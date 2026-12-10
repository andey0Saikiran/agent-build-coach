"""agent-coach command line: `web`, `cases`, `new-case`. See CONTRACTS.md 3.6."""
from __future__ import annotations

import argparse
import os
import sys
import threading
import webbrowser
from typing import Optional, Sequence

NEW_CASE_HINT = (
    "No API key found. Use the new-case skill in Claude Code instead (say \"make me a case\"), "
    "or set ANTHROPIC_API_KEY and run again."
)


def _load_env() -> None:
    import os

    if os.environ.get("AGENT_COACH_NO_DOTENV"):
        return  # tests and CI: never pick up a real key from the repo .env
    from dotenv import load_dotenv

    from . import REPO_ROOT

    load_dotenv(REPO_ROOT / ".env", override=False)


def _cmd_web(a: argparse.Namespace) -> int:
    import uvicorn

    _load_env()
    if a.host not in ("127.0.0.1", "localhost", "::1"):
        print("The coach UI only binds to localhost. Use --host 127.0.0.1.", file=sys.stderr)
        return 2
    url = f"http://127.0.0.1:{a.port}"
    print(f"Coach UI on {url}  (Ctrl+C to stop)")
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        print("Note: no ANTHROPIC_API_KEY found. The page will show a banner; set the key and restart.")
    if not a.no_open:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    uvicorn.run("coachlib.web.app:get_app", factory=True, host="127.0.0.1", port=a.port, log_level="warning")
    return 0


def _cmd_cases(a: argparse.Namespace) -> int:
    from .web.app import CaseSource

    for c in CaseSource().list():
        print(f"{c.slug}\t{c.title}\t{c.difficulty}")
    return 0


def _cmd_new_case(a: argparse.Namespace) -> int:
    _load_env()
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        print(NEW_CASE_HINT, file=sys.stderr)
        return 2
    from generator import cli as gen_cli

    return int(gen_cli.run(a) or 0)


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="agent-coach")
    sub = p.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("web", help="run the local coach UI")
    w.add_argument("--host", default="127.0.0.1")
    w.add_argument("--port", type=int, default=8765)
    w.add_argument("--no-open", action="store_true")
    w.set_defaults(fn=_cmd_web)
    c = sub.add_parser("cases", help="list bundled cases")
    c.set_defaults(fn=_cmd_cases)
    n = sub.add_parser("new-case", help="generate a case pack")
    from generator import cli as gen_cli

    gen_cli.add_arguments(n)
    n.set_defaults(fn=_cmd_new_case)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
