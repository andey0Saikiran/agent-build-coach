"""FastAPI app for the local coach UI. Binds to 127.0.0.1 only (see coachlib.cli). No CORS.

Endpoints: CONTRACTS.md 3.7, plus the short aliases /messages, /state, /timer, /build.
"""
from __future__ import annotations

import asyncio
import inspect
import json
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from .. import COACH_MODEL
from ..folder_reader import BuildFolder, FolderError, check_build_dir
from ..method import beat as get_beat
from . import state as st
from .coach_runtime import CoachRuntime, key_present

STATIC = Path(__file__).resolve().parent / "static"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def _hostname(host_header: str) -> str:
    h = (host_header or "").strip().lower()
    if h.startswith("["):
        return h[1:].split("]")[0]
    return h.split(":")[0]


def _origin_host(origin: str) -> str:
    rest = origin.split("://", 1)[-1]
    return _hostname(rest.split("/")[0])


class CaseSource:
    """Thin wrapper over coachlib.cases (W2) with a fallback to the built-in pack reader."""

    def _mod(self):
        try:
            from .. import cases

            return cases
        except ImportError:
            return None

    def list(self) -> list[Any]:
        m = self._mod()
        if m is not None:
            return list(m.list_cases())
        import yaml

        from .. import CASES_DIR
        from ..schemas import SLUG_RE, CaseMeta

        out = []
        if CASES_DIR.is_dir():
            for p in sorted(CASES_DIR.iterdir()):
                f = p / "case.yaml"
                if f.is_file() and SLUG_RE.match(p.name):
                    out.append(CaseMeta(**yaml.safe_load(f.read_text(encoding="utf-8"))))
        return out

    def get(self, slug: str):
        m = self._mod()
        if m is not None:
            return m.load_case(slug)
        from ..method import _load_pack

        return _load_pack(slug)

    def save(self, spec: Any):
        m = self._mod()
        if m is None:
            raise HTTPException(501, "The case library is not installed in this build.")
        return m.save_case(spec)


class CreateSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    case_slug: Optional[str] = None
    case: Optional[str] = None
    mode: str = "guided"
    build_folder: Optional[str] = None
    build_dir: Optional[str] = None


class Message(BaseModel):
    text: str
    retry: bool = False


class Clock(BaseModel):
    action: str


class Phase(BaseModel):
    phase: str


class Folder(BaseModel):
    path: str


class GenerateReq(BaseModel):
    model_config = ConfigDict(extra="ignore")
    requirements: Optional[str] = None
    random: bool = False
    seed: Optional[int] = None
    difficulty: Optional[str] = None
    channel: Optional[str] = None


class SaveCaseReq(BaseModel):
    spec: dict[str, Any]


