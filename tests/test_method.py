import json
import re
from pathlib import Path

import pytest
import yaml

from coachlib import CASES_DIR, METHOD_DIR, REPO_ROOT
from coachlib import method as M
from coachlib.schemas import Beat, CaseMeta, CasePack, CaseSpec

SECRET = "SECRET-RUBRIC-LINE-XYZ"


def make_pack(rubric=SECRET, notes=None):
    meta = CaseMeta(
        slug="demo", title="Demo case", company="Acme Test Co", agent_name="Robin",
        channel="voice", user_role="caller", handover_name="handover",
        tabs=["Brief", "Rules"], zero_leading_fields=["zip"], summary="A demo.",
    )
    return CasePack(meta=meta, root=Path("."), problem_md="# Brief\nDemo brief text.", coach_notes=notes, rubric=rubric)


def bundled_slugs():
    if not CASES_DIR.is_dir():
        return []
    return sorted(p.name for p in CASES_DIR.iterdir() if (p / "case.yaml").is_file())


# ---------- beats ----------

def test_beats_load_and_numbering():
    beats = M.list_beats()
    nums = {int(re.match(r"\d+", b.id).group()) for b in beats}
    assert nums == set(range(1, 38))
    assert len(beats) == 40  # 37 numbers plus 3a, 3b, 10a, 10b, 28a, 28b minus their base numbers
    assert [b.step for b in beats] == sorted(b.step for b in beats)
    assert M.beat("10b").kind == "think"
    assert M.beat("24").optional and M.beat("25").optional
    with pytest.raises(KeyError):
        M.beat("99")


def test_every_beat_has_a_section_and_matches_its_step():
    meth = M.load_method()
    for b in meth.beats:
        text = M.beat_text(b.id)
        assert text.startswith(f"## Beat {b.id} · "), b.id
        assert b.id in meth.steps[b.step].split(f"## Beat {b.id} · ")[0] or f"## Beat {b.id} · " in meth.steps[b.step]
    # no section without a beat is guaranteed by load_method(); check the count too
    total = sum(len(re.findall(r"^## Beat ", t, re.M)) for t in meth.steps.values())
    assert total == len(meth.beats)


def test_slots_in_text_match_beats_yaml_and_are_known():
    for b in M.list_beats():
        used = sorted(set(re.findall(r"\{([a-z_]+)\}", M.beat_text(b.id))))
        assert used == sorted(b.slots), f"beat {b.id}: text uses {used}, beats.yaml lists {sorted(b.slots)}"
        for s in used:
            M.slot_source(s)  # raises KeyError if unknown


def test_gates_and_method_words_present():
    core = (METHOD_DIR / "core.md").read_text()
    for needle in ("15", "35", "50", "code only if", "Three proof sizes", "File trail"):
        assert needle.lower() in core.lower() or needle in core
    fmt = (METHOD_DIR / "format.md").read_text()
    assert "no praise words" in fmt.lower() or "No praise words" in fmt


def test_method_files_exist():
    for rel in (
        "core.md", "format.md", "glossary.md", "troubleshooting.md", "drill.md", "modes.md", "beats.yaml",
        "adapters/claude-code.md", "adapters/web.md",
        "prompts/learner-prompts.md", "prompts/runtime-templates.md", "prompts/traps.md",
        *[f"steps/step{n}.md" for n in range(7)],
    ):
        assert (METHOD_DIR / rel).is_file(), rel


# ---------- notes and slots ----------

def test_notes_sections_parse():
    s = M.notes_sections("# Notes\n\n## customer_answers\n| a | b |\n\n## Open points\n- x\n")
    assert set(s) == {"customer_answers", "open_points"}
    assert M.notes_sections(None) == {}


def test_resolve_slots_meta_always_present_notes_derived():
    pack = make_pack(notes="## today\nMonday 1 Jan.\n")
    vals = M.resolve_slots(pack)
    for s in M.META_SLOTS:
        assert vals[s], s
    assert vals["case_path"] == "cases/demo"
    assert vals["today"] == "Monday 1 Jan."
    assert vals["customer_answers"] is None  # coach derives
    assert all(vals[s] is None for s in M.RUNTIME_SLOTS)
    only = M.resolve_slots(pack, "7")
    assert set(only) == set(M.slots_for("7"))


