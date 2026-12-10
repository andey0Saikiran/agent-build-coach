"""Read-only view of the learner's build folder. See CONTRACTS.md 3.5.

Everything the web coach learns about the build goes through `BuildFolder`. It never writes, never runs
Python or anything that costs API credit, and git is run with fixed subcommands as argument lists.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from typing import Optional

from . import REPO_ROOT

MAX_FILE_BYTES = 64 * 1024
MAX_TURN_BYTES = 200 * 1024
MAX_LIST_ENTRIES = 500
MAX_GIT_BYTES = 32 * 1024
GIT_TIMEOUT = 10

ALLOWED_EXT = {
    ".py", ".md", ".txt", ".yaml", ".yml", ".json", ".jsonl", ".toml", ".csv", ".tsv",
    ".ini", ".cfg", ".sh", ".js", ".ts", ".html", ".css", ".xml", ".rst",
}
ALLOWED_NAMES = {"makefile", "dockerfile", "license", ".gitignore", "requirements.txt"}
DENIED_DIRS = {".git", "_interviewer", "node_modules", "__pycache__", ".venv", "venv", ".ssh", ".aws", ".pytest_cache"}
DENIED_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".crt", ".keystore"}
DENIED_NAMES = {".netrc", ".npmrc", ".pypirc", "credentials", "credentials.json", "secrets.json", ".htpasswd"}

_REDACTIONS = [
    re.compile(r"sk-ant-[A-Za-z0-9_-]+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{16,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S),
]
_ASSIGN = re.compile(
    r"""(?ix)\b([A-Za-z0-9_]*(?:API_?KEY|TOKEN|SECRET|PASSWORD|PASSWD)[A-Za-z0-9_]*)(\s*[:=]\s*)(["']?)([^\s"']{8,})(["']?)"""
)
_LONG_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{32,}(?![A-Za-z0-9_-])")
MASK = "[REDACTED]"


def redact(text: str) -> str:
    """Mask API-key-like strings: sk-ant-..., other well-known token shapes, KEY=value assignments, long mixed tokens."""
    if not text:
        return text
    for rx in _REDACTIONS:
        text = rx.sub(MASK, text)
    text = _ASSIGN.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{MASK}{m.group(5)}", text)

    def long_tok(m: re.Match) -> str:
        t = m.group(0)
        if re.fullmatch(r"[0-9a-fA-F]+", t):  # git hashes, hex digests
            return t
        if re.search(r"\d", t) and re.search(r"[A-Za-z]", t) and not t.startswith(("http", "test_")):
            return MASK
        return t

    return _LONG_TOKEN.sub(long_tok, text)


class FolderError(ValueError):
    """The request is refused. The message is safe to show to the learner and to the coach."""


def _is_denied_name(name: str) -> bool:
    low = name.lower()
    return (
        low.startswith(".env")
        or low in DENIED_NAMES
        or Path(low).suffix in DENIED_SUFFIXES
        or low.startswith("id_")
        or low.endswith(".pem")
    )


def _denied_parts(parts: tuple[str, ...]) -> Optional[str]:
    for p in parts[:-1] if parts else ():
        if p in DENIED_DIRS or p.lower() in DENIED_DIRS:
            return p
        if _is_denied_name(p) and p.lower().startswith(".env"):
            return p
    if parts:
        last = parts[-1]
        if last in DENIED_DIRS or _is_denied_name(last):
            return last
    return None


def check_build_dir(path: str | Path) -> Path:
    """Resolve and validate a build folder. Raises FolderError for home, /, the repo itself or their ancestors."""
    if not str(path).strip():
        raise FolderError("No build folder given.")
    try:
        p = Path(os.path.expanduser(str(path))).resolve(strict=True)
    except (OSError, RuntimeError):
        raise FolderError("That build folder does not exist.")
    if not p.is_dir():
        raise FolderError("The build folder must be a folder.")
    home = Path.home().resolve()
    repo = REPO_ROOT.resolve()
    if p == Path(p.anchor):
        raise FolderError("Pick a project folder, not the root of the disk.")
    for bad, label in ((home, "your home folder"), (repo, "this coach repo")):
        if p == bad or p in bad.parents:
            raise FolderError(f"Pick a separate folder for your build, not {label} or a parent of it.")
    return p


def _clip(text: str, limit: int = MAX_GIT_BYTES) -> str:
    if len(text.encode("utf-8", "replace")) <= limit:
        return text
    return text.encode("utf-8", "replace")[:limit].decode("utf-8", "ignore") + "\n[truncated]"


class BuildFolder:
    def __init__(self, path: str | Path):
        self.root = check_build_dir(path)
        self._turn_bytes = 0

    # ----- budget -----
    def new_turn(self) -> None:
        """Reset the per-turn read budget (200 KB)."""
        self._turn_bytes = 0

    # ----- files -----
    def _skip_dir(self, name: str) -> bool:
        return name in DENIED_DIRS or name.lower().startswith(".env")

    def list(self) -> list[str]:
        out: list[str] = []
        for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if not self._skip_dir(d) and not (Path(dirpath) / d).is_symlink())
            for fn in sorted(filenames):
                full = Path(dirpath) / fn
                if _is_denied_name(fn) or full.is_symlink():
                    continue
                out.append(full.relative_to(self.root).as_posix())
                if len(out) >= MAX_LIST_ENTRIES:
                    return out
        return out

    def _resolve(self, rel: str) -> Path:
        if not isinstance(rel, str) or not rel.strip() or "\x00" in rel:
            raise FolderError("Give a relative file path.")
        if rel.startswith(("/", "\\", "~")) or re.match(r"^[A-Za-z]:", rel) or Path(rel).is_absolute():
            raise FolderError("Only relative paths inside the build folder are allowed.")
        pp = Path(rel.replace("\\", "/"))
        if ".." in pp.parts:
            raise FolderError("Paths with '..' are not allowed.")
        hit = _denied_parts(pp.parts)
        if hit:
            raise FolderError(f"'{hit}' is not readable (secrets, git internals and dependency folders are off limits).")
        try:
            full = (self.root / pp).resolve(strict=True)
        except (OSError, RuntimeError):
            raise FolderError(f"No such file: {rel}")
        try:
            inside = full.relative_to(self.root)
        except ValueError:
            raise FolderError("That path leaves the build folder.")
        hit = _denied_parts(inside.parts)  # a symlink inside the folder may point at a denied file
        if hit:
            raise FolderError(f"'{hit}' is not readable.")
        if not full.is_file():
            raise FolderError(f"Not a file: {rel}")
        ext = full.suffix.lower()
        if ext not in ALLOWED_EXT and full.name.lower() not in ALLOWED_NAMES:
            raise FolderError(f"File type '{ext or full.name}' is not readable here (text and code files only).")
        return full

    def read(self, rel: str) -> str:
        full = self._resolve(rel)
        remaining = MAX_TURN_BYTES - self._turn_bytes
        if remaining <= 0:
            raise FolderError("Read budget for this turn is used up (200 KB). Ask again next turn.")
        size = full.stat().st_size
        cap = min(MAX_FILE_BYTES, remaining)
        with open(full, "rb") as fh:
            raw = fh.read(cap + 1)
        if b"\x00" in raw[:8192]:
            raise FolderError("Binary file: not readable.")
        truncated = len(raw) > cap
        raw = raw[:cap]
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = raw[: max(0, len(raw) - 3)].decode("utf-8") if truncated else raw.decode("utf-8")
            except UnicodeDecodeError:
                raise FolderError("Binary or non-UTF-8 file: not readable.")
        self._turn_bytes += len(raw)
        text = redact(text)
        if truncated:
            text += f"\n[truncated: file is {size} bytes, showing the first {cap}]"
        return text

    # ----- git -----
    def _git(self, *args: str) -> str:
        if not (self.root / ".git").exists():
            return "(this folder has no git repository yet)"
        cmd = [
            "git", "--no-pager", "-C", str(self.root),
            "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-c", "core.pager=cat",
            "-c", "safe.directory=" + str(self.root),
            *args,
        ]
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")}
        env.update({"GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1"})
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=GIT_TIMEOUT, env=env, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            return "(git timed out)"
        except (OSError, ValueError):
            return "(git is not available)"
        if r.returncode != 0:
            msg = (r.stderr or r.stdout).strip().splitlines()
            return "(git: " + (redact(msg[0]) if msg else "failed") + ")"
        return _clip(redact(r.stdout)).rstrip() or "(nothing to show)"

    _EXCLUDES = ("--", ".", ":(exclude,glob)**/.env*", ":(exclude,glob)**/*.pem", ":(exclude,glob)**/*.key", ":(exclude,glob)**/id_*")

    def git_log(self, limit: int = 20) -> str:
        n = max(1, min(int(limit), 50))
        return self._git("log", f"-n{n}", "--date=format:%Y-%m-%d %H:%M", "--format=%h %ad %s")

    def git_status(self) -> str:
        return self._git("status", "--short", "--untracked-files=normal", *self._EXCLUDES)

    def git_diff(self, ref: Optional[str] = None) -> str:
        base = ["diff", "--no-ext-diff", "--no-textconv", "--no-color"]
        if ref:
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./~^@{}-]{0,99}", ref) or ".." in ref:
                raise FolderError("That git ref is not allowed (use a commit, branch or HEAD~N).")
            base.append(ref)
        return self._git(*base, *self._EXCLUDES)

    def git_diff_stat(self, ref: Optional[str] = None) -> str:
        base = ["diff", "--no-ext-diff", "--no-textconv", "--stat", "--no-color"]
        if ref:
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./~^@{}-]{0,99}", ref) or ".." in ref:
                raise FolderError("That git ref is not allowed.")
            base.append(ref)
        return self._git(*base, *self._EXCLUDES)
