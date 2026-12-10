"""Cross-workstream wiring checks. No API calls."""
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from fastapi.testclient import TestClient

from coachlib import CASES_DIR, METHOD_DIR, REPO_ROOT
from coachlib import method as M
from coachlib.cases import list_cases, load_case, load_rubric
from coachlib.web.app import create_app
from coachlib.web.coach_runtime import CoachRuntime

SLUGS = [c.slug for c in list_cases()]
GOOD = 'Step 0 of 6 · Set the stage · beat 1 of 37\n\nOpen your build session in the folder you chose.\n\nType "done" when Claude has stopped.'


def test_cases_present():
    assert len(SLUGS) >= 4


@pytest.mark.parametrize("slug", SLUGS)
def test_every_case_loads(slug):
    p = load_case(slug)
    assert p.meta.slug == slug and p.problem_md.strip()
    assert p.rubric is None  # hidden by default
    assert (CASES_DIR / slug / "case.yaml").is_file()


BEATS = ["1", "3a", "10a", "20", "37"]


@pytest.mark.parametrize("slug", SLUGS)
@pytest.mark.parametrize("mode", ["guided", "paced", "drill"])
@pytest.mark.parametrize("adapter", ["claude-code", "web"])
def test_system_prompt_builds(slug, mode, adapter):
    for b in BEATS:
        t = M.build_system_prompt(slug, mode, adapter, b)
        assert len(t) > 2000 and "{agent_name}" not in t


def _canary(rubric: str) -> list[str]:
    lines = [l.strip(" -*|#") for l in rubric.splitlines()]
    return [l for l in lines if len(l) > 45][:12]


@pytest.mark.parametrize("slug", SLUGS)
def test_drill_hides_rubric_until_debrief(slug):
    rub = load_rubric(slug)
    assert rub, "bundled case without rubric"
    canaries = _canary(rub)
    assert canaries
    for adapter in ("claude-code", "web"):
        for b in ("1", "20"):
            run = M.build_system_prompt(slug, "drill", adapter, b, "run")
            for c in canaries:
                assert c not in run, f"rubric line leaked in drill run: {c[:50]}"
            for mode in ("guided", "paced"):
                assert canaries[0] not in M.build_system_prompt(slug, mode, adapter, b, "debrief")
    deb = M.build_system_prompt(slug, "drill", "web", "37", "debrief")
    assert canaries[0] in deb


@pytest.mark.parametrize("slug", SLUGS)
def test_coach_notes_not_in_file_listing_api(slug, tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_COACH_HOME", str(tmp_path))
    c = TestClient(create_app(runtime=CoachRuntime(client=object())), base_url="http://localhost")
    d = c.get(f"/api/cases/{slug}")
    assert d.status_code == 200
    body = json.dumps(d.json())
    assert "rubric" not in d.json() and "coach_notes" not in d.json()
    for cn in _canary(load_rubric(slug)):
        assert cn not in body


class _Stream:
    def __init__(self, text):
        self.text = text

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    @property
    def text_stream(self):
        async def g():
            yield self.text
        return g()

    async def get_final_message(self):
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.text)], stop_reason="end_turn",
                               usage=SimpleNamespace(input_tokens=10, output_tokens=5, cache_read_input_tokens=0,
                                                     cache_creation_input_tokens=0))


class _Client:
    def __init__(self):
        self.messages = self
        self.calls = []

    def stream(self, **kw):
        self.calls.append(kw)
        return _Stream(GOOD)


def test_web_full_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_COACH_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    build = tmp_path / "build"
    build.mkdir()
    fc = _Client()
    c = TestClient(create_app(runtime=CoachRuntime(client=fc)), base_url="http://localhost")
    assert c.get("/api/health").json()["key_present"] is True
    slug = SLUGS[0]
    r = c.post("/api/sessions", json={"case_slug": slug, "mode": "guided", "build_folder": str(build)})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    r = c.post(f"/api/sessions/{sid}/messages", json={"text": "start"})
    assert r.status_code == 200
    evs = [json.loads(b[5:]) for b in r.text.split("\n\n") if b.startswith("data:")]
    assert "".join(e["text"] for e in evs if e["type"] == "text") == GOOD
    assert evs[-1]["type"] == "done"
    kw = fc.calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["max_tokens"] == 16000
    assert "temperature" not in kw and "tool_choice" not in kw
    st = c.get(f"/api/sessions/{sid}").json()
    assert st["beat_id"] == "1"
    assert c.get("/").status_code == 200


def test_cli_help_and_cases():
    for args in (["--help"], ["new-case", "--help"], ["web", "--help"], ["cases"]):
        r = subprocess.run([sys.executable, "-m", "coachlib.cli", *args], cwd=REPO_ROOT, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
    assert SLUGS[0] in subprocess.run([sys.executable, "-m", "coachlib.cli", "cases"], cwd=REPO_ROOT,
                                      capture_output=True, text=True).stdout


def test_generator_cli_help():
    r = subprocess.run([sys.executable, "-m", "generator.cli", "new-case", "--help"], cwd=REPO_ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and "--from-requirements" in r.stdout


def test_new_case_without_key_exits_2(monkeypatch, tmp_path):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "AGENT_COACH_NO_DOTENV": "1"}
    r = subprocess.run([sys.executable, "-m", "coachlib.cli", "new-case", "--random", "--out", str(tmp_path / "x")],
                       cwd=tmp_path, capture_output=True, text=True, env={**env, "PYTHONPATH": str(REPO_ROOT)})
    assert r.returncode == 2, r.stderr


def test_manifests():
    mk = json.loads((REPO_ROOT / ".claude-plugin/marketplace.json").read_text())
    assert mk["name"] and mk["owner"]["name"] and mk["plugins"]
    for p in mk["plugins"]:
        assert p["name"] and p["source"]
        assert (REPO_ROOT / p["source"] / ".claude-plugin/plugin.json").is_file()
    pj = json.loads((REPO_ROOT / "plugin/.claude-plugin/plugin.json").read_text())
    assert pj["name"] and pj["version"] and pj["description"]


@pytest.mark.parametrize("skill", ["coach", "new-case"])
def test_skill_frontmatter(skill):
    t = (REPO_ROOT / "plugin/skills" / skill / "SKILL.md").read_text()
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    assert m
    fm = yaml.safe_load(m.group(1))
    assert fm["name"] == skill and len(fm["description"]) > 30


def test_pyproject_packages():
    t = (REPO_ROOT / "pyproject.toml").read_text()
    for need in ("coachlib*", "generator*", "agent-coach", "fastapi", "uvicorn", "pyyaml", "openpyxl", "anthropic", "httpx", "python-dotenv"):
        assert need in t
    assert (REPO_ROOT / "README.md").is_file()


LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)\)")


def _md_files():
    return [REPO_ROOT / "README.md", *sorted((REPO_ROOT / "docs").glob("*.md"))]


@pytest.mark.parametrize("f", _md_files(), ids=lambda p: p.name)
def test_relative_links_resolve(f):
    bad = []
    text = re.sub(r"```.*?```", "", f.read_text(), flags=re.S)
    for target in LINK.findall(text):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        path = target.split("#")[0]
        if not path:
            continue
        if not (f.parent / path).resolve().exists() and not (f.parent / (path.rstrip("/") + ".md")).exists():
            bad.append(target)
    assert not bad, f"{f.name}: {bad}"


def test_rehearsal_wiring_with_fake_client():
    from evals.rehearsal import main

    assert main([]) == 0


def test_rehearsal_live_needs_key(capsys):
    from evals.rehearsal import main

    assert main(["--live"]) == 2
