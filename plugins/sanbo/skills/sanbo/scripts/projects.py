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
    python3 -I projects.py gather [--since "YYYY-MM-DD HH:MM"] [--head]   what happened since a time,
                                        for the catch-up, in order: Resume notes, the four
                                        quadrants of urgent and important (with Soft dates passed
                                        and Untagged), Waiting for a topic, Closed tasks waiting on their result, the
                                        progress list, changed task records, the user's own words
                                        in the session transcripts. --head stops after the closed
                                        tasks. With no board (or one still in the old folder) it
                                        says so, prints the board parts as not read, and exits 1
                                        (read-only; writes nothing)
    python3 -I projects.py urgent       each line in the urgent and important quadrant (as `gather` computes it),
                                        whole, with the mail and Slack threads it names: hisho's start check
                                        (read-only; with no board it says so and exits 1)
    python3 -I projects.py rules        the mail rules the user approved, with line numbers
    python3 -I projects.py write --as <persona> [--word "<the user's words>"] <op> ...
    python3 -I projects.py write --task <session> <op> ...    the only way to change the record:
                                        `write --help` lists the ops (add, set, remove, top,
                                        topic, move-topic, remove-topic, check, log, unlog, park, unpark, rule, unrule)

Every write takes one lock for the whole record, asserts that its anchor occurs exactly once,
refuses a kind of line its writer doesn't own (unless it cites the user's word, or is a task
session's own line), writes a temporary file and renames it over the original, and keeps a backup.

`gather` reads the catch-up note, $COS_CATCHUP or catch-up.md beside the board (its first line,
`Caught up: YYYY-MM-DD HH:MM`, sets the default --since; else 24 hours before now), and the session
transcripts, $COS_TRANSCRIPTS or ~/.claude/projects (`<session-id>.jsonl` files, one JSON object a line).

The board is $COS_BOARD (or the older $COS_PROJECTS), else ~/.claude/sanbo/board.md. The progress
and parked lists are $COS_PROGRESS and $COS_PARKED, else progress.md and parked.md beside it.
A board still in the folder of the skill's old name is named for the user to move, never read.
The mail rules hisho applies are $COS_MAIL_RULES, else mail-rules.md beside the board; `write rule` and
`write unrule` change them, on the user's word only, and a rule may only label or archive mail.
$COS_TODAY (YYYY-MM-DD) pins today and $COS_NOW (YYYY-MM-DD HH:MM) the time, for checks.
$COS_FRESH (`fukukan=3,hisho=12`) sets a persona's freshness lifetime in hours; the default is 6, and 192 for
shoki, whose sweep is weekly.
$COS_WORKLOG is the user's work log, shoki's, else work-log.md beside the board; only the shoki skill's
worklog.py writes it.
$COS_RISK_WINDOW (`hard=5,firm=3`) sets the working days of warning before a Due line is urgent.

Risk is the Eisenhower/Covey matrix. A Due or Owed to line may carry one tag group between its kind
and the colon: `Due 2026-12-22 (firm · Dana · high): ...`, tokens separated by `·`: how hard
(hard = lateness does damage beyond the late work; firm = the late work is worthless; soft = late
work still helps), a priority (high | low; absent = unmarked; the user's own word, so the writer
refuses a changed priority without --word) and, on Due lines, who set the date. gather's
urgent parts come from the date and hardness; important is the priority alone.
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
HARDNESS = ("hard", "firm", "soft")  # what lateness costs: damage beyond the work, the work worthless, the work still helps
PRIORITY = ("high", "low")  # the user's own judgement of how much a deadline matters; absent = unmarked
TAGS = re.compile(r"\s*\(([^()]*)\)")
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


WORDS = re.compile(r"\b(hard|firm|soft|high|low)\b", re.I)
PRIO_WORD = re.compile(r"\b(high|low)\b", re.I)
MARKS = ("overhead", "closed", "check")  # parentheticals the board already uses; never a tag group


def tags(extra: str, kind: str) -> tuple:
    """Read the tag group `( … )` of a Due or Owed line's text between its kind and the colon.
    A clean group separates its tokens with `·`: a hardness word, a priority word and (Due only)
    who set the deadline; a group of one token that is a name, `you` or `guessed` sets only that.
    An `(overhead …)`, `(closed …)` or `(check …)` parenthetical is not a group. A parenthetical
    with a hardness or priority word that is not a clean group (commas, semicolons, slashes), a
    second group, a date or a mark as a token, or a second setter makes the line unreadable.
    Returns (extra without the group, hard, setter, priority, readable)."""
    found, ok, rest = None, True, extra
    for m in TAGS.finditer(extra):
        text = m.group(1).strip()
        if text.lower().startswith(MARKS):
            continue
        toks = [t.strip() for t in text.split("·") if t.strip()]
        low = [t.lower() for t in toks]
        words = any(t in HARDNESS or t in PRIORITY for t in low)
        if re.search(r"[,;/]", text) and WORDS.search(text):
            ok = False  # a malformed group: left in place, never read
            continue
        if not words and not (kind == "Due" and len(toks) == 1 and not re.search(r"[,;/]", text)):
            continue
        if found is not None:
            ok = False  # a second tag group
            continue
        found = (m, toks, low)
    if found is None:
        return extra, None, "", None, ok
    m, toks, low = found
    rest = (extra[: m.start()] + extra[m.end():]).strip()
    hard = [t for t in low if t in HARDNESS]
    prio = [t for t in low if t in PRIORITY]
    other = [t for t, l in zip(toks, low) if l not in HARDNESS and l not in PRIORITY]
    ok = ok and len(hard) <= 1 and len(prio) <= 1 and len(other) <= (1 if kind == "Due" else 0)
    if any(ISO.search(t) or t.lower().startswith(MARKS) for t in other):
        ok = False
    return (rest, hard[0] if hard else None, other[0] if other and ok else "", prio[0] if prio else None, ok)


