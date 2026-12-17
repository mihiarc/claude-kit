#!/usr/bin/env python3
"""Read and write the record the staff share: the board, the progress list and the parked list.

The board is the staff's working state, not a page for the user: one `## ` section per topic,
each with its kind and the goal it serves, a project's outcome and end, its state file, its Resume
note, where the work lives, the session on it, its dated deadlines and what waits on the user. A
task that fits none of the user's topics waits under a `# No topic` heading until the user places
it. Its format, and the persona that owns each kind of line, are in `references/board.md`. The
read commands print what the board and the running sessions say, with line numbers, so a session
reads only the lines it needs; the rest of a check comes from live sources (GitHub, mail, Slack).

    python3 -I projects.py [brief] [--days N] [--no-sessions]  what the board and the sessions say
    python3 -I projects.py calendar     each deadline as the all-day event it would have, as JSON
                                        (used only when the user's CLAUDE.md names a deadline calendar)
    python3 -I projects.py record <folder|file>   a task's progress record: its why and task, Next,
                                                  what waits on the user, its latest checks against
                                                  the why, Branch and the end of Done
    python3 -I projects.py write --as <persona> [--word "<the user's words>"] <op> ...
    python3 -I projects.py write --task <session> <op> ...    the only way to change the record:
                                        `write --help` lists the ops (add, set, remove, top,
                                        topic, move-topic, remove-topic, check, log, park, unpark)

Every write takes one lock for the whole record, asserts that its anchor occurs exactly once,
refuses a kind of line its writer doesn't own (unless it cites the user's word, or is a task
session's own line), writes a temporary file and renames it over the original, and keeps a backup.

The board is $COS_BOARD (or the older $COS_PROJECTS), else ~/.claude/sanbo/board.md. The progress
and parked lists are $COS_PROGRESS and $COS_PARKED, else progress.md and parked.md beside it.
A board still in the folder of the skill's old name is named for the user to move, never read.
$COS_TODAY (YYYY-MM-DD) pins today and $COS_NOW (YYYY-MM-DD HH:MM) the time, for checks.
$COS_FRESH (`fukukan=3,hisho=12`) sets a persona's freshness lifetime in hours; the default is 6.
"""
import argparse
import contextlib
import datetime as dt
import json
import os
import re
import subprocess
import shutil
import sys
import tempfile
from pathlib import Path

try:
    import fcntl
except ImportError:  # not on Windows; the writer refuses to run without its lock
    fcntl = None

SOURCE = Path(os.environ.get("COS_BOARD") or os.environ.get("COS_PROJECTS")
              or "~/.claude/sanbo/board.md").expanduser()
FORMER = "chief-of-staff"  # the skill's name, and its folder under ~/.claude, until kit 2.0.0
OLD = "projects.md"  # version 2's project list, read in place of a board not yet moved
DAYS = 7  # the brief's window: today and the six days after it
CAP = 400  # characters in any line of the list
RECORD_BUDGET = 3_000  # bytes of a progress-record digest
EVENT = "Due: {project} – {what}"  # the title of a deadline's all-day event

H1, H2, H3 = re.compile(r"^# (.+)"), re.compile(r"^## (.+)"), re.compile(r"^### (.+)")
FENCE = re.compile(r"^\s*(```|~~~)")
ITEM = re.compile(r"^- (?:\*\*)?(Serves|Outcome|State|Resume|Where|Session|Due|You|Owed to|Decide|Run|Waiting on)\b((?:[^:]|(?<=\d):(?=\d))*?)(?:\*\*)?:(?!\d)\s*(.*)$")
ISO = re.compile(r"(\d{4}-\d{2}-\d{2})")
CHECK = re.compile(r"\bcheck(?:\s+back)?(?:\s+on)?\s+(\d{4}-\d{2}-\d{2})")
SET_ASIDE = ("someday", "set aside", "parked")  # a `# ` heading holding topics off the brief
UNPLACED = ("no topic",)  # a `# ` heading holding tasks that wait for the user to give them a topic
STAMP = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[ T](\d{1,2}:\d{2}))?")  # a Resume note's date and time
PARKED = re.compile(r"^Parked:\s*(.*)$")  # `Parked: weekly <date|none> · monthly <date|none>`
# `Touch <date>: <topic> · <topic>[ · closed]`: the day's touch list as last offered or told
TOUCH = re.compile(r"^Touch\s+(\d{4}-\d{2}-\d{2}):\s*(.*?)((?:^|\s+)·\s*closed)?\s*$")
RECORD = re.compile(r"\s*\bRecord:\s*(\S+)\s*$")  # a Decide line's pointer to the full record
WEEK = 7  # days between weekly reflections on the parked list
ON_CAL = re.compile(r"\s*\[cal\]\s*$")  # a Due line whose event is on the deadline calendar ends `[cal]`
# `Serves: <goal> (project|area) · shown by <how>`: the topic's kind (PARA) and the goal it serves
SHOWN = re.compile(r"\s*·\s*shown by:?\s*(.*)$", re.I)  # read first, so a line with no kind keeps its goal clean
SERVES = re.compile(r"^(.*?)\s*\((projects?|areas?)\)\s*(?:·\s*(.*))?$", re.I)
# `- You (overhead since 2026-12-01): …`: a line that serves no goal but still has to be done
OVERHEAD = re.compile(r"\s*\(overhead(?:\s+since\s+(\d{4}-\d{2}-\d{2}))?\)", re.I)
WAITS = ("You", "Owed to", "Decide", "Run")  # the kinds of line that wait on the user
# `Checked fukukan: 2026-12-17 09:05 · GitHub, sessions`: when a persona last read its sources
CHECKED = re.compile(r"^Checked\s+(\w+):\s*(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})\s*(?:·\s*(.*))?$")
# `- Session (closed 2026-12-17): …`: a finished task held until its result is recorded
CLOSED = re.compile(r"\s*\(closed(?:\s+(\d{4}-\d{2}-\d{2}))?\)", re.I)
# ` (Ana, "move it to Friday")` at a line's end: a line written on the user's word
WORD = re.compile(r'\s+\(([^(),"]+), "([^"]*)"\)\s*$')
ENDS = re.compile(r"\s*·\s*ends?:?\s+(.+)$", re.I)  # an Outcome line's end: a date or the event that ends it


def home(path) -> str:
    p, h = str(path), str(Path.home())
    return "~" + p[len(h):] if p == h or p.startswith(h + os.sep) else p


