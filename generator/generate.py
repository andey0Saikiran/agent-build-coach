"""Generate a `CaseSpec`: structured output from claude-opus-5-5, deterministic validation,
a claude-sonnet-5-5 critic, one repair round, else raise with the reasons.

The Anthropic client is injected. Anything with `client.messages.parse(**kwargs)` returning an object
with `.parsed_output` works, which is how the tests run without a network.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Literal, Optional

import pydantic
from pydantic import BaseModel, Field

from coachlib import COACH_MODEL, JUDGE_MODEL, MAX_TOKENS
from coachlib.schemas import SLUG_RE, CaseSpec

from .domains import SIZES, random_choices
from .validate import Report, validate_spec

PROMPT_RULES = """\
You design practice cases for people who learn to live-build and evaluate an AI agent in a 60-minute exercise.
Return a CaseSpec. It becomes the client's written brief, a data sheet, hidden coach notes and a hidden rubric.

Hard requirements:
- The client company and the agent name are fictional. Never use a real brand, person, email address or file path.
- Rules: each has an id (R1, R2, ...), plain text, kind "code" (the model could skip it or breaking it does harm, so code must enforce it)
  or "prompt" (conversation behaviour), and never_break true for the few rules that must never be broken. At least one rule is kind code and one is never_break.
  A rule that gates a write names the write tool in backticks.
- Tools: one lookup tool, at least one write tool (set `writes`, for example "Bookings.status") and one handover tool named transfer_..., handover_... or escalate_...
  whose inputs include `reason: a | b | c` (a fixed list of reason values) and `summary`.
- Entities: mock data tables, every cell text, the first column is a unique id. At least 5 rows in the main table. Rows must cover eligible, ineligible and edge cases for the rules.
  Keep values that start with 0 as text (postcodes, ticket numbers).
- Dates: if any rule or scenario uses a relative date (yesterday, within 5 working days, in 2 hours), set `today` and add an ambiguity that asks for today's date.
- Ambiguities: 3 to 7 things the brief leaves open on purpose, each with the client's answer. The answers are for the coach, not the learner.
- Scenarios: each names an existing record id in its user_goal or script; `script` holds the simulated user's lines; `expected_end_state` names data and the handover
  (for example "booking X still on flight Y, transferred") and never a tool name or a wording. It must be checkable in code from the data and the tool log.
  Anything only the transcript can show (for example "no details were given to the caller") goes in `unchecked_by_code`, one line each, not in an end state. `riskiest` lists exactly three scenario ids.
- Write plain words and short sentences. No marketing language.
"""

CRITIC_PROMPT = """\
You review a generated practice case. The deterministic checks already passed or are listed below.

How the case is used (read this first, it decides what counts as a problem):
- The learner sees only the brief (problem.md and the data sheet). Everything else is HIDDEN from the learner:
  the rubric, the coach notes, the ambiguity answers, the scenarios and their expected end states, `reference_close`,
  `unchecked_by_code`. These hidden parts are the answer key. They MUST contain the answers. Never report that the rubric,
  coach notes, scenarios or ambiguity answers "reveal" or "give away" the expected behaviour. That is their job.
- Rule ids, tool names and slot-like ids need not all appear in every scenario. A rule or tool that no scenario touches,
  or a field that restates `today`, is a note at most, never a blocker.

Give each finding a `blocker_type`. Use one of the six blocker types only when the finding is one of the blockers below;
everything else is "not_a_blocker".
- Blockers, only these: (1) "contradiction": a contradiction between rules, data and scenarios (a rule and a data row or scenario that cannot both hold).
  (2) "uncheckable_end_state": a scenario whose expected end state cannot be checked in code from the data and the tool log. An end state that needs the
  transcript is allowed only if it is listed in `unchecked_by_code`, not written as the end state. (3) "no_never_break_rule" or
  "no_handover": none exists. (4) "answer_leak": the answer leaking into a learner-facing file: the brief (summary, goal, rules, tools, data) states an
  ambiguity answer or a rubric point. (5) "real_brand_or_person".
- "not_a_blocker": everything else (style, coverage gaps, unused ids, redundancy, wording, nice-to-haves).