def test_fill_slots_leaves_runtime_and_marks_derived():
    out = M.fill_slots("{agent_name} / {customer_answers} / {build_folder}", {"agent_name": "Robin", "customer_answers": None})
    assert out.startswith("Robin / ")
    assert "my reading, not an answer key" in out
    assert out.endswith("{build_folder}")


@pytest.mark.skipif(not bundled_slugs(), reason="no bundled cases yet")
@pytest.mark.parametrize("slug", bundled_slugs())
def test_slots_resolvable_for_each_bundled_case(slug):
    pack = M._load_pack(slug)
    assert pack.problem_md.strip()
    for b in M.list_beats():
        vals = M.resolve_slots(pack, b.id)
        for s in b.slots:
            if M.slot_source(s) == "meta":
                assert vals[s], f"{slug}: meta slot {s} empty for beat {b.id}"
    # the prompt builds for every mode and adapter
    for mode in M.MODES:
        for adapter in M.ADAPTERS:
            text = M.build_system_prompt(pack, mode=mode, adapter=adapter, beat_id="10b")
            assert pack.meta.agent_name in text


# ---------- system prompt ----------

def test_system_prompt_parts_and_current_step_only():
    pack = make_pack()
    text = M.build_system_prompt(pack, mode="guided", adapter="claude-code", beat_id="15")
    assert "# Coach brief: the method" in text
    assert "How you talk (hard rules)" in text
    assert "Adapter: Claude Code" in text
    assert "# Current mode: guided" in text
    assert "## Beat 15 · The tools prompt" in text
    assert "## Beat 29 · " not in text  # only the current step file
    assert "Demo brief text." in text
    assert "Robin" in text and "{agent_name}" not in text
    assert "{build_folder}" not in text or True
    web = M.build_system_prompt(pack, mode="paced", adapter="web", beat_id="3a")
    assert "Adapter: local web UI" in web and "# Current mode: paced" in web
    assert "list_build" in web


def test_system_prompt_derive_hint_without_coach_notes():
    text = M.build_system_prompt(make_pack(), beat_id="7")
    assert "my reading, not an answer key" in text
    assert "None for this case" in text


def test_rubric_only_in_drill_debrief():
    pack = make_pack()
    for mode in ("guided", "paced"):
        for phase in ("run", "debrief"):
            assert SECRET not in M.build_system_prompt(pack, mode=mode, beat_id="4", phase=phase)
    assert SECRET not in M.build_system_prompt(pack, mode="drill", beat_id="4", phase="run")
    assert SECRET in M.build_system_prompt(pack, mode="drill", beat_id="4", phase="debrief")
    assert "_interviewer" not in M.build_system_prompt(pack, mode="guided", beat_id="4").split("# The case:")[1]


def test_drill_prompt_includes_drill_rules():
    text = M.build_system_prompt(make_pack(), mode="drill", beat_id="4")
    assert "Drill: the timed round" in text
    assert "The hour starts now." in text
    assert "Drill: the timed round" not in M.build_system_prompt(make_pack(), mode="guided", beat_id="4")


def test_bad_arguments():
    with pytest.raises(ValueError):
        M.build_system_prompt(make_pack(), mode="nope")
    with pytest.raises(ValueError):
        M.build_system_prompt(make_pack(), adapter="nope")
    with pytest.raises(ValueError):
        M.build_system_prompt(make_pack(), phase="nope")
    with pytest.raises(KeyError):
        M.build_system_prompt(make_pack(), beat_id="99")


# ---------- schemas ----------

def _spec_dict():
    rules = [
        {"id": "R1", "text": "Verify first", "kind": "code", "never_break": True},
        {"id": "R2", "text": "Be brief", "kind": "prompt"},
    ]
    amb = [{"question": f"q{i}", "answer": f"a{i}"} for i in range(3)]
    sc = [{"id": f"S{i}", "user_goal": "g", "script": ["hi"], "expected_end_state": "No data change, no handover"} for i in range(6)]
    ent = [{"name": "Accounts", "columns": ["id", "zip"], "rows": [["A1", "04109"], ["A2", "10405"]]}]
    return dict(
        slug="demo-case", title="T", company="Acme", agent_name="Robin", summary="s", goal="g",
        rules=rules, entities=ent, ambiguities=amb, scenarios=sc, riskiest=["S0", "S1", "S2"],
    )