def clip(text: str, n: int) -> str:
    """One line of at most n characters, bold marks dropped, cut at a word with an ellipsis."""
    t = re.sub(r"\s+", " ", text.replace("**", "")).strip()
    if len(t) <= n:
        return t
    cut = t[: n - 1].rsplit(" ", 1)[0]
    return (cut if len(cut) > n // 2 else t[: n - 1]) + "…"


def day(d: dt.date) -> str:
    return f"{d:%a %b} {d.day}"


def date(text: str) -> "dt.date | None":
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def in_fence(lines: list) -> list:
    """For each line, whether it sits inside a fenced code block (a fence line counts as inside)."""
    out, fence = [], False
    for line in lines:
        is_fence = bool(FENCE.match(line))
        out.append(fence or is_fence)
        fence = fence != is_fence
    return out


def parse(text: str) -> dict:
    """The board as {topics: [...], parked: (line, text) or None, touch: (line, date, text, closed) or None,
    checked: {persona: {...}}, over_cap: [(n, len)], unread: [(n, line)]}.

    A topic is a `## ` heading. Its items are top-level `- ` lines that start with a known kind
    (Serves, Outcome, State, Resume, Where, Session, Due, You, Decide, Run, Waiting on); an indented
    line belongs to the item above it. A topic's first Serves line gives its kind (project or area)
    and the goal it serves; a board without Serves lines reads as it did before they existed. A topic under a `# ` heading named Someday (or set aside, parked) stays off
    the start pass; a section under `# No topic` is a task waiting for the user to place it, listed
    on its own and kept off the rest. The `Parked:` and `Checked <persona>:` lines sit above the
    first topic. A line written on the user's word ends with its citation, `(<user>, "<words>")`,
    which is read off before the rest of the line, so a Record or a `[cal]` before it still ends
    the line."""
    lines = text.split("\n")
    topics, over, unread, parked, touch, checked = [], [], [], None, None, {}
    cur, item, aside, unplaced = None, None, False, False
    for n, (line, code) in enumerate(zip(lines, in_fence(lines)), 1):
        if not code and len(line) > CAP:
            over.append((n, len(line)))
        if code:
            continue
        if H1.match(line):
            head = H1.match(line).group(1).lower()
            unplaced = any(w in head for w in UNPLACED)
            aside = unplaced or any(w in head for w in SET_ASIDE)
            cur = item = None
            continue
        m = H2.match(line)
        if m:
            name = m.group(1).strip()
            cur = {"name": name, "line": n, "end": n, "aside": aside, "unplaced": unplaced, "items": [],
                   "serves": None}
            topics.append(cur)
            item = None
            continue
        if cur is None:
            if PARKED.match(line) and parked is None:
                parked = (n, PARKED.match(line).group(1))
            if re.match(r"Touch\b", line):  # one line, with a date that reads: any other is flagged, never skipped
                t = TOUCH.match(line)
                if t and touch is None and date(t.group(1)):
                    touch = (n, date(t.group(1)), t.group(2).strip(), bool(t.group(3)))
                else:
                    unread.append((n, line))
            c = CHECKED.match(line)
            if c and c.group(1).lower() not in checked:
                when = stamp(c.group(2), c.group(3))
                checked[c.group(1).lower()] = {"line": n, "when": when, "sources": (c.group(4) or "").strip()}
                if when is None:
                    unread.append((n, line))
            elif line.startswith("Checked"):
                unread.append((n, line))
            continue
        if line.strip():
            cur["end"] = n
        if H3.match(line):
            item = None
            continue
        if re.match(r"Touch\b", line):  # below a topic heading it is never read as the day's list
            unread.append((n, line))
            continue
        m = ITEM.match(line)
        if m:
            kind, extra, rest = m.group(1), m.group(2).strip(), m.group(3).lstrip("* ").strip()
            w = WORD.search(rest)
            word = (w.group(1).strip(), w.group(2)) if w else None
            rest = rest[: w.start()] if w else rest
            c = CLOSED.search(extra)
            closed = (date(c.group(1)) if c.group(1) else today()) if c else None
            if c:
                extra = (extra[: c.start()] + extra[c.end():]).strip()
            o = OVERHEAD.search(extra)
            if o:
                extra = (extra[: o.start()] + extra[o.end():]).strip()
                if o.group(1) and date(o.group(1)) is None:
                    unread.append((n, line))  # a date that doesn't exist
            on_cal = bool(ON_CAL.search(rest))
            rest = ON_CAL.sub("", rest)
            item = {"kind": kind, "line": n, "end": n, "text": rest, "who": "", "date": None, "cal": on_cal,
                    "sub": [], "record": "", "overhead": bool(o), "since": date(o.group(1)) if o and o.group(1) else None,
                    "word": word, "closed": closed}
            if kind == "Due":
                d = ISO.search(extra) or ISO.match(rest)
                item["date"] = date(d.group(1)) if d else None
                if not extra and d:  # `- Due: 2026-12-10, the draft`
                    item["text"] = rest[d.end():].lstrip(" ,:–-")
                if item["date"] is None:
                    unread.append((n, line))
            elif kind == "Owed to":
                item["who"] = extra
            elif kind == "Waiting on":
                # `Waiting on Dana (check 2026-12-09): the export`, or the older
                # `Waiting on Dana: the export, check 2026-12-09`
                c = CHECK.search(extra) or CHECK.search(rest)
                item["who"] = re.sub(r"\s*\(\s*check[^)]*\)\s*$", "", extra)
                item["date"] = date(c.group(1)) if c else None
            elif kind == "Resume":
                s = STAMP.search(extra)
                item["date"] = date(s.group(1)) if s else None
                item["when"] = s.group(0) if s else ""
                if item["date"] is None:
                    unread.append((n, line))
            elif kind == "Serves":
                sh = SHOWN.search(rest)
                head = rest[: sh.start()] if sh else rest
                s = SERVES.match(head)
                item["goal"] = (s.group(1) if s else head).strip(" ·")
                item["type"] = s.group(2).lower().rstrip("s") if s else ""
                item["shown"] = (sh.group(1) if sh else (s.group(3) or "") if s else "").strip()
                if cur["serves"] is None:
                    cur["serves"] = item
            elif kind == "Outcome":
                e = ENDS.search(rest)
                item["project"] = extra.strip("() ")
                item["ends"] = e.group(1).strip() if e else ""
                d = ISO.match(item["ends"])
                item["date"] = date(d.group(1)) if d else None
                if e:
                    item["text"] = rest[: e.start()].strip()
            elif kind in ("Decide", "Session"):
                r = RECORD.search(rest)
                if r:
                    item["record"], item["text"] = r.group(1), rest[: r.start()].rstrip(" ·")
            cur["items"].append(item)
        elif line[:1] in (" ", "\t") and item is not None and line.strip():
            item["end"] = n
            item["sub"].append(line.strip().lstrip("- ").strip())
        elif line.startswith("- "):
            item = None
            unread.append((n, line))
    return {"topics": topics, "parked": parked, "touch": touch, "checked": checked, "over_cap": over, "unread": unread}


def stamp(day_text: str, hm: str) -> "dt.datetime | None":
    try:
        return dt.datetime.fromisoformat(f"{day_text} {int(hm.split(':')[0]):02d}:{hm.split(':')[1]}")
    except ValueError:
        return None


def items(topics: list, kind: str) -> list:
    return [(p, i) for p in topics if not p["aside"] for i in p["items"] if i["kind"] == kind]


def span(i: dict) -> str:
    return f"L{i['line']}" + (f"-{i['end']}" if i["end"] != i["line"] else "")


def agent_list() -> "list | None":
    """Every session `claude agents --json` reports as running; None if the call fails, so a
    failure never reads as "no sessions"."""
    try:
        raw = subprocess.run(["claude", "agents", "--json"], capture_output=True, text=True, timeout=20).stdout
        data = json.loads(raw)
        return data if isinstance(data, list) else data["agents"]
    except Exception:
        return None


def live(data: list) -> list:
    seen, out = set(), []
    for a in data:
        name = a.get("name") or ""
        state = a.get("status") or a.get("state") or ""
        if state in ("done", "stopped", "completed") or not name or name in seen:
            continue
        seen.add(name)
        out.append({"name": name, "state": state, "cwd": a.get("cwd") or "", "id": a.get("id") or "",
                    "kind": a.get("kind") or ""})
    return sorted(out, key=lambda s: s["name"])


def record_next(cwd: str) -> str:
    """The first line of the Next section of the progress record in a session's folder, or ""."""
    path = Path(cwd) / "CLAUDE.local.md"
    try:
        text = path.read_text()
    except OSError:
        return ""
    m = re.search(r"^### Next[^\n]*\n((?:(?!#{1,6} ).*\n?)*)", text, flags=re.M)
    first = [l.strip(" -") for l in (m.group(1).split("\n") if m else []) if l.strip()]
    return clip(first[0], 160) if first else ""


def reflection(parked, today: dt.date) -> list:
    """What the `Parked:` line says is due: the monthly reflection at the first start of a month,
    the weekly one once a week has passed since the last. Never both: the monthly covers the week."""
    if parked is None:
        return ["- No `Parked:` line above the first topic; add `Parked: weekly none · monthly none` "
                "(references/board.md)."]
    n, text = parked
    got = {}
    for kind in ("weekly", "monthly"):
        m = re.search(kind + r"\s+(\d{4}-\d{2}-\d{2})", text)
        got[kind] = date(m.group(1)) if m else None
    month = got["monthly"]
    if month is None or (month.year, month.month) < (today.year, today.month):
        return [f"- Offer the monthly reflection once this session (last: {month or 'none'}; L{n})."]
    week = got["weekly"]
    if week is None or (today - week).days >= WEEK:
        return [f"- Offer the weekly reflection once this session (last: {week or 'none'}; L{n})."]
    return []


def touch_list(touch, today: dt.date) -> list:
    """Whether this is the day's first start, from the `Touch` line: the first start gives the
    morning opening and writes the day's line; a later start the same day is a return."""
    out = ["\n## Touch list"]
    if touch is None:
        return out + ["- No `Touch` line yet: the day's first start. Give the morning opening and write the "
                      "line above the first topic (references/board.md)."]
    n, when, text, closed = touch
    if when == today:
        return out + [f"- Today's list (L{n}): {clip(text, 300) or 'no topics'}. A return: the short opening."]
    first = f"- The day's first start: give the morning opening and rewrite L{n} for today. "
    if when > today:
        return out + [first + f"L{n} is dated {day(when)}, a day still to come: a slip, so there is no last list."]
    if not text:
        return out + [first + f"The last list, {day(when)}, named no topics."]
    return out + [first + f"Last list, {day(when)}: {clip(text, 300)}"
                  + ("." if closed else ". Not closed: ask once what got checked, in words or a photo.")]


def brief(source: Path, text: str, today: dt.date, agents, days: int = DAYS, progress: str = "",
          at: "dt.datetime | None" = None) -> str:
    """What the board and the sessions say, for the session to check against the live sources.
    `progress` is the progress list's text, read for the results of closed tasks."""
    data = parse(text)
    lines = text.split("\n")
    for p in data["topics"]:
        for i in p["items"]:
            if i["since"] and i["since"] > today:  # waiting since a day still to come: counted as undated
                data["unread"].append((i["line"], lines[i["line"] - 1]))
                i["since"] = None
    data["unread"].sort()
    topics = data["topics"]
    active = [p for p in topics if not p["aside"]]
    unplaced = [p for p in topics if p["unplaced"]]
    end = today + dt.timedelta(days=days - 1)
    out = [f"Board: {home(source)}, {len(active)} active topics and {len(topics) - len(active) - len(unplaced)} set aside"
           + (f", {len(unplaced)} waiting for a topic" if unplaced else "")
           + f", {len(text.splitlines())} lines. Today {day(today)} {today.year}; the window ends {day(end)}."]
    out += checks(data["checked"], at or dt.datetime.combine(today, dt.time(12)))
    if unplaced:
        out.append("\n## Waiting for a topic (ask the user to place each: one of their topics, a new topic, "
                   "or a drop; start nothing new for it until then)")
        for p in unplaced:
            sess = next((i for i in p["items"] if i["kind"] == "Session"), None)
            out.append(f"- {p['name']} (L{p['line']}" + (f"-{p['end']}" if p["end"] != p["line"] else "") + ")"
                       + (f" · session: {clip(sess['text'], 80)}" if sess else "")
                       + (f" · record: {sess['record']}" if sess and sess["record"] else ""))
            out += [f"  - {i['kind']}{' ' + i['date'].isoformat() if i['kind'] == 'Due' and i['date'] else ''}"
                    + (" (past due)" if i["kind"] == "Due" and i["date"] and i["date"] < today else "")
                    + f": {clip(i['text'], 160)} ({span(i)})"
                    for i in p["items"] if i["kind"] in ("Due", "You", "Decide", "Run")]

    dues = sorted(items(topics, "Due"), key=lambda pi: (pi[1]["date"] or dt.date.max, pi[0]["name"]))
    late = [(p, i) for p, i in dues if i["date"] and i["date"] < today]
    week = [(p, i) for p, i in dues if i["date"] and today <= i["date"] <= end]
    out.append("\n## Due in the window, by day (check each is still due before you name it)")
    if week:
        for d in sorted({i["date"] for _, i in week}):
            row = [f"{p['name']}: {clip(i['text'], 90)} ({span(i)})" for p, i in week if i["date"] == d]
            out.append(f"- {day(d)}{' (today)' if d == today else ''}: " + " · ".join(row))
    else:
        out.append("- Nothing.")
    if late:
        out.append("\n## Past due (ask the user of each: done, moved or still owed? Never name it as due)")
        out += [f"- {day(i['date'])} · {p['name']}: {clip(i['text'], 90)} ({span(i)})" for p, i in late]
    ended = [(p, i) for p, i in items(topics, "Outcome") if i["date"] and i["date"] < today]
    if ended:
        out.append("\n## Projects past their end (ask the user of each: closed, or a new end? A closed one "
                   "gets its closing record: SKILL.md, When a project ends)")
        out += [f"- {day(i['date'])} · {p['name']}" + (f" · {i['project']}" if i["project"] else "")
                + f": {clip(i['text'], 90)} ({span(i)})" for p, i in ended]
    after = {}
    for p, i in dues:
        if i["date"] and i["date"] > end and p["name"] not in after:
            after[p["name"]] = (p, i)
    quiet = [p for p in active if p["name"] in after and p["name"] not in {q["name"] for q, _ in week + late}]
    if quiet:
        out.append("\n## Next deadline of each topic with none in the window")
        for p in quiet:
            _, i = after[p["name"]]
            out.append(f"- {p['name']}: {day(i['date'])}, {clip(i['text'], 80)} ({span(i)})")

    soonest = {p["name"]: min((i["date"] for i in p["items"] if i["kind"] == "Due" and i["date"]), default=dt.date.max)
               for p in active}
    order = {p["name"]: k for k, p in enumerate(active)}
    waits = sorted(((p, i) for p in active for i in p["items"] if i["kind"] in WAITS),
                   key=lambda pi: (soonest[pi[0]["name"]], order[pi[0]["name"]]))
    out.append("\n## Waiting on the user, soonest topic deadline first (rank by what each blocks, "
               "then this order; check each against its live source)")
    out += [f"- {p['name']} · {i['kind']}{' ' + i['who'] if i['who'] and i['kind'] == 'Owed to' else ''}: {clip(i['text'], CAP if i['kind'] == 'Decide' else 120)} ({span(i)})"
            + (f" · record: {i['record']}" if i["record"] else "")
            + (" · overhead" if i["overhead"] or overhead_topic(p) else "") for p, i in waits] or ["- Nothing."]
    out += overhead(waits, today)
    others = items(topics, "Waiting on")
    due_back = [(p, i) for p, i in others if i["date"] and i["date"] <= today]
    undated = [(p, i) for p, i in others if not i["date"]]
    if due_back:
        out.append("\n## Waiting on others, check date come (look for the answer both ways first)")
        out += [f"- {p['name']} · {i['who']}: {clip(i['text'], 110)} ({span(i)})" for p, i in due_back]
    if undated:
        out.append("\n## Waiting on others with no check date (check now, then give each a `(check <date>)`)")
        out += [f"- {p['name']} · {i['who']}: {clip(i['text'], 110)} ({span(i)})" for p, i in undated]
    later = len(others) - len(due_back) - len(undated)
    if later:
        out.append(f"({later} more waiting on others, not yet due for a check.)")

    notes = sorted(items(topics, "Resume"), key=lambda pi: pi[1].get("when", ""), reverse=True)
    out.append("\n## Resume notes, newest first (the thread the user left in each topic)")
    for p, i in notes:
        out.append(f"- {p['name']}, {i.get('when') or 'undated'} ({span(i)})")
        out += [f"  - {clip(s, 160)}" for s in i["sub"][:2]]
    if not notes:
        out.append("- None yet.")
    stalled = [(p, i) for p, i in notes for s in i["sub"] if re.match(r"Next\b.*\(carried\b.*\(carried\b", s)]
    if stalled:
        out.append("\n## Next actions carried twice (the first step is too big: propose a smaller one)")
        out += [f"- {p['name']} ({span(i)})" for p, i in stalled]

    parked = reflection(data["parked"], today)
    if parked:
        out.append("\n## Parked list")
        out += parked

    named, records = {}, {}
    for p, i in items(topics, "Session") + [(p, i) for p in unplaced for i in p["items"] if i["kind"] == "Session"]:
        name = (i["text"].split() or [""])[0].strip("`*,.;()")
        if name and name.lower() not in ("none", "-") and not name.startswith("<"):
            named[name] = p["name"]
            records[name] = i["record"]
    out += touch_list(data["touch"], today)

    out.append("\n## Sessions")
    if agents is None:
        out.append("- Not read (--no-sessions).")
    elif agents == "unavailable":
        out.append("- `claude agents --json` failed or timed out: run it yourself.")
    else:
        running = [s for s in live(agents) if s["kind"] != "interactive" or s["name"] in named]
        for s in running:
            nxt = record_next(s["cwd"]) if s["cwd"] else ""
            out.append(f"- {s['name']} ({s['id']}, {s['state']}) · {named.get(s['name'], 'no topic names it')}"
                       + (f" · record's Next: {nxt}" if nxt else " · no record Next; read `claude logs " + s["id"] + " | tail -20`"))
        if not running:
            out.append("- No background sessions running.")
        gone = sorted(n for n in named if n not in {s["name"] for s in live(agents)})
        if gone:
            out.append("- Named on the board but not running: " + ", ".join(
                f"{n} ({named[n]})" + (f" · record {records[n]}" if records[n] else "") for n in gone))

    out += closed(topics, progress)
    out += unstated(active)

    if data["over_cap"]:
        out.append(f"\n## Lines over {CAP} characters (rewrite each to current state; history goes to the progress list)")
        out.append("- " + ", ".join(f"L{n} ({k})" for n, k in data["over_cap"]))
    if data["unread"]:
        out.append("\n## Lines this script can't read (fix the format: references/board.md)")
        out += [f"- L{n}: {clip(l, 100)}" for n, l in data["unread"]]
    return "\n".join(out) + "\n"


def checks(checked: dict, at: dt.datetime) -> list:
    """Each staff persona's last check, with its age, fresh or stale against its freshness lifetime."""
    life = freshness()
    rows = []
    for persona in STAFF:
        c = checked.get(persona)
        hours = life.get(persona, FRESH_HOURS)
        if c is None or c["when"] is None:
            rows.append(f"- {persona}: no check yet: stale; ask {persona} for one")
            continue
        age = (at - c["when"]).total_seconds() / 3600
        state = "fresh" if 0 <= age <= hours else "stale"
        rows.append(f"- {persona}: {c['when']:%Y-%m-%d %H:%M}, {age:.0f} h ago, {state} (lifetime {hours:g} h)"
                    + (f" · {c['sources']}" if c["sources"] else "") + f" (L{c['line']})"
                    + ("" if state == "fresh" else f": ask {persona} for a check"))
    return ["\n## Staff checks (a stale one is asked for before its part of the opening: SKILL.md, step 3)"] + rows


def closed(topics: list, progress: str) -> list:
    """The tasks fukukan closed and holds until their result is recorded, split by whether the
    progress list has a line `- <date> · <topic> · Result: <name>…` dated on or after the close.
    Only sanbo writes that kind, and a task session's own lines carry no kind, so no other line counts."""
    rows = {"wait": [], "done": []}
    for p in topics:
        for i in p["items"]:
            if i["kind"] != "Session" or not i["closed"]:
                continue
            name = (i["text"].split() or [""])[0].strip("`*,.;()")
            result = re.compile(r"^- (\d{4}-\d{2}-\d{2}) · [^·]+ · Result: `?" + re.escape(name) + r"`?(?![\w-])")
            got = any((m := result.match(l)) and date(m.group(1)) and date(m.group(1)) >= i["closed"]
                      for l in progress.split("\n"))
            rows["done" if got else "wait"].append(
                f"- {p['name']} · {name} (closed {i['closed']:%a %b} {i['closed'].day})"
                + (f" · record: {i['record']}" if i["record"] else "") + f" ({span(i)})")
    out = []
    if rows["wait"]:
        out += ["\n## Closed tasks waiting on their result (sanbo records each: SKILL.md, When a task closes)"] + rows["wait"]
    if rows["done"]:
        out += ["\n## Closed tasks whose result is recorded (fukukan finishes each wrap-up)"] + rows["done"]
    return out


def overhead_topic(p: dict) -> bool:
    """A topic whose Serves line says it serves no goal: `Serves: overhead (area)`."""
    return p["serves"] is not None and p["serves"]["goal"].lower() == "overhead"


def overhead(waits: list, today: dt.date) -> list:
    """How many of the actions waiting on the user are overhead (marked, or in an overhead topic),
    and how long the oldest has waited, in one line for the opening. Nothing when there are none."""
    marked = [(p, i) for p, i in waits if i["overhead"] or overhead_topic(p)]
    if not marked:
        return []
    dated = [i["since"] for _, i in marked if i["since"]]
    oldest = min(dated) if dated else None
    undated = len(marked) - len(dated)
    return ["\n## Overhead waiting on the user (give this in the opening, in one line: SKILL.md, Overhead)",
            f"- {len(marked)} action{'s' if len(marked) != 1 else ''} at "
            + ", ".join(span(i) for _, i in sorted(marked, key=lambda pi: pi[1]["line"]))
            + (f"; the oldest waiting since {day(oldest)}, {(today - oldest).days} days" if oldest else "")
            + (f"; {undated} with no date" if undated else "") + "."]


def unstated(active: list) -> list:
    """The active topics that don't yet say what they serve, and the projects with no outcome: one
    line each kind, for the session to ask the user a few at a time. Nothing when every topic does."""
    rows = []
    none = [p for p in active if p["serves"] is None]
    untyped = [p for p in active if p["serves"] is not None and not p["serves"]["type"]]
    bare = [p for p in active if p["serves"] is not None and p["serves"]["type"] == "project"
            and not any(i["kind"] == "Outcome" for i in p["items"])]
    endless = [(p, i) for p in active for i in p["items"] if i["kind"] == "Outcome" and not i["ends"]]
    if none:
        rows.append(f"- No Serves line ({len(none)}): " + ", ".join(f"{p['name']} (L{p['line']})" for p in none))
    if untyped:
        rows.append("- A Serves line with no (project) or (area): "
                    + ", ".join(f"{p['name']} ({span(p['serves'])})" for p in untyped))
    if bare:
        rows.append("- Projects with no Outcome line: " + ", ".join(f"{p['name']} (L{p['line']})" for p in bare))
    if endless:
        rows.append("- Outcome lines with no `· ends <date or event>`: "
                    + ", ".join(f"{p['name']} ({span(i)})" for p, i in endless))
    if not rows:
        return []
    return ["\n## Topics that don't yet say what they serve (ask the user a few at a time, never as the "
            "opening's next action: references/board.md, Serves and Outcome)"] + rows


def calendar(text: str) -> list:
    """Each dated deadline of an active topic as the all-day event it would have, and whether its
    line says the event was made (`[cal]`). Used only when the user names a deadline calendar."""
    return [{"date": i["date"].isoformat(), "title": EVENT.format(project=p["name"], what=clip(i["text"], 120)),
             "line": i["line"], "on_calendar": i["cal"]} for p, i in items(parse(text)["topics"], "Due") if i["date"]]


def record(path: Path) -> str:
    """A progress record cut to what a check needs: the why and the task, Next, what waits on the
    user, the last 3 checks against the why, Branch and the last 5 lines of Done, with the line
    numbers of everything else."""
    path = path / "CLAUDE.local.md" if path.is_dir() else path
    lines = path.read_text().split("\n")
    fence = in_fence(lines)
    starts = [n for n, (l, c) in enumerate(zip(lines, fence)) if not c and H2.match(l)]
    prog = [n for n in starts if H2.match(lines[n]).group(1).lower().startswith("progress")]
    if not prog:
        return f"No `## Progress` section in {home(path)}.\n"
    a = prog[0]
    b = next((n for n in starts if n > a), len(lines))
    out = [f"# Progress record: {home(path)}, L{a + 1}-{b} of {len(lines)} lines"
           + (f" (and {len(prog) - 1} more Progress sections)" if len(prog) > 1 else "")]
    heads = [n for n in range(a + 1, b) if not fence[n] and H3.match(lines[n])] + [b]
    task = " ".join(l.strip() for l in lines[a + 1: heads[0]] if l.strip())
    if task:
        out.append(clip(task, 400))
    rest = []
    for h, nxt in zip(heads, heads[1:]):
        head = H3.match(lines[h]).group(1).strip()
        key, body = head.lower(), [l for l in lines[h + 1: nxt] if l.strip()]
        where = f"L{h + 1}-{nxt}"
        if re.match(r"done\b(?! when)", key):
            out += [f"### {head} (last {min(5, len(body))} of {len(body)} lines) {where}",
                    *([clip(l, 300) for l in body[-5:]] or ["(empty)"])]
        elif re.match(r"check against the why\b", key):
            out += [f"### {head} (last {min(3, len(body))} of {len(body)} lines) {where}",
                    *([clip(l, 300) for l in body[-3:]] or ["(empty: no check against the why yet)"])]
        elif re.match(r"(next|branch|(open )?questions?|waiting on (the user|me|you))\b", key):
            shown = [clip(l, 300) for l in body[:12]] + ([f"… {len(body) - 12} more lines"] if len(body) > 12 else [])
            out += [f"### {head} {where}", *(shown or ["(empty)"])]
        else:
            rest.append(f"{head} {where}")
    if rest:
        out.append("Other sections: " + " · ".join(rest))
    text = "\n".join(out) + "\n"
    if len(text.encode()) > RECORD_BUDGET:
        note = "\n[Cut to stay under the budget; read the rest by line number.]\n"
        text = text.encode()[: RECORD_BUDGET - len(note.encode())].decode(errors="ignore").rsplit("\n", 1)[0] + note
    return text


# The writer. Every change to the record goes through here: the board, the progress list and the
# parked list are shared by the staff sessions, and a read-change-write that two sessions run at
# once silently loses one of them (docs/staff-personas.md, Sharing one record).

PERSONAS = ("sanbo", "fukukan", "hisho", "shoki")
STAFF = ("fukukan",)  # the built personas that read live sources and stamp a `Checked` line
FRESH_HOURS = 6  # a check's default freshness lifetime (RFC 9111's term), per persona
# Who may write each kind of board line now (references/board.md, Who writes each line). A kind
# the design gives to a persona not yet built stays with sanbo until that persona's build.
OWNER = {
    "Parked": "sanbo", "Touch": "sanbo", "Serves": "sanbo", "Outcome": "sanbo", "State": "sanbo", "Resume": "sanbo",
    "Decide": "sanbo", "Due": "sanbo", "Owed to": "sanbo", "Waiting on": "sanbo",
    "Where": "fukukan", "Session": "fukukan", "You": "fukukan", "Run": "fukukan",
}
# Who may write each kind of progress-list line now.
LOG_OWNER = {
    "Decided": "sanbo", "Settled": "sanbo", "Touch": "sanbo",
    "Met": "sanbo", "Moved": "sanbo", "Sent": "sanbo", "Arrived": "sanbo",
    "Result": "sanbo", "Closed": "sanbo",
    "Started": "fukukan", "Merged": "fukukan", "Done": "fukukan", "Wrapped up": "fukukan",
}
BACKUPS = 20  # backups kept per file
WHERE = {"board": None, "someday": ("someday", "set aside", "parked"), "no-topic": UNPLACED}


class Refused(Exception):
    """A write the record's rules refuse. Nothing was written."""


def now() -> dt.datetime:
    pinned = os.environ.get("COS_NOW", "")
    try:
        return dt.datetime.fromisoformat(pinned) if pinned else dt.datetime.now().replace(second=0, microsecond=0)
    except ValueError:
        return dt.datetime.now().replace(second=0, microsecond=0)


def record_paths(board: "Path | None" = None) -> dict:
    """The record's three files and its one lock, from the board's path."""
    board = Path(board or SOURCE).expanduser()
    near = board.parent
    return {"board": board,
            "progress": Path(os.environ.get("COS_PROGRESS") or near / "progress.md").expanduser(),
            "parked": Path(os.environ.get("COS_PARKED") or near / "parked.md").expanduser(),
            "lock": near / ".record.lock"}


def freshness() -> dict:
    """Each persona's freshness lifetime in hours: $COS_FRESH (`fukukan=3,hisho=12`), else 6."""
    out = {}
    for part in os.environ.get("COS_FRESH", "").split(","):
        name, _, hours = part.partition("=")
        try:
            out[name.strip().lower()] = float(hours)
        except ValueError:
            pass
    return out


@contextlib.contextmanager
def locked(lock: Path):
    """One advisory lock (flock) for the whole record, so no two writes interleave."""
    if fcntl is None:
        raise Refused("this system has no flock, so the writer can't lock the record")
    fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def commit(path: Path, text: str) -> None:
    """Keep a backup of the file as it was, then write a temporary file and rename it over it."""
    if path.is_file():
        keep = path.parent / ".record-backups"
        keep.mkdir(mode=0o700, exist_ok=True)
        shutil.copy2(path, keep / f"{path.name}.{dt.datetime.now():%Y%m%d-%H%M%S-%f}")
        for old in sorted(keep.glob(path.name + ".*"))[:-BACKUPS]:
            with contextlib.suppress(FileNotFoundError):
                old.unlink()
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, path.stat().st_mode & 0o777 if path.exists() else 0o600)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def kind_of(line: str) -> "str | None":
    """The kind of a top-level board line: an item's kind, `Parked`, `Checked <persona>`, or None."""
    if PARKED.match(line):
        return "Parked"
    if re.match(r"Touch\b", line):
        return "Touch"
    c = CHECKED.match(line)
    if c or line.startswith("Checked "):
        return "Checked " + (c.group(1).lower() if c else line.split()[1].rstrip(":").lower())
    m = ITEM.match(line)
    return m.group(1) if m else None