def parse(text: str) -> dict:
    """The board as {topics: [...], parked: (line, text) or None,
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
    topics, over, unread, parked, checked = [], [], [], None, {}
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
            if re.match(r"Touch\b", line):  # the touch list is gone: a leftover line is flagged, never skipped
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
        if re.match(r"Touch\b", line):  # a leftover touch line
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
            hard, setter, priority = None, "", None
            if kind in ("Due", "Owed to"):
                whole = extra
                extra, hard, setter, priority, ok = tags(extra, kind)
                if not ok:
                    unread.append((n, line))  # a malformed or second group, doubled words, a date or mark as setter
            on_cal = bool(ON_CAL.search(rest))
            rest = ON_CAL.sub("", rest)
            item = {"kind": kind, "line": n, "end": n, "text": rest, "who": "", "date": None, "cal": on_cal,
                    "sub": [], "record": "", "overhead": bool(o), "since": date(o.group(1)) if o and o.group(1) else None,
                    "word": word, "closed": closed, "hard": hard, "setter": setter, "priority": priority}
            if kind == "Due":
                d = ISO.search(whole) or ISO.match(rest)
                item["date"] = date(d.group(1)) if d else None
                if not extra and d and not ISO.search(whole):  # `- Due: 2026-12-10, the draft`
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
    unread = list(dict(unread).items())  # a line can be unreadable twice (a bad tag and a bad date): list it once
    return {"topics": topics, "parked": parked, "checked": checked, "over_cap": over, "unread": unread}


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


def resume_notes(notes: list, title: str) -> list:
    """The Resume-notes part: each note's topic, stamp and line numbers, and its first two lines."""
    out = [title]
    for p, i in notes:
        out.append(f"- {p['name']}, {i.get('when') or 'undated'} ({span(i)})")
        out += [f"  - {clip(s, 160)}" for s in i["sub"][:2]]
    if not notes:
        out.append("- None yet.")
    return out


WAITING_TITLE = ("\n## Waiting for a topic (ask the user to place each: one of their topics, a new topic, "
                 "or a drop; start nothing new for it until then)")
CLOSED_TITLE = "\n## Closed tasks waiting on their result (shoki records each: the shoki skill, references/results.md)"


def waiting_for_topic(unplaced: list, today: dt.date, always: bool = False) -> list:
    """The tasks under the `# No topic` heading, each with the lines that wait on the user.
    With `always`, the heading and "- None." when there are none."""
    out = []
    if not unplaced and always:
        return [WAITING_TITLE, "- None."]
    if unplaced:
        out.append(WAITING_TITLE)
        for p in unplaced:
            sess = next((i for i in p["items"] if i["kind"] == "Session"), None)
            out.append(f"- {p['name']} (L{p['line']}" + (f"-{p['end']}" if p["end"] != p["line"] else "") + ")"
                       + (f" · session: {clip(sess['text'], 80)}" if sess else "")
                       + (f" · record: {sess['record']}" if sess and sess["record"] else ""))
            out += [f"  - {i['kind']}{' ' + i['date'].isoformat() if i['kind'] == 'Due' and i['date'] else ''}"
                    + (f" {i['who']}" if i['kind'] in ('Owed to', 'Waiting on') and i.get('who') else '')
                    + (" (past due)" if i["kind"] == "Due" and i["date"] and i["date"] < today else "")
                    + f": {clip(i['text'], 160)} ({span(i)})"
                    for i in p["items"] if i["kind"] in ("Due", "Owed to", "Waiting on", "You", "Decide", "Run")]
    return out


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
    out += waiting_for_topic(unplaced, today)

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
                   "gets its closing as a work-log entry: the shoki skill, references/closing.md)")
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
    out += resume_notes(notes, "\n## Resume notes, newest first (the thread the user left in each topic)")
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


LEFT_OUT = 30_000  # characters of the user's own words that `gather` prints
CLIP_WORDS = 500  # characters of one message of the user's
REMINDER = re.compile(r"<system-reminder\b[^>]*>.*?</system-reminder[^>]*>", re.S)
ARTIFACT = re.compile(r"<artifact-view-context\b[^>]*>.*?</artifact-view-context>|<artifact-content-authored-by-others\s*/>", re.S)
PASTED = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content>", re.S)
NOT_TYPED = ("Base directory for this skill:", "This session is being continued from a previous conversation",
             "The summarized conversation included", "[Request interrupted", "Caveat:",
             "Another Claude session sent a message", "Start on the task in CLAUDE.local.md",
             "Use the fukukan skill. sanbo asks:")  # a session wrote these
SKILL_OPENERS = ("Use the sanbo skill.", "Use the fukukan skill.")  # the launcher's opening sentence, then the user's words
IDE_BLOCK = re.compile(r"<(ide_\w+)\b[^>]*>.*?</\1>|<ide_\w+\b[^>]*/>", re.S)
COMMAND_MESSAGE = re.compile(r"<command-message>.*?</command-message>", re.S)
COMMAND = re.compile(r"<command-name>\s*(.*?)\s*</command-name>\s*(?:<command-args>(.*?)</command-args>)?", re.S)


