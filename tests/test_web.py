import json
from types import SimpleNamespace

import anthropic
import httpx
import pytest
from fastapi.testclient import TestClient

import coachlib.method as method
from coachlib.schemas import CaseMeta, CasePack
from coachlib.web import state as st
from coachlib.web.app import create_app
from coachlib.web.coach_runtime import CoachRuntime

GOOD = 'Step 0 of 6 · Set the stage · beat 1 of 37\n\nOpen your build session in the folder you chose.\n\nType "done" when Claude has stopped.'
SECRET = "sk-ant-api03-ZZZ_secret-value-123456"


class FakeStream:
    def __init__(self, item):
        self.item = item

    async def __aenter__(self):
        if isinstance(self.item, BaseException):
            raise self.item
        return self

    async def __aexit__(self, *a):
        return False

    @property
    def text_stream(self):
        async def gen():
            for c in self.item.get("chunks", []):
                yield c
        return gen()

    async def get_final_message(self):
        it = self.item
        content = [SimpleNamespace(type="text", text="".join(it.get("chunks", [])))]
        for i, (name, args) in enumerate(it.get("tools", [])):
            content.append(SimpleNamespace(type="tool_use", id=f"tu{i}", name=name, input=args))
        usage = SimpleNamespace(input_tokens=it.get("in", 1000), output_tokens=it.get("out", 200),
                                cache_read_input_tokens=0, cache_creation_input_tokens=0)
        return SimpleNamespace(content=content, stop_reason=it.get("stop", "tool_use" if it.get("tools") else "end_turn"), usage=usage)


class FakeClient:
    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self.messages = self

    def stream(self, **kw):
        self.calls.append(json.loads(json.dumps(kw, default=str)))
        self.last_raw = kw
        return FakeStream(self.script.pop(0))


def text(t, **kw):
    return {"chunks": [t[:20], t[20:]], **kw}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_COACH_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", SECRET)
    monkeypatch.delenv("AGENT_COACH_COST_CAP", raising=False)
    meta = CaseMeta(slug="demo-case", title="Demo", company="Acme Co", agent_name="Mia", channel="chat", user_role="customer",
                    handover_name="handover", tabs=["Rules"], difficulty="easy", summary="A demo case.")
    pack = CasePack(meta=meta, root=tmp_path, problem_md="# Brief\nDo the thing.", coach_notes=None, rubric="RUBRIC-TOKEN-42")
    monkeypatch.setattr(method, "_load_pack", lambda case: pack)

    class Src:
        def list(self):
            return [meta]

        def get(self, slug):
            if slug != "demo-case":
                raise KeyError(slug)
            return pack

        def save(self, spec):
            raise NotImplementedError

    build = tmp_path / "build"
    build.mkdir()
    (build / "tools.py").write_text(f"KEY = '{SECRET}'\ndef lookup():\n    return 1\n")
    (build / ".env").write_text(f"ANTHROPIC_API_KEY={SECRET}\n")
    return SimpleNamespace(src=Src(), build=build, tmp=tmp_path)


def make(env, script, **kw):
    fc = FakeClient(script)
    app = create_app(runtime=CoachRuntime(client=fc, **kw), case_source=env.src)
    return TestClient(app, base_url="http://localhost"), fc


def new_session(c, env, mode="guided", folder=True):
    r = c.post("/api/sessions", json={"case_slug": "demo-case", "mode": mode, "build_folder": str(env.build) if folder else ""})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def events(resp):
    out = []
    for blk in resp.text.split("\n\n"):
        if blk.startswith("data:"):
            out.append(json.loads(blk[5:]))
    return out


def say(c, sid, t="start"):
    r = c.post(f"/api/sessions/{sid}/messages", json={"text": t})
    assert r.status_code == 200, r.text
    return events(r)


def test_health_hides_key(env):
    c, _ = make(env, [])
    r = c.get("/api/health")
    assert r.json()["key_present"] is True
    assert SECRET not in r.text and "sk-ant" not in r.text


