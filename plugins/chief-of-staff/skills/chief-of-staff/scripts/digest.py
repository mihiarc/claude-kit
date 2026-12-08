#!/usr/bin/env python3
"""Print a short digest of the chief-of-staff questions file for a session's start pass.

The session reads this instead of whole sections. It holds, per project, the Status, Now and Next
lines; the open questions with their rank; item titles by work type; Waiting on others and
Someday; the PR table and the commands; what closed in the last week; and the live sessions.
Each entry carries its line numbers, so the session reads only the lines it needs
(`sed -n '<a>,<b>p' <file>`). The digest stays under BUDGET bytes, and it lists every line in the
live sections (all but Done and Answered) longer than CAP characters, and every one that is due
or stale: it names today or a past day with its weekday, or was last `checked` before today.

    python3 -I digest.py [--no-sessions]        the questions file ($COS_QUESTIONS or the default)
    python3 -I digest.py record <folder|file>   a task's progress record: its task, Next, open
                                                questions, Branch and the end of Done
"""
import datetime as dt
import os
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive  # noqa: E402  the archive rule, so the digest says when a run is due
import questions  # noqa: E402  the file's parts, read the way archive.py reads them

BUDGET = 12_000  # bytes of digest: under 15 KB with room to read the records the session asks about
RECORD_BUDGET = 3_000  # bytes of a progress-record digest
UNAVAILABLE = "unavailable"  # in place of the session list when `claude agents` fails
CAP = 400  # characters in any line of a live section
LIVE_EXEMPT = ("Done", "Answered")
QUESTION = re.compile(r"(\d+)\.\s+(?:\[([^\]]+)\]\s+)?(?:([^:]+):\s+)?(.*)")
TAGGED = re.compile(r"^- \[([^\],]+)(?:,\s*done\s+(\d{4}-\d{2}-\d{2}))?\]\s+(.+)")

# Dates in a live line. A date with its weekday (`Tue Dec 8`, `Tuesday, December 8, 2026`,
# `Tue 2026-12-08`) names something due; a bare one (`sent Dec 7`) is history and isn't read.
# `checked <date>` (also `checked: Dec 3`, `checked (Dec 3)`, `checked on GitHub Dec 3`) is the
# last time the line was checked.
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_WEEKDAY = (r"\b(?P<wd>Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?:day|sday|nesday|rsday|urday|rs|r|s)?\.?,?\s+")
_DATE = (r"(?:(?P<mon>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?"
         r"|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+(?P<day>\d{1,2})(?![\d:])(?:,?\s+(?P<year>\d{4})(?!\d))?"
         r"|(?P<iy>\d{4})-(?P<im>\d{2})-(?P<iday>\d{2})(?!\d))")
DATED = re.compile(_WEEKDAY + _DATE)
CHECKED = re.compile(r"\b[Cc]hecked(?:\s+(?:on|in|via|by)(?:\s+[\w.-]+){1,4}?)?[\s:(]+(?:on\s+)?(?:" + _WEEKDAY + ")?"
                     + _DATE)
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DUE_SHOW = 30  # due or stale lines shown with their text; the rest by line number


