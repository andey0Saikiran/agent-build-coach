"""`agent-coach new-case` logic. W3 wires it into `coachlib.cli`; it also runs alone:
`python -m generator.cli new-case --random --seed 3 --out cases/my-case`.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Optional, Sequence

from coachlib import CASES_DIR
from coachlib.schemas import SLUG_RE

from .domains import CHANNEL_ALIASES, DIFFICULTY_ALIASES
from .generate import CaseGenerationError, Request, generate_case, make_client, random_request
from .export import export_case

NO_KEY_HINT = (
    "No ANTHROPIC_API_KEY in the environment. In Claude Code, use the `new-case` skill instead: "
    "it generates a case pack without this command."
)


def add_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--domain", help="for example 'hotel bookings'")
    p.add_argument("--difficulty", choices=sorted(DIFFICULTY_ALIASES), help="S|M|L or easy|medium|hard")
    p.add_argument("--channel", choices=sorted(CHANNEL_ALIASES), help="phone|chat|email (voice is accepted for phone)")
    p.add_argument("--rules", type=int, help="number of rules")
    p.add_argument("--tools", type=int, help="number of tools")
    p.add_argument("--tests", dest="tests", action="store_true", default=True, help="the brief brings test scenarios (default)")
    p.add_argument("--no-tests", dest="tests", action="store_false", help="no test list for the learner; scenarios go to the coach notes")
    p.add_argument("--random", action="store_true", help="pick domain, company, agent and channel from lists")
    p.add_argument("--seed", type=int, help="seed for --random")
    p.add_argument("--from-requirements", metavar="FILE|-", help="requirements text from a file or stdin")
    p.add_argument("--slug", help="folder name")
    p.add_argument("--out", help="parent folder; the pack is written to <out>/<slug> (default: cases/)")
    p.add_argument("--overwrite", action="store_true")


def build_request(a: argparse.Namespace) -> Request:
    if a.slug and not SLUG_RE.match(a.slug):
        raise ValueError(f"--slug must be lowercase letters, digits and single hyphens, got {a.slug!r}")
    if a.from_requirements:
        text = sys.stdin.read() if a.from_requirements == "-" else Path(a.from_requirements).read_text(encoding="utf-8")
        diff = DIFFICULTY_ALIASES[a.difficulty] if a.difficulty else "medium"
        chan = CHANNEL_ALIASES[a.channel] if a.channel else "voice"
        return Request(text, a.slug, diff, chan, a.rules, a.tools, a.tests)
    if a.random or not a.domain:
        r = random_request(a.seed, a.domain, a.difficulty, a.channel, a.rules, a.tools, a.tests)
    else:
        diff = DIFFICULTY_ALIASES[a.difficulty] if a.difficulty else "medium"
        chan = CHANNEL_ALIASES[a.channel] if a.channel else "voice"
        r = Request(f"Domain: {a.domain}.", None, diff, chan, a.rules, a.tools, a.tests)
    r.slug = a.slug
    return r


def run(a: argparse.Namespace, client: Any = None) -> int:
    """Returns an exit code: 0 ok, 1 generation failed, 2 no API key."""
    try:
        req = build_request(a)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    if client is None:
        try:
            client = make_client()
        except RuntimeError:
            print(NO_KEY_HINT, file=sys.stderr)
            return 2
    try:
        spec = generate_case(client, req)
    except CaseGenerationError as e:
        print("The case did not pass validation after one repair round:", file=sys.stderr)
        for r in e.reasons:
            print(f"- {r}", file=sys.stderr)
        return 1
    except Exception as e:  # anthropic.APIError and friends
        if type(e).__module__.split(".")[0] != "anthropic":
            raise
        print(f"The API call failed: {str(e)[:300]}", file=sys.stderr)
        return 1
    for n in spec.review_notes:
        print(f"note: {n}", file=sys.stderr)
    out_dir = Path(a.out) if a.out else CASES_DIR
    try:
        root = export_case(spec, out_dir, overwrite=a.overwrite, include_tests=a.tests)
    except (FileExistsError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1
    if out_dir.resolve() == Path(CASES_DIR).resolve():
        from coachlib.cases import write_index

        write_index(out_dir)
    print(root)
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="agent-coach")
    sub = ap.add_subparsers(dest="cmd", required=True)
    add_arguments(sub.add_parser("new-case", help="generate a case pack"))
    a = ap.parse_args(argv)
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