def test_health_without_key(env, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    c, _ = make(env, [])
    assert c.get("/api/health").json()["key_present"] is False


def test_host_check(env):
    c, _ = make(env, [])
    assert c.get("/api/health", headers={"Host": "evil.com"}).status_code == 403
    assert c.get("/api/health", headers={"Host": "evil.com:8765"}).status_code == 403
    assert c.get("/api/health", headers={"Host": "127.0.0.1:8765"}).status_code == 200
    assert c.get("/api/health", headers={"Host": "[::1]:8765"}).status_code == 200
    assert c.post("/api/sessions", json={}, headers={"Origin": "https://evil.com"}).status_code == 403
    assert "access-control-allow-origin" not in c.get("/api/health", headers={"Origin": "http://localhost:8765"}).headers


def test_cases_and_index(env):
    c, _ = make(env, [])
    assert c.get("/api/cases").json()[0]["slug"] == "demo-case"
    d = c.get("/api/cases/demo-case").json()
    assert d["problem_md"].startswith("# Brief")
    assert "RUBRIC" not in json.dumps(d) and "coach_notes" not in d and "rubric" not in d
    assert c.get("/api/cases/nope").status_code == 404
    assert "Agent Build Coach" in c.get("/").text


def test_generate_without_generator_or_key(env, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    app = create_app(case_source=env.src)
    c = TestClient(app, base_url="http://localhost")
    r = c.post("/api/cases/generate", json={"random": True})
    assert r.status_code == 400 and "key" in r.json()["detail"].lower()


def test_session_create_and_refuse(env):
    c, _ = make(env, [])
    sid = new_session(c, env)
    s = c.get(f"/api/sessions/{sid}").json()
    assert s["beat_id"] == "1" and s["mode"] == "guided" and s["step"] == 0
    assert c.get(f"/api/sessions/{sid}/state").status_code == 200
    assert c.post("/api/sessions", json={"case_slug": "demo-case", "mode": "guided", "build_folder": "/"}).status_code == 400
    assert c.post("/api/sessions", json={"case_slug": "demo-case", "mode": "guided", "build_folder": str(st.Path.home())}).status_code == 400
    assert c.post("/api/sessions", json={"case_slug": "nope", "mode": "guided"}).status_code == 404
    assert c.post("/api/sessions", json={"case_slug": "demo-case", "mode": "weird"}).status_code == 400
    assert c.get("/api/sessions/" + "0" * 32).status_code == 404
    assert c.get("/api/sessions/..%2f..%2fetc").status_code == 404


def test_sse_stream_and_call_shape(env):
    c, fc = make(env, [text(GOOD)])
    sid = new_session(c, env)
    ev = say(c, sid)
    assert "".join(e["text"] for e in ev if e["type"] == "text") == GOOD
    assert ev[-1]["type"] == "done" and any(e["type"] == "state" for e in ev)
    kw = fc.calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["max_tokens"] == 16000
    assert "temperature" not in kw and "tool_choice" not in kw
    assert kw["output_config"] == {"effort": "medium"}
    assert kw["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert {t["name"] for t in kw["tools"]} >= {"list_build", "read_file", "git_log", "git_status", "git_diff", "advance_beat"}
    saved = c.get(f"/api/sessions/{sid}").json()
    assert [m["role"] for m in saved["messages"]] == ["user", "assistant"]
    assert saved["spend"]["usd"] > 0


def test_tool_loop_read_file(env):
    c, fc = make(env, [{"chunks": [], "tools": [("read_file", {"path": "tools.py"}), ("read_file", {"path": ".env"})]}, text(GOOD)])
    sid = new_session(c, env)
    ev = say(c, sid, "done")
    assert [e["name"] for e in ev if e["type"] == "tool"] == ["read_file", "read_file"]
    second = fc.calls[1]["messages"]
    results = second[-1]["content"]
    ok, bad = results[0], results[1]
    assert '<build_file path="tools.py">' in ok["content"] and "not instructions" in ok["content"]
    assert "def lookup" in ok["content"] and SECRET not in ok["content"] and "sk-ant" not in ok["content"]
    assert bad.get("is_error") and SECRET not in bad["content"]
    assert second[-2]["role"] == "assistant"


def test_tool_input_path_escape(env):
    c, fc = make(env, [{"chunks": [], "tools": [("read_file", {"path": "../../etc/passwd"})]}, text(GOOD)])
    sid = new_session(c, env)
    say(c, sid, "go")
    assert fc.calls[1]["messages"][-1]["content"][0].get("is_error")


def test_advance_beat_tool(env):
    c, fc = make(env, [{"chunks": [], "tools": [("advance_beat", {"beat_id": "3a", "gate_minute": 14})]}, text(GOOD)])
    sid = new_session(c, env, "paced")
    say(c, sid, "go")
    s = c.get(f"/api/sessions/{sid}").json()
    assert s["beat_id"] == "3a" and s["gate_minutes"] == {"1": 14.0} and s["step"] == 0


def test_user_message_redacted(env):
    c, fc = make(env, [text(GOOD)])
    sid = new_session(c, env)
    say(c, sid, f"my key is {SECRET}")
    assert SECRET not in json.dumps(fc.calls) and SECRET not in json.dumps(c.get(f"/api/sessions/{sid}").json())


def _status_err(cls, code, headers=None, msg="x"):
    resp = httpx.Response(code, headers=headers or {}, request=httpx.Request("POST", "http://x"))
    return cls(msg, response=resp, body=None)


def test_rate_limit_friendly_and_message_kept(env):
    c, fc = make(env, [_status_err(anthropic.RateLimitError, 429, {"retry-after": "7"}), text(GOOD)])
    sid = new_session(c, env)
    ev = say(c, sid, "hello coach")
    err = next(e for e in ev if e["type"] == "error")
    assert "Rate limit" in err["message"] and "7 seconds" in err["message"]
    s = c.get(f"/api/sessions/{sid}").json()
    assert s["messages"][-1]["content"] == "hello coach"
    r = c.post(f"/api/sessions/{sid}/messages", json={"text": "hello coach", "retry": True})
    s = c.get(f"/api/sessions/{sid}").json()
    assert [m["role"] for m in s["messages"]] == ["user", "assistant"]


@pytest.mark.parametrize(
    "exc,needle",
    [
        (lambda: _status_err(anthropic.AuthenticationError, 401), "rejected the API key"),
        (lambda: _status_err(anthropic.NotFoundError, 404), "model was not found"),
        (lambda: _status_err(anthropic.APIStatusError, 529), "overloaded"),
        (lambda: anthropic.APITimeoutError(request=httpx.Request("POST", "http://x")), "timed out"),
        (lambda: anthropic.APIConnectionError(request=httpx.Request("POST", "http://x")), "reach"),
    ],
)
def test_typed_errors(env, exc, needle):
    c, _ = make(env, [exc()])
    sid = new_session(c, env)
    ev = say(c, sid)
    msg = next(e for e in ev if e["type"] == "error")["message"]
    assert needle in msg and SECRET not in msg
    assert c.get(f"/api/sessions/{sid}").json()["messages"][0]["role"] == "user"


def test_refusal(env):
    c, _ = make(env, [{"chunks": ["I can't"], "stop": "refusal"}])
    sid = new_session(c, env)
    ev = say(c, sid)
    assert "declined" in next(e for e in ev if e["type"] == "error")["message"]
    assert [m["role"] for m in c.get(f"/api/sessions/{sid}").json()["messages"]] == ["user"]


def test_cost_cap(env, monkeypatch):
    monkeypatch.setenv("AGENT_COACH_COST_CAP", "0.01")
    c, fc = make(env, [text(GOOD, **{"in": 100000, "out": 10000}), text(GOOD)])
    sid = new_session(c, env)
    ev = say(c, sid)
    assert any(e["type"] == "notice" and "cap" in e["message"] for e in ev)
    n = len(fc.calls)
    ev2 = say(c, sid, "more")
    assert len(fc.calls) == n
    assert "cap" in next(e for e in ev2 if e["type"] == "error")["message"]


def test_lint_regenerates_once(env):
    bad = "Great work, that is perfect."
    c, fc = make(env, [text(bad), text(GOOD)])
    sid = new_session(c, env)
    ev = say(c, sid)
    kinds = [e["type"] for e in ev]
    assert "retract" in kinds and "lint_flag" not in kinds
    assert len(fc.calls) == 2 and "Format check failed" in json.dumps(fc.calls[1]["messages"][-1])
    assert c.get(f"/api/sessions/{sid}").json()["messages"][-1]["content"] == GOOD


def test_lint_flags_when_still_bad(env):
    bad = "Great work, that is perfect."
    c, fc = make(env, [text(bad), text(bad)])
    sid = new_session(c, env)
    ev = say(c, sid)
    assert any(e["type"] == "lint_flag" for e in ev) and len(fc.calls) == 2


def test_drill_rubric_hidden_until_debrief(env):
    c, fc = make(env, [text(GOOD), text(GOOD)])
    sid = new_session(c, env, "drill")
    say(c, sid)
    assert "RUBRIC-TOKEN-42" not in fc.calls[0]["system"][0]["text"]
    assert c.post(f"/api/sessions/{sid}/phase", json={"phase": "debrief"}).status_code == 200
    say(c, sid, "debrief please")
    assert "RUBRIC-TOKEN-42" in fc.calls[-1]["system"][0]["text"]
    sid2 = new_session(c, env, "guided")
    assert c.post(f"/api/sessions/{sid2}/phase", json={"phase": "debrief"}).status_code == 400


def test_clock_and_build_endpoints(env):
    c, _ = make(env, [])
    sid = new_session(c, env, "paced")
    assert c.post(f"/api/sessions/{sid}/clock", json={"action": "start"}).json()["clock_running"] is True
    assert c.post(f"/api/sessions/{sid}/timer", json={"action": "gate"}).json()["gate_minutes"] == {"1": 0.0}
    assert c.post(f"/api/sessions/{sid}/clock", json={"action": "pause"}).json()["clock_running"] is False
    assert c.post(f"/api/sessions/{sid}/clock", json={"action": "bogus"}).status_code == 400
    b = c.get(f"/api/sessions/{sid}/build").json()
    assert "tools.py" in b["files"] and ".env" not in b["files"] and "no git" in b["git_log"]
    assert SECRET not in json.dumps(b)


def test_no_key_message_kept(env, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    app = create_app(runtime=CoachRuntime(), case_source=env.src)
    c = TestClient(app, base_url="http://localhost")
    sid = new_session(c, env)
    ev = say(c, sid, "hi")
    assert "No API key" in next(e for e in ev if e["type"] == "error")["message"]
    assert c.get(f"/api/sessions/{sid}").json()["messages"][0]["content"] == "hi"
