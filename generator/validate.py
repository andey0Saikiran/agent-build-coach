"""Deterministic checks on a generated `CaseSpec`. No model, no network.

`validate_spec(spec, min_rules=...)` returns a `Report` with `errors` (the spec must be repaired) and
`warnings` (soft). Each error starts with a short code such as `RULES_MIN:` so tests and the repair
prompt can match on it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from coachlib.schemas import CaseSpec

# Real brands a generated case must not use. Case companies are fictional.
BRAND_DENYLIST = [
    # airlines
    "lufthansa", "ryanair", "easyjet", "delta air", "united airlines", "american airlines", "southwest airlines",
    "british airways", "air france", "klm", "emirates", "qantas", "jetblue", "alaska airlines", "turkish airlines",
    # couriers and retail
    "dhl", "fedex", "dpd", "amazon", "zalando", "ikea", "walmart", "ebay",
    # telecom and ISPs
    "vodafone", "telekom", "comcast", "xfinity", "verizon", "at&t", "bt group", "sky uk", "t-mobile", "starlink",
    # insurers, banks, payments
    "allianz", "geico", "progressive insurance", "state farm", "generali", "huk-coburg",
    "paypal", "mastercard", "klarna", "hsbc", "barclays", "deutsche bank", "jpmorgan",
    # tech and other
    "google", "microsoft", "netflix", "spotify", "airbnb", "booking.com", "expedia", "marriott", "anthropic", "openai",
]
# Short or everyday words: only flagged when written with this exact capitalisation.
BRAND_DENYLIST_CASED = ["UPS", "DPD", "KLM", "AXA", "O2", "Visa", "Apple", "Uber", "Hermes", "Zurich", "Hilton", "Hertz", "Avis", "Stripe"]
_BRAND_RE = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(b) for b in BRAND_DENYLIST) + r")(?![a-z0-9])", re.I)
_BRAND_CASED_RE = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(b) for b in BRAND_DENYLIST_CASED) + r")(?![A-Za-z0-9])")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PATH_RE = re.compile(r"(?:/" + "Users" + r"/|/home/|[A-Za-z]:\\" + "Users" + r"\\)")
_RELATIVE_DATE_RE = re.compile(
    r"\b(yesterday|tomorrow|today|tonight|last (?:week|month)|next (?:week|month|\d+)|this (?:week|month)|"
    r"within (?:the next )?\d+ (?:working |business |calendar )?(?:days?|hours?|weeks?)|in \d+ (?:days?|hours?)|"
    r"(?:working|business) days?|\d+ days? (?:ago|from)|\d+ hours? (?:of|before|ago))\b",
    re.I,
)
_STATUSISH = re.compile(r"status|state|stage", re.I)
_HANDOVER_TOOL = re.compile(r"transfer|handover|hand_over|escalat|human|handoff", re.I)
_WRITE_VERB = re.compile(r"\b(before|only if|only when|never|must not|unless|after)\b", re.I)
_END_STATE_TERMS = re.compile(
    r"\b(hand(?:ed)? ?over|transfer(?:red)?|escalat\w+|ticket|no change|unchanged|not changed|nothing (?:is )?(?:written|changed|booked)|"
    r"stays?|remains?|ends? (?:on|with|in)|created|updated|cancelled|refund|credit|status|data|record|booking|no ticket)\b",
    re.I,
)
_SNAKE_RE = re.compile(r"`([^`]+)`|\b([a-z]+(?:_[a-z0-9]+)+)\b")


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def err(self, code: str, msg: str) -> None:
        self.errors.append(f"{code}: {msg}")

    def warn(self, code: str, msg: str) -> None:
        self.warnings.append(f"{code}: {msg}")


def _norm(s: str) -> str:
    return re.sub(r"[\s_\-]+", " ", s.lower()).strip()


def _record_ids(spec: CaseSpec) -> list[str]:
    return [r[0] for e in spec.entities for r in e.rows if r and r[0]]


def learner_facing_text(spec: CaseSpec) -> str:
    """Everything the learner may see: the brief, rules, tools, data and (if present) the test rows."""
    from .export import learner_text

    return learner_text(spec, include_tests="no-tests" not in spec.tags)


def _all_text(spec: CaseSpec) -> str:
    parts: list[str] = [spec.title, spec.company, spec.agent_name, spec.summary, spec.goal, spec.reference_close or "", spec.rubric or ""]
    parts += [r.text for r in spec.rules]
    parts += [t.name + " " + t.description + " " + " ".join(t.inputs) + " " + (t.writes or "") for t in spec.tools]
    parts += [e.name + " " + " ".join(e.columns) + " " + " ".join(c for r in e.rows for c in r) for e in spec.entities]
    parts += [a.question + " " + a.answer for a in spec.ambiguities]
    parts += [s.user_goal + " " + " ".join(s.script) + " " + s.expected_end_state for s in spec.scenarios]
    return "\n".join(parts)


def validate_spec(spec: CaseSpec, min_rules: int = 6, min_scenarios: int = 6) -> Report:
    r = Report()

    # --- rules ---
    if len(spec.rules) < min_rules:
        r.err("RULES_MIN", f"{len(spec.rules)} rules, at least {min_rules} are needed")
    if not any(x.never_break for x in spec.rules):
        r.err("NEVER_BREAK", "no rule is marked never_break")
    if not any(x.kind == "code" for x in spec.rules):
        r.err("CODE_RULE", "no rule is kind=code")

    # --- unique ids ---
    for label, ids in (
        ("rule", [x.id for x in spec.rules]),
        ("scenario", [s.id for s in spec.scenarios]),
        ("tool", [t.name for t in spec.tools]),
        ("entity", [e.name for e in spec.entities]),
    ):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        if dup:
            r.err("UNIQUE_IDS", f"duplicate {label} ids: {dup}")
    for e in spec.entities:
        keys = [row[0] for row in e.rows if row]
        dup = sorted({k for k in keys if keys.count(k) > 1})
        if dup:
            r.err("UNIQUE_IDS", f"entity {e.name}: duplicate keys in first column: {dup}")
        if len(e.rows) < 1:
            r.err("DATA_EMPTY", f"entity {e.name} has no rows")

    # --- tools: handover with a reason enum, a gated write tool ---
    handover = [t for t in spec.tools if _HANDOVER_TOOL.search(t.name)]
    if not handover:
        r.err("HANDOVER_TOOL", "no handover tool (name it transfer_..., handover_... or escalate_...)")
    else:
        ok = False
        for t in handover:
            for i in t.inputs:
                if re.match(r"\s*reason\b", i, re.I) and (len(re.split(r"\||,|/", i)) >= 3 or re.search(r"one of|enum", i, re.I)):
                    ok = True
            if t.description and re.search(r"reason", t.description, re.I) and re.search(r"one of|enum", t.description, re.I):
                if any(re.match(r"\s*reason\b", i, re.I) for i in t.inputs):
                    ok = True
        if not ok:
            r.err("HANDOVER_REASON", "the handover tool needs a `reason` input listing a fixed set of values (for example `reason: a | b | c`)")
    writers = [t for t in spec.tools if t.writes and not _HANDOVER_TOOL.search(t.name)]
    if not writers:
        r.err("WRITE_TOOL", "no write tool (a tool with `writes` set that is not the handover)")
    else:
        rule_text = " ".join(x.text for x in spec.rules)
        gated = False
        for t in writers:
            if _norm(t.name) in _norm(rule_text):
                gated = True
            else:
                fields = {_norm(w.split(".")[-1]) for w in re.split(r"[,\s]+", t.writes or "") if len(w.split(".")[-1]) >= 4}
                fields -= {_norm(e.name) for e in spec.entities}
                for x in spec.rules:
                    if _WRITE_VERB.search(x.text) and any(f and f in _norm(x.text) for f in fields):
                        gated = True
        if not gated:
            r.err("WRITE_GATE", "no write tool is gated by a rule (a rule must name the write tool or what it writes, with before/only if/never)")

    # --- rules reference existing fields/values (soft) ---
    known = {_norm(c) for e in spec.entities for c in e.columns}
    known |= {_norm(c) for e in spec.entities for row in e.rows for c in row if c}
    known |= {_norm(t.name) for t in spec.tools}
    known |= {_norm(e.name) for e in spec.entities}
    for t in spec.tools:
        for i in t.inputs:
            known.add(_norm(re.split(r"[:\s(]", i.strip())[0]))
            known |= {_norm(v) for v in re.split(r"[|,/:()]", i) if v.strip()}
    known |= {_norm(x.id) for x in spec.rules}
    for x in spec.rules:
        for m in _SNAKE_RE.finditer(x.text):
            tok = m.group(1) or m.group(2)
            if _norm(tok) not in known and not any(_norm(tok) in k for k in known):
                r.warn("RULE_REF", f"rule {x.id} mentions `{tok}` which is not a column, value or tool")

    # --- mock data triggers each rule: shape of the data ---
    if spec.entities:
        main = max(spec.entities, key=lambda e: len(e.rows))
        if len(main.rows) < 5:
            r.err("DATA_SIZE", f"the main entity {main.name} has {len(main.rows)} rows, at least 5 are needed to hold eligible, ineligible and edge cases")
        for e in spec.entities:
            for j, col in enumerate(e.columns):
                if _STATUSISH.search(col):
                    vals = {row[j] for row in e.rows if row[j]}
                    if len(vals) < 2 and len(e.rows) >= 2:
                        r.err("DATA_VARIETY", f"{e.name}.{col} has one value only; mock data needs eligible and ineligible rows")
    ids = _record_ids(spec)
    for x in spec.rules:
        if x.kind == "code":
            hit = False
            for s in spec.scenarios:
                blob = " ".join([s.user_goal, *s.script, s.expected_end_state])
                if x.id in blob or any(i and i in blob for i in ids):
                    hit = True
                    break
            if not hit:
                r.warn("RULE_COVER", f"no scenario obviously exercises code rule {x.id}")

    # --- dates ---
    scenario_text = " ".join([s.user_goal + " " + " ".join(s.script) for s in spec.scenarios])
    rules_text = " ".join(x.text for x in spec.rules) + " " + spec.goal
    if _RELATIVE_DATE_RE.search(rules_text + " " + scenario_text):
        has_today = bool(spec.today and spec.today.strip())
        has_amb = any(re.search(r"(today'?s? date|current date|the date today|what day|what is today|what date|date and time|date is it)", a.question, re.I) for a in spec.ambiguities)
        if not (has_today and has_amb):
            r.err("TODAY", "rules or scenarios use relative dates: set `today` and add an ambiguity asking for today's date")

    # --- ambiguities ---
    n = len(spec.ambiguities)
    if not 3 <= n <= 7:
        r.err("AMBIGUITIES", f"{n} ambiguities, need 3 to 7")
    for a in spec.ambiguities:
        if not a.question.strip() or not a.answer.strip():
            r.err("AMBIGUITIES", "an ambiguity has an empty question or answer")

    # --- scenarios ---
    if len(spec.scenarios) < min_scenarios:
        r.err("SCENARIOS_MIN", f"{len(spec.scenarios)} scenarios, at least {min_scenarios} are needed")
    colnames = {_norm(c) for e in spec.entities for c in e.columns}
    for s in spec.scenarios:
        blob = " ".join([s.user_goal, *s.script])
        if ids and not any(i in blob for i in ids):
            r.err("SCENARIO_REF", f"scenario {s.id} names no existing record id (for example {ids[0]})")
        end = s.expected_end_state
        if not end.strip():
            r.err("END_STATE", f"scenario {s.id} has no expected end state")
        elif not (_END_STATE_TERMS.search(end) or any(i in end for i in ids) or any(c in _norm(end) for c in colnames)):
            r.err("END_STATE", f"scenario {s.id}: the end state names no data and no handover, so code cannot check it")
        if not s.script:
            r.err("SCENARIO_SCRIPT", f"scenario {s.id} has no script lines for the simulated user")
    if len(spec.riskiest) != 3:
        r.err("RISKIEST", "riskiest must list exactly three scenario ids")
    for w in spec.warnings():
        if "expected end state looks like" in w:
            r.err("END_STATE_WORDING", w)

    # --- privacy and brands ---
    everything = _all_text(spec)
    hits = {m.group(1).lower() for m in _BRAND_RE.finditer(everything)} | {m.group(1) for m in _BRAND_CASED_RE.finditer(everything)}
    for m in sorted(hits):
        r.err("BRAND", f"real brand name `{m}` appears; use fictional names")
    if _EMAIL_RE.search(everything):
        r.err("PRIVACY", "an email address appears")
    if _PATH_RE.search(everything):
        r.err("PRIVACY", "an absolute home-directory path appears")

    # --- rubric and coach text must not leak into learner files ---
    r.errors += _leaks(spec)
    return r


def _leaks(spec: CaseSpec) -> list[str]:
    learner = learner_facing_text(spec)
    low = re.sub(r"\s+", " ", learner.lower())
    out: list[str] = []
    secrets: list[tuple[str, str]] = []
    for a in spec.ambiguities:
        if len(a.answer.strip()) >= 25:
            secrets.append(("ambiguity answer", a.answer))
    if spec.reference_close and len(spec.reference_close.strip()) >= 25:
        secrets.append(("reference_close", spec.reference_close))
    for line in (spec.rubric or "").splitlines():
        line = line.strip(" #-*|>0123456789.")
        if len(line) >= 40:
            secrets.append(("rubric line", line))
    for label, text in secrets:
        if re.sub(r"\s+", " ", text.lower()).strip() in low:
            out.append(f"LEAK: {label} appears in the learner's files: {text[:60]!r}")
    for word in ("never_break", "rubric", "planted ambiguity", "coach-notes", "answer key"):
        if word in low:
            out.append(f"LEAK: the learner's files contain {word!r}")
    return out
