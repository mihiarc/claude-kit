#!/usr/bin/env python3
"""SessionStart hook: warn when another session holds this session's name, and
remove background sessions that finished long ago.

It reads the hook's JSON on stdin and the session list from
`claude agents --json --all`. It prints nothing when there is nothing to say.

Name check: any other session with this session's name, live or left over, is
reported, because a message to that name can reach the other session.

Tidy-up: a background session in state `done`, started more than
KIT_SESSION_TIDY_DAYS days ago (default 14), is removed with `claude rm`, which
refuses when the session's worktree has unpushed work. A session is left alone
when any session that is staying shares its folder, since `claude rm` deletes
the worktree. Sessions that are stopped or blocked are counted, never removed.
KIT_SESSION_TIDY=off turns the tidy-up off; the name check still runs.
"""
import json
import os
import subprocess
import sys
import time

DAY_MS = 86400000
BUDGET_S = 4.0   # time spent on removals in one start
LIST_TIMEOUT = 3
RM_TIMEOUT = 3


def sessions(run=subprocess.run):
    try:
        out = run(["claude", "agents", "--json", "--all"], capture_output=True, text=True,
                  timeout=LIST_TIMEOUT).stdout
        data = json.loads(out)
    except (OSError, ValueError, subprocess.SubprocessError):
        return []
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


def same_name(rows, sid, title):
    """Other sessions that hold this session's name."""
    me = next((x for x in rows if x.get("sessionId") == sid), None)
    name = (me or {}).get("name") or title
    if not name:
        return name, []
    return name, [x for x in rows if x.get("name") == name and x.get("sessionId") != sid]


def removable(rows, sid, now_ms, days):
    """Finished background sessions old enough to remove, oldest first, leaving
    out any whose folder a session that is staying also uses."""
    def old_done(x):
        started = x.get("startedAt")
        return (x.get("kind") == "background" and x.get("state") == "done" and x.get("id")
                and x.get("sessionId") != sid and isinstance(started, (int, float))
                and now_ms - started > days * DAY_MS)
    picked = [x for x in rows if old_done(x)]
    ids = {x["id"] for x in picked}
    kept_folders = {x.get("cwd") for x in rows if x.get("id") not in ids}
    return sorted((x for x in picked if x.get("cwd") not in kept_folders), key=lambda x: x["startedAt"])


def tidy(picked, run=subprocess.run, clock=time.monotonic, budget=BUDGET_S):
    """Remove what fits in the time budget. Returns (removed, refused, left)."""
    removed, refused, start = [], [], clock()
    for i, x in enumerate(picked):
        if clock() - start > budget:
            return removed, refused, len(picked) - i
        try:
            ok = run(["claude", "rm", x["id"]], capture_output=True, text=True,
                     timeout=RM_TIMEOUT).returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        (removed if ok else refused).append(x)
    return removed, refused, 0


def describe(x):
    state = x.get("state") or x.get("status") or "live"
    return f"{x.get('id') or str(x.get('sessionId'))[:8]} ({x.get('kind')}, {state})"


def message(name, twins, removed, refused, left, waiting, days):
    parts = []
    if twins:
        parts.append(f"Session name check: {len(twins)} other session(s) hold the name \"{name}\": "
                     + ", ".join(describe(x) for x in twins)
                     + ". A message to this name can reach one of them. Tell the user before doing anything else.")
    if removed or refused or left:
        line = f"Session tidy-up: removed {len(removed)} background session(s) that finished more than {days} days ago"
        if refused:
            line += (f"; `claude rm` refused {len(refused)} ("
                     + ", ".join(x.get("name") or x["id"] for x in refused[:5])
                     + ("" if len(refused) <= 5 else ", …") + "), which may hold unpushed work")
        if left:
            line += f"; {left} more wait for the next start"
        parts.append(line + ".")
    if waiting:
        parts.append(f"{waiting} stopped or blocked background session(s) older than {days} days were left alone; "
                     "wrap each up with the wrap-up-task skill when its task is merged or dropped.")
    return " ".join(parts)


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    sid = str(data.get("session_id") or "")
    rows = sessions()
    if not rows:
        return 0
    name, twins = same_name(rows, sid, str(data.get("session_title") or ""))
    try:
        days = max(1, int(os.environ.get("KIT_SESSION_TIDY_DAYS", "14")))
    except ValueError:
        days = 14
    removed, refused, left, waiting = [], [], 0, 0
    if os.environ.get("KIT_SESSION_TIDY", "").lower() != "off":
        now_ms = time.time() * 1000
        removed, refused, left = tidy(removable(rows, sid, now_ms, days))
        waiting = sum(1 for x in rows if x.get("kind") == "background"
                      and x.get("state") in ("stopped", "blocked")
                      and isinstance(x.get("startedAt"), (int, float))
                      and now_ms - x["startedAt"] > days * DAY_MS)
        if not (removed or refused or left):
            waiting = 0  # say it only alongside a tidy-up, so a quiet start stays quiet
    line = message(name, twins, removed, refused, left, waiting, days)
    if line:
        print(json.dumps({"systemMessage": line,
                          "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