def session_name(line: str) -> str:
    m = ITEM.match(line)
    if not m or m.group(1) != "Session":
        return ""
    rest = WORD.sub("", m.group(3))
    return (rest.split() or [""])[0].strip("`*,.;()")


def cite(line: str, word: "tuple | None") -> str:
    """The line with the user's words at its end, `(<user>, "<words>")`, after any Record or [cal]."""
    if not word:
        return line
    user, words = word
    return f'{WORD.sub("", line.rstrip())} ({user}, "{words}")'


class Writer:
    """Who is writing: a persona, a task session (its own lines only), and whether the user's word
    is cited. The user's word lets any session write any kind but a `Checked` line."""

    def __init__(self, persona: str = "", task: str = "", word: "tuple | None" = None):
        self.persona, self.task, self.word = persona.lower(), task, word
        if self.persona and self.persona not in PERSONAS:
            raise Refused(f"unknown persona {persona!r}: one of {', '.join(PERSONAS)}")
        if not (self.persona or self.task or self.word):
            raise Refused("say who writes: --as <persona>, --task <session>, or --word with the user's words")

    def name(self) -> str:
        return self.persona or (f"task session {self.task}" if self.task else "a session on the user's word")

    def may(self, kind: str, line: str = "") -> None:
        """Refuse a kind of board line this writer doesn't own."""
        if kind is None:
            raise Refused(f"not a kind of line the board holds: {clip(line, 80)!r} (references/board.md)")
        if kind.startswith("Checked "):
            whose = kind[len("Checked "):]
            if not whose or self.persona != whose:
                raise Refused(f"a `{kind}` line is written only by {whose or 'its persona'}, at its own check")
            return
        if self.word:
            return
        if self.task and kind == "Session" and session_name(line) == self.task:
            return
        owner = OWNER.get(kind)
        if owner != self.persona:
            raise Refused(f"{self.name()} doesn't own `{kind}` lines; {owner} does. Ask {owner}, or write it "
                          "on the user's word with --word \"<their words>\" (references/board.md, Who writes each line)")

    def may_log(self, kind: str) -> None:
        if self.word or self.task:
            return  # write_list refuses a kind from a task session
        owner = LOG_OWNER.get(kind)
        if owner != self.persona:
            raise Refused(f"{self.name()} doesn't own `{kind}` lines in the progress list; {owner} does")