def utc_local(stamp_text: str) -> "dt.datetime | None":
    """An ISO timestamp in UTC (`...Z`) as naive local time."""
    try:
        t = dt.datetime.fromisoformat(stamp_text.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return t.astimezone().replace(tzinfo=None) if t.tzinfo else t


def typed(entry: dict) -> "str | None":
    """What the user typed in one transcript entry, cleaned, or None when it isn't theirs."""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain") or entry.get("entrypoint") == "sdk-cli":
        return None
    msg = entry.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    if isinstance(content, list):
        if any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
            return None
        content = "\n".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"
                            and isinstance(c.get("text"), str))
    if not isinstance(content, str):
        return None
    text = PASTED.sub("[pasted text]", ARTIFACT.sub("", REMINDER.sub("", content)))
    text = COMMAND.sub(lambda m: (m.group(1) + " " + (m.group(2) or "").strip()).strip(),
                       COMMAND_MESSAGE.sub("", IDE_BLOCK.sub("", text))).strip()
    if not text or text.startswith("<") or text.startswith(NOT_TYPED):
        return None
    for opener in SKILL_OPENERS:
        if text.startswith(opener):
            text = text[len(opener):].strip()
            break
    if not text or re.fullmatch(r"/[\w:.-]+", text):  # nothing left, or a slash command with no arguments
        return None
    return text


def own_words(root: Path, since: dt.datetime) -> list:
    """The user's typed messages since `since`, one entry per transcript, oldest first:
    [(folder label, session id, [(time, text)] in time order)]."""
    sessions = []
    for f in sorted(root.rglob("*.jsonl")) if root.is_dir() else []:
        try:
            if dt.datetime.fromtimestamp(f.stat().st_mtime) <= since:
                continue
            cwd, rows = "", []
            with open(f, encoding="utf-8", errors="replace") as fh:
                for raw in fh:
                    try:
                        e = json.loads(raw)
                    except ValueError:
                        continue
                    if not isinstance(e, dict):
                        continue
                    if not cwd and isinstance(e.get("cwd"), str):
                        cwd = e["cwd"]
                    t, text = utc_local(e.get("timestamp")), typed(e)
                    if text is not None and t is not None and t >= since:
                        rows.append((t, clip(text, CLIP_WORDS)))
        except OSError:
            continue
        if rows:
            rows.sort(key=lambda r: r[0])
            sessions.append((home(cwd) if cwd else "(no folder)", f.stem[:8], rows))
    return sorted(sessions, key=lambda s: s[2][0][0])


def own_words_part(sessions: list, since: dt.datetime, at: dt.datetime) -> list:
    """The lines of the user's-words part: the newest messages across all sessions up to the
    character budget (oldest dropped first, inside sessions too), grouped by session in order of
    their first kept message, with the time as `MM-DD HH:MM` when the window spans days."""
    fmt = "%m-%d %H:%M" if since.date() != at.date() else "%H:%M"
    flat = sorted(((t, k, x) for k, (_, _, rows) in enumerate(sessions) for t, x in rows),
                  key=lambda r: (r[0], r[1]), reverse=True)
    def header(k: int) -> str:
        label, sid, rows = sessions[k]
        return f"### {label} · {sid} · {rows[0][0]:{fmt}}–{rows[-1][0]:{fmt}}"

    kept, used, seen = [], 0, set()
    for t, k, x in flat:
        cost = len(f"- {t:{fmt}} {x}") + 1 + (0 if k in seen else len(header(k)) + 1)
        if used + cost > LEFT_OUT:
            break
        used += cost
        seen.add(k)
        kept.append((t, k, x))
    out = []
    by = {}
    for t, k, x in sorted(kept):
        by.setdefault(k, []).append((t, x))
    for k in sorted(by, key=lambda k: by[k][0][0]):
        label, sid, _ = sessions[k]
        rows = by[k]
        out.append(f"### {label} · {sid} · {rows[0][0]:{fmt}}–{rows[-1][0]:{fmt}}")
        out += [f"- {t:{fmt}} {x}" for t, x in rows]
    if len(kept) < len(flat):
        out.append(f"- ({len(flat) - len(kept)} older messages left out: over the {LEFT_OUT:,}-character budget)")
    return out


NOT_READ = "- Not read: no board."


