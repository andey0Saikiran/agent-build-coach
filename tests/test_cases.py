"""Bundled case packs: they load, they are consistent, and nothing private or hidden leaks into learner files."""
import re
from pathlib import Path

import pytest

from coachlib import CASES_DIR
from coachlib.cases import case_path, list_cases, load_case, load_rubric, render_index
from generator.export import parse_problem_md, read_xlsx, zero_leading_columns
from generator.validate import _BRAND_CASED_RE, _BRAND_RE

SLUGS = ["airline-changes", "courier-hotline", "insurance-claims", "isp-troubleshooting"]
KNOWN_SLOTS = {"today", "customer_answers", "open_points", "done_sentence", "spec_watch", "riskiest_rows",
               "hand_calls", "reference_close", "curveball", "this_case"}


def test_list_cases_sorted_and_complete():
    metas = list_cases()
    assert [m.slug for m in metas] == SLUGS


@pytest.mark.parametrize("slug", SLUGS)
def test_load_case_fields(slug):
    pack = load_case(slug)
    m = pack.meta
    assert m.slug == slug and m.company and m.agent_name
    assert m.channel in {"voice", "chat"}
    assert pack.problem_md.startswith("# ")
    assert pack.problem_xlsx and pack.problem_xlsx.is_file()
    assert pack.coach_notes
    assert pack.rubric is None  # hidden unless asked for


@pytest.mark.parametrize("slug", SLUGS)
def test_rubric_only_on_request(slug):
    text = load_rubric(slug)
    assert text and "rubric" in text.lower()
    assert load_case(slug, include_rubric=True).rubric == text
    pack = load_case(slug)
    assert text.strip().splitlines()[2] not in (pack.problem_md + (pack.coach_notes or ""))


@pytest.mark.parametrize("bad", ["../etc", "nope", "a/b", "", "UPPER", "-x"])
def test_bad_slug_is_key_error(bad):
    with pytest.raises(KeyError):
        load_case(bad)
    with pytest.raises(KeyError):
        case_path(bad)


@pytest.mark.parametrize("slug", SLUGS)
def test_md_and_xlsx_hold_the_same_cells(slug):
    pack = load_case(slug)
    md = parse_problem_md(pack.problem_md)
    xl = read_xlsx(pack.problem_xlsx)
    assert list(md) == pack.meta.tabs
    assert list(xl) == pack.meta.tabs
    for tab in md:
        assert md[tab] == xl[tab], tab


@pytest.mark.parametrize("slug", SLUGS)
def test_zero_leading_fields_match_data_and_stay_text(slug):
    pack = load_case(slug)
    xl = read_xlsx(pack.problem_xlsx)
    assert pack.meta.zero_leading_fields == zero_leading_columns(xl)
    from openpyxl import load_workbook

    wb = load_workbook(pack.problem_xlsx)
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                assert c.value is None or isinstance(c.value, str), (ws.title, c.coordinate)


def test_leading_zero_examples():
    courier = read_xlsx(load_case("courier-hotline").problem_xlsx)["Parcels"]
    zips = {r[4] for r in courier[1:]}
    assert {"04109", "01067"} <= zips
    assert "delivery_postcode" in load_case("courier-hotline").meta.zero_leading_fields
    assert load_case("airline-changes").meta.zero_leading_fields == ["ticket_no"]
    assert load_case("isp-troubleshooting").meta.zero_leading_fields == ["phone"]


@pytest.mark.parametrize("slug", SLUGS)
def test_coach_notes_sections(slug):
    from coachlib.method import notes_sections

    sec = notes_sections(load_case(slug).coach_notes)
    assert set(sec) <= KNOWN_SLOTS
    for need in ("today", "customer_answers", "open_points", "done_sentence", "spec_watch",
                 "riskiest_rows", "hand_calls", "reference_close", "curveball"):
        assert sec.get(need), f"{slug}: missing {need}"
    # three hand-call scripts
    assert len(re.findall(r"^\*\*.+\*\*$", sec["hand_calls"], re.M)) == 3


@pytest.mark.parametrize("slug", SLUGS)
def test_has_test_scenarios_matches_tabs(slug):
    m = load_case(slug).meta
    assert m.has_test_scenarios == ("Test scenarios" in m.tabs)
    assert m.has_test_scenarios == (slug != "courier-hotline")


def _all_case_files():
    for p in Path(CASES_DIR).rglob("*"):
        if p.is_file() and p.suffix in {".md", ".yaml"}:
            yield p
    yield from (p for p in (Path(__file__).parent / "fixtures").rglob("*.json"))


def test_no_private_content_anywhere():
    bad = re.compile("par" + "loa|/Us" + "ers/|@[a-z0-9-]+\\.[a-z]{2,}|\\bSa" + "i\\b|sai" + "kiran", re.I)
    for p in _all_case_files():
        text = p.read_text(encoding="utf-8")
        assert not bad.search(text), p
        assert not _BRAND_RE.search(text) and not _BRAND_CASED_RE.search(text), p


def test_no_private_content_in_xlsx():
    for slug in SLUGS:
        for rows in read_xlsx(load_case(slug).problem_xlsx).values():
            for r in rows:
                for c in r:
                    assert not re.search("par" + "loa|/Us" + "ers/|@\\w+\\.\\w+", c, re.I)


@pytest.mark.parametrize("slug", SLUGS)
def test_learner_files_hold_no_coach_text(slug):
    pack = load_case(slug, include_rubric=True)
    learner = re.sub(r"\s+", " ", pack.problem_md.lower())
    for line in pack.rubric.splitlines():
        line = line.strip(" #-*|>0123456789.")
        if len(line) >= 50:
            assert re.sub(r"\s+", " ", line.lower()) not in learner
    for w in ("never_break", "coach notes", "planted ambiguit"):
        assert w not in learner


def test_courier_has_the_documented_tabs_and_counts():
    tabs = read_xlsx(load_case("courier-hotline").problem_xlsx)
    assert (len(tabs["Brief"]) - 1, len(tabs["Rules"]) - 1, len(tabs["Parcels"]) - 1) == (11, 11, 10)


def test_insurance_rows():
    tabs = read_xlsx(load_case("insurance-claims").problem_xlsx)
    assert len(tabs["Test scenarios"]) - 1 == 12 and len(tabs["Policies"]) - 1 == 13


def test_index_is_in_sync():
    assert (Path(CASES_DIR) / "INDEX.md").read_text(encoding="utf-8") == render_index()
    for s in SLUGS:
        assert f"`{s}`" in render_index()


def test_airline_data_is_consistent():
    t = read_xlsx(load_case("airline-changes").problem_xlsx)
    flights = {r[0]: r for r in t["Flights"][1:]}
    for r in t["Bookings"][1:]:
        assert r[7] in flights
    by = {r[0]: r for r in t["Bookings"][1:]}
    assert by["B6J5CU"][6] == "cancelled"
    # T3: 75 fee + (275 - 140) fare difference = 210
    assert 75 + int(flights["SN416"][5]) - int(by["M4TR2B"][5]) == 210
    # T5: departs 90 minutes after the 10:00 clock
    assert flights["SN118"][3] == "2026-12-07 11:30"