def bounds(lines: list, fence: list, start: int) -> int:
    """The index just past a section that starts at `start`: the next `# ` or `## ` heading."""
    j = start + 1
    while j < len(lines) and (fence[j] or not (H1.match(lines[j]) or H2.match(lines[j]))):
        j += 1
    return j


def topic_at(lines: list, name: str) -> "int | None":
    fence = in_fence(lines)
    found = [n for n, l in enumerate(lines) if not fence[n] and H2.match(l)
             and H2.match(l).group(1).strip().lower() == name.strip().lower()]
    if len(found) > 1:
        raise Refused(f"{len(found)} topics are named {name!r}; the anchor must occur exactly once")
    return found[0] if found else None


def item_end(lines: list, n: int) -> int:
    """The index just past the item at `n` and its indented lines."""
    j = n + 1
    while j < len(lines) and lines[j][:1] in (" ", "\t") and lines[j].strip():
        j += 1
    return j


def find(lines: list, anchor: str, topic: str = "") -> "tuple[int, int]":
    """The one item (or `Parked:`/`Checked` line) whose text holds the anchor, as (start, end)
    indexes. The anchor must occur exactly once in the board, or in the topic's section when a
    topic is named."""
    lo, hi = 0, len(lines)
    if topic:
        t = topic_at(lines, topic)
        if t is None:
            raise Refused(f"no topic named {topic!r} on the board")
        lo, hi = t, bounds(lines, in_fence(lines), t)
    region = lines[lo:hi]
    count = "\n".join(region).count(anchor)
    if count != 1 or "\n" in anchor:
        where = f"in topic {topic!r}" if topic else "on the board"
        raise Refused(f"the anchor {clip(anchor, 60)!r} occurs {count} times {where}; it must occur exactly once"
                      " on one line (give more of the line, or --topic)")
    n = lo + next(k for k, l in enumerate(region) if anchor in l)
    while n > lo and lines[n][:1] in (" ", "\t") and lines[n].strip():
        n -= 1
    if kind_of(lines[n]) is None:
        raise Refused(f"the anchor is on L{n + 1}, which is not a line the writer changes: {clip(lines[n], 80)!r}")
    return n, item_end(lines, n)


