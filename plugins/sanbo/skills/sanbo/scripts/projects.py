#!/usr/bin/env python3
"""Read sanbo's board for the session's start pass. Nothing here writes a file.

The board is the session's working state, not a page for the user: one `## ` section per topic,
each with its kind and the goal it serves, a project's outcome and end, its state file, its Resume
note, where the work lives, the session on it, its dated deadlines and what waits on the user. A
task that fits none of the user's topics waits under a `# No topic` heading until the user places it. Its format is in `references/board.md`. This
script prints what the board and the running sessions say, with line numbers, so the session
reads only the lines it needs; the rest of the start pass comes from live sources (GitHub, mail, Slack).

    python3 -I projects.py [brief] [--days N] [--no-sessions]  what the board and the sessions say
    python3 -I projects.py calendar     each deadline as the all-day event it would have, as JSON
                                        (used only when the user's CLAUDE.md names a deadline calendar)
    python3 -I projects.py record <folder|file>   a task's progress record: its why and task, Next,
                                                  what waits on the user, its latest checks against
                                                  the why, Branch and the end of Done

The board is $COS_BOARD (or the older $COS_PROJECTS), else ~/.claude/sanbo/board.md.
A board still in the folder of the skill's old name is named for the user to move, never read.
$COS_TODAY (YYYY-MM-DD) pins today, for checks.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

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
ITEM = re.compile(r"^- (?:\*\*)?(Serves|Outcome|State|Resume|Where|Session|Due|You|Decide|Run|Waiting on)\b((?:[^:]|(?<=\d):(?=\d))*?)(?:\*\*)?:(?!\d)\s*(.*)$")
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
WAITS = ("You", "Decide", "Run")  # the kinds of line that wait on the user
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
    """The board as {topics: [...], parked: (line, text) or None, touch: (line, date, text, closed) or None, over_cap: [(n, len)], unread: [(n, line)]}.

    A topic is a `## ` heading. Its items are top-level `- ` lines that start with a known kind
    (Serves, Outcome, State, Resume, Where, Session, Due, You, Decide, Run, Waiting on); an indented
    line belongs to the item above it. A topic's first Serves line gives its kind (project or area)
    and the goal it serves; a board without Serves lines reads as it did before they existed. A topic under a `# ` heading named Someday (or set aside, parked) stays off
    the start pass; a section under `# No topic` is a task waiting for the user to place it, listed
    on its own and kept off the rest. The `Parked:` line sits above the first topic."""
    lines = text.split("\n")
    topics, over, unread, parked, touch = [], [], [], None, None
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
            o = OVERHEAD.search(extra)
            if o:
                extra = (extra[: o.start()] + extra[o.end():]).strip()
                if o.group(1) and date(o.group(1)) is None:
                    unread.append((n, line))  # a date that doesn't exist
            on_cal = bool(ON_CAL.search(rest))
            rest = ON_CAL.sub("", rest)
            item = {"kind": kind, "line": n, "end": n, "text": rest, "who": "", "date": None, "cal": on_cal,
                    "sub": [], "record": "", "overhead": bool(o), "since": date(o.group(1)) if o and o.group(1) else None}
            if kind == "Due":
                d = ISO.search(extra) or ISO.match(rest)
                item["date"] = date(d.group(1)) if d else None
                if not extra and d:  # `- Due: 2026-12-10, the draft`
                    item["text"] = rest[d.end():].lstrip(" ,:–-")
                if item["date"] is None:
                    unread.append((n, line))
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
    return {"topics": topics, "parked": parked, "touch": touch, "over_cap": over, "unread": unread}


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


def brief(source: Path, text: str, today: dt.date, agents, days: int = DAYS) -> str:
    """What the board and the sessions say, for the session to check against the live sources."""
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
    out += [f"- {p['name']} · {i['kind']}: {clip(i['text'], CAP if i['kind'] == 'Decide' else 120)} ({span(i)})"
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

    out += unstated(active)

    if data["over_cap"]:
        out.append(f"\n## Lines over {CAP} characters (rewrite each to current state; history goes to the progress list)")
        out.append("- " + ", ".join(f"L{n} ({k})" for n, k in data["over_cap"]))
    if data["unread"]:
        out.append("\n## Lines this script can't read (fix the format: references/board.md)")
        out += [f"- L{n}: {clip(l, 100)}" for n, l in data["unread"]]
    return "\n".join(out) + "\n"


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
    sys.stdout.write(note + brief(source, text, today(), agents, days))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
