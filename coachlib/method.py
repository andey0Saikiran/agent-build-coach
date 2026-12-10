"""Loads the coaching method (plugin/skills/coach/method) and builds system prompts for the web coach.

Public API, see CONTRACTS.md section 3.2:
    load_method, list_beats, beat, step_text, beat_text, slots_for, slot_source,
    resolve_slots, notes_sections, build_system_prompt
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Optional, Union

import yaml

from . import CASES_DIR, METHOD_DIR
from .schemas import SLUG_RE, Beat, CaseMeta, CasePack

MODES = ("guided", "paced", "drill")
ADAPTERS = ("claude-code", "web")
PHASES = ("run", "debrief")

META_SLOTS = (
    "agent_name", "company", "channel", "user_role", "handover_name",
    "tabs", "title", "summary", "zero_leading_fields", "case_path",
)
NOTES_SLOTS = (
    "today", "customer_answers", "open_points", "done_sentence", "spec_watch",
    "riskiest_rows", "hand_calls", "reference_close", "curveball", "this_case",
)
RUNTIME_SLOTS = ("build_folder", "elapsed_min", "gate_minutes")
ALL_SLOTS = META_SLOTS + NOTES_SLOTS + RUNTIME_SLOTS

_SLOT_RE = re.compile(r"\{([a-z_]+)\}")
_BEAT_HEAD_RE = re.compile(r"^## Beat (\d{1,2}[ab]?) · (.+)$", re.M)

DERIVE_HINT = '(not in the case notes: derive it from problem.md and label it "my reading, not an answer key")'


class MethodError(Exception):
    """The method files are inconsistent."""


@dataclass
class Method:
    beats: list[Beat]
    steps: dict[int, str]
    beat_texts: dict[str, str]
    files: dict[str, str] = field(default_factory=dict)  # name -> text, for core/format/...


def slot_source(name: str) -> str:
    if name in META_SLOTS:
        return "meta"
    if name in NOTES_SLOTS:
        return "notes"
    if name in RUNTIME_SLOTS:
        return "runtime"
    raise KeyError(f"unknown slot {name!r}")


def _read(rel: str) -> str:
    return (METHOD_DIR / rel).read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def load_method() -> Method:
    data = yaml.safe_load(_read("beats.yaml"))
    beats = [Beat(**b) for b in data["beats"]]
    ids = [b.id for b in beats]
    if len(set(ids)) != len(ids):
        raise MethodError("duplicate beat ids in beats.yaml")

    steps: dict[int, str] = {}
    beat_texts: dict[str, str] = {}
    for n in range(7):
        text = _read(f"steps/step{n}.md")
        steps[n] = text
        heads = list(_BEAT_HEAD_RE.finditer(text))
        for i, m in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            bid = m.group(1)
            if bid in beat_texts:
                raise MethodError(f"beat {bid} appears twice in the step files")
            beat_texts[bid] = text[m.start():end].rstrip() + "\n"
            b = next((x for x in beats if x.id == bid), None)
            if b is None:
                raise MethodError(f"step{n}.md has beat {bid} that beats.yaml does not list")
            if b.step != n:
                raise MethodError(f"beat {bid} is in step{n}.md but beats.yaml says step {b.step}")
    missing = [i for i in ids if i not in beat_texts]
    if missing:
        raise MethodError(f"beats.yaml lists beats with no section in the step files: {missing}")

    files = {}
    for name in ("core", "format", "glossary", "troubleshooting", "drill", "modes"):
        files[name] = _read(f"{name}.md")
    files["adapter:claude-code"] = _read("adapters/claude-code.md")
    files["adapter:web"] = _read("adapters/web.md")
    return Method(beats=beats, steps=steps, beat_texts=beat_texts, files=files)


def list_beats() -> list[Beat]:
    return list(load_method().beats)


def beat(beat_id: str) -> Beat:
    for b in load_method().beats:
        if b.id == str(beat_id):
            return b
    raise KeyError(f"no beat {beat_id!r}")


def step_text(step: int) -> str:
    return load_method().steps[step]


def beat_text(beat_id: str) -> str:
    beat(beat_id)  # raises KeyError if unknown
    return load_method().beat_texts[str(beat_id)]


def slots_for(beat_id: str) -> list[str]:
    return list(beat(beat_id).slots)


# ---------- case packs ----------


def notes_sections(coach_notes: Optional[str]) -> dict[str, str]:
    """Split coach-notes.md into {slot: body} on level-2 headings."""
    out: dict[str, str] = {}
    if not coach_notes:
        return out
    parts = re.split(r"^## +", coach_notes, flags=re.M)
    for p in parts[1:]:
        head, _, body = p.partition("\n")
        key = head.strip().lower().replace(" ", "_").replace("-", "_")
        body = body.strip()
        if key and body:
            out[key] = body
    return out


def _load_pack(case: Union[str, CaseMeta, CasePack]) -> CasePack:
    if isinstance(case, CasePack):
        return case
    slug = case.slug if isinstance(case, CaseMeta) else str(case)
    try:
        from . import cases as _cases  # W2

        return _cases.load_case(slug)
    except ImportError:
        pass
    if not SLUG_RE.match(slug):
        raise KeyError(f"bad case slug {slug!r}")
    root = CASES_DIR / slug
    if not (root / "case.yaml").is_file():
        raise KeyError(f"no case {slug!r}")

    def opt(p: Path) -> Optional[str]:
        return p.read_text(encoding="utf-8") if p.is_file() else None

    meta = CaseMeta(**yaml.safe_load((root / "case.yaml").read_text(encoding="utf-8")))
    xlsx = root / "problem.xlsx"
    return CasePack(
        meta=meta,
        root=root,
        problem_md=(root / "problem.md").read_text(encoding="utf-8"),
        problem_xlsx=xlsx if xlsx.is_file() else None,
        coach_notes=opt(root / "coach-notes.md"),
        rubric=opt(root / "_interviewer" / "rubric.md"),
    )


def resolve_slots(case: Union[str, CaseMeta, CasePack], beat_id: Optional[str] = None) -> dict[str, Optional[str]]:
    """Values for the slots of one beat (or all slots when beat_id is None).

    Meta slots always resolve. Notes slots are None when the pack has no such section: the coach derives them.
    Runtime slots are None: the session fills them.
    """
    pack = _load_pack(case)
    m = pack.meta
    notes = notes_sections(pack.coach_notes)
    values: dict[str, Optional[str]] = {
        "agent_name": m.agent_name,
        "company": m.company,
        "channel": m.channel,
        "user_role": m.user_role,
        "handover_name": m.handover_name,
        "tabs": ", ".join(m.tabs) if m.tabs else "the tables in problem.md",
        "title": m.title,
        "summary": m.summary,
        "zero_leading_fields": ", ".join(m.zero_leading_fields) if m.zero_leading_fields else "none in this case",
        "case_path": f"cases/{m.slug}",
    }
    for s in NOTES_SLOTS:
        values[s] = notes.get(s)
    for s in RUNTIME_SLOTS:
        values[s] = None
    wanted = slots_for(beat_id) if beat_id is not None else list(ALL_SLOTS)
    return {s: values[s] for s in wanted}


def fill_slots(text: str, values: dict[str, Optional[str]]) -> str:
    """Replace known {slots}. A missing notes slot becomes a derive hint; runtime slots stay as written."""

    def sub(mo: re.Match) -> str:
        name = mo.group(1)
        if name not in ALL_SLOTS:
            return mo.group(0)
        if slot_source(name) == "runtime":
            return mo.group(0)
        v = values.get(name)
        return v if v else DERIVE_HINT

    return _SLOT_RE.sub(sub, text)


# ---------- system prompt ----------


def _mode_block(mode: str) -> str:
    text = load_method().files["modes"]
    parts = re.split(r"^## ", text, flags=re.M)
    section = next((p for p in parts[1:] if p.startswith(mode)), "")
    return f"# Current mode: {mode}\n\n" + section.partition("\n")[2].strip() + "\n"


def build_system_prompt(
    case: Union[str, CaseMeta, CasePack],
    mode: str = "guided",
    adapter: str = "claude-code",
    beat_id: str = "1",
    phase: str = "run",
) -> str:
    """core + format + glossary + troubleshooting + mode + adapter + current step + case pack.

    Never includes anything from `_interviewer/` unless mode == "drill" and phase == "debrief".
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if adapter not in ADAPTERS:
        raise ValueError(f"adapter must be one of {ADAPTERS}")
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {PHASES}")
    meth = load_method()
    b = beat(beat_id)
    pack = _load_pack(case)
    values = resolve_slots(pack)

    parts = [
        meth.files["core"],
        meth.files["format"],
        meth.files["glossary"],
        meth.files["troubleshooting"],
        _mode_block(mode),
        meth.files[f"adapter:{adapter}"],
    ]
    if mode == "drill":
        parts.append(meth.files["drill"])
    step = fill_slots(meth.steps[b.step], values)
    parts.append(f"# Current step (you are at beat {b.id} of 37: {b.title})\n\n{step}")

    m = pack.meta
    case_block = [
        f"# The case: {m.title}",
        f"slug: {m.slug}\ncompany: {m.company}\nagent: {m.agent_name}\nchannel: {m.channel}\nuser role: {m.user_role}\n"
        f"handover is called: {m.handover_name}\ntabs: {', '.join(m.tabs)}\nhas test scenarios: {m.has_test_scenarios}\n"
        f"difficulty: {m.difficulty}\nsummary: {m.summary}",
        "## problem.md (the client's brief)\n\n" + pack.problem_md.strip(),
    ]
    if pack.coach_notes:
        case_block.append("## Coach notes (for you only; never print them as a file)\n\n" + pack.coach_notes.strip())
    else:
        case_block.append(
            "## Coach notes\n\nNone for this case. Derive the client's answers, the open points and the three "
            'riskiest rows from problem.md and label them "my reading, not an answer key".'
        )
    parts.append("\n\n".join(case_block))

    rubric = pack.rubric
    if mode == "drill" and phase == "debrief" and not rubric:
        try:
            from . import cases as _cases

            rubric = _cases.load_rubric(pack.meta.slug)
        except (ImportError, KeyError):
            rubric = None
    if mode == "drill" and phase == "debrief" and rubric:
        parts.append("# Hidden rubric (open now: the hour is over)\n\n" + rubric.strip())

    return "\n\n---\n\n".join(p.strip() for p in parts) + "\n"