def check_new(new: str) -> list:
    """The new line, and any indented lines under it, checked for the board's format."""
    rows = new.rstrip("\n").split("\n")
    if not rows[0].startswith("- ") and not PARKED.match(rows[0]) and not TOUCH.match(rows[0]):
        raise Refused(f"a board line starts with `- <Kind>`: {clip(rows[0], 80)!r}")
    for r in rows[1:]:
        if not r[:1] in (" ", "\t") or not r.strip():
            raise Refused(f"the lines under an item are indented: {clip(r, 80)!r}")
    for r in rows:
        if len(r) > CAP:
            raise Refused(f"a line holds at most {CAP} characters; this one has {len(r)}: say the rest in its record")
    return rows


def write_board(paths: dict, writer: Writer, op: str, args: argparse.Namespace) -> str:
    board = paths["board"]
    if not board.is_file():
        raise Refused(f"no board at {home(board)}")
    lines = board.read_text().split("\n")
    fence = in_fence(lines)
    if op == "add":
        rows = [cite(r, writer.word) if k == 0 else r for k, r in enumerate(check_new(args.line))]
        check_new("\n".join(rows))
        writer.may(kind_of(rows[0]), rows[0])
        name = session_name(rows[0])
        if name and name != "none" and any(session_name(l) == name for l in lines):
            raise Refused(f"the board already has a `Session: {name}` line; change it with set, anchored on "
                          f"\"{name} · Record\"")
        t = topic_at(lines, args.topic)
        if t is None:
            if not args.new_topic:
                raise Refused(f"no topic named {args.topic!r}; add --new-topic to start its section")
            lines, t = new_section(lines, args.topic, args.under)
            fence = in_fence(lines)
        end = bounds(lines, fence, t)
        while end - 1 > t and not lines[end - 1].strip():
            end -= 1
        lines[end:end] = rows
        done = f"added under {args.topic}: {clip(rows[0], 120)}"
    elif op in ("set", "remove"):
        a, b = find(lines, args.anchor, args.topic)
        writer.may(kind_of(lines[a]), lines[a])
        if op == "set":
            rows = check_new(args.line)
            rows[0] = cite(rows[0], writer.word)
            check_new("\n".join(rows))
            writer.may(kind_of(rows[0]), rows[0])
            lines[a:b] = rows
            done = f"L{a + 1}: {clip(rows[0], 120)}"
        else:
            gone = lines[a]
            del lines[a:b]
            done = f"removed L{a + 1}: {clip(gone, 120)}"
    elif op == "topic":
        if writer.persona != "sanbo" and not writer.word:
            raise Refused("the board's sections are sanbo's (add --new-topic with a line starts one for that line)")
        if topic_at(lines, args.name) is not None:
            raise Refused(f"a topic named {args.name!r} is already on the board")
        lines, t = new_section(lines, args.name, args.under)
        done = f"started topic {args.name} (L{t + 1})"
    elif op == "move-topic":
        if writer.persona != "sanbo" and not writer.word:
            raise Refused("moving a topic is sanbo's (the pass at each start, or placing a task)")
        t = topic_at(lines, args.name)
        if t is None:
            raise Refused(f"no topic named {args.name!r}")
        end = bounds(lines, fence, t)
        body = [l for l in lines[t + 1:end]]
        while body and not body[-1].strip():
            body.pop()
        del lines[t:end]
        if args.into:
            d = topic_at(lines, args.into)
            if d is None:
                raise Refused(f"no topic named {args.into!r} to move the lines into")
            stop = bounds(lines, in_fence(lines), d)
            while stop - 1 > d and not lines[stop - 1].strip():
                stop -= 1
            lines[stop:stop] = [l for l in body if l.strip()]
            done = f"moved the lines of {args.name} into {args.into}"
        else:
            lines, t2 = new_section(lines, args.name, args.to)
            lines[t2 + 1:t2 + 1] = body
            done = f"moved {args.name} under {args.to}"
    elif op == "remove-topic":
        if writer.persona != "sanbo" and not writer.word:
            raise Refused("removing a topic is sanbo's")
        t = topic_at(lines, args.name)
        if t is None:
            raise Refused(f"no topic named {args.name!r}")
        end = bounds(lines, fence, t)
        left = [l for l in lines[t + 1:end] if l.strip()]
        if left and not writer.word:
            raise Refused(f"topic {args.name!r} still holds {len(left)} lines; each goes first, by its owner")
        del lines[t:end]
        done = f"removed topic {args.name}"
    elif op == "top":
        rows = check_new(args.line)
        kind = kind_of(rows[0])
        if len(rows) != 1 or kind not in ("Parked", "Touch"):
            raise Refused("`top` sets one `Parked:` or `Touch` line above the first topic")
        rows[0] = cite(rows[0], writer.word)
        writer.may(kind, rows[0])
        lines = put_head(lines, fence, kind, rows[0])
        done = rows[0]
    elif op == "check":
        if writer.persona not in STAFF:
            raise Refused(f"{writer.persona or 'only a staff persona'} stamps a check: "
                          f"a `Checked` line is written by its own persona ({', '.join(STAFF)}), never on another's behalf")
        kind = f"Checked {writer.persona}"
        writer.may(kind)
        line = f"Checked {writer.persona}: {now():%Y-%m-%d %H:%M} · {args.sources}"
        lines = put_head(lines, fence, kind, line)
        done = line
    else:
        raise Refused(f"unknown op {op!r}")
    commit(board, "\n".join(lines))
    return done