def gather(board: Path, text: str, since: "dt.datetime | None" = None, at: "dt.datetime | None" = None,
           head: bool = False, unread: "str | None" = None) -> str:
    """What happened since the last catch-up, for the next one, in order: the Gathered line, Resume
    notes, the six risk parts (Urgent and important, Urgent not important, Important not urgent, Not
    urgent not important, Soft dates passed, Untagged), Waiting for a topic, Closed tasks waiting on their result (each prints "- None."
    when empty), then Progress list since, Task records changed since and The user's own words since.
    `head` stops after the closed tasks. `unread` is the line saying no board was read (none at the
    path, or still in the old folder): it comes first, the board parts say "not read", and the rest
    prints. Reads only; writes nothing."""
    paths = record_paths(board)
    at = at or now()
    if since is None:
        first = (paths["catchup"].read_text().split("\n")[0:1] or [""])[0] if paths["catchup"].is_file() else ""
        m = re.match(r"^Caught up:\s*(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})\s*$", first)
        since = (m and stamp(m.group(1), m.group(2))) or at - dt.timedelta(hours=24)
    out = [f"Gathered: {at:%Y-%m-%d %H:%M} · since {since:%Y-%m-%d %H:%M}", ""]
    data = parse(text)
    if unread:
        out += [unread, "", "## Resume notes, newest first", NOT_READ]
        for k in RISK_PARTS:
            out += [RISK_TITLES[k].format(windows=""), NOT_READ]
        out += [WAITING_TITLE, NOT_READ, CLOSED_TITLE, NOT_READ]
        data = parse("")
    else:
        notes = sorted(items(data["topics"], "Resume"), key=lambda pi: pi[1].get("when", ""), reverse=True)
        out += resume_notes(notes, "## Resume notes, newest first")
        day_now = date(os.environ.get("COS_TODAY", "")) or at.date()
        out += at_risk(data["topics"], day_now)
        out += waiting_for_topic([p for p in data["topics"] if p["unplaced"]], day_now, always=True)
        out += closed(data["topics"], paths["progress"].read_text() if paths["progress"].is_file() else "", always=True)
    if head:
        return "\n".join(out) + "\n"
    out.append(f"\n## Progress list since {since:%Y-%m-%d}")
    prog = paths["progress"]
    if not prog.is_file():
        out.append(f"- The progress list is missing ({home(prog)}).")
    else:
        got = [l for l in prog.read_text().split("\n")
               if (m := re.match(r"^- (\d{4}-\d{2}-\d{2}) · ", l)) and (d := date(m.group(1))) and d >= since.date()]
        out += got or ["- None."]
    out.append(f"\n## Task records changed since {since:%Y-%m-%d %H:%M}")
    sessions = items(data["topics"], "Session") + [(p, i) for p in data["topics"] if p["unplaced"]
                                                  for i in p["items"] if i["kind"] == "Session"]
    seen, rows = set(), []
    for p, i in sessions:
        name = (i["text"].split() or [""])[0].strip("`*,.;()")
        if not i["record"] or not name or name in seen:
            continue
        seen.add(name)
        path = Path(i["record"]).expanduser()
        file = path / "CLAUDE.local.md" if path.is_dir() else path
        try:
            if not file.is_file() or dt.datetime.fromtimestamp(file.stat().st_mtime) <= since:
                continue
            digest = record(path)
        except (OSError, UnicodeDecodeError):
            continue
        rows += [f"### {name} · {p['name']}", digest[:1200].rstrip()]
    out += rows or ["- None."]
    out.append(f"\n## The user's own words since {since:%Y-%m-%d %H:%M}")
    blocks = own_words(Path(os.environ.get("COS_TRANSCRIPTS") or "~/.claude/projects").expanduser(), since)
    if not blocks:
        out.append("- None.")
    else:
        out += own_words_part(blocks, since, at)
    return "\n".join(out) + "\n"


def workdays(today: dt.date, due: dt.date) -> int:
    """The Mon-Fri dates after `today` up to and including `due`; 0 when due is today or past."""
    if due <= today:
        return 0
    n = (due - today).days
    full, rest = divmod(n, 7)
    return full * 5 + sum(1 for k in range(1, rest + 1) if (today + dt.timedelta(days=full * 7 + k)).weekday() < 5)


def risk_window(notes: "list | None" = None) -> dict:
    """Working days of warning per hardness: $COS_RISK_WINDOW (`hard=5,firm=3` or `hard 5, firm 3`),
    else hard 5, firm 3. A value that is not a positive whole number, or an unknown key, keeps the
    default and adds a warning line to `notes`."""
    out = {"hard": 5, "firm": 3}
    for part in os.environ.get("COS_RISK_WINDOW", "").split(","):
        toks = [t for t in re.split(r"[=\s]+", part.strip()) if t]
        for k in range(0, len(toks), 2):
            name, val = toks[k].lower(), toks[k + 1] if k + 1 < len(toks) else ""
            if name not in out:
                if notes is not None:
                    notes.append(f'- Note: COS_RISK_WINDOW "{val}" not read for {toks[k]}; using the defaults '
                                 f"(hard {out['hard']}, firm {out['firm']}).")
            elif val.isascii() and val.isdigit() and int(val) > 0:
                out[name] = int(val)
            elif notes is not None:
                notes.append(f'- Note: COS_RISK_WINDOW "{val}" not read for {name}; using {out[name]}.')
    return out


RISK_PARTS = ("urgent_important", "urgent_not_important", "important_not_urgent", "neither", "soft_passed",
              "untagged")
RISK_TITLES = {
    "urgent_important": "\n## Urgent and important (reaches the user{windows})",
    "urgent_not_important": "\n## Urgent, not important (low priority: chores to hand off)",
    "important_not_urgent": "\n## Important, not urgent (high priority, with time to spare)",
    "neither": "\n## Not urgent, not important (low priority: propose dropping)",
    "soft_passed": "\n## Soft dates passed (done, moved or dropped?)",
    "untagged": "\n## Untagged (propose how hard and, for a Due line, who set it; never a priority)",
}
RISK_RANK = {"high": 0, None: 1, "low": 2}


