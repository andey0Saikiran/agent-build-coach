"""Whole-repo privacy scan. Forbidden words are assembled from parts so this file does not trip itself."""
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF_SCANNERS = {"tests/test_method.py", "tests/test_privacy.py"}  # these hold the forbidden words as patterns
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules"}
GITHUB_OK = ("an" + "dey0" + "Sai" + "kiran", "an" + "dey0" + "sai" + "kiran",
             "medium.com/@" + "saiki." + "an" + "dey/")  # the published article's author URL

PLAIN = [
    "Par" + "loa",
    "Sai" + "kiran",
    "sai" + "kiran",
    "neon" + ".stark",
    "/Us" + "ers/",
    "LED" + "GER",
]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
LEARNER = re.compile(r"\b" + "Sa" + r"i\b")
ANDEY = re.compile("an" + "dey", re.I)
KEY = re.compile("sk" + r"-ant-[A-Za-z0-9_\-]{8,}")
# files that may mention a key-shaped string on purpose (redaction regex and its tests)
KEY_OK = {"tests/test_web.py", "tests/test_folder_reader.py", "coachlib/folder_reader.py", "evals/rehearsal.py",
          "evals/personas", "tests/test_integration.py", "evals/judge.py"}
EMAIL_OK = {"noreply@anthropic.com", "user@example.com", "you@example.com", "name@example.com"}


def _files():
    """Every file that would be published: tracked or untracked, minus git-ignored ones (.env, local notes)."""
    import subprocess

    listed = None
    if (ROOT / ".git").exists():
        r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            listed = [ROOT / x for x in r.stdout.split("\0") if x]
    for p in listed if listed is not None else ROOT.rglob("*"):
        if not p.is_file() or set(p.relative_to(ROOT).parts) & SKIP_DIRS:
            continue
        yield p


def _text(p: Path):
    if p.suffix == ".xlsx":
        try:
            with zipfile.ZipFile(p) as z:
                return "\n".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))
        except zipfile.BadZipFile:
            return ""
    try:
        return p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _strip_ok(t: str) -> str:
    for g in GITHUB_OK:
        t = t.replace(g, "")
    return t


def test_privacy_scan():
    bad = []
    n = 0
    for p in _files():
        if p.name.startswith(".env") and p.name != ".env.example":
            bad.append(f"{p.relative_to(ROOT)}: .env file present in repo")
            continue
        t = _text(p)
        if t is None:
            continue
        n += 1
        rel = str(p.relative_to(ROOT))
        if rel in SELF_SCANNERS:
            continue
        t2 = _strip_ok(t)
        for w in PLAIN:
            if w in t2:
                bad.append(f"{rel}: contains {w!r}")
        if ANDEY.search(t2):
            bad.append(f"{rel}: contains the owner handle")
        if LEARNER.search(t2):
            bad.append(f"{rel}: learner name as a word")
        for m in EMAIL.findall(t2):
            if m not in EMAIL_OK and not m.startswith("@") and "example" not in m:
                bad.append(f"{rel}: email-like {m!r}")
        if KEY.search(t2) and not any(rel == k or rel.startswith(k) for k in KEY_OK):
            bad.append(f"{rel}: key-shaped string")
    assert n > 50, "scan found too few files"
    assert not bad, "\n".join(bad[:40])


def test_no_env_file_tracked_or_read():
    assert not (ROOT / ".env").exists() or ".env" in (ROOT / ".gitignore").read_text()
    assert ".env" in (ROOT / ".gitignore").read_text()