def put_head(lines: list, fence: list, kind: str, line: str) -> list:
    """Set the one line of a kind that sits above the first topic (`Parked:`, `Touch`, `Checked
    <persona>`): rewrite it, or add it after the others there."""
    first = next((n for n, l in enumerate(lines) if not fence[n] and H2.match(l)), len(lines))
    at = [n for n in range(first) if not fence[n] and kind_of(lines[n]) == kind]
    if len(at) > 1:
        raise Refused(f"{len(at)} `{kind}` lines above the first topic; there is one")
    if at:
        lines[at[0]] = line
        return lines
    last = max([n for n in range(first) if not fence[n] and kind_of(lines[n]) in ("Parked", "Touch")
                or lines[n].startswith("Checked ")], default=None)
    if last is None:
        lines[first:first] = [line, ""]
    else:
        lines[last + 1:last + 1] = [line]
    return lines


def new_section(lines: list, name: str, under: str) -> "tuple[list, int]":
    """Start an empty `## <name>` section: at the end of the active topics, or under the
    `# Someday` or `# No topic` heading (added at the end of the board when missing)."""
    fence = in_fence(lines)
    heads = [(n, H1.match(l).group(1).lower()) for n, l in enumerate(lines) if not fence[n] and H1.match(l)]
    if under == "board":
        after = [n for n, h in heads if any(w in h for w in SET_ASIDE + UNPLACED)]
        at = after[0] if after else len(lines)
    else:
        words = WHERE[under]
        mine = [n for n, h in heads if any(w in h for w in words)]
        if mine:
            at = bounds_h1(lines, fence, mine[0])
        else:
            while lines and not lines[-1].strip():
                lines.pop()
            lines += ["", "# Someday" if under == "someday" else "# No topic"]
            at = len(lines)
    while at > 0 and not lines[at - 1].strip():
        at -= 1
    block = ["", f"## {name}"] + ([""] if at < len(lines) else [])
    lines[at:at] = block
    return lines, at + 1