def classify(topics: list, today: dt.date, full: bool = False) -> tuple:
    """The quadrants' rows: (parts, notes, window), each part a list of (sort key, row, topic, item).
    `full` leaves each line's text unclipped. The Eisenhower/Covey quadrants of the Due and Owed to lines of the topics the brief reads
    (Someday and set-aside topics left out; the lines of a task waiting for a topic counted, its
    name marked `(no topic)`, since a date or a reply owed is no less urgent for lacking a topic). Urgent: a hard or firm Due line past due or within its
    window of working days ($COS_RISK_WINDOW), or a hard or firm Owed to line; a Due line with no
    hardness tag counts as firm, an Owed one as soft, and a high priority lifts soft to firm. Important:
    the user's own priority, never judged here. A soft Due line passed is asked about, not counted
    as urgent. Untagged lines are listed so their hardness and setter can be proposed."""
    cut = (lambda t, n: re.sub(r"\s+", " ", t.replace("**", "")).strip()) if full else clip
    notes = []
    window = risk_window(notes)
    parts = {k: [] for k in RISK_PARTS}
    for kind in ("Due", "Owed to"):
        for p, i in [(p, i) for p in topics if not p["aside"] or p["unplaced"] for i in p["items"] if i["kind"] == kind]:
            d, prio = i["date"], i["priority"]
            name = p["name"] + (" (no topic)" if p["unplaced"] else "")
            if kind == "Due" and d is None:
                continue
            eff = base = i["hard"] or ("firm" if kind == "Due" else "soft")
            if eff == "soft" and prio == "high":
                eff = "firm"
            lift = ["counted as firm (high)"] if eff != base else []
            left = workdays(today, d) if d else 0
            late = bool(d and d < today)
            if kind == "Due":
                if eff == "soft" and not late:
                    urgent = False
                elif eff == "soft":
                    urgent = None  # a soft date passed
                else:
                    urgent = late or left <= window[eff]
                when = ("past due" if late else "today" if d == today else "this weekend" if left == 0
                        else "tomorrow" if d == today + dt.timedelta(days=1)
                        else f"in {left} working day{'s' if left != 1 else ''}")
                tag = [base if i["hard"] else f"{base}, untagged"] + lift + [
                    i["setter"] or "setter unknown", prio or "priority unmarked"]
                row = f"- {name} · Due {day(d)} ({when}) [{', '.join(tag)}]: {cut(i['text'], 90)} ({span(i)})"
            else:
                urgent = eff in ("hard", "firm")
                tag = [i["hard"] or "soft, untagged"] + lift + [prio or "priority unmarked"]
                who = " " + i["who"] if i["who"] else ""
                row = f"- {name} · Owed to{who} [{', '.join(tag)}]: {cut(i['text'], 120)} ({span(i)})"
            key = (RISK_RANK[prio], d or dt.date.max, p["name"], i["line"])
            if urgent is None:
                parts["soft_passed"].append((key, row, p, i))
            elif urgent:
                parts["urgent_not_important" if prio == "low" else "urgent_important"].append((key, row, p, i))
            elif prio == "high":
                parts["important_not_urgent"].append((key, row, p, i))
            elif prio == "low":
                parts["neither"].append((key, row, p, i))
            if not i["hard"]:
                parts["untagged"].append((key, row, p, i))
    return parts, notes, window


def at_risk(topics: list, today: dt.date) -> list:
    """The quadrants as the `gather` and brief parts: a heading and the rows of each (see classify)."""
    parts, notes, window = classify(topics, today)
    out = []
    for k in RISK_PARTS:
        out.append(RISK_TITLES[k].format(windows=f"; windows: hard {window['hard']}, firm {window['firm']} "
                                                 "working days" if k == "urgent_important" else ""))
        if k == "urgent_important":
            out += notes
        out += [x[1] for x in sorted(parts[k], key=lambda x: x[0])] or ["- None."]
    return out


HEX16 = r"[0-9a-f]{16}"
# `Gmail <id>`, `Gmail: <id>`, `Gmail thread <id>`, and the ids listed after it (`Gmail <a>, <b> and <c>`)
GMAIL = re.compile(rf"\bGmail(?:\s+(?:thread|message))?:?\s+({HEX16}(?:\s*(?:,|and)\s*{HEX16})*)\b")
SLACK_ID = re.compile(r"\b(C(?=[0-9A-Z]*[0-9])[0-9A-Z]{8,11})\b")  # a channel id holds at least one digit
SLACK_NAME = re.compile(r"(?<![\w&/#])#(?=[a-z0-9_-]*[a-z])([a-z0-9][a-z0-9_-]+)")  # a letter in it: `PR #13` is no channel
SLACK_URL = re.compile(r"https?://[\w.-]*slack\.com/[^\s)>\]\"']*")


def threads_named(text: str) -> list:
    """The mail and Slack threads a board line names, in the order they appear, once each: Gmail ids
    (each 16-hex id after `Gmail`, `Gmail:` or `Gmail thread`), Slack channel ids, `#channel-name`s
    (a `#` followed by digits alone is a PR or an issue) and slack.com URLs."""
    found = []
    for m in sorted([(m.start(1) + k.start(), "Gmail " + k.group()) for m in GMAIL.finditer(text)
                     for k in re.finditer(HEX16, m.group(1))]
                    + [(m.start(), m.group(1)) for m in SLACK_ID.finditer(text)]
                    + [(m.start(), "#" + m.group(1)) for m in SLACK_NAME.finditer(text)]
                    + [(m.start(), m.group().rstrip(".,;:")) for m in SLACK_URL.finditer(text)]):
        if m[1] not in found:
            found.append(m[1])
    return found


