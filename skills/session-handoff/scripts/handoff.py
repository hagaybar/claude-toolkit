#!/usr/bin/env python3
"""Deterministic storage operations for the session-handoff skill.

Handoffs live in ~/.claude/handoffs/, which is its own git repo,
auto-committed on every save. Project slug is derived from the git
remote URL of the current working directory (fallback: directory name),
so the same project resolves identically from any clone or worktree.

Commands:
  resolve         Print slug and paths for the current project.
  save <file>     Install <file> as the new handoff (timestamped archive
                  + latest.md), then git-commit the handoffs repo.
  latest          Print path of latest.md for the current project, or NONE.
  list            List archived handoffs for the current project, newest first.
  for-session <id>
                  Print the newest handoff saved by that Claude session (any
                  project), or NONE.

Every saved handoff starts with one stamp line, an HTML comment that does not
render:  <!-- handoff: session=<id> pid=<pid> saved=<ISO time> branch=<b> cwd=<path> -->
The session id comes from CLAUDE_CODE_SESSION_ID (Claude Code sets it). A copy
also goes to <project>/by-session/<id>.md, so two sessions in one repo never
overwrite each other's handoff, and tools (the agent board) can tell whether a
given session saved its history after its last turn.
"""

import datetime
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HANDOFFS_ROOT = Path.home() / ".claude" / "handoffs"


def run(cmd, cwd=None, check=True):
    return subprocess.run(
        cmd, cwd=cwd, check=check, capture_output=True, text=True
    )


def project_slug():
    """Slug from git remote URL; fallback to cwd directory name."""
    try:
        url = run(["git", "remote", "get-url", "origin"]).stdout.strip()
        # e.g. git@github.com:hagaybar/rare-books-bot.git -> hagaybar__rare-books-bot
        m = re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?$", url)
        if m:
            return f"{m.group(1)}__{m.group(2)}"
    except subprocess.CalledProcessError:
        pass
    try:
        top = run(["git", "rev-parse", "--show-toplevel"]).stdout.strip()
        return Path(top).name
    except subprocess.CalledProcessError:
        return Path.cwd().name


def ensure_repo():
    HANDOFFS_ROOT.mkdir(parents=True, exist_ok=True)
    if not (HANDOFFS_ROOT / ".git").exists():
        run(["git", "init"], cwd=HANDOFFS_ROOT)
        # A repo needs an identity to commit; set a local one if none exists.
        for key, val in [("user.name", "session-handoff"),
                         ("user.email", "handoff@local")]:
            if run(["git", "config", key], cwd=HANDOFFS_ROOT,
                   check=False).returncode != 0:
                run(["git", "config", key, val], cwd=HANDOFFS_ROOT)


def project_dir():
    d = HANDOFFS_ROOT / project_slug()
    d.mkdir(parents=True, exist_ok=True)
    return d


def cmd_resolve():
    d = project_dir()
    print(f"slug: {project_slug()}")
    print(f"dir: {d}")
    print(f"latest: {d / 'latest.md'}")


STAMP_RE = re.compile(r"^<!-- handoff: (.*?) -->\n?")
SAFE_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")


def current_branch():
    try:
        return run(["git", "branch", "--show-current"]).stdout.strip() or "-"
    except subprocess.CalledProcessError:
        return "-"


def stamp_line(now):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not SAFE_ID.match(sid):
        sid = "unknown"
    pid = os.environ.get("CLAUDE_PID", "")
    pid = pid if pid.isdigit() else "-"
    saved = now.astimezone().isoformat(timespec="seconds")
    cwd = str(Path.cwd()).replace(" ", "%20")
    return sid, (f"<!-- handoff: session={sid} pid={pid} saved={saved} "
                 f"branch={current_branch()} cwd={cwd} -->\n")


def cmd_save(src):
    src = Path(src)
    if not src.is_file():
        sys.exit(f"error: no such file: {src}")
    ensure_repo()
    d = project_dir()
    now = datetime.datetime.now()
    sid, line = stamp_line(now)
    body = STAMP_RE.sub("", src.read_text(encoding="utf-8"), count=1)
    text = line + body
    stamp = now.strftime("%Y-%m-%d-%H%M")
    tag = sid[:8] if sid != "unknown" else now.strftime("%S")
    archive = d / f"{stamp}-{tag}.md"
    if archive.exists():  # same session, same minute
        archive = d / f"{stamp}-{tag}-{now.strftime('%S')}.md"
    archive.write_text(text, encoding="utf-8")
    (d / "latest.md").write_text(text, encoding="utf-8")
    if sid != "unknown":
        (d / "by-session").mkdir(exist_ok=True)
        (d / "by-session" / f"{sid}.md").write_text(text, encoding="utf-8")
    run(["git", "add", "-A"], cwd=HANDOFFS_ROOT)
    msg = f"handoff: {project_slug()} {stamp}"
    run(["git", "commit", "-m", msg], cwd=HANDOFFS_ROOT)
    print(f"saved: {archive}")
    print(f"latest: {d / 'latest.md'}")
    print(f"committed: {msg}")


def cmd_for_session(sid):
    if not SAFE_ID.match(sid or ""):
        sys.exit("error: bad session id")
    hits = sorted(HANDOFFS_ROOT.glob(f"*/by-session/{sid}.md"),
                  key=lambda f: f.stat().st_mtime, reverse=True)
    print(hits[0] if hits else "NONE")


def cmd_latest():
    p = project_dir() / "latest.md"
    print(p if p.is_file() else "NONE")


def cmd_list():
    d = project_dir()
    archives = sorted(
        (f for f in d.glob("*.md") if f.name != "latest.md"),  # by-session/ is a subfolder
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )
    if not archives:
        print("NONE")
        return
    for f in archives:
        print(f)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "resolve":
        cmd_resolve()
    elif cmd == "save":
        if len(sys.argv) != 3:
            sys.exit("usage: handoff.py save <file>")
        cmd_save(sys.argv[2])
    elif cmd == "latest":
        cmd_latest()
    elif cmd == "list":
        cmd_list()
    elif cmd == "for-session":
        if len(sys.argv) != 3:
            sys.exit("usage: handoff.py for-session <session-id>")
        cmd_for_session(sys.argv[2])
    else:
        sys.exit(f"unknown command: {cmd}\n{__doc__}")


if __name__ == "__main__":
    main()