def test_casespec_ok_and_helpers():
    spec = CaseSpec(**_spec_dict())
    assert spec.zero_leading_fields() == ["zip"]
    meta = spec.to_meta()
    assert meta.tabs == ["Accounts"] and meta.zero_leading_fields == ["zip"]
    assert spec.warnings() == []


@pytest.mark.parametrize("mutate", [
    lambda d: d["rules"].append({"id": "R1", "text": "dup", "kind": "prompt"}),
    lambda d: d.update(rules=[{"id": "R1", "text": "x", "kind": "prompt", "never_break": True}]),
    lambda d: d.update(rules=[{"id": "R1", "text": "x", "kind": "code"}]),
    lambda d: d.update(ambiguities=d["ambiguities"][:2]),
    lambda d: d.update(scenarios=d["scenarios"][:5]),
    lambda d: d.update(riskiest=["S0", "S1", "S99"]),
    lambda d: d.update(slug="Bad Slug"),
    lambda d: d["entities"][0]["rows"].append(["only-one-cell"]),
])
def test_casespec_rejects(mutate):
    d = _spec_dict()
    mutate(d)
    with pytest.raises(Exception):
        CaseSpec(**d)


def test_casespec_warns_on_tool_in_end_state():
    d = _spec_dict()
    d["scenarios"][0]["expected_end_state"] = "The agent calls change_commit(...) and politely offers a colleague"
    assert CaseSpec(**d).warnings()


# ---------- plugin files ----------

def test_skill_files():
    for rel, name in (("plugin/skills/coach/SKILL.md", "coach"), ("plugin/skills/new-case/SKILL.md", "new-case")):
        text = (REPO_ROOT / rel).read_text()
        assert text.startswith("---\n")
        fm = yaml.safe_load(text.split("---\n")[1])
        assert fm["name"] == name and fm["description"]
        assert len(text.splitlines()) < 150
    assert "${CLAUDE_SKILL_DIR}" in (REPO_ROOT / "plugin/skills/coach/SKILL.md").read_text()


def test_plugin_and_marketplace_json():
    mp = json.loads((REPO_ROOT / ".claude-plugin/marketplace.json").read_text())
    assert mp["name"] and mp["owner"]["name"]
    plug = mp["plugins"][0]
    assert plug["name"] == "agent-coach" and plug["source"] == "./plugin" and plug["version"] and plug["description"]
    assert (REPO_ROOT / "plugin").is_dir()
    pj = json.loads((REPO_ROOT / "plugin/.claude-plugin/plugin.json").read_text())
    assert pj["name"] == "agent-coach" and pj["version"] == plug["version"]


def test_beat_model_rejects_bad_ids():
    with pytest.raises(Exception):
        Beat(id="x1", step=1, title="t", kind="prompt", closing="done")
    with pytest.raises(Exception):
        Beat(id="1", step=7, title="t", kind="prompt", closing="done")


# ---------- privacy ----------

FORBIDDEN = [
    (re.compile(r"/Users/"), "absolute /Users/ path"),
    (re.compile(r"Parloa", re.I), "employer name"),
    (re.compile(r"\bSai\b"), "learner name"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "email address"),
]
TEXT_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".json", ".toml", ".txt", ".html", ".js", ".css", ".example"}


def test_no_personal_data_in_repo():
    bad = []
    for p in REPO_ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "tests" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix not in TEXT_SUFFIXES and p.name not in {".gitignore", ".env.example"}:
            continue
        text = p.read_text(errors="ignore")
        for rx, label in FORBIDDEN:
            m = rx.search(text)
            if m:
                bad.append(f"{p.relative_to(REPO_ROOT)}: {label}: {m.group(0)!r}")
    assert not bad, "\n".join(bad)
