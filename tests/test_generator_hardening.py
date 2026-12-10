import argparse, re
from pathlib import Path

import pydantic
import pytest

from coachlib import cases as cases_mod
from coachlib.schemas import CaseSpec
from generator import cli
from generator.generate import CaseGenerationError, Request, generate_case

ROOT = Path(__file__).resolve().parent.parent


def test_readme_and_docs_tables_match_cases():
    metas = cases_mod.list_cases()
    assert metas
    readme = (ROOT / "README.md").read_text()
    docs = (ROOT / "docs" / "cases.md").read_text()
    for m in metas:
        row = next(l for l in readme.splitlines() if l.startswith("|") and f"| {m.agent_name} |" in l)
        assert row.rstrip().endswith(f"| {m.difficulty} |"), (m.slug, row)
        drow = next(l for l in docs.splitlines() if l.startswith("|") and f"| {m.agent_name} |" in l)
        assert f"| {m.channel} |" in drow, (m.slug, drow)


def _args(**kw):
    d = dict(domain=None, difficulty=None, channel=None, rules=None, tools=None, tests=True, random=True,
             seed=1, from_requirements=None, slug=None, out=None, overwrite=False)
    d.update(kw)
    return argparse.Namespace(**d)


def test_bad_slug_rejected(tmp_path):
    assert cli.run(_args(slug="../x"), client=object()) == 1


def test_export_never_deletes_foreign_folder(tmp_path):
    import json
    from generator import export
    good = json.loads((Path(__file__).parent / "fixtures" / "cases" / "good_spec.json").read_text())
    spec = CaseSpec.model_validate({**good, "slug": "keep"})
    victim = tmp_path / "keep"
    victim.mkdir()
    (victim / "f.txt").write_text("x")
    with pytest.raises(FileExistsError):
        export.export_case(spec, tmp_path, overwrite=True)
    assert (victim / "f.txt").exists()


def test_parse_validation_error_becomes_repair(monkeypatch):
    try:
        CaseSpec.model_validate({})
    except pydantic.ValidationError as e:
        err = e
    calls = []

    class Msgs:
        def parse(self, **kw):
            calls.append(kw)
            raise err

    class C:
        messages = Msgs()

    with pytest.raises(CaseGenerationError):
        generate_case(C(), Request("Domain: x."), use_critic=False)
    assert len(calls) == 2  # first pass failed, one repair round was tried
