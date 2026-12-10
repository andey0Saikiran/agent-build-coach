"""Lint a coach message against the message-format rules (plugin/skills/coach/method/format.md).

    lint(text, mode, *, beat_id=None, kind=None, closing=None, max_blocks=None) -> list[str]

Returns a list of violations; empty means the message is fine.
"""
from __future__ import annotations

import re
from typing import Optional

PRAISE_WORDS = ("good", "great", "nice", "strong", "perfect", "excellent", "well done")

WORD_CAP = 120
WORD_CAP_BY_KIND = {"prompt": 120, "think": 120, "say": 120, "check": 130, "teach": 130}
WORD_CAP_EXTENDED = 190  # beats 1, 2, 27 and the first message: two copyable blocks need room
EXTENDED_FIRST_LINES = ("Start",)  # the first message of a session
EXTENDED_BEATS = ("1", "2", "27")

CLOSING_DONE = 'Type "done" when Claude has stopped.'
CLOSING_DONE_PASTE = 'Type "done" when it has stopped, and paste the last lines here.'
CLOSING_NEXT = 'Say "next" when you are ready.'
CLOSINGS = (CLOSING_DONE, CLOSING_DONE_PASTE, CLOSING_NEXT)

_POS_BASE = r"Step [0-6] of 6 · [^·\n]+ · beat \d{1,2}[ab]? of 37"
POSITION_RE = {
    "guided": re.compile(rf"^{_POS_BASE}$"),
    "paced": re.compile(rf"^{_POS_BASE} · \d{{1,3}} min · (?:gate [123] at (?:15|35|50)|gates done)$"),
    "drill": re.compile(rf"^{_POS_BASE}$"),
}
FIRST_LINES = ("Start", "Plan", "Run 2 · setup", "Run 2 · debrief")

_FENCE_RE = re.compile(r"^```.*?^```[ \t]*$", re.M | re.S)
_FENCE_OPEN_RE = re.compile(r"^```", re.M)
_CHECK_LINE_RE = re.compile(r"^\s*(?:[-*]\s+)?[✓✗]")
_BOLD_WRAP = re.compile(r"^(\*\*|`|_)+|(\*\*|`|_)+$")
_TRAILING_REQUEST = ("Type ", "Say ", "Write ", "Paste ", "Tell me", "Send ")


def _strip_fences(text: str) -> str:
    return _FENCE_RE.sub("", text)


def _lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.strip()]


def _count_blocks(text: str) -> int:
    n = len(_FENCE_OPEN_RE.findall(text))
    return n // 2


def _word_count(prose: str) -> int:
    # drop table separator rows, count words elsewhere (tables count: they are prose)
    prose = re.sub(r"^\s*\|?[\s:\-|]+\|?\s*$", "", prose, flags=re.M)
    return len(re.findall(r"[A-Za-z0-9ÄÖÜäöüß'’`·✓✗-]+", prose))


def _norm(line: str) -> str:
    return line.strip().replace("“", '"').replace("”", '"').replace("’", "'")


def lint(
    text: str,
    mode: str = "guided",
    *,
    beat_id: Optional[str] = None,
    kind: Optional[str] = None,
    closing: Optional[str] = None,
    max_blocks: Optional[int] = None,
) -> list[str]:
    """Check one coach message. `closing` is the beat's closing (done|done_paste|question|next) if known."""
    if mode not in POSITION_RE:
        raise ValueError(f"unknown mode {mode!r}")
    problems: list[str] = []
    body = text.strip("\n")
    if not body.strip():
        return ["empty message"]

    prose = _strip_fences(body)
    plines = _lines(prose)
    first = _norm(_BOLD_WRAP.sub("", plines[0].strip())) if plines else ""
    is_interviewer = first.startswith("Interviewer:") or first.startswith("Client:")
    is_special_first = any(first == f or first.startswith(f + " ") or first.startswith(f + "\n") for f in FIRST_LINES) or first in FIRST_LINES

    # --- position line
    if mode == "drill" and is_interviewer:
        pass  # in the hour: no position line, no closing line
    elif is_special_first:
        pass
    else:
        if not POSITION_RE[mode].match(first):
            shape = {
                "guided": "Step N of 6 · Title · beat N of 37",
                "paced": "Step N of 6 · Title · beat N of 37 · M min · gate G at T (or 'gates done')",
                "drill": "Step N of 6 · Title · beat N of 37",
            }[mode]
            problems.append(f"position line: first line must be '{shape}', got {first!r}")

    # --- word cap
    extended = first == "Start" or beat_id in EXTENDED_BEATS
    cap = WORD_CAP_EXTENDED if extended else WORD_CAP_BY_KIND.get(kind or "", WORD_CAP)
    words = _word_count(prose)
    if words > cap:
        problems.append(f"word cap: {words} words, limit {cap}")

    # --- check / cross lines
    marks = [ln for ln in body.splitlines() if _CHECK_LINE_RE.match(ln)]
    if len(marks) > 3:
        problems.append(f"check lines: {len(marks)} ✓/✗ lines, at most 3")

    # --- code blocks
    blocks = _count_blocks(body)
    limit = 1 if max_blocks is None else max_blocks
    if "Run 2 · setup" in first or first == "Start":
        limit = max(limit, 3)
    if blocks > limit:
        problems.append(f"code blocks: {blocks}, at most {limit}")
    if len(_FENCE_OPEN_RE.findall(body)) % 2:
        problems.append("code blocks: unclosed fence")

    # --- praise words
    low = prose.lower()
    for w in PRAISE_WORDS:
        if re.search(rf"\b{re.escape(w)}\b", low):
            problems.append(f"praise word: '{w}'")

    # --- closing line
    needs_closing = not (mode == "drill" and is_interviewer)
    if needs_closing:
        last = _norm(plines[-1]) if plines else ""
        problems.extend(_check_closing(last, closing))
    elif plines:
        last = _norm(plines[-1])
        if last in CLOSINGS or last.startswith('Say "start"'):
            problems.append("drill hour: no closing line")
    return problems


def _check_closing(last: str, closing: Optional[str]) -> list[str]:
    allowed = (
        last in CLOSINGS
        or last.startswith('Type "done"')
        or last.startswith('Say "next"')
        or last.startswith('Say "start"')
        or last.startswith("Come back to this chat")
        or last.endswith("?")
    )
    if closing == "question":
        allowed = last.endswith("?") or last.startswith(_TRAILING_REQUEST) or last.endswith(":")
    elif closing == "done":
        allowed = last.startswith('Type "done"') or last.startswith("Come back to this chat")
    elif closing == "done_paste":
        allowed = last.startswith('Type "done"') and "paste" in last
    elif closing == "next":
        allowed = last == CLOSING_NEXT or last.startswith('Say "next"')
    elif not allowed:
        allowed = last.startswith(_TRAILING_REQUEST)
    if allowed:
        return []
    label = f" ({closing})" if closing else ""
    return [f"closing line{label}: last line {last!r} is not an allowed closing"]