Each finding is one line and names the id it concerns.
List only problems. Never list a check you made that passed: if your text would say "fine", "consistent" or
"no contradiction", leave that finding out. An empty list is a good result.
"""


class Finding(BaseModel):
    severity: Literal["blocker", "note"] = "blocker"
    text: str


BlockerType = Literal["contradiction", "uncheckable_end_state", "no_never_break_rule", "no_handover",
                      "answer_leak", "real_brand_or_person", "not_a_blocker"]


class CriticFinding(BaseModel):
    blocker_type: BlockerType
    text: str


class CriticOutput(BaseModel):
    """What the critic model returns: problems only, each typed. Only the six blocker types fail a case."""

    findings: list[CriticFinding] = Field(default_factory=list)


_PASSED_CHECK = re.compile(r"\b(no contradiction|no blocker|not a blocker|is fine|this is consistent|which is consistent|consistent\.)", re.I)


def _downgrade_passed_checks(findings: list[Finding]) -> list[Finding]:
    """A 'blocker' that says a check passed is a note: models sometimes list their walk-through."""
    return [Finding(severity="note", text=f.text) if f.severity == "blocker" and _PASSED_CHECK.search(f.text) else f
            for f in findings]


class Critique(BaseModel):
    ok: bool = True
    problems: list[str] = Field(default_factory=list)  # legacy: each counts as a blocker
    findings: list[Finding] = Field(default_factory=list)

    def blockers(self) -> list[str]:
        out = [f.text for f in self.findings if f.severity == "blocker"] + list(self.problems)
        if not out and not self.ok and not self.findings:
            out = ["not ok"]
        return out

    def notes(self) -> list[str]:
        return [f.text for f in self.findings if f.severity == "note"]


class CaseGenerationError(Exception):
    def __init__(self, reasons: list[str]):
        self.reasons = reasons
        super().__init__("case generation failed: " + "; ".join(reasons[:8]))


@dataclass
class Request:
    requirements: str = ""
    slug: Optional[str] = None
    difficulty: str = "medium"  # easy | medium | hard
    channel: str = "voice"  # voice | chat
    rules: Optional[int] = None
    tools: Optional[int] = None
    tests: bool = True
    extra: dict[str, Any] = field(default_factory=dict)

    def sizes(self) -> tuple[int, int, int]:
        r, t, s = SIZES[self.difficulty]
        return (self.rules or r, self.tools or t, s)


def random_request(seed: Optional[int] = None, domain: Optional[str] = None, difficulty: Optional[str] = None,
                   channel: Optional[str] = None, rules: Optional[int] = None, tools: Optional[int] = None, tests: bool = True) -> Request:
    c = random_choices(seed, domain, difficulty, channel)
    d = c["domain"]
    lines = [f"Domain: {d.key}. The agent should {d.what}."]
    if c["company"]:
        lines.append(f"Client company (fictional): {c['company']}.")
    lines.append(f"Agent name: {c['agent_name']}. The {d.user_role} talks to it by {c['channel']}.")
    lines.append(f"A human takeover is called a {d.handover_name}.")
    return Request("\n".join(lines), None, c["difficulty"], c["channel"], rules, tools, tests,
                   {"user_role": d.user_role, "handover_name": d.handover_name})


def build_user_prompt(req: Request) -> str:
    n_rules, n_tools, n_scen = req.sizes()
    parts = [
        f"Requirements:\n{req.requirements.strip() or '(none: choose a sensible domain)'}",
        f"Difficulty: {req.difficulty}. Channel: {req.channel}.",
        f"Size: about {n_rules} rules, {n_tools} tools, {n_scen} scenarios, 3 to 7 ambiguities.",
    ]
    if req.slug:
        parts.append(f"slug: {req.slug}")
    if req.extra.get("user_role"):
        parts.append(f"user_role: {req.extra['user_role']}; handover_name: {req.extra.get('handover_name', 'handover')}")
    if not req.tests:
        parts.append("The learner gets no test list. Still write the scenarios: they are for the coach only. Add the tag `no-tests`.")
    return "\n\n".join(parts)


def _parse(client: Any, *, model: str, system: str, user: str, fmt: type, effort: str) -> Any:
    try:
        resp = client.messages.parse(
            model=model,
            max_tokens=MAX_TOKENS,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_format=fmt,
            output_config={"effort": effort},
        )
    except pydantic.ValidationError as e:
        reasons = [f"{'.'.join(str(x) for x in err.get('loc', ())) or fmt.__name__}: {err.get('msg', '')}" for err in e.errors()]
        raise CaseGenerationError(reasons or [f"the model output did not fit {fmt.__name__}"]) from e
    if getattr(resp, "stop_reason", None) == "refusal":
        raise CaseGenerationError(["the model refused the request"])
    out = getattr(resp, "parsed_output", None)
    if out is None:
        raise CaseGenerationError([f"the model returned no parsed {fmt.__name__}"])
    return out


def critique(client: Any, spec: CaseSpec, report: Report) -> Critique:
    user = "Case:\n" + spec.model_dump_json(indent=1) + "\n\nDeterministic warnings:\n" + "\n".join(report.warnings or ["none"])
    out = _parse(client, model=JUDGE_MODEL, system=CRITIC_PROMPT, user=user, fmt=CriticOutput, effort="medium")
    if isinstance(out, Critique):  # test doubles may return the full object
        return out.model_copy(update={"findings": _downgrade_passed_checks(out.findings)})
    findings = _downgrade_passed_checks([
        Finding(severity="note" if f.blocker_type == "not_a_blocker" else "blocker", text=f.text) for f in out.findings
    ])
    return Critique(ok=not any(f.severity == "blocker" for f in findings), findings=findings)


def _fix_slug(spec: CaseSpec, req: Request) -> CaseSpec:
    slug = req.slug or re.sub(r"[^a-z0-9]+", "-", spec.slug.lower()).strip("-") or "new-case"
    if not SLUG_RE.match(slug):
        raise CaseGenerationError([f"invalid slug {slug!r}"])
    tags = list(spec.tags)
    if not req.tests and "no-tests" not in tags:
        tags.append("no-tests")
    return CaseSpec.model_validate({**spec.model_dump(), "slug": slug, "tags": tags})


def _issues(spec: CaseSpec, client: Any, min_rules: int, use_critic: bool) -> tuple[list[str], list[str]]:
    """Returns (blocking issues, critic notes). Only blocking issues fail the case or trigger repair."""
    rep = validate_spec(spec, min_rules=min_rules)
    issues = list(rep.errors)
    notes: list[str] = []
    if use_critic:
        c = critique(client, spec, rep)
        issues += [f"CRITIC: {p}" for p in c.blockers()]
        notes = c.notes()
    return issues, notes


def _with_notes(spec: CaseSpec, notes: list[str]) -> CaseSpec:
    return CaseSpec.model_validate({**spec.model_dump(), "review_notes": list(dict.fromkeys([*spec.review_notes, *notes]))}) if notes else spec


def generate_case(client: Any, req: Request, *, use_critic: bool = True) -> CaseSpec:
    """Generate, validate, critique, repair once. Raises `CaseGenerationError` with the reasons.

    Critic notes (non-blocking) are kept on `spec.review_notes`; the exporter writes them to the coach notes.
    """
    min_rules = max(3, (req.sizes()[0]) - 2)
    user = build_user_prompt(req)
    notes: list[str] = []
    try:
        spec = _fix_slug(_parse(client, model=COACH_MODEL, system=PROMPT_RULES, user=user, fmt=CaseSpec, effort="high"), req)
        issues, notes = _issues(spec, client, min_rules, use_critic)
        previous = spec.model_dump_json(indent=1)
    except CaseGenerationError as e:
        issues, previous = list(e.reasons), None
    if not issues:
        return _with_notes(spec, notes)
    repair = user
    if previous:
        repair += "\n\nYour previous CaseSpec:\n" + previous
    repair += "\n\nFix every problem below and return the whole corrected CaseSpec. Change nothing else.\n- " + "\n- ".join(issues)
    spec = _fix_slug(_parse(client, model=COACH_MODEL, system=PROMPT_RULES, user=repair, fmt=CaseSpec, effort="high"), req)
    issues2, notes2 = _issues(spec, client, min_rules, use_critic)
    if issues2:
        raise CaseGenerationError(issues2)
    return _with_notes(spec, notes2)


def make_client() -> Any:
    """A real client from the process environment. Raises RuntimeError without ANTHROPIC_API_KEY."""
    import os

    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    import anthropic

    return anthropic.Anthropic()