def urgent(text: str, today: dt.date, unread: "str | None" = None) -> str:
    """Each line of the urgent and important quadrant (the one `gather` prints), whole, with its topic and
    line number, and under it the mail and Slack threads it names: hisho's start check reads these.
    Reads only; writes nothing."""
    window = risk_window([])
    title = RISK_TITLES["urgent_important"].format(windows="").strip()
    head = (f"Urgent and important as of {today.isoformat()} · windows: hard {window['hard']}, "
            f"firm {window['firm']} working days")
    if unread:
        return "\n".join([unread, "", head, "", title, NOT_READ]) + "\n"
    rows = text.split("\n")
    parts, notes, window = classify(parse(text)["topics"], today, full=True)
    out = [f"Urgent and important as of {today.isoformat()} · windows: hard {window['hard']}, "
           f"firm {window['firm']} working days", ""] + notes + [title]
    got = sorted(parts["urgent_important"], key=lambda x: x[0])
    for _, row, p, i in got:
        named = threads_named("\n".join(rows[i["line"] - 1:i["end"]]))
        out += [row, "  threads: " + ("; ".join(named) if named else "none named")]
    return "\n".join(out + ([] if got else ["- None."])) + "\n"


def checks(checked: dict, at: dt.datetime) -> list:
    """Each staff persona's last check, with its age, fresh or stale against its freshness lifetime."""
    life = freshness()
    rows = []
    for persona in STAFF:
        c = checked.get(persona)
        hours = life.get(persona, FRESH_BY_PERSONA.get(persona, FRESH_HOURS))
        if c is None or c["when"] is None:
            rows.append(f"- {persona}: no check yet: stale; ask {persona} for one")
            continue
        age = (at - c["when"]).total_seconds() / 3600
        state = "fresh" if 0 <= age <= hours else "stale"
        rows.append(f"- {persona}: {c['when']:%Y-%m-%d %H:%M}, {age:.0f} h ago, {state} (lifetime {hours:g} h)"
                    + (f" · {c['sources']}" if c["sources"] else "") + f" (L{c['line']})"
                    + ("" if state == "fresh" else f": ask {persona} for a check"))
    return ["\n## Staff checks (a stale one is asked for only when the user asks for status)"] + rows


def closed(topics: list, progress: str, always: bool = False) -> list:
    """The tasks fukukan closed and holds until their result is recorded, split by whether the
    progress list has a line `- <date> · <topic> · Result: <name>…` dated on or after the close.
    Only shoki writes that kind, and a task session's own lines carry no kind, so no other line counts."""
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
    if rows["wait"] or always:
        out += [CLOSED_TITLE] + (rows["wait"] or ["- None."])
    if rows["done"]:
        out += ["\n## Closed tasks whose result is recorded (fukukan finishes each wrap-up)"] + rows["done"]
    return out


def overhead_topic(p: dict) -> bool:
    """A topic whose Serves line says it serves no goal: `Serves: overhead (area)`."""
    return p["serves"] is not None and p["serves"]["goal"].lower() == "overhead"


