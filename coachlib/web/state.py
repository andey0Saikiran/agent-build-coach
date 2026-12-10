"""Session state as JSON files under ~/.agent-build-coach/sessions/ (override the base with AGENT_COACH_HOME).

Never stores the API key. Messages are the plain text turns only.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

ID_RE = re.compile(r"^[0-9a-f]{32}$")
MODES = ("guided", "paced", "drill")
GATES = (15, 35, 50)
DEFAULT_COST_CAP_USD = 5.0


def base_dir() -> Path:
    env = os.environ.get("AGENT_COACH_HOME")
    return Path(env).expanduser() if env else Path.home() / ".agent-build-coach"


def sessions_dir() -> Path:
    d = base_dir() / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def cost_cap_usd() -> float:
    try:
        return float(os.environ.get("AGENT_COACH_COST_CAP", DEFAULT_COST_CAP_USD))
    except ValueError:
        return DEFAULT_COST_CAP_USD


@dataclass
class Session:
    id: str
    case_slug: str
    mode: str = "guided"
    build_dir: str = ""
    beat_id: str = "1"
    phase: str = "run"  # run | debrief (drill only)
    created_at: float = field(default_factory=time.time)
    clock_running_since: Optional[float] = None
    clock_elapsed_s: float = 0.0
    clock_started_at: Optional[float] = None
    gates: dict[str, float] = field(default_factory=dict)  # gate number -> minute it was passed
    messages: list[dict[str, Any]] = field(default_factory=list)
    spend: dict[str, float] = field(
        default_factory=lambda: {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "usd": 0.0}
    )
    lint_flags: list[dict[str, Any]] = field(default_factory=list)

    # ----- clock -----
    def elapsed_min(self, now: Optional[float] = None) -> int:
        now = time.time() if now is None else now
        s = self.clock_elapsed_s
        if self.clock_running_since is not None:
            s += max(0.0, now - self.clock_running_since)
        return int(s // 60)

    def elapsed_s(self, now: Optional[float] = None) -> float:
        now = time.time() if now is None else now
        s = self.clock_elapsed_s
        if self.clock_running_since is not None:
            s += max(0.0, now - self.clock_running_since)
        return s

    def clock_start(self, now: Optional[float] = None) -> None:
        now = time.time() if now is None else now
        if self.clock_running_since is None:
            self.clock_running_since = now
            self.clock_started_at = self.clock_started_at or now

    def clock_pause(self, now: Optional[float] = None) -> None:
        now = time.time() if now is None else now
        if self.clock_running_since is not None:
            self.clock_elapsed_s += max(0.0, now - self.clock_running_since)
            self.clock_running_since = None

    def gate_minutes(self) -> dict[str, float]:
        return dict(self.gates)

    def next_gate(self) -> Optional[int]:
        for i, g in enumerate(GATES, start=1):
            if str(i) not in self.gates:
                return i
        return None

    def public(self, step: Optional[int] = None, title: Optional[str] = None) -> dict[str, Any]:
        cap = cost_cap_usd()
        return {
            "id": self.id,
            "case_slug": self.case_slug,
            "mode": self.mode,
            "phase": self.phase,
            "build_dir": self.build_dir,
            "beat_id": self.beat_id,
            "step": step,
            "beat_title": title,
            "started_at": self.clock_started_at,
            "clock_running": self.clock_running_since is not None,
            "elapsed_min": self.elapsed_min(),
            "elapsed_s": int(self.elapsed_s()),
            "gate_minutes": self.gate_minutes(),
            "gate_marks": list(GATES),
            "next_gate": self.next_gate(),
            "spend": {**self.spend, "cap_usd": cap},
            "messages": self.messages,
            "lint_flags": self.lint_flags[-5:],
        }


def _path(session_id: str) -> Path:
    if not ID_RE.match(session_id or ""):
        raise KeyError("bad session id")
    return sessions_dir() / f"{session_id}.json"


def new_id() -> str:
    return uuid.uuid4().hex


def save(s: Session) -> None:
    p = _path(s.id)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(asdict(s), fh, ensure_ascii=False)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load(session_id: str) -> Session:
    p = _path(session_id)
    if not p.is_file():
        raise KeyError("no such session")
    data = json.loads(p.read_text(encoding="utf-8"))
    known = {k: v for k, v in data.items() if k in Session.__dataclass_fields__}
    return Session(**known)


def create(case_slug: str, mode: str, build_dir: str) -> Session:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    s = Session(id=new_id(), case_slug=case_slug, mode=mode, build_dir=build_dir)
    save(s)
    return s
