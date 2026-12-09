"""session-handoff: each handoff is stamped with its session and kept per session."""
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "handoff.py"
SID_A = "11111111-aaaa-4bbb-8ccc-000000000001"
SID_B = "22222222-aaaa-4bbb-8ccc-000000000002"


def run(tmp_path, *args, sid=None):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
    env["HOME"] = str(tmp_path / "home")
    if sid:
        env["CLAUDE_CODE_SESSION_ID"] = sid
        env["CLAUDE_PID"] = "4242"
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=tmp_path / "repo", env=env,
                          capture_output=True, text=True, check=True).stdout


def setup(tmp_path):
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    (tmp_path / "h.md").write_text("# Handoff\nbody\n")


def test_save_stamps_session_and_keeps_one_per_session(tmp_path):
    setup(tmp_path)
    run(tmp_path, "save", str(tmp_path / "h.md"), sid=SID_A)
    run(tmp_path, "save", str(tmp_path / "h.md"), sid=SID_B)
    a = Path(run(tmp_path, "for-session", SID_A).strip())
    text = a.read_text()
    assert text.startswith(f"<!-- handoff: session={SID_A} pid=4242 saved=")
    assert "branch=main" in text.splitlines()[0]
    assert text.count("<!-- handoff:") == 1 and text.endswith("body\n")
    b = Path(run(tmp_path, "for-session", SID_B).strip())
    assert a != b and SID_B in b.read_text().splitlines()[0]          # B did not overwrite A
    latest = Path(run(tmp_path, "latest").strip()).read_text()
    assert SID_B in latest.splitlines()[0]                           # latest still works as before
    names = [Path(p).name for p in run(tmp_path, "list").split()]
    assert any(SID_A[:8] in n for n in names) and "latest.md" not in names


def test_resave_replaces_the_old_stamp(tmp_path):
    setup(tmp_path)
    first = Path(run(tmp_path, "save", str(tmp_path / "h.md"), sid=SID_A).split()[1])
    (tmp_path / "h.md").write_text(first.read_text())                  # an edited copy of a stamped handoff
    run(tmp_path, "save", str(tmp_path / "h.md"), sid=SID_A)
    assert Path(run(tmp_path, "for-session", SID_A).strip()).read_text().count("<!-- handoff:") == 1


def test_unknown_session(tmp_path):
    setup(tmp_path)
    run(tmp_path, "save", str(tmp_path / "h.md"))
    assert run(tmp_path, "for-session", SID_A).strip() == "NONE"
    assert "session=unknown" in Path(run(tmp_path, "latest").strip()).read_text().splitlines()[0]
