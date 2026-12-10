#!/usr/bin/env python3
"""SessionStart hook: warn when another session holds this session's name, and
remove background sessions that finished long ago.

It reads the hook's JSON on stdin and the session list from
`claude agents --json --all`. It prints nothing when there is nothing to say.

Name check: any other session with this session's name, live or left over, is
reported, because a message to that name can reach the other session.

Tidy-up: a background session in state `done` that has been idle for more than
KIT_SESSION_TIDY_DAYS days (default 14) is removed with `claude rm`, which
refuses when the session's worktree has unpushed work. Idle time runs from the
last write to the session's transcript, or from its start when no transcript is
found. `claude rm` deletes the session's worktree, so a session is left alone
when its folder is or holds the folder of the starting session or of any
session that is staying, or when the folder still has a task's progress
record (a `## Progress` section in CLAUDE.local.md), which the wrap-up-task
skill clears. A session `claude rm` refused is not tried again for a week.
Sessions that are stopped or blocked are counted, never removed.
KIT_SESSION_TIDY=off turns the tidy-up off; the name check still runs.
"""
import glob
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


def config_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def last_active_ms(x):
    """The last write to the session's transcript, or its start when none is found."""
    sid = str(x.get("sessionId") or "")
    times = []
    if sid and not any(c in sid for c in "*?[/"):
        for f in glob.glob(os.path.join(config_dir(), "projects", "*", sid + ".jsonl")):
            try:
                times.append(os.path.getmtime(f) * 1000)
            except OSError:
                pass
    started = x.get("startedAt")
    return max(times) if times else (started if isinstance(started, (int, float)) else None)


def holds(folder, other):
    """True when `other` is `folder` or sits inside it, so deleting `folder` would take `other` with it."""
    if not folder or not other:
        return False
    folder, other = os.path.normpath(folder), os.path.normpath(other)
    return other == folder or other.startswith(folder + os.sep)


def has_progress_record(folder):
    try:
        with open(os.path.join(folder, "CLAUDE.local.md"), encoding="utf-8", errors="replace") as f:
            return any(line.startswith("## Progress") for line in f)
    except OSError:
        return False


def removable(rows, sid, now_ms, days, own_cwd="", skip_ids=(), active=last_active_ms):
    """Finished background sessions idle long enough to remove, oldest first.
    Left out: any whose folder is or holds the starting session's folder or the
    folder of a session that is staying, and any whose folder still holds a
    task's progress record."""
    def old_done(x):
        if not (x.get("kind") == "background" and x.get("state") == "done" and x.get("id")
                and isinstance(x.get("cwd"), str) and x["cwd"] and x.get("sessionId") != sid and x.get("id") not in skip_ids):
            return False
        last = active(x)
        return last is not None and now_ms - last > days * DAY_MS
    picked = [x for x in rows if old_done(x)]
    ids = {x["id"] for x in picked}
    kept = [x.get("cwd") for x in rows if x.get("id") not in ids] + [own_cwd or None]
    return sorted((x for x in picked
                   if not any(holds(x["cwd"], k) for k in kept) and not has_progress_record(x["cwd"])),
                  key=lambda x: x.get("startedAt") or 0)


def refused_recently(path, now_ms):
    """Ids `claude rm` refused in the last week, read from the hook's own state file."""
    try:
        with open(path) as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if isinstance(v, (int, float)) and now_ms - v < 7 * DAY_MS}
    except (OSError, ValueError, AttributeError):
        return {}


def remember_refused(path, known, refused, now_ms):
    known = dict(known, **{x["id"]: now_ms for x in refused})
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w") as f:
            json.dump(known, f)
        os.replace(path + ".tmp", path)
    except OSError:
        pass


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
        line = f"Session tidy-up: removed {len(removed)} finished background session(s) idle for more than {days} days"
        if refused:
            line += (f"; `claude rm` did not remove {len(refused)} ("
                     + ", ".join(x.get("name") or x["id"] for x in refused[:5])
                     + ("" if len(refused) <= 5 else ", …") + "), which may hold unpushed work, "
                     "and they won't be tried again for a week")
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
    try:
        days = max(1, int(os.environ.get("KIT_SESSION_TIDY_DAYS", "14")))
    except ValueError:
        days = 14
    removed, refused, left, waiting = [], [], 0, 0
    if os.environ.get("KIT_SESSION_TIDY", "").lower() != "off":
        now_ms = time.time() * 1000
        state = os.path.join(config_dir(), "kit-session-check.json")
        known = refused_recently(state, now_ms)
        removed, refused, left = tidy(removable(rows, sid, now_ms, days, str(data.get("cwd") or ""), known))
        if refused or len(known) != len(refused_recently(state, 0)):
            remember_refused(state, known, refused, now_ms)
        waiting = sum(1 for x in rows if x.get("kind") == "background"
                      and x.get("state") in ("stopped", "blocked")
                      and (last_active_ms(x) or now_ms) < now_ms - days * DAY_MS)
        if not (removed or refused or left):
            waiting = 0  # say it only alongside a tidy-up, so a quiet start stays quiet
    gone = {x["id"] for x in removed}
    name, twins = same_name([x for x in rows if x.get("id") not in gone], sid, str(data.get("session_title") or ""))
    line = message(name, twins, removed, refused, left, waiting, days)
    if line:
        print(json.dumps({"systemMessage": line,
                          "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