def create_app(runtime: Optional[CoachRuntime] = None, case_source: Optional[CaseSource] = None) -> FastAPI:
    app = FastAPI(title="agent-build-coach", docs_url=None, redoc_url=None, openapi_url=None)
    rt = runtime or CoachRuntime()
    cases = case_source or CaseSource()
    locks: dict[str, asyncio.Lock] = {}

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if _hostname(request.headers.get("host", "")) not in LOCAL_HOSTS:
            return JSONResponse({"error": "Only localhost is allowed."}, status_code=403)
        origin = request.headers.get("origin")
        if origin and origin != "null" and _origin_host(origin) not in LOCAL_HOSTS:
            return JSONResponse({"error": "Cross-origin requests are not allowed."}, status_code=403)
        resp = await call_next(request)
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'"
        return resp

    def get_session(sid: str) -> st.Session:
        try:
            return st.load(sid)
        except KeyError:
            raise HTTPException(404, "No such session.")

    # ----- health and cases -----
    @app.get("/api/health")
    async def health():
        return {
            "ok": True,
            "key_present": key_present(),
            "model": COACH_MODEL,
            "effort": rt.effort,
            "cost_cap_usd": st.cost_cap_usd(),
        }

    @app.get("/api/cases")
    async def list_cases():
        return [c.model_dump() for c in cases.list()]

    @app.get("/api/cases/{slug}")
    async def case_detail(slug: str):
        try:
            pack = cases.get(slug)
        except KeyError:
            raise HTTPException(404, "No such case.")
        return {**pack.meta.model_dump(), "problem_md": pack.problem_md}

    @app.post("/api/cases/generate")
    async def generate_case(req: GenerateReq):
        if not key_present() and runtime is None:
            raise HTTPException(400, "Generating a case needs an API key. Set ANTHROPIC_API_KEY and restart, or use the new-case skill in Claude Code.")
        if not req.random and not (req.requirements or "").strip():
            raise HTTPException(400, "Give requirements, or tick random.")
        try:
            from generator.generate import Request, generate_case, make_client, random_request
            from generator.domains import CHANNEL_ALIASES, DIFFICULTY_ALIASES
        except ImportError:
            raise HTTPException(501, "The case generator is not available in this build.")

        def work():
            diff = req.difficulty if req.difficulty in DIFFICULTY_ALIASES else None
            chan = req.channel if req.channel in CHANNEL_ALIASES else None
            if req.random:
                r = random_request(req.seed, None, diff, chan, None, None, True)
            else:
                r = Request(req.requirements, None, DIFFICULTY_ALIASES.get(diff, "medium") if diff else "medium",
                            CHANNEL_ALIASES.get(chan, "voice") if chan else "voice", None, None, True)
            return generate_case(make_client(), r)

        try:
            result = await asyncio.to_thread(work)
        except HTTPException:
            raise
        except Exception as e:
            from .coach_runtime import friendly_error

            raise HTTPException(502, friendly_error(e) if "anthropic" in type(e).__module__ else f"The generator failed: {str(e)[:300]}")
        return result.model_dump() if hasattr(result, "model_dump") else result

    @app.post("/api/cases")
    async def save_case(req: SaveCaseReq):
        try:
            from ..schemas import CaseSpec  # type: ignore
        except ImportError:
            raise HTTPException(501, "Saving cases is not available in this build.")
        try:
            spec = CaseSpec(**req.spec)
        except Exception as e:
            raise HTTPException(422, f"The case spec is not valid: {str(e)[:400]}")
        try:
            from generator.validate import validate_spec

            errors = list(validate_spec(spec).errors)
        except ImportError:
            errors = []
        if errors:
            raise HTTPException(422, "The case did not pass the checks: " + "; ".join(errors[:10]))
        try:
            path = cases.save(spec)
        except FileExistsError:
            raise HTTPException(409, "A case with that slug already exists.")
        return {**spec.to_meta().model_dump(), "saved": True, "path_name": Path(str(path)).name}

    # ----- sessions -----
    @app.post("/api/sessions")
    async def create_session(req: CreateSession):
        slug = req.case_slug or req.case or ""
        try:
            cases.get(slug)
        except KeyError:
            raise HTTPException(404, "No such case.")
        if req.mode not in st.MODES:
            raise HTTPException(400, f"mode must be one of {list(st.MODES)}")
        folder = req.build_folder if req.build_folder is not None else (req.build_dir or "")
        resolved = ""
        if folder.strip():
            try:
                resolved = str(check_build_dir(folder))
            except FolderError as e:
                raise HTTPException(400, str(e))
        s = st.create(slug, req.mode, resolved)
        return {"id": s.id, "state": rt.public(s)}

    @app.get("/api/sessions/{sid}")
    @app.get("/api/sessions/{sid}/state")
    async def session_state(sid: str):
        return rt.public(get_session(sid))

    @app.post("/api/sessions/{sid}/message")
    @app.post("/api/sessions/{sid}/messages")
    async def message(sid: str, req: Message):
        s = get_session(sid)
        if not req.text.strip():
            raise HTTPException(400, "Empty message.")
        if len(req.text) > 20000:
            raise HTTPException(413, "Message too long (20,000 characters at most).")
        lock = locks.setdefault(sid, asyncio.Lock())
        if lock.locked():
            raise HTTPException(409, "The coach is still answering. Wait for it to finish.")

        async def gen():
            async with lock:
                try:
                    async for ev in rt.run_turn(s, req.text, retry=req.retry):
                        yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
                except Exception:
                    yield f"data: {json.dumps({'type': 'error', 'message': 'The app hit an unexpected error. Your message is kept.'})}\n\n"
                yield 'data: {"type": "done"}\n\n'

        return StreamingResponse(gen(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})

    @app.post("/api/sessions/{sid}/clock")
    @app.post("/api/sessions/{sid}/timer")
    async def clock(sid: str, req: Clock):
        s = get_session(sid)
        a = req.action
        if s.mode == "guided" and a in ("start", "pause", "gate"):
            pass  # a guided learner may still keep a clock; it is not shown to the coach
        if a == "start":
            s.clock_start()
        elif a == "pause":
            s.clock_pause()
        elif a == "gate":
            g = s.next_gate()
            if g is not None:
                s.gates[str(g)] = float(s.elapsed_min())
        else:
            raise HTTPException(400, "action must be start, pause or gate")
        st.save(s)
        return rt.public(s)

    @app.post("/api/sessions/{sid}/phase")
    async def phase(sid: str, req: Phase):
        s = get_session(sid)
        if req.phase not in ("run", "debrief"):
            raise HTTPException(400, "phase must be run or debrief")
        if req.phase == "debrief" and s.mode != "drill":
            raise HTTPException(400, "Debrief is only for drill mode.")
        s.phase = req.phase
        st.save(s)
        return rt.public(s)

    @app.post("/api/sessions/{sid}/folder")
    async def set_folder(sid: str, req: Folder):
        s = get_session(sid)
        try:
            s.build_dir = str(check_build_dir(req.path))
        except FolderError as e:
            raise HTTPException(400, str(e))
        st.save(s)
        return rt.public(s)

    @app.get("/api/sessions/{sid}/build")
    async def build(sid: str):
        s = get_session(sid)
        if not s.build_dir:
            return {"files": [], "git_log": "", "git_status": "", "diff_stat": "", "note": "No build folder set yet."}
        try:
            bf = BuildFolder(s.build_dir)
            return {
                "files": await asyncio.to_thread(bf.list),
                "git_log": await asyncio.to_thread(bf.git_log, 5),
                "git_status": await asyncio.to_thread(bf.git_status),
                "diff_stat": await asyncio.to_thread(bf.git_diff_stat),
            }
        except FolderError as e:
            return {"files": [], "git_log": "", "git_status": "", "diff_stat": "", "note": str(e)}

    # ----- static -----
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

    @app.get("/")
    async def index():
        return FileResponse(STATIC / "index.html")

    return app


def get_app() -> FastAPI:  # uvicorn factory
    return create_app()
