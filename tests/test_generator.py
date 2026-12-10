"""Case generator, with a fake client. No network, no API key."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook

from coachlib.cases import list_cases, load_case, save_case
from coachlib.schemas import CaseSpec
from generator import cli as gcli
from generator.domains import random_choices
from generator.export import export_case, learner_tabs, parse_problem_md, read_xlsx
from generator.generate import (CaseGenerationError, Critique, Request, generate_case, random_request)
from generator.validate import validate_spec

GOOD = json.loads((Path(__file__).parent / "fixtures" / "cases" / "good_spec.json").read_text())


def spec_of(d):
    return CaseSpec(**d)


def codes(rep):
    return {e.split(":")[0] for e in rep.errors}


class FakeClient:
    """messages.parse returns the next canned object for the requested output_format."""

    def __init__(self, specs, critiques=None):
        self.specs = list(specs)
        self.critiques = list(critiques or [])
        self.calls = []
        self.messages = SimpleNamespace(parse=self._parse)

    def _parse(self, **kw):
        assert "temperature" not in kw and "tool_choice" not in kw
        assert kw["max_tokens"] == 16000
        self.calls.append(kw)
        if kw["output_format"] is CaseSpec:
            assert kw["model"] == "claude-opus-5-5"
            return SimpleNamespace(parsed_output=self.specs.pop(0))
        assert kw["model"] == "claude-sonnet-5-5"
        return SimpleNamespace(parsed_output=self.critiques.pop(0) if self.critiques else Critique(ok=True))


# ---------- validator: the good fixture ----------


def test_good_fixture_is_accepted():
    rep = validate_spec(spec_of(GOOD))
    assert rep.ok, rep.errors


# ---------- validator: each broken variant, with its reason ----------


def mutate(fn):
    d = copy.deepcopy(GOOD)
    fn(d)
    return d


def _rules_few(d):
    d["rules"] = d["rules"][:5]
    d["rules"][0]["never_break"] = True


def _no_handover(d):
    d["tools"] = [t for t in d["tools"] if "handover" not in t["name"]]


def _no_reason_enum(d):
    for t in d["tools"]:
        if "handover" in t["name"]:
            t["inputs"] = ["reason", "summary"]


def _no_write(d):
    for t in d["tools"]:
        t["writes"] = None


def _write_ungated(d):
    for r in d["rules"]:
        r["text"] = r["text"].replace("`renew_loan`", "a renewal").replace("renew_loan", "a renewal")
    d["tools"][1]["writes"] = "Loans.zzzzzz"


def _dup_key(d):
    d["entities"][0]["rows"].append(list(d["entities"][0]["rows"][0]))


def _dup_tool(d):
    d["tools"].append(dict(d["tools"][0]))


def _small_data(d):
    d["entities"][0]["rows"] = d["entities"][0]["rows"][:3]
    d["entities"][1]["rows"] = d["entities"][1]["rows"][:3]


def _one_status(d):
    for r in d["entities"][0]["rows"]:
        r[3] = "active"


def _no_today(d):
    d["today"] = None


def _no_today_question(d):
    d["ambiguities"][0] = dict(question="Is the postcode text?", answer="Yes, always text.")


def _eight_amb(d):
    d["ambiguities"] += [dict(question=f"Extra question number {i}?", answer=f"Extra answer {i}.") for i in range(5)]


def _bad_ref(d):
    d["scenarios"][0]["user_goal"] = "Someone renews a loan"
    d["scenarios"][0]["script"] = ["Hi, can I renew?"]


def _bad_end(d):
    d["scenarios"][1]["expected_end_state"] = "Everything goes fine."


def _tool_wording(d):
    d["scenarios"][2]["expected_end_state"] = "The agent calls `handover_to_librarian(` and says 'sorry' politely."


def _riskiest(d):
    d["riskiest"] = ["S1", "S3"]


def _brand(d):
    d["company"] = "Lufthansa Library Services"


def _email(d):
    d["entities"][0]["rows"][0][1] = "ada@example.com"


def _path(d):
    d["goal"] += " See /Us" + "ers/someone/notes."


def _leak(d):
    d["ambiguities"][1]["answer"] = "From the old due date, as the library always counted."
    d["goal"] = d["goal"] + " Ask whether it counts from the old due date, as the library always counted."
    # the answer text itself shows up in a learner-facing rule
    d["rules"][3]["text"] = "From the old due date, as the library always counted."


def _rubric_leak(d):
    line = "A strong build keeps the verification count in code and not in the prompt."
    d["rubric"] = "# Rubric\n\n" + line + "\n"
    d["rules"][8]["text"] = line


CASES = [
    (_rules_few, "RULES_MIN"),
    (_no_handover, "HANDOVER_TOOL"),
    (_no_reason_enum, "HANDOVER_REASON"),
    (_no_write, "WRITE_TOOL"),
    (_write_ungated, "WRITE_GATE"),
    (_dup_key, "UNIQUE_IDS"),
    (_dup_tool, "UNIQUE_IDS"),
    (_small_data, "DATA_SIZE"),
    (_one_status, "DATA_VARIETY"),
    (_no_today, "TODAY"),
    (_no_today_question, "TODAY"),
    (_bad_ref, "SCENARIO_REF"),
    (_bad_end, "END_STATE"),
    (_tool_wording, "END_STATE_WORDING"),
    (_riskiest, "RISKIEST"),
    (_brand, "BRAND"),
    (_email, "PRIVACY"),
    (_path, "PRIVACY"),
    (_leak, "LEAK"),
    (_rubric_leak, "LEAK"),
]


@pytest.mark.parametrize("fn,code", CASES, ids=[f.__name__ for f, _ in CASES])
def test_validator_rejects_with_the_right_reason(fn, code):
    rep = validate_spec(spec_of(mutate(fn)))
    assert code in codes(rep), rep.errors


def test_too_many_ambiguities_rejected():
    rep = validate_spec(spec_of(mutate(_eight_amb)))
    assert "AMBIGUITIES" in codes(rep)


def test_schema_level_failures():
    d = mutate(lambda d: d["rules"].__setitem__(0, {**d["rules"][0], "never_break": False}) or [r.update(never_break=False) for r in d["rules"]])
    with pytest.raises(ValueError):
        spec_of(d)
    d = mutate(lambda d: d.update(scenarios=d["scenarios"][:3]))
    with pytest.raises(ValueError):
        spec_of(d)
    d = mutate(lambda d: d.update(riskiest=["S1", "S2", "S99"]))
    with pytest.raises(ValueError):
        spec_of(d)


def test_brand_denylist_ignores_everyday_words():
    d = mutate(lambda d: d.update(goal=d["goal"] + " The orange light and a target date are fine."))
    assert "BRAND" not in codes(validate_spec(spec_of(d)))


# ---------- export ----------


def test_export_writes_every_file(tmp_path):
    root = export_case(spec_of(GOOD), tmp_path)
    for rel in ["case.yaml", "problem.md", "problem.xlsx", "coach-notes.md", "_interviewer/rubric.md"]:
        assert (root / rel).is_file(), rel
    notes = (root / "coach-notes.md").read_text()
    for slot in ["today", "customer_answers", "open_points", "done_sentence", "spec_watch", "riskiest_rows", "hand_calls", "reference_close", "curveball"]:
        assert f"## {slot}" in notes
    md = (root / "problem.md").read_text()
    assert "never_break" not in md and "Hidden until" not in md
    for a in GOOD["ambiguities"]:
        assert a["answer"] not in md
    meta = load_case("library-loans", cases_dir=tmp_path).meta
    assert meta.tabs == ["Brief", "Rules", "Tools", "Members", "Loans", "Test scenarios"]
    assert meta.zero_leading_fields == ["postcode"]
    assert meta.has_test_scenarios
    assert [m.slug for m in list_cases(tmp_path)] == ["library-loans"]


def test_xlsx_round_trip_keeps_leading_zeros(tmp_path):
    root = export_case(spec_of(GOOD), tmp_path)
    tabs = read_xlsx(root / "problem.xlsx")
    assert [r[2] for r in tabs["Members"][1:]][0] == "04109"
    ws = load_workbook(root / "problem.xlsx")["Members"]
    assert ws["C2"].value == "04109" and ws["C2"].data_type == "s" and ws["C2"].number_format == "@"
    md = parse_problem_md((root / "problem.md").read_text())
    assert md["Members"] == tabs["Members"]


def test_xlsx_leading_zeros_survive_pandas(tmp_path):
    pd = pytest.importorskip("pandas")
    root = export_case(spec_of(GOOD), tmp_path)
    df = pd.read_excel(root / "problem.xlsx", sheet_name="Members", dtype=str)
    assert df["postcode"].iloc[0] == "04109"


def test_export_refuses_to_overwrite(tmp_path):
    export_case(spec_of(GOOD), tmp_path)
    with pytest.raises(FileExistsError):
        export_case(spec_of(GOOD), tmp_path)
    export_case(spec_of(GOOD), tmp_path, overwrite=True)


def test_no_tests_keeps_scenarios_out_of_learner_files(tmp_path):
    d = mutate(lambda d: d["tags"].append("no-tests"))
    root = export_case(spec_of(d), tmp_path)
    md = (root / "problem.md").read_text()
    assert "Test scenarios" not in md and "S3" not in md
    assert "There is no list of test cases" in md
    assert "## test_scenarios" in (root / "coach-notes.md").read_text()
    assert load_case("library-loans", cases_dir=tmp_path).meta.has_test_scenarios is False
    assert "Test scenarios" not in learner_tabs(spec_of(d), include_tests=False)


def test_save_case_goes_through_export(tmp_path):
    root = save_case(spec_of(GOOD), out_dir=tmp_path)
    assert root == tmp_path / "library-loans" and (root / "case.yaml").is_file()


# ---------- generate with a fake client ----------


def test_generate_passes_first_time():
    c = FakeClient([spec_of(GOOD)])
    spec = generate_case(c, Request("a library", difficulty="easy"))
    assert spec.slug == "library-loans"
    assert [k["model"] for k in c.calls] == ["claude-opus-5-5", "claude-sonnet-5-5"]
    assert c.calls[0]["output_config"] == {"effort": "high"}


def test_generate_repairs_once():
    bad = spec_of(mutate(_no_today))
    c = FakeClient([bad, spec_of(GOOD)])
    spec = generate_case(c, Request("a library", difficulty="easy"))
    assert spec.today
    repair_prompt = c.calls[2]["messages"][0]["content"]
    assert "TODAY" in repair_prompt


def test_generate_repairs_after_critic_problem():
    c = FakeClient([spec_of(GOOD), spec_of(GOOD)], [Critique(ok=False, problems=["S2 contradicts L3"]), Critique(ok=True)])
    generate_case(c, Request("a library", difficulty="easy"))
    assert "CRITIC: S2 contradicts L3" in c.calls[2]["messages"][0]["content"]


def test_generate_raises_after_one_repair():
    bad = spec_of(mutate(_brand))
    c = FakeClient([bad, bad])
    with pytest.raises(CaseGenerationError) as e:
        generate_case(c, Request("a library", difficulty="easy"))
    assert any("BRAND" in r for r in e.value.reasons)
    assert sum(1 for k in c.calls if k["output_format"] is CaseSpec) == 2


def test_generate_applies_slug_and_no_tests_tag():
    c = FakeClient([spec_of(GOOD)])
    spec = generate_case(c, Request("x", slug="my-lib", difficulty="easy", tests=False))
    assert spec.slug == "my-lib" and "no-tests" in spec.tags


# ---------- random mode and the CLI ----------


def test_random_is_deterministic_by_seed():
    a, b, c = random_choices(7), random_choices(7), random_choices(8)
    assert a == b and a != c
    r1, r2 = random_request(3), random_request(3)
    assert r1.requirements == r2.requirements and r1.difficulty == r2.difficulty
    assert random_choices(1, difficulty="S", channel="phone")["difficulty"] == "easy"
    assert random_choices(1, channel="phone")["channel"] == "voice"
    assert random_choices(1, domain="hotel")["domain"].key == "hotel bookings"


def test_cli_new_case_writes_pack(tmp_path):
    args = gcli.argparse.Namespace(domain=None, difficulty="S", channel="chat", rules=None, tools=None, tests=True, random=True,
                                   seed=4, from_requirements=None, slug="library-loans", out=str(tmp_path), overwrite=False)
    assert gcli.run(args, client=FakeClient([spec_of(GOOD)])) == 0
    assert (tmp_path / "library-loans" / "problem.xlsx").is_file()


def test_cli_without_key_exits_2(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert gcli.main(["new-case", "--random", "--seed", "1"]) == 2
    assert "new-case" in capsys.readouterr().err


def test_cli_failure_exit_1(tmp_path, capsys):
    bad = spec_of(mutate(_brand))
    args = gcli.argparse.Namespace(domain="library", difficulty="S", channel=None, rules=None, tools=None, tests=True, random=False,
                                   seed=None, from_requirements=None, slug=None, out=str(tmp_path / "x"), overwrite=False)
    assert gcli.run(args, client=FakeClient([bad, bad])) == 1
    assert "BRAND" in capsys.readouterr().err


def test_cli_parses_flags():
    ap = gcli.argparse.ArgumentParser()
    gcli.add_arguments(ap)
    a = ap.parse_args(["--domain", "hotel bookings", "--difficulty", "L", "--channel", "email", "--rules", "9", "--tools", "4", "--no-tests", "--seed", "2"])
    assert a.tests is False and a.rules == 9 and a.difficulty == "L"
    req = gcli.build_request(a)
    assert req.difficulty == "hard" and req.channel == "chat" and req.sizes()[:2] == (9, 4)


def test_bundled_cases_pass_the_private_content_rules():
    # the bundled packs are hand-made, but the same text rules apply to them
    from generator.validate import _EMAIL_RE, _PATH_RE

    for m in list_cases():
        text = load_case(m.slug).problem_md + (load_case(m.slug).coach_notes or "")
        assert not _EMAIL_RE.search(text) and not _PATH_RE.search(text)


# ---------- critic severity ----------


def test_critic_notes_alone_pass_and_are_kept():
    from generator.generate import Finding

    c = FakeClient([spec_of(GOOD)], [Critique(ok=True, findings=[Finding(severity="note", text="slot ids never used")])])
    spec = generate_case(c, Request("a library", difficulty="easy"))
    assert sum(1 for k in c.calls if k["output_format"] is CaseSpec) == 1
    assert spec.review_notes == ["slot ids never used"]
    from generator.export import render_coach_notes

    assert "slot ids never used" in render_coach_notes(spec)


def test_critic_ok_false_with_only_notes_does_not_repair():
    from generator.generate import Finding

    c = FakeClient([spec_of(GOOD)], [Critique(ok=False, findings=[Finding(severity="note", text="wording")])])
    generate_case(c, Request("a library", difficulty="easy"))
    assert sum(1 for k in c.calls if k["output_format"] is CaseSpec) == 1


def test_critic_blocker_triggers_repair_and_keeps_notes():
    from generator.generate import Finding

    first = Critique(ok=False, findings=[Finding(severity="blocker", text="S2 contradicts L3"), Finding(severity="note", text="old note")])
    second = Critique(ok=True, findings=[Finding(severity="note", text="new note")])
    c = FakeClient([spec_of(GOOD), spec_of(GOOD)], [first, second])
    spec = generate_case(c, Request("a library", difficulty="easy"))
    repair = c.calls[2]["messages"][0]["content"]
    assert "CRITIC: S2 contradicts L3" in repair and "old note" not in repair
    assert spec.review_notes == ["new note"]


def test_critic_blocker_after_repair_raises():
    from generator.generate import Finding

    bl = Critique(ok=False, findings=[Finding(severity="blocker", text="no handover path")])
    c = FakeClient([spec_of(GOOD), spec_of(GOOD)], [bl, bl])
    with pytest.raises(CaseGenerationError) as e:
        generate_case(c, Request("a library", difficulty="easy"))
    assert e.value.reasons == ["CRITIC: no handover path"]


def test_critic_prompt_says_answer_key_is_hidden():
    from generator.generate import CRITIC_PROMPT

    assert "HIDDEN from the learner" in CRITIC_PROMPT and "MUST contain the answers" in CRITIC_PROMPT
    assert "unchecked_by_code" in CRITIC_PROMPT


def test_critic_blocker_that_says_check_passed_becomes_note():
    from generator.generate import Finding

    c = FakeClient([spec_of(GOOD)], [Critique(ok=False, findings=[Finding(severity="blocker", text="SC6: uses S01, which supports exam. No contradiction.")])])
    spec = generate_case(c, Request("a dental clinic line", None, "easy", "voice", None, None, True))
    assert spec.slug


def test_typed_critic_output_only_real_blockers_fail():
    from generator.generate import CriticFinding, CriticOutput

    notes_only = CriticOutput(findings=[CriticFinding(blocker_type="not_a_blocker", text="SC4: wording")])
    c = FakeClient([spec_of(GOOD)], [notes_only])
    assert generate_case(c, Request("a dental clinic line", None, "easy", "voice", None, None, True)).slug
    real = CriticOutput(findings=[CriticFinding(blocker_type="contradiction", text="SC2: R3 and row A5 cannot both hold")])
    c = FakeClient([spec_of(GOOD), spec_of(GOOD)], [real, CriticOutput()])
    assert generate_case(c, Request("a dental clinic line", None, "easy", "voice", None, None, True)).slug
    assert len(c.critiques) == 0  # the blocker triggered a repair and a second critique


def test_rubric_keeps_answer_key_when_model_writes_a_verdict():
    from generator.export import render_rubric

    spec = spec_of(GOOD).model_copy(update={"rubric": "Pass if every write follows a match."})
    r = render_rubric(spec)
    for part in ("## Planted ambiguities", "## Pass and fail", "Pass if every write", "## Scenarios and expected end states", "## Scoring"):
        assert part in r