def overhead(waits: list, today: dt.date) -> list:
    """How many of the actions waiting on the user are overhead (marked, or in an overhead topic),
    and how long the oldest has waited, in one line when the user asks for status. Nothing when there are none."""
    marked = [(p, i) for p, i in waits if i["overhead"] or overhead_topic(p)]
    if not marked:
        return []
    dated = [i["since"] for _, i in marked if i["since"]]
    oldest = min(dated) if dated else None
    undated = len(marked) - len(dated)
    return ["\n## Overhead waiting on the user (hisho gives this in one line when the user asks for status: hisho's references/deadlines.md, Overhead)",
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
    return ["\n## Topics that don't yet say what they serve (ask the user a few at a time, none "
            "is a ranked action: references/board.md, Serves and Outcome)"] + rows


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
STAFF = ("fukukan", "hisho", "shoki")  # the personas that read live sources and stamp a `Checked` line
FRESH_HOURS = 6  # a check's default freshness lifetime (RFC 9111's term), per persona
FRESH_BY_PERSONA = {"shoki": 192}  # shoki sweeps weekly, so its check stays fresh through the week to the next Friday run
# Who may write each kind of board line (references/board.md, Who writes each line).
OWNER = {
    "Parked": "sanbo", "Serves": "sanbo", "Outcome": "sanbo", "State": "sanbo", "Resume": "sanbo",
    "Decide": "sanbo", "Due": "hisho", "Owed to": "hisho", "Waiting on": "hisho",
    "Where": "fukukan", "Session": "fukukan", "You": "fukukan", "Run": "fukukan",
}
# Who may write each kind of progress-list line now.
LOG_OWNER = {
    "Decided": "sanbo", "Settled": "sanbo",
    "Met": "hisho", "Moved": "hisho", "Sent": "hisho", "Arrived": "hisho",
    "Result": "shoki",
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
    """The record's three files, the mail rules file, the work log (shoki's, written by its worklog.py), the catch-up note and its one lock, from the board's path."""
    board = Path(board or SOURCE).expanduser()
    near = board.parent
    return {"board": board,
            "progress": Path(os.environ.get("COS_PROGRESS") or near / "progress.md").expanduser(),
            "parked": Path(os.environ.get("COS_PARKED") or near / "parked.md").expanduser(),
            "rules": Path(os.environ.get("COS_MAIL_RULES") or near / "mail-rules.md").expanduser(),
            "worklog": Path(os.environ.get("COS_WORKLOG") or near / "work-log.md").expanduser(),
            "catchup": Path(os.environ.get("COS_CATCHUP") or near / "catch-up.md").expanduser(),
            "lock": near / ".record.lock"}


def freshness() -> dict:
    """Each persona's freshness lifetime in hours: $COS_FRESH (`fukukan=3,hisho=12`), else 6 (192 for shoki)."""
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


# A leftover `Touch <date>: …` line: the touch list was retired in sanbo 4.0.0. Sanbo may remove one,
# and nothing may write one.
RETIRED = re.compile(r"^Touch\b")


def kind_of(line: str) -> "str | None":
    """The kind of a top-level board line: an item's kind, `Parked`, `Checked <persona>`, or None."""
    if PARKED.match(line):
        return "Parked"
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
    if kind_of(lines[n]) is None and not RETIRED.match(lines[n]):
        raise Refused(f"the anchor is on L{n + 1}, which is not a line the writer changes: {clip(lines[n], 80)!r}")
    return n, item_end(lines, n)


def priority_of(line: str) -> "tuple | None":
    """The priority words (high or low, any case) in any parenthetical before the colon of a Due or
    Owed to line, else None: a malformed group carries a priority as well as a clean one."""
    m = ITEM.match(line)
    if not m or m.group(1) not in ("Due", "Owed to"):
        return None
    found = tuple(w.lower() for g in TAGS.finditer(m.group(2)) for w in PRIO_WORD.findall(g.group(1)))
    return found or None


def guard_priority(writer: Writer, old: "str | None", new: str) -> None:
    """A priority is the user's own word: a new line whose priority differs from the old line's
    (an added line has none to differ from) is refused unless the write cites the user."""
    if priority_of(new) != (priority_of(old) if old is not None else None) and not writer.word:
        raise Refused("a priority is the user's own word: write it with --word \"<their words>\"")


def check_new(new: str) -> list:
    """The new line, and any indented lines under it, checked for the board's format."""
    rows = new.rstrip("\n").split("\n")
    if not rows[0].startswith("- ") and not PARKED.match(rows[0]):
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
        guard_priority(writer, None, rows[0])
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
        if RETIRED.match(lines[a]):
            if op == "set" or (writer.persona != "sanbo" and not writer.word):
                raise Refused("a leftover `Touch` line (the touch list was retired in sanbo 4.0.0) can only be removed, by sanbo")
        else:
            writer.may(kind_of(lines[a]), lines[a])
        if op == "set":
            rows = check_new(args.line)
            rows[0] = cite(rows[0], writer.word)
            check_new("\n".join(rows))
            writer.may(kind_of(rows[0]), rows[0])
            guard_priority(writer, lines[a], rows[0])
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
            raise Refused("moving a topic is sanbo's (the pass in the catch-up, or placing a task)")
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
        if len(rows) != 1 or kind != "Parked":
            raise Refused("`top` sets the one `Parked:` line above the first topic")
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
    """Set the one line of a kind that sits above the first topic (`Parked:`, `Checked
    <persona>`): rewrite it, or add it after the others there."""
    first = next((n for n, l in enumerate(lines) if not fence[n] and H2.match(l)), len(lines))
    at = [n for n in range(first) if not fence[n] and kind_of(lines[n]) == kind]
    if len(at) > 1:
        raise Refused(f"{len(at)} `{kind}` lines above the first topic; there is one")
    if at:
        lines[at[0]] = line
        return lines
    last = max([n for n in range(first) if not fence[n] and kind_of(lines[n]) == "Parked"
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
    if op == "unlog":
        if not writer.word:
            raise Refused("removing a progress-list line needs the user's word: --word \"<their words>\"")
        path = paths["progress"]
        lines = path.read_text().split("\n") if path.is_file() else []
        at = [n for n, l in enumerate(lines) if l.startswith("- ") and text in l]
        if len(at) != 1 or sum(l.count(text) for l in lines if l.startswith("- ")) != 1:
            raise Refused(f"the anchor {clip(text, 60)!r} occurs {len(at)} times in the progress list's lines; it must occur once")
        gone = lines.pop(at[0])
        commit(path, "\n".join(lines))
        return f"{home(path)}: removed {clip(gone, 140)}"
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
        if (args.kind or "").lower() == "closed":
            raise Refused("`Closed` is retired: a project's closing is a work-log entry now (the shoki skill, "
                          "references/closing.md)")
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


RULES_HEAD = ("# Mail rules\n\nhisho applies only these rules to the inbox, and each was set on the user's word "
              "(the hisho skill's references/mail.md, Triage).\n\n")
# A rule's action, the part before its first colon, is one of three forms; what follows the colon says
# which mail, and may name anything (`archive: mail from no-reply@example.org`).
RULE_FORM = re.compile(r"(?:label\s+(?P<name>[^:]+?)(?:\s+and\s+archive)?|archive)\s*:\s*\S", re.I)
RULE_FORMS = "`label <name>: <which mail>`, `label <name> and archive: <which mail>` or `archive: <which mail>`"
SYSTEM_LABELS = {"trash", "spam", "bin", "junk"}  # applying Gmail's TRASH or SPAM label trashes or marks spam


def write_rules(paths: dict, writer: Writer, op: str, args: argparse.Namespace) -> str:
    """Add or remove one mail rule, a dated line in the rules file. Only on the user's word, from any writer."""
    if not writer.word:
        raise Refused("a mail rule is the user's own word: write it with --word \"<their words>\"")
    text = args.text.strip()
    if "\n" in text or not text:
        raise Refused("one line of text")
    path = paths["rules"]
    lines = path.read_text().split("\n") if path.is_file() else []
    if op == "rule":
        form = RULE_FORM.match(text.strip())
        name = (form.group("name") or "").strip().lower() if form else ""
        if not form or name in SYSTEM_LABELS:
            raise Refused(f"a mail rule only labels or archives, and reads {RULE_FORMS}, with no system label "
                          "such as Trash or Spam (hisho's references/mail.md, Triage)")
        line = cite(f"- {today().isoformat()} · {text}", writer.word)
        if len(line) > CAP:
            raise Refused(f"a rule line holds at most {CAP} characters; this one has {len(line)}")
        if not lines:
            lines = RULES_HEAD.rstrip("\n").split("\n") + [""]
        while len(lines) > 4 and not lines[-1].strip():
            lines.pop()
        lines += [line, ""]
        done = f"{home(path)}: {clip(line, 140)}"
    else:
        at = [n for n, l in enumerate(lines) if l.startswith("- ") and text in l]
        times = max(len(at), "\n".join(lines).count(text))
        if len(at) != 1 or times != 1:
            raise Refused(f"the anchor {clip(text, 60)!r} occurs {times} times in the mail rules; "
                          "it must occur once, in one rule line")
        done = f"{home(path)}: removed {clip(lines.pop(at[0]), 140)}"
    commit(path, "\n".join(lines))
    return done


def rules(path: Path) -> str:
    """The mail rules with their line numbers, or `- None.`. Reads only."""
    got = [f"L{n}: {l[2:]}" for n, l in enumerate(path.read_text().split("\n"), 1) if l.startswith("- ")] \
        if path.is_file() else []
    return "\n".join(["## Mail rules (hisho applies only these)"] + (got or ["- None."])) + "\n"


def write(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="projects.py write", description=(
        "Change the record. Each write locks the record, checks its anchor occurs once and that its writer "
        "owns the kind of line, keeps a backup, and replaces the file whole. A LINE of `-` is read from stdin."))
    ap.add_argument("--as", dest="persona", default="", help="the persona writing: " + ", ".join(PERSONAS))
    ap.add_argument("--task", default="", help="the session writing its own line, by its name: a task session's Session line, "
                    "or any session's progress line")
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
    o = ops.add_parser("top", help="set the `Parked:` line above the first topic (sanbo)")
    o.add_argument("line")
    o = ops.add_parser("check", help="stamp this persona's Checked line with the time and the sources read")
    o.add_argument("sources")
    o = ops.add_parser("log", help="add a line to the progress list")
    o.add_argument("topic"); o.add_argument("text"); o.add_argument("--kind", default="")
    o = ops.add_parser("unlog", help="remove the one progress-list line holding TEXT, on the user's word only (--word)")
    o.add_argument("text")
    o = ops.add_parser("park", help="add a line to the parked list (sanbo)")
    o.add_argument("text")
    o = ops.add_parser("unpark", help="remove the one parked-list line holding TEXT (sanbo)")
    o.add_argument("text")
    o = ops.add_parser("rule", help="add a mail rule, on the user's word only (--word): it may only label or archive")
    o.add_argument("text")
    o = ops.add_parser("unrule", help="remove the one mail rule holding TEXT, on the user's word only (--word)")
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
            if args.op in ("rule", "unrule"):
                done = write_rules(paths, writer, args.op, args)
            elif args.op in ("log", "unlog", "park", "unpark"):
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
    if argv[:1] == ["gather"]:
        since, rest = None, argv[1:]
        head = "--head" in rest
        rest = [a for a in rest if a != "--head"]
        if rest[:1] == ["--since"]:
            m = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})$", (rest[1:2] or [""])[0].strip())
            since = m and stamp(m.group(1), m.group(2))
        if (rest and (rest[:1] != ["--since"] or len(rest) != 2)) or (rest[:1] == ["--since"] and not since):
            print('usage: projects.py gather [--since "YYYY-MM-DD HH:MM"] [--head]', file=sys.stderr)
            return 2
        board = SOURCE if SOURCE.is_file() or not (SOURCE.parent / OLD).is_file() else SOURCE.parent / OLD
        unread = unmoved(SOURCE) or (None if board.is_file() else f"No board was read at {home(SOURCE)}.")
        sys.stdout.write(gather(SOURCE, board.read_text() if board.is_file() and not unread else "", since,
                                head=head, unread=unread))
        return 1 if unread else 0
    if argv[:1] == ["rules"]:
        if len(argv) != 1:
            print("usage: projects.py rules", file=sys.stderr)
            return 2
        sys.stdout.write(rules(record_paths(SOURCE)["rules"]))
        return 0
    if argv[:1] == ["urgent"]:
        if len(argv) != 1:
            print("usage: projects.py urgent", file=sys.stderr)
            return 2
        board = SOURCE if SOURCE.is_file() or not (SOURCE.parent / OLD).is_file() else SOURCE.parent / OLD
        unread = unmoved(SOURCE) or (None if board.is_file() else f"No board was read at {home(SOURCE)}.")
        sys.stdout.write(urgent(board.read_text() if board.is_file() and not unread else "", today(), unread))
        return 1 if unread else 0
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