def clip(text: str, n: int) -> str:
    """One line of at most n characters, bold marks dropped, cut at a word with an ellipsis."""
    t = re.sub(r"\s+", " ", text.replace("**", "")).strip()
    if len(t) <= n:
        return t
    cut = t[: n - 1].rsplit(" ", 1)[0]
    return (cut if len(cut) > n // 2 else t[: n - 1]) + "…"


def home(path) -> str:
    p, h = str(path), str(Path.home())
    return "~" + p[len(h):] if p == h or p.startswith(h + os.sep) else p


def shell(path) -> str:
    """A path as one shell word: a leading ~/ stays bare so the shell expands it; the rest is quoted
    when it needs to be."""
    h = home(path)
    return "~/" + shlex.quote(h[2:]) if h.startswith("~/") else shlex.quote(h)


class Section:
    def __init__(self, name: str, lines: list, start: int):
        self.name, self.start = name, start
        self.rows = list(enumerate(lines, start))  # (line number, line)
        while len(self.rows) > 1 and not self.rows[-1][1].strip():
            self.rows.pop()
        self.end = self.rows[-1][0] if self.rows else start

    def blocks(self) -> list:
        """[(heading, first line, last line, body text)] for each `### ` block outside a code fence."""
        out = []
        for (n, line), code in zip(self.rows, questions.in_fence([l for _, l in self.rows])):
            m = None if code else questions.H3.match(line)
            if m:
                out.append([m.group(1).strip(), n, n, []])
            elif out:
                out[-1][3].append(line)
                if line.strip():
                    out[-1][2] = n
        return [(h, a, b, "\n".join(body)) for h, a, b, body in out]

    def preamble(self) -> list:
        """(line number, line) before the first `### `."""
        out = []
        for (n, line), code in zip(self.rows, questions.in_fence([l for _, l in self.rows])):
            if not code and questions.H3.match(line):
                break
            out.append((n, line))
        return out

    def span(self) -> str:
        return f"L{self.start}-{self.end}" if self.start else "(no such section)"


def over_cap(secs: list) -> list:
    """(line number, section, length, line) for each line over CAP in a live section; table rows
    and fenced code don't count."""
    out = []
    for s in secs:
        if s.name in LIVE_EXEMPT:
            continue
        for (n, line), code in zip(s.rows, questions.in_fence([l for _, l in s.rows])):
            if not code and not line.lstrip().startswith("|") and len(line) > CAP:
                out.append((n, s.name, len(line), line))
    return out


def date_of(m: "re.Match", today: dt.date, past: bool = False) -> "dt.date | None":
    """The date a _DATE match names. A date with no year (or a four-digit number after it that
    isn't a year from 2000 to 2099) takes, of last, this and next year, one whose weekday matches
    the one written, and of those the nearest today: in December `Mon Jan 4` is next month, in
    January `Thu Dec 31` last month. With past (a `checked` date) it takes the latest on or
    before today."""
    g = m.groupdict()
    try:
        if g["iy"]:
            return dt.date(int(g["iy"]), int(g["im"]), int(g["iday"]))
        month, day = MONTHS.index(g["mon"][:3]) + 1, int(g["day"])
        if g["year"] and 2000 <= int(g["year"]) <= 2099:
            return dt.date(int(g["year"]), month, day)
    except ValueError:
        return None
    near = []
    for y in (today.year - 1, today.year, today.year + 1):
        try:
            near.append(dt.date(y, month, day))
        except ValueError:  # Feb 29 outside a leap year, or no such day
            pass
    if past:
        near = [d for d in near if d <= today]
        return max(near) if near else None
    wd = g.get("wd")
    same = [d for d in near if wd and WEEKDAYS[d.weekday()] == wd]
    return min(same or near, key=lambda d: abs((d - today).days)) if near else None


def short_date(d: dt.date, today: dt.date) -> str:
    return "today" if d == today else f"{d:%a %b} {d.day}" + (f", {d.year}" if d.year != today.year else "")


def due_or_stale(secs: list, today: dt.date) -> list:
    """(line number, section, reason, line) for each line outside Done and Answered that names
    today or a past day with its weekday, or whose newest `checked <date>` is before today.
    Fenced code doesn't count."""
    out = []
    for s in secs:
        if s.name in LIVE_EXEMPT:
            continue
        for (n, line), code in zip(s.rows, questions.in_fence([l for _, l in s.rows])):
            if code:
                continue
            checks = list(CHECKED.finditer(line))
            checked = [d for d in (date_of(m, today, past=True) for m in checks) if d]
            inside = lambda m: any(c.start() <= m.start() < c.end() for c in checks)  # the checked date itself
            due = [d for d in (date_of(m, today) for m in DATED.finditer(line) if not inside(m)) if d and d <= today]
            why = [f"names {short_date(max(due), today)}"] if due else []
            if checked and max(checked) < today:
                why.append(f"checked {short_date(max(checked), today).split(' ', 1)[1]}")
            if why:
                out.append((n, s.name, ", ".join(why), line))
    return out


def question_line(head: str, a: int, b: int, body: str, extra: str = "") -> str:
    m = QUESTION.match(head)
    if not m:
        return f"- {clip(head, 110)} · L{a}-{b}"
    num, tag, project, title = m.groups()
    label = " ".join(x for x in [f"[{tag}]" if tag else "", f"{project.strip()}:" if project else "", title] if x)
    return f"- {num}. {clip(label, 110)} · L{a}-{b}" + (f" · {extra}" if extra else "")


def item_line(n: int, text: str, prefix: str = "") -> str:
    c = questions.item(text)
    if not c:
        return ""
    return f"- {prefix}{clip(c['title'], 80)}" + (f" ({c['project']})" if c["project"] else "") + f" · L{n}"


ACTIVE = ("waiting on you", "blocked", "in progress")


def projects(sec: Section, detail: bool = True) -> list:
    """Per project its Status line; with detail, also the Now and Next lines of active projects
    (Waiting on you, Blocked, In progress)."""
    out = []
    for head, a, b, body in sec.blocks():
        name = re.sub(r"\s*\(.*\)\s*$", "", head).strip()
        lead, others = {}, 0
        n0 = a + 1
        for i, line in enumerate(body.split("\n")):
            m = re.match(r"^- \*\*([^*:]+):\*\*\s*(.*)", line)
            key = m.group(1).strip().lower() if m else ""
            if key in ("status", "now", "next"):
                lead[key] = (n0 + i, m.group(2))
            elif line.startswith("- "):
                others += 1
        status = clip(lead["status"][1], 100) if "status" in lead else "no Status line"
        out.append(f"- **{clip(name, 50)}** · L{a}-{b} · {status}")
        if not (detail and status.lower().startswith(ACTIVE)):
            continue
        for key in ("now", "next"):
            if key in lead:
                out.append(f"  {key.title()} (L{lead[key][0]}): {clip(lead[key][1], 140)}")
    return out


def tagged_column(sec: Section) -> list:
    out = []
    for n, line in sec.preamble():
        m = TAGGED.match(line)
        if m:
            entry = item_line(n, m.group(3), f"[{m.group(1)}] ")
            if entry:
                out.append(entry)
    return out + [question_line(h, a, b, body) for h, a, b, body in sec.blocks()]


def part(key: str, title: str, lines: list, pointer: str = "", compact: "list | None" = None) -> dict:
    """A digest part at its levels: full, then (optionally) compact, then a one-line pointer."""
    levels = ["\n".join([f"## {title}", *lines]) + "\n"]
    if compact is not None:
        levels.append("\n".join([f"## {title}", *compact]) + "\n")
    if pointer:
        levels.append(f"## {pointer}\n")
    return {"key": key, "levels": levels, "level": 0}


# To stay in the budget, the digest steps parts down in this order, each to its next level.
TRIM = ["someday", "closed", "projects", "waiting", "types", "commands", "prs", "due", "projects", "open", "sessions",
        "open", "sessions"]
OPEN_SHORT = 30  # open questions listed by title once the list itself has to shrink


def digest(source: Path, text: str, today: dt.date, agents: "list | None") -> str:
    secs = {name: Section(name, lines, start) for name, lines, start in questions.split_file(text)}
    order = list(secs.values())
    since = (today - dt.timedelta(days=questions.RECENT_DAYS)).isoformat()
    empty = Section("", [], 0)
    get = lambda name: secs.get(name, empty)
    parts = []

    # Header: size, the counters, where each section is.
    nums = re.search(r"^Next free number:.*$", text, flags=re.M)
    parts.append({"key": "head", "level": 0, "levels": ["\n".join([
        f"# Digest of {home(source)} ({len(text.splitlines()):,} lines, {len(text.encode()) / 1024:,.0f} KB), {today}",
        nums.group(0) if nums else "No 'Next free number' line.",
        "Sections: " + " · ".join(f"{s.name} {s.span()}" for s in order if s.name != "_head"),
        f"Read more with: sed -n '<first>,<last>p' {home(source)}",
    ]) + "\n"]})

    # Lines over the cap, and whether an archive run is due.
    long = over_cap(order)
    if long:
        lines = [f"- L{n} ({sec}, {ln:,} chars): {clip(line, 60)}" for n, sec, ln, line in long[:10]]
        if len(long) > 10:
            lines.append(f"- and {len(long) - 10} more")
        parts.append(part("cap", f"Over the {CAP}-character cap ({len(long)} lines)", lines))
    try:
        p = archive.plan(text, {}, today, questions.RECENT_DAYS, source.stem)
        due = p.count
    except Exception as e:  # SystemExit from a failed check, or anything unexpected: the digest goes on
        due, p = None, None
        parts.append(part("archive", "Archive check failed", [str(e)]))
    if due and (due["done"] or due["answered"]):
        env = f"COS_QUESTIONS={shell(source)} " if os.environ.get("COS_QUESTIONS") else ""
        cmd = f"{env}python3 -I {shell(Path(os.path.abspath(__file__)).with_name('archive.py'))}"
        what = (f"{archive.plural(due['done'], 'Done item')} and {archive.plural(due['answered'], 'Answered record')} "
                f"closed before {p.since}.")
        if any(source.parent.glob(f"{source.stem}.archive-*.md")):
            parts.append(part("archive", "Archive due", [f"{what} Run: {cmd} --apply"]))
        else:  # no archive beside the file yet: the user sees the first run before it writes
            parts.append(part("archive", "Archive due, first run", [
                f"{what} This is the first run for this file: run the dry run, {cmd}, show the user what "
                "it would move, and write it only on their word."]))

    # Lines that name a day now come or past, or were last checked before today: the session
    # checks each against live state before it presents anything.
    due = due_or_stale(order, today)
    if due:
        lines = [f"- L{n} ({sec}) {why}: " + clip(re.sub(r"^\s*[-*]\s+", "", line), 100)
                 for n, sec, why, line in due[:DUE_SHOW]]
        if len(due) > DUE_SHOW:
            lines.append(f"- and {len(due) - DUE_SHOW} more: " + ", ".join(f"L{n}" for n, *_ in due[DUE_SHOW:]))
        title = f"Due or stale ({len(due)}): check each against live state before presenting it"
        parts.append(part("due", title, lines, compact=[
            "Reasons and text left out to stay under the budget: " + ", ".join(f"L{n}" for n, *_ in due)]))

    # Open questions, highest rank first as the file orders them.
    sec = get("Open, by rank")
    blocks = sec.blocks()
    qs = [question_line(h, a, b, body, "Rank: " + clip(questions.field(body, "Rank"), 160)) for h, a, b, body in blocks]
    short = [question_line(clip(h, 80), a, b, body) for h, a, b, body in blocks]
    shorter = short[:OPEN_SHORT] + ([f"- and {len(short) - OPEN_SHORT} more: read them by number in {sec.span()}"]
                                    if len(short) > OPEN_SHORT else [])
    head = f"Open, by rank ({len(qs)}) {sec.span()}"
    parts.append({"key": "open", "level": 0, "levels": ["\n".join([f"## {head}", *(x or ["None."])]) + "\n"
                                                         for x in (qs, short, shorter)]})

    sec = get("Where things stand")
    parts.append(part("projects", f"Where things stand ({archive.plural(len(sec.blocks()), 'project')}) {sec.span()}", projects(sec),
                      f"Where things stand: left out to stay under the budget; read {sec.span()}", projects(sec, False)))

    sec = get("PRs ready to merge")
    rows = [clip(line, 240) for _, line in sec.rows if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|\s*$", line)]
    parts.append(part("prs", f"PRs ready to merge ({max(len(rows) - 1, 0)}) {sec.span()}", rows or ["None."],
                      f"PRs ready to merge: left out; read {sec.span()}"))

    sec = get("Commands for you to run")
    cmds = [f"- {clip(h, 110)} · L{a}-{b}" for h, a, b, _ in sec.blocks()]
    parts.append(part("commands", f"Commands for you to run ({len(cmds)}) {sec.span()}", cmds or ["None."],
                      f"Commands for you to run: left out; read {sec.span()}"))

    if agents == UNAVAILABLE:
        parts.append(part("sessions", "Live sessions: the session list failed", [
            "`claude agents --json --all` failed or timed out. Run it yourself and read only the live sessions."]))
    elif agents is not None:
        live = questions.live_sessions(agents)
        rows = [f"- {s['name']} · {s['status']} · {s['kind']} · id {s['id']} · {s['cwd']}" for s in live]
        title = f"Live sessions ({len(live)} of {len(agents)}; finished and stopped ones left out)"
        names = [f"{s['name']} ({s['status']})" for s in live]
        compact = [" · ".join(names[i:i + 6]) for i in range(0, min(len(names), 60), 6)]
        compact += [f"and {len(names) - 60} more"] if len(names) > 60 else []
        parts.append(part("sessions", title, rows or ["None."],
                          f"{title}: left out to stay under the budget; list them with `claude agents --json --all`",
                          compact or ["None."]))

    sec = get("By work type")
    lines, counts = [], []
    for head, a, b, body in sec.blocks():
        items = [item_line(a + 1 + i, m.group(1))
                 for i, l in enumerate(body.split("\n")) for m in [re.match(r"^- (.+)", l)] if m]
        items = [x for x in items if x]
        lines.append(f"### {questions.type_label(head)} ({len(items)}) L{a}-{b}")
        lines += items
        counts.append(f"{questions.type_label(head)} {len(items)} L{a}-{b}")
    parts.append(part("types", f"By work type {sec.span()}", lines, f"By work type: left out; read {sec.span()}",
                      ["Titles left out to stay under the budget. " + " · ".join(counts)]))

    sec = get("Waiting on others")
    lines = tagged_column(sec)
    parts.append(part("waiting", f"Waiting on others ({len(lines)}) {sec.span()}", lines or ["None."],
                      f"Waiting on others: left out; read {sec.span()}"))

    closed = []
    for n, line in get("Done").preamble():
        m = TAGGED.match(line)
        if m and (m.group(2) or "") >= since:
            closed.append((m.group(2), item_line(n, m.group(3), f"{m.group(2)} done: ")))
    for h, a, b, body in get("Answered").blocks():
        day = questions.closed_on(body)
        if day >= since:
            closed.append((day, question_line(h, a, b, body).replace("- ", f"- {day} answered: ", 1)))
    closed.sort(key=lambda x: x[0], reverse=True)
    lines = [x for _, x in closed[:12] if x] + ([f"- and {len(closed) - 12} more"] if len(closed) > 12 else [])
    parts.append(part("closed", f"Closed since {since} ({len(closed)})", lines or ["None."],
                      f"Closed since {since}: left out; read Done {get('Done').span()} and Answered {get('Answered').span()}"))

    sec = get("Someday")
    lines = tagged_column(sec)
    parts.append(part("someday", f"Someday ({len(lines)}) {sec.span()}", lines or ["None."],
                      f"Someday: left out; read {sec.span()}"))

    return fit(parts, BUDGET)


def fit(parts: list, budget: int, trim: list = TRIM) -> str:
    """Join the parts, stepping them down in `trim` order until the whole is under budget, then
    stepping back up, most important first, every part that still fits; as a last resort, cut the
    text at the budget."""
    parts = [dict(p) for p in parts]
    text = lambda: "\n".join(p["levels"][p["level"]] for p in parts)
    steps = []
    for key in trim:
        if len(text().encode()) < budget:
            break
        for i, p in enumerate(parts):
            if p["key"] == key and p["level"] < len(p["levels"]) - 1:
                p["level"] += 1
                steps.append(i)
    for i in reversed(steps):
        if parts[i]["level"] == 0:
            continue
        parts[i]["level"] -= 1
        if len(text().encode()) >= budget:
            parts[i]["level"] += 1
    out = text()
    if len(out.encode()) >= budget:
        note = ("\n[Digest cut at the budget: the parts below this point are left out. The header gives every "
                "section's lines; `claude agents --json --all` lists the sessions.]\n")
        out = out.encode()[: budget - len(note.encode())].decode(errors="ignore").rsplit("\n", 1)[0] + note
    return out


def record(path: Path) -> str:
    """A progress record cut to what a check needs: the task, Next, open questions, Branch and the
    last 5 lines of Done, with the line numbers of everything else."""
    path = path / "CLAUDE.local.md" if path.is_dir() else path
    text = path.read_text()
    secs = [Section(n, l, s) for n, l, s in questions.split_file(text)]
    prog = [s for s in secs if s.name.lower().startswith("progress")]
    if not prog:
        return f"No `## Progress` section in {home(path)}.\n"
    s = prog[0]
    out = [f"# Progress record: {home(path)}, {s.span()} of {len(text.splitlines())} lines"
           + (f" (and {len(prog) - 1} more Progress sections)" if len(prog) > 1 else "")]
    task = " ".join(l.strip() for _, l in s.preamble()[1:] if l.strip())
    if task:
        out.append(clip(task, 400))
    rest = []
    for head, a, b, body in s.blocks():
        key = head.lower()
        lines = [l for l in body.split("\n") if l.strip()]
        if re.match(r"done\b(?! when)", key):
            out += [f"### {head} (last {min(5, len(lines))} of {len(lines)} lines) L{a}-{b}",
                    *([clip(l, 300) for l in lines[-5:]] or ["(empty)"])]
        elif re.match(r"(next|branch|(open )?questions?)\b", key):
            shown = [clip(l, 300) for l in lines[:12]] + ([f"… {len(lines) - 12} more lines"] if len(lines) > 12 else [])
            out += [f"### {head} L{a}-{b}", *(shown or ["(empty)"])]
        else:
            rest.append(f"{head} L{a}-{b}")
    if rest:
        out.append("Other sections: " + " · ".join(rest))
    return fit([{"key": "record", "levels": ["\n".join(out) + "\n"], "level": 0}], RECORD_BUDGET, [])


def main(argv: list) -> int:
    if argv[:1] == ["record"]:
        if len(argv) != 2:
            print("usage: digest.py record <folder|file>", file=sys.stderr)
            return 2
        path = Path(argv[1]).expanduser()
        if not (path / "CLAUDE.local.md" if path.is_dir() else path).is_file():
            print(f"No progress record at {home(path)}: no such file, or a folder without CLAUDE.local.md.", file=sys.stderr)
            return 1
        sys.stdout.write(record(path))
        return 0
    agents = None if "--no-sessions" in argv else questions.agent_list()
    if agents is None and "--no-sessions" not in argv:
        agents = UNAVAILABLE
    sys.stdout.write(digest(questions.SOURCE, questions.SOURCE.read_text(), dt.date.today(), agents))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