def bounds_h1(lines: list, fence: list, start: int) -> int:
    j = start + 1
    while j < len(lines) and (fence[j] or not H1.match(lines[j])):
        j += 1
    return j


def write_list(paths: dict, writer: Writer, op: str, args: argparse.Namespace) -> str:
    """A dated line in the progress list (under the topic's `## ` heading, newest first, when the
    list has one; at its end otherwise) or the parked list (at its end)."""
    text = args.text.strip()
    if "\n" in text or not text:
        raise Refused("one line of text")
    if op in ("park", "unpark"):
        if writer.persona != "sanbo" and not writer.word:
            raise Refused("the parked list is sanbo's")
        path, line = paths["parked"], cite(f"- {today().isoformat()} · {text}", writer.word)
        if op == "unpark":
            lines = path.read_text().split("\n") if path.is_file() else []
            at = [n for n, l in enumerate(lines) if text in l]
            if len(at) != 1 or "\n".join(lines).count(text) != 1:
                raise Refused(f"the anchor {clip(text, 60)!r} occurs {len(at)} times in the parked list; it must occur once")
            gone = lines.pop(at[0])
            commit(path, "\n".join(lines))
            return f"{home(path)}: removed {clip(gone, 140)}"
    else:
        kind = next((k for k in LOG_OWNER if k.lower() == (args.kind or "").lower()), None)
        if args.kind and kind is None:
            raise Refused(f"unknown kind {args.kind!r}: one of {', '.join(LOG_OWNER)}")
        if kind is None and not writer.task:
            raise Refused("give --kind (one of " + ", ".join(LOG_OWNER) + ")")
        writer.may_log(kind)
        if writer.task:
            if kind or re.match(r"^\s*(" + "|".join(map(re.escape, LOG_OWNER)) + r")\s*:", text, re.I):
                raise Refused("a task session's own progress line carries no kind: a kind is its owner's "
                              "(references/board.md, Who writes each line)")
            board = paths["board"].read_text().split("\n") if paths["board"].is_file() else []
            t = topic_at(board, args.topic)
            fence = in_fence(board)
            mine = t is not None and any(session_name(l) == writer.task for l in board[t:bounds(board, fence, t)])
            if not mine:
                raise Refused(f"no `Session: {writer.task}` line under the topic {args.topic!r} on the board: a task "
                              "session writes the lines of its own task, under the topic that holds its Session line")
        body = f"{kind}: {text}" if kind else text
        line = f"- {today().isoformat()} · {args.topic} · {body}" + (f" · {writer.task}" if writer.task else "")
        line = cite(line, writer.word)
        path = paths["progress"]
    if len(line) > 1000:
        raise Refused("a history line holds at most 1000 characters")
    lines = path.read_text().split("\n") if path.is_file() else []
    at = None
    if op == "log":
        t = topic_at(lines, args.topic)
        if t is not None:
            at = t + 1
            while at < len(lines) and not lines[at].strip():
                at += 1
    if at is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += [line, ""]
    else:
        lines[at:at] = [line]
    commit(path, "\n".join(lines))
    return f"{home(path)}: {clip(line, 140)}"


