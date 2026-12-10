import os
import subprocess

import pytest

from coachlib import REPO_ROOT
from coachlib.folder_reader import (
    MAX_FILE_BYTES,
    MAX_TURN_BYTES,
    BuildFolder,
    FolderError,
    check_build_dir,
    redact,
)


@pytest.fixture()
def build(tmp_path):
    d = tmp_path / "build"
    d.mkdir()
    (d / "tools.py").write_text("def lookup():\n    return 1\n")
    (d / "SPEC.md").write_text("# Spec\n")
    (d / ".env").write_text("ANTHROPIC_API_KEY=sk-ant-api03-SECRETSECRETSECRET\n")
    (d / ".env.local").write_text("X=1\n")
    (d / "server.pem").write_text("pem")
    (d / "deploy.key").write_text("key")
    (d / "id_rsa").write_text("rsa")
    (d / "node_modules").mkdir()
    (d / "node_modules" / "x.js").write_text("1")
    (d / "_interviewer").mkdir()
    (d / "_interviewer" / "rubric.md").write_text("hidden")
    (d / "sub").mkdir()
    (d / "sub" / "a.py").write_text("a = 1\n")
    return d


def test_list_hides_secrets(build):
    names = BuildFolder(build).list()
    assert "tools.py" in names and "sub/a.py" in names and "SPEC.md" in names
    for bad in (".env", ".env.local", "server.pem", "deploy.key", "id_rsa"):
        assert bad not in names
    assert not any(n.startswith(("node_modules", "_interviewer", ".git/")) for n in names)


def test_read_ok(build):
    assert "def lookup" in BuildFolder(build).read("tools.py")


@pytest.mark.parametrize(
    "rel",
    ["../x", "sub/../../x", "/etc/passwd", "~/x", ".env", ".env.local", "server.pem", "deploy.key", "id_rsa",
     "node_modules/x.js", "_interviewer/rubric.md", ".git/config", "nope.py", "sub", "C:/x", "a\x00b"],
)
def test_read_refuses(build, rel):
    with pytest.raises(FolderError):
        BuildFolder(build).read(rel)


def test_symlink_escape(build, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("top secret")
    os.symlink(outside, build / "link.txt")
    os.symlink(tmp_path, build / "dirlink")
    bf = BuildFolder(build)
    with pytest.raises(FolderError):
        bf.read("link.txt")
    with pytest.raises(FolderError):
        bf.read("dirlink/outside.txt")
    assert "link.txt" not in bf.list()
    assert not any(n.startswith("dirlink") for n in bf.list())


def test_symlink_to_env_inside_refused(build):
    os.symlink(build / ".env", build / "innocent.txt")
    with pytest.raises(FolderError):
        BuildFolder(build).read("innocent.txt")


def test_oversize_truncated(build):
    (build / "big.txt").write_text("x" * (MAX_FILE_BYTES + 5000))
    out = BuildFolder(build).read("big.txt")
    assert "[truncated" in out and len(out) < MAX_FILE_BYTES + 200


def test_turn_budget(build):
    bf = BuildFolder(build)
    n = MAX_TURN_BYTES // MAX_FILE_BYTES + 1
    for i in range(n):
        (build / f"f{i}.txt").write_text("y" * MAX_FILE_BYTES)
    with pytest.raises(FolderError):
        for i in range(n + 1):
            bf.read(f"f{i % n}.txt")
    bf.new_turn()
    assert bf.read("f0.txt")


def test_binary_and_extension(build):
    (build / "blob.py").write_bytes(b"abc\x00\x01\x02")
    (build / "data.xlsx").write_bytes(b"PK\x03\x04")
    bf = BuildFolder(build)
    with pytest.raises(FolderError):
        bf.read("blob.py")
    with pytest.raises(FolderError):
        bf.read("data.xlsx")


def test_redaction_in_file(build):
    (build / "agent.py").write_text('client = X(api_key="sk-ant-api03-abcDEF_123-xyz")\nTOKEN = "abcd1234efgh5678"\n')
    out = BuildFolder(build).read("agent.py")
    assert "sk-ant" not in out and "abcd1234efgh5678" not in out


def test_redact_function():
    assert "sk-ant" not in redact("key sk-ant-api03-AAAA_bbbb-CCCC here")
    assert "sk-proj" not in redact("sk-proj-abcdefghijklmnopqrstuv0123")
    long = "Zx9" * 15
    assert long not in redact(f"token {long}")
    sha = "a" * 40
    assert sha in redact(f"commit {sha}")
    assert redact("plain text") == "plain text"


@pytest.mark.parametrize("bad", ["/", str(os.path.expanduser("~")), str(REPO_ROOT), str(REPO_ROOT.parent), ""])
def test_refuse_build_dir(bad):
    with pytest.raises(FolderError):
        check_build_dir(bad)


def test_refuse_missing_and_file(tmp_path):
    with pytest.raises(FolderError):
        check_build_dir(tmp_path / "missing")
    f = tmp_path / "f.txt"
    f.write_text("x")
    with pytest.raises(FolderError):
        check_build_dir(f)


def test_no_git(build):
    bf = BuildFolder(build)
    assert "no git" in bf.git_log()
    assert "no git" in bf.git_status()
    assert "no git" in bf.git_diff()


def _git(d, *a):
    subprocess.run(["git", "-C", str(d), "-c", "user.email=t@example.com", "-c", "user.name=t", *a],
                   check=True, capture_output=True)


def test_git_roundtrip(build):
    _git(build, "init", "-q")
    (build / ".gitignore").write_text(".env*\n")
    _git(build, "add", "tools.py", "SPEC.md", ".gitignore")
    _git(build, "commit", "-q", "-m", "first commit sk-ant-api03-LEAKYLEAKY")
    (build / "tools.py").write_text("def lookup():\n    return 2\n")
    bf = BuildFolder(build)
    log = bf.git_log()
    assert "first commit" in log and "sk-ant" not in log
    assert "tools.py" in bf.git_status()
    assert "return 2" in bf.git_diff()
    assert "tools.py" in bf.git_diff_stat()
    with pytest.raises(FolderError):
        bf.git_diff("--output=/tmp/x")
    with pytest.raises(FolderError):
        bf.git_diff("HEAD..main")
    with pytest.raises(FolderError):
        bf.read(".git/config")
