#!/usr/bin/env python3
"""Read the chief-of-staff project list for the session's start pass. Nothing here writes a file.

The project list is the session's working state, not a page for the user: per project, its dated
deadlines, where the work lives, the session on it and what waits on the user. Its format is in
`references/project-list.md`. This script prints the parts of the brief that come from the list
and from the running sessions, with line numbers, so the session reads only the lines it needs;
the rest of the brief comes from live sources (the calendar, GitHub, mail, Slack).

    python3 -I projects.py [brief] [--days N] [--no-sessions]  what the list and the sessions say
    python3 -I projects.py calendar     each deadline as the all-day event it should have, as JSON
    python3 -I projects.py record <folder|file>   a task's progress record: its task, Next, open
                                                  questions, Branch and the end of Done

The list is $COS_PROJECTS, or ~/.claude/chief-of-staff/projects.md. $COS_TODAY (YYYY-MM-DD) pins
today, for checks.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SOURCE = Path(os.environ.get("COS_PROJECTS", "~/.claude/chief-of-staff/projects.md")).expanduser()
DAYS = 7  # the brief's window: today and the six days after it
CAP = 400  # characters in any line of the list
RECORD_BUDGET = 3_000  # bytes of a progress-record digest
EVENT = "Due: {project} – {what}"  # the title of a deadline's all-day event

H1, H2, H3 = re.compile(r"^# (.+)"), re.compile(r"^## (.+)"), re.compile(r"^### (.+)")
FENCE = re.compile(r"^\s*(```|~~~)")
ITEM = re.compile(r"^- (?:\*\*)?(Where|Session|Due|You|Decide|Run|Waiting on)\b([^:]*?)(?:\*\*)?:\s*(.*)$")
ISO = re.compile(r"(\d{4}-\d{2}-\d{2})")
CHECK = re.compile(r"\bcheck(?:\s+back)?(?:\s+on)?\s+(\d{4}-\d{2}-\d{2})")
SET_ASIDE = ("someday", "set aside", "parked")  # a `# ` heading holding projects off the brief
ON_CAL = re.compile(r"\s*\[cal\]\s*$")  # a Due line whose event is on the deadline calendar ends `[cal]`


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
    """The list as {projects: [...], over_cap: [(n, len)], unread: [(n, line)]}.

    A project is a `## ` heading. Its items are top-level `- ` lines that start with a known kind
    (Where, Session, Due, You, Decide, Run, Waiting on); an indented line belongs to the item above
    it. A project under a `# ` heading named Someday (or set aside, parked) stays off the brief."""
    lines = text.split("\n")
    projects, over, unread = [], [], []
    cur, item, aside = None, None, False
    for n, (line, code) in enumerate(zip(lines, in_fence(lines)), 1):
        if not code and len(line) > CAP:
            over.append((n, len(line)))
        if code:
            continue
        if H1.match(line):
            aside = any(w in H1.match(line).group(1).lower() for w in SET_ASIDE)
            cur = item = None
            continue
        m = H2.match(line)
        if m:
            name = m.group(1).strip()
            cur = {"name": name, "line": n, "end": n, "aside": aside, "items": []}
            projects.append(cur)
            item = None
            continue
        if cur is None:
            continue
        if line.strip():
            cur["end"] = n
        if H3.match(line):
            item = None
            continue
        m = ITEM.match(line)
        if m:
            kind, extra, rest = m.group(1), m.group(2).strip(), m.group(3).lstrip("* ").strip()
            on_cal = bool(ON_CAL.search(rest))
            rest = ON_CAL.sub("", rest)
            item = {"kind": kind, "line": n, "end": n, "text": rest, "who": "", "date": None, "cal": on_cal}
            if kind == "Due":
                d = ISO.search(extra) or ISO.match(rest)
                item["date"] = date(d.group(1)) if d else None
                if not extra and d:  # `- Due: 2026-12-10, the draft`
                    item["text"] = rest[d.end():].lstrip(" ,:–-")
                if item["date"] is None:
                    unread.append((n, line))
            elif kind == "Waiting on":
                item["who"] = extra
                c = CHECK.search(rest)
                item["date"] = date(c.group(1)) if c else None
            cur["items"].append(item)
        elif line[:1] in (" ", "\t") and item is not None and line.strip():
            item["end"] = n
        elif line.startswith("- "):
            item = None
            unread.append((n, line))
    return {"projects": projects, "over_cap": over, "unread": unread}


def items(projects: list, kind: str) -> list:
    return [(p, i) for p in projects if not p["aside"] for i in p["items"] if i["kind"] == kind]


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


def brief(source: Path, text: str, today: dt.date, agents, days: int = DAYS) -> str:
    """What the list and the sessions say, for the session to merge with the live sources."""
    data = parse(text)
    projects = data["projects"]
    active = [p for p in projects if not p["aside"]]
    end = today + dt.timedelta(days=days - 1)
    out = [f"Project list: {home(source)}, {len(active)} active and {len(projects) - len(active)} set aside, "
           f"{len(text.splitlines())} lines. Today {day(today)} {today.year}; the window ends {day(end)}."]

    dues = sorted(items(projects, "Due"), key=lambda pi: (pi[1]["date"] or dt.date.max, pi[0]["name"]))
    late = [(p, i) for p, i in dues if i["date"] and i["date"] < today]
    week = [(p, i) for p, i in dues if i["date"] and today <= i["date"] <= end]
    out.append("\n## Due in the window, by day (check each is still due before you present it)")
    if week:
        for d in sorted({i["date"] for _, i in week}):
            row = [f"{p['name']}: {clip(i['text'], 90)} ({span(i)})" for p, i in week if i["date"] == d]
            out.append(f"- {day(d)}{' (today)' if d == today else ''}: " + " · ".join(row))
    else:
        out.append("- Nothing.")
    if late:
        out.append("\n## Past due (ask whether each is done, moved or still owed; never present it as due)")
        out += [f"- {day(i['date'])} · {p['name']}: {clip(i['text'], 90)} ({span(i)})" for p, i in late]
    after = {}
    for p, i in dues:
        if i["date"] and i["date"] > end and p["name"] not in after:
            after[p["name"]] = (p, i)
    quiet = [p for p in active if p["name"] not in {q["name"] for q, _ in week + late}]
    if quiet:
        out.append("\n## Next deadline of each project with none in the window")
        for p in quiet:
            if p["name"] in after:
                _, i = after[p["name"]]
                out.append(f"- {p['name']}: {day(i['date'])}, {clip(i['text'], 80)} ({span(i)})")
            else:
                out.append(f"- {p['name']}: no dated deadline (L{p['line']}); ask the user for one")

    waits = [(p, i) for p in active for i in p["items"] if i["kind"] in ("You", "Decide", "Run")]
    out.append("\n## Waiting on the user, per the list (check each against its live source)")
    out += [f"- {p['name']} · {i['kind']}: {clip(i['text'], 120)} ({span(i)})" for p, i in waits] or ["- Nothing."]
    others = items(projects, "Waiting on")
    due_back = [(p, i) for p, i in others if i["date"] and i["date"] <= today]
    undated = [(p, i) for p, i in others if not i["date"]]
    if due_back:
        out.append("\n## Waiting on others, check date come (look for the answer both ways first)")
        out += [f"- {p['name']} · {i['who']}: {clip(i['text'], 110)} ({span(i)})" for p, i in due_back]
    if undated:
        out.append("\n## Waiting on others with no check date (check now, then give each a `check <date>`)")
        out += [f"- {p['name']} · {i['who']}: {clip(i['text'], 110)} ({span(i)})" for p, i in undated]
    later = len(others) - len(due_back) - len(undated)
    if later:
        out.append(f"({later} more waiting on others, not yet due for a check.)")

    named = {}
    for p, i in items(projects, "Session"):
        name = (i["text"].split() or [""])[0].strip("`*,.;()")
        if name and name.lower() not in ("none", "-") and not name.startswith("<"):
            named[name] = p["name"]
    out.append("\n## Sessions")
    if agents is None:
        out.append("- Not read (--no-sessions).")
    elif agents == "unavailable":
        out.append("- `claude agents --json` failed or timed out: run it yourself.")
    else:
        running = [s for s in live(agents) if s["kind"] != "interactive" or s["name"] in named]
        for s in running:
            nxt = record_next(s["cwd"]) if s["cwd"] else ""
            out.append(f"- {s['name']} ({s['id']}, {s['state']}) · {named.get(s['name'], 'no project names it')}"
                       + (f" · record's Next: {nxt}" if nxt else " · no record Next; read `claude logs " + s["id"] + " | tail -20`"))
        if not running:
            out.append("- No background sessions running.")
        gone = sorted(n for n in named if n not in {s["name"] for s in live(agents)})
        if gone:
            out.append("- Named on the list but not running: " + ", ".join(f"{n} ({named[n]})" for n in gone))

    if data["over_cap"]:
        out.append(f"\n## Lines over {CAP} characters (rewrite each to current state; history goes to the progress list)")
        out.append("- " + ", ".join(f"L{n} ({k})" for n, k in data["over_cap"]))
    if data["unread"]:
        out.append("\n## Lines this script can't read (fix the format: references/project-list.md)")
        out += [f"- L{n}: {clip(l, 100)}" for n, l in data["unread"]]
    return "\n".join(out) + "\n"


def calendar(text: str) -> list:
    """Each dated deadline of an active project as the all-day event it should have, and whether
    its line says the event was made (`[cal]`)."""
    return [{"date": i["date"].isoformat(), "title": EVENT.format(project=p["name"], what=clip(i["text"], 120)),
             "line": i["line"], "on_calendar": i["cal"]} for p, i in items(parse(text)["projects"], "Due") if i["date"]]


def record(path: Path) -> str:
    """A progress record cut to what a check needs: the task, Next, open questions, Branch and the
    last 5 lines of Done, with the line numbers of everything else."""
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
        elif re.match(r"(next|branch|(open )?questions?)\b", key):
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
    if not SOURCE.is_file():
        print(f"No project list at {home(SOURCE)}. Start one from the skill's assets/projects-template.md "
              "(or set COS_PROJECTS).", file=sys.stderr)
        return 1
    text = SOURCE.read_text()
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
    sys.stdout.write(brief(SOURCE, text, today(), agents, days))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