def write(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="projects.py write", description=(
        "Change the record. Each write locks the record, checks its anchor occurs once and that its writer "
        "owns the kind of line, keeps a backup, and replaces the file whole. A LINE of `-` is read from stdin."))
    ap.add_argument("--as", dest="persona", default="", help="the persona writing: " + ", ".join(PERSONAS))
    ap.add_argument("--task", default="", help="a task session writing its own Session or progress line")
    ap.add_argument("--word", default="", help="the user's words that ask for this write; cited on the line")
    ap.add_argument("--user", default="user", help="how to name the user in the citation (default: user)")
    ops = ap.add_subparsers(dest="op", required=True)
    o = ops.add_parser("add", help="add a line at the end of a topic's lines")
    o.add_argument("topic"); o.add_argument("line")
    o.add_argument("--new-topic", action="store_true", help="start the topic's section when it is missing")
    o.add_argument("--under", choices=list(WHERE), default="board")
    for name in ("set", "remove"):
        o = ops.add_parser(name, help=("replace" if name == "set" else "remove") + " the one line holding ANCHOR")
        o.add_argument("anchor")
        if name == "set":
            o.add_argument("line")
        o.add_argument("--topic", default="", help="look for the anchor only in this topic's section")
    o = ops.add_parser("topic", help="start an empty topic section (sanbo)")
    o.add_argument("name"); o.add_argument("--under", choices=list(WHERE), default="board")
    o = ops.add_parser("move-topic", help="move a topic under another heading, or its lines into a topic (sanbo)")
    o.add_argument("name"); o.add_argument("--to", choices=list(WHERE), default="board"); o.add_argument("--into", default="")
    o = ops.add_parser("remove-topic", help="remove a topic's empty section (sanbo)")
    o.add_argument("name")
    o = ops.add_parser("top", help="set the `Parked:` or `Touch` line above the first topic (sanbo)")
    o.add_argument("line")
    o = ops.add_parser("check", help="stamp this persona's Checked line with the time and the sources read")
    o.add_argument("sources")
    o = ops.add_parser("log", help="add a line to the progress list")
    o.add_argument("topic"); o.add_argument("text"); o.add_argument("--kind", default="")
    o = ops.add_parser("park", help="add a line to the parked list (sanbo)")
    o.add_argument("text")
    o = ops.add_parser("unpark", help="remove the one parked-list line holding TEXT (sanbo)")
    o.add_argument("text")
    args = ap.parse_args(argv)
    for key in ("line", "text"):
        if getattr(args, key, None) == "-":
            setattr(args, key, sys.stdin.read())
    paths = record_paths()
    try:
        words = args.word.strip().replace('"', "'")
        word = (args.user.strip().replace(",", " ").replace("(", "").replace(")", "") or "user", words) if words else None
        writer = Writer(args.persona, args.task, word)
        if not paths["lock"].parent.is_dir():
            raise Refused(f"no folder {home(paths['lock'].parent)} for the record: set COS_BOARD to the board")
        with locked(paths["lock"]):
            if args.op in ("log", "park", "unpark"):
                done = write_list(paths, writer, args.op, args)
            else:
                done = write_board(paths, writer, args.op, args)
    except Refused as e:
        print(f"Refused, nothing written: {e}.", file=sys.stderr)
        return 3
    print(done)
    return 0


def today() -> dt.date:
    pinned = os.environ.get("COS_TODAY", "")
    return date(pinned) or dt.date.today()


def unmoved(source: Path) -> "str | None":
    """One line naming what to move, when the default board is absent and the old folder holds one."""
    new, old = Path("~/.claude/sanbo").expanduser(), Path("~/.claude", FORMER).expanduser()
    if source != new / "board.md" or source.is_file() or (new / OLD).is_file():
        return None
    if not any((old / name).is_file() for name in ("board.md", OLD)):
        return None
    how = (f"`mv -n {home(old)}/* {home(new)}/`, and merge by hand any file both hold" if new.exists()
           else f"`mv {home(old)} {home(new)}`")
    return (f"The board is still in {home(old)}, this skill's old folder. Move it to {home(new)} "
            f"({how}); don't start a new board. The session is now named `sanbo` and running tasks "
            "need that name: the skill's references/migration.md has the steps.")


def main(argv: list) -> int:
    if argv[:1] == ["write"]:
        return write(argv[1:])
    if argv[:1] == ["record"]:
        if len(argv) != 2:
            print("usage: projects.py record <folder|file>", file=sys.stderr)
            return 2
        path = Path(argv[1]).expanduser()
        if not (path / "CLAUDE.local.md" if path.is_dir() else path).is_file():
            print(f"No progress record at {home(path)}: no such file, or a folder without CLAUDE.local.md.",
                  file=sys.stderr)
            return 1
        sys.stdout.write(record(path))
        return 0
    source, note = SOURCE, ""
    move = unmoved(source)
    if move:
        print(move, file=sys.stderr)
        return 1
    if not source.is_file() and (source.parent / OLD).is_file():
        source = source.parent / OLD
        note = f"(No board yet: reading the project list {home(source)}; references/migration.md moves it.)\n"
    if not source.is_file():
        print(f"No board at {home(SOURCE)}. Start one from the skill's assets/board-template.md "
              "(or set COS_BOARD).", file=sys.stderr)
        return 1
    text = source.read_text()
    if argv[:1] == ["calendar"]:
        print(json.dumps(calendar(text), indent=1, ensure_ascii=False))
        return 0
    args = argv[1:] if argv[:1] == ["brief"] else argv
    days = DAYS
    if "--days" in args:
        try:
            days = max(1, int(args[args.index("--days") + 1]))
        except (IndexError, ValueError):
            print("usage: projects.py brief [--days N] [--no-sessions]", file=sys.stderr)
            return 2
    agents = None
    if "--no-sessions" not in args:
        agents = agent_list()
        agents = "unavailable" if agents is None else agents
    prog = record_paths(SOURCE)["progress"]
    history = prog.read_text() if prog.is_file() else ""
    sys.stdout.write(note + brief(source, text, today(), agents, days, history,
                                  now() if os.environ.get("COS_NOW") or not os.environ.get("COS_TODAY") else None))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
