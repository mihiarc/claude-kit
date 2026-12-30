#!/usr/bin/env python3
"""Keep the person's work log and read the sources for its weekly sweep. shoki's script.

The log is one private Markdown file of one-line entries under `## Week of YYYY-MM-DD` headings
(Mondays), with a `## Praise` list at the end. Every command takes --log PATH. Every write takes a
lock (<log>.lock) for the whole read-change-write, keeps a backup in .work-log-backups/ beside the
log (the newest 20) and replaces the file whole. Entry format:

  - [draft|confirmed] [public|internal] **What.** Role: led|co-led|contributed|supported. Serves: <objective>[; <objective>]. Outcome: ... Evidence: <link>[; <link>]

`Serves:` is optional and may name several objectives, separated by `; `. New entries go in as
[draft]; older ones may be [confirmed].

A week runs Monday to Sunday. A week belongs to the month, quarter and year that hold its Thursday,
the rule ISO 8601 uses to give a week to a year, so no week is split between two notes.

When $SHOKI_LOG is set (the Monday job sets it), --log must name that file, and every file a
command writes must be inside that log's folder: a run that reads untrusted text can't point the
script at another file.

Subcommands:
  plan DATE             For a run on DATE: the week to sweep (the last whole Monday-to-Sunday week
                        before DATE), the weekly note's file name, and each monthly, quarterly or
                        yearly note that week completes, with the weeks it covers. Read-only.
  plan --month YYYY-MM | --quarter YYYY-Qn | --year YYYY
                        The weeks and file name of one rollup, for a rollup or backfill on request.
  merge FILE            Add the entries in FILE (## Week of headings + entry lines) to the log; `-`
                        reads stdin. Creates missing week headings in date order, skips an entry
                        whose first evidence link is already in the log (so give each entry its own
                        first link), and rejects malformed lines, any other `## ` heading with the
                        entries under it, non-Monday headings, any entry that is not a [draft], and
                        an entry line that doesn't start with `- `. The good entries are written
                        even when some are rejected.
  praise WHO QUOTE LINK [--date YYYY-MM-DD]
                        Append one line to ## Praise, once per link.
  keep NOTE             Copy a note in the log's notes/ folder to .sweep/<its name>.orig.md, the
                        copy as written that the next run compares with the person's edits.
  check --from D --to D Report Mondays in the range with no heading, and entries with no link.
  entries --from D --to D
                        Print the entries of the weeks that start in the range (a --from inside a
                        week takes that week), by week, and the praise dated in the range. What a
                        rollup reads: give it the `days:` range `plan` prints.
  public                Print the [public] entries, with their week.
  commits FROM TO --root DIR [--root DIR]... [--author REGEX]
                        The person's commits and tags in the range across the git clones under the
                        roots (worktrees under .claude/worktrees included), with GitHub links.
                        Author: --author, else git config --global user.email.
  sessions FROM TO [--root DIR] [--out FILE]
                        The Claude Code sessions with the person's prompts in the range (default
                        root ~/.claude/projects; subagents' transcripts left out): folder, title,
                        the first prompts and the session's last words, which name what it made.
                        Times are local, so Sunday evening stays in its week. --out writes the
                        listing to FILE and prints a count.
  records FROM TO --root DIR [--root DIR]...
                        Task records changed in the range: SPEC.md, progress.txt and
                        CLAUDE.local.md under the roots, worktrees included, with each file's
                        first heading and modification date.
  dated FILE FROM TO    The lines of a dated list (each `- YYYY-MM-DD · ...`) dated in the range,
                        with the `## ` heading each falls under.

The log never leaves this machine. Dates are YYYY-MM-DD. Exit codes: 0 done; 1 refused, or a
problem found (merge still writes the good entries); 2 usage.
"""
import argparse
import contextlib
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

try:
    import fcntl
except ImportError:  # not on Windows; writes refuse to run without the lock
    fcntl = None

BACKUPS = 20
SWEEP_MARK = "shoki: unattended Monday run"  # the first words of the Monday run's prompt
PROBE_PROMPT = "Reply with the single word OK."

HEADER = """# Work log

The private record of my finished work. It stays on this machine and is never posted or synced.
Kept by shoki (`claude --agent work-log:shoki`), which sweeps each week into draft entries and a Monday note.

Entry format: `- [draft|confirmed] [public|internal] **What.** Role: led|co-led|contributed|supported. Serves: <objective>[; <objective>]. Outcome: … Evidence: <link>[; <link>]`
Anything naming a client, a contract term or a dollar value is `internal`.

"""

WEEK_RE = re.compile(r"^## Week of (\d{4}-\d{2}-\d{2})\s*$")
ENTRY_RE = re.compile(
    r"^- \[(draft|confirmed)\] \[(public|internal)\] \*\*.+?\*\* "
    r"Role: (led|co-led|contributed|supported)\. .*Evidence: (\S+)"
)
PRAISE_DATE_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) · ")
DATED_RE = re.compile(r"^\s*- (\d{4}-\d{2}-\d{2}) · ")

LOG: str = ""  # set from --log


class Refused(Exception):
    """A change the log's rules refuse. Nothing was written."""


# ---- weeks and periods -----------------------------------------------------------------------

def day(s):
    return dt.date.fromisoformat(s)


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def thursday(week):
    return week + dt.timedelta(days=3)


def quarter_of(d):
    return (d.month - 1) // 3 + 1


def weeks_where(test, around):
    """The Mondays whose Thursday passes `test`, searched within a year either side of `around`."""
    d = monday(around) - dt.timedelta(days=371)
    out = []
    while d <= around + dt.timedelta(days=371):
        if test(thursday(d)):
            out.append(d)
        d += dt.timedelta(days=7)
    return out


def month_weeks(y, m):
    return weeks_where(lambda t: (t.year, t.month) == (y, m), dt.date(y, m, 15))


def quarter_weeks(y, q):
    return weeks_where(lambda t: (t.year, quarter_of(t)) == (y, q), dt.date(y, 3 * q - 1, 15))


def year_weeks(y):
    return weeks_where(lambda t: t.year == y, dt.date(y, 7, 1))


def span(weeks):
    return f"{weeks[0].isoformat()} to {(weeks[-1] + dt.timedelta(days=6)).isoformat()}"


def rollup_lines(kind, label, weeks):
    return [f"{kind} {label}: work-log_{kind}_{label}.md",
            f"  weeks: {', '.join(w.isoformat() for w in weeks)}",
            f"  days: {span(weeks)}"]


def cmd_plan(date, month, quarter, year):
    if month:
        y, m = map(int, month.split("-"))
        print("\n".join(rollup_lines("month", f"{y:04d}-{m:02d}", month_weeks(y, m))))
        return 0
    if quarter:
        mt = re.fullmatch(r"(\d{4})-Q([1-4])", quarter)
        if not mt:
            print("--quarter is YYYY-Qn", file=sys.stderr)
            return 2
        y, q = int(mt.group(1)), int(mt.group(2))
        print("\n".join(rollup_lines("quarter", f"{y}-Q{q}", quarter_weeks(y, q))))
        return 0
    if year:
        print("\n".join(rollup_lines("year", str(int(year)), year_weeks(int(year)))))
        return 0
    run = day(date)
    week = monday(run) - dt.timedelta(days=7)
    note = monday(run)
    print(f"week: {week.isoformat()} to {(week + dt.timedelta(days=6)).isoformat()}")
    print(f"note: work-log_monday-note_{note.isoformat()}.md")
    t, nt = thursday(week), thursday(week + dt.timedelta(days=7))
    due = []
    if (t.year, t.month) != (nt.year, nt.month):
        due += rollup_lines("month", f"{t.year:04d}-{t.month:02d}", month_weeks(t.year, t.month))
    if (t.year, quarter_of(t)) != (nt.year, quarter_of(nt)):
        due += rollup_lines("quarter", f"{t.year}-Q{quarter_of(t)}", quarter_weeks(t.year, quarter_of(t)))
    if t.year != nt.year:
        due += rollup_lines("year", str(t.year), year_weeks(t.year))
    print("rollups due:" + (" none" if not due else ""))
    for line in due:
        print("  " + line)
    return 0


# ---- reading and writing the log -------------------------------------------------------------

def read_log():
    if not os.path.exists(LOG):
        return HEADER + "## Praise\n"
    with open(LOG, encoding="utf-8") as f:
        return f.read()


def split(text):
    """Return (preamble, {week: [lines]}, praise_lines)."""
    pre, weeks, praise = [], {}, []
    cur = None  # None = preamble, "praise", or a week's date
    for ln in text.splitlines():
        m = WEEK_RE.match(ln)
        if m:
            cur = m.group(1)
            weeks.setdefault(cur, [])
            continue
        if ln.strip() == "## Praise":
            cur = "praise"
            continue
        if cur is None:
            pre.append(ln)
        elif cur == "praise":
            praise.append(ln)
        else:
            weeks[cur].append(ln)
    return pre, weeks, praise


def join(pre, weeks, praise):
    out = "\n".join(pre).rstrip() + "\n\n"
    for w in sorted(weeks):
        body = list(weeks[w])
        while body and not body[-1].strip():
            body.pop()
        while body and not body[0].strip():
            body.pop(0)
        out += f"## Week of {w}\n\n" + ("\n".join(body) + "\n" if body else "") + "\n"
    pbody = [l for l in praise if l.strip()]
    out += "## Praise\n\n" + ("\n".join(pbody) + "\n" if pbody else "")
    return out


@contextlib.contextmanager
def locked():
    """One advisory lock (flock) on <log>.lock for the whole read-change-write."""
    if fcntl is None:
        raise Refused("this system has no flock, so the log can't be locked")
    os.makedirs(os.path.dirname(LOG) or ".", exist_ok=True)
    fd = os.open(LOG + ".lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def write_log(text):
    """Keep a backup of the log as it was, then write a temporary file and rename it over the log."""
    folder = os.path.dirname(LOG) or "."
    name = os.path.basename(LOG)
    if os.path.isfile(LOG):
        with open(LOG, encoding="utf-8") as f:
            if f.read() == text:
                return  # nothing changed: no backup, no rewrite
        keep = os.path.join(folder, ".work-log-backups")
        os.makedirs(keep, mode=0o700, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        shutil.copy2(LOG, os.path.join(keep, f"{name}.{stamp}"))
        for old in sorted(glob.glob(os.path.join(glob.escape(keep), glob.escape(name) + ".*")))[:-BACKUPS]:
            with contextlib.suppress(OSError):
                os.unlink(old)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=f".{name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, os.stat(LOG).st_mode & 0o777 if os.path.exists(LOG) else 0o600)
        os.replace(tmp, LOG)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def first_link(line):
    """The entry's first evidence link: a Markdown link's target, a URL, or a path, which may hold spaces."""
    m = re.search(r"Evidence: (\S.*)", line)
    if not m:
        return None
    ev = m.group(1)
    md = re.match(r"\[[^\]]*\]\(([^)\s]+)\)", ev)
    if md:
        return md.group(1)
    link = ev.split()[0] if re.match(r"https?://", ev) else ev.split("; ")[0].rstrip()
    return link.rstrip(".,;")


def is_entry(line):
    return line.startswith("- [")


def guard(path, what):
    """Under $SHOKI_LOG, refuse a file outside the log's folder."""
    pinned = os.environ.get("SHOKI_LOG")
    if not pinned:
        return
    home = os.path.dirname(os.path.realpath(os.path.expanduser(pinned)))
    real = os.path.realpath(path)
    if os.path.commonpath([home, real]) != home:
        raise Refused(f"{what} {path} is outside the log's folder {home}")


def cmd_keep(note):
    folder = os.path.dirname(LOG)
    src = os.path.realpath(note)
    if os.path.dirname(src) != os.path.realpath(os.path.join(folder, "notes")) or not src.endswith(".md"):
        raise Refused(f"{note} is not a note in {os.path.join(folder, 'notes')}")
    dst = os.path.join(folder, ".sweep", os.path.basename(src)[:-3] + ".orig.md")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    print(f"kept {dst}")
    return 0


# ---- merge, praise, check, entries, public ---------------------------------------------------

def cmd_merge(path):
    with locked():
        pre, weeks, praise = split(read_log())
        existing = {k for ls in weeks.values() for l in ls if (k := first_link(l))}
        added = 0
        bad, skips = [], []
        cur = None
        with contextlib.nullcontext(sys.stdin) if path == "-" else open(path, encoding="utf-8") as src:
            for n, ln in enumerate(src, 1):
                ln = ln.rstrip("\n")
                m = WEEK_RE.match(ln)
                if m:
                    cur = m.group(1)
                    if day(cur).weekday() != 0:
                        bad.append(f"line {n}: {cur} is not a Monday")
                        cur = None
                        continue
                    weeks.setdefault(cur, [])
                    continue
                if not ln.strip():
                    continue
                if ln.startswith("## "):
                    bad.append(f"line {n}: not a `## Week of YYYY-MM-DD` heading: {ln[:120]}")
                    cur = None  # its entries must not land in the week above
                    continue
                if ln.startswith("<!--") and cur:
                    if ln not in weeks[cur]:
                        weeks[cur].append(ln)
                    continue
                if not ln.startswith("- "):
                    if re.search(r"\[(?:draft|confirmed)\]|Evidence: ", ln):
                        bad.append(f"line {n}: an entry must start with '- ': {ln[:120]}")
                    continue
                if cur is None:
                    bad.append(f"line {n}: entry before any week heading")
                    continue
                if not ENTRY_RE.match(ln):
                    bad.append(f"line {n}: malformed entry: {ln[:120]}")
                    continue
                if not ln.startswith("- [draft] "):
                    bad.append(f"line {n}: not a [draft] entry: {ln[:120]}")
                    continue
                k = first_link(ln)
                if k in existing:
                    skips.append(k)
                    continue
                existing.add(k)
                weeks[cur].append(ln)
                added += 1
        write_log(join(pre, weeks, praise))
    print(f"added {added}, skipped {len(skips)} already in the log, rejected {len(bad)}")
    for k in skips:
        print(f"  skipped, first link already in the log: {k}")
    for b in bad:
        print("  " + b)
    return 1 if bad else 0


def cmd_praise(who, quote, link, date):
    date = date or dt.date.today().isoformat()
    with locked():
        pre, weeks, praise = split(read_log())
        if any(l.rstrip().endswith(" · " + link) for l in praise):
            print("already recorded")
            return 0
        quote = " ".join(quote.split()).strip('"“”')  # one line, whatever the quote's own breaks
        end = next((i for i, l in enumerate(praise) if l.startswith("#")), len(praise))
        said = [l for l in praise[:end] if l.strip()] + [f'- {date} · {who} · "{quote}" · {link}']
        praise = sorted(said) + praise[end:]  # a section the person added below is not praise
        write_log(join(pre, weeks, praise))
    print(f"praise recorded: {date} · {who}")
    return 0


def cmd_check(a, b):
    _, weeks, _ = split(read_log())
    lo = monday(day(a))
    d, end = lo, day(b)
    missing = []
    while d <= end:
        if d.isoformat() not in weeks:
            missing.append(d.isoformat())
        d += dt.timedelta(days=7)
    nolink = [(w, l) for w, ls in weeks.items() if lo.isoformat() <= w <= b
              for l in ls if l.startswith("- ") and not first_link(l)]
    print(f"weeks missing: {missing or 'none'}")
    print(f"entries with no evidence link: {len(nolink)}")
    for w, l in nolink:
        print(f"  {w}: {l[:100]}")
    return 1 if missing or nolink else 0


def cmd_entries(a, b):
    _, weeks, praise = split(read_log())
    lo = monday(day(a)).isoformat()
    n = 0
    for w in sorted(weeks):
        if not lo <= w <= b:
            continue
        ents = [l for l in weeks[w] if is_entry(l) or l.startswith("<!--")]
        print(f"## Week of {w}  ({sum(1 for l in ents if is_entry(l))} entries)")
        for l in ents:
            print(l)
        print()
        n += 1
    said = [l for l in praise if (m := PRAISE_DATE_RE.match(l)) and a <= m.group(1) <= b]
    print(f"## Praise {a} to {b}  ({len(said)})")
    for l in said:
        print(l)
    if not n:
        print(f"no weeks in the log from {a} to {b}", file=sys.stderr)
        return 1
    return 0


def cmd_public():
    _, weeks, _ = split(read_log())
    for w in sorted(weeks):
        for l in weeks[w]:
            if "] [public] " in l:
                print(f"{w} {l}")
    return 0


# ---- sources for the sweep: commits, sessions, records, dated lists --------------------------

SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", ".git"}


def walk(root, depth=7):
    """os.walk under root, skipping hidden folders except .claude, and inside .claude all but worktrees."""
    for dp, dns, fns in os.walk(root):
        if os.path.basename(dp) == ".claude":
            dns[:] = [d for d in dns if d == "worktrees"]
        else:
            dns[:] = [d for d in dns if d not in SKIP_DIRS and (not d.startswith(".") or d == ".claude")]
        if dp.count(os.sep) - root.rstrip(os.sep).count(os.sep) >= depth:
            dns[:] = []
        yield dp, dns, fns


def repos(roots):
    """Each git checkout under the roots, worktrees under .claude/worktrees included."""
    for root in roots:
        for dp, dns, fns in walk(root):
            if ".git" in fns or os.path.isdir(os.path.join(dp, ".git")):
                yield dp


def web(repo):
    try:
        url = subprocess.run(["git", "-C", repo, "remote", "get-url", "origin"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None
    m = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url)
    return f"https://github.com/{m.group(1)}" if m else None


def tilde(p):
    home = os.path.expanduser("~")
    return "~" + p[len(home):] if p.startswith(home) else p


def cmd_commits(a, b, roots, author):
    roots = [os.path.expanduser(r) for r in roots]
    if not roots:
        print("give --root DIR (repeatable): the folders that hold the person's clones", file=sys.stderr)
        return 2
    author = author or subprocess.run(["git", "config", "--global", "user.email"],
                                      capture_output=True, text=True).stdout.strip()
    if not author:
        print("no author: give --author REGEX or set git config --global user.email", file=sys.stderr)
        return 2
    seen = set()  # the same commit in a second clone or worktree prints once
    for r in sorted(set(repos([x for x in roots if os.path.isdir(x)]))):
        try:
            out = subprocess.run(
                ["git", "-C", r, "log", "--all", "--no-merges", "-i", f"--author={author}",
                 f"--since={a} 00:00", f"--until={b} 23:59", "--date=short", "--format=%h|%H|%ad|%s"],
                capture_output=True, text=True, timeout=60).stdout.strip()
            tags = subprocess.run(
                ["git", "-C", r, "for-each-ref", "refs/tags", "--format=%(refname:short)|%(creatordate:short)"],
                capture_output=True, text=True, timeout=30).stdout.strip()
        except subprocess.TimeoutExpired:
            print(f"\n### {tilde(r)}  (git timed out; not read)")
            continue
        tags = [t for t in tags.splitlines() if "|" in t and a <= t.split("|")[1] <= b]
        lines = [l for l in (out.splitlines() if out else []) if l.split("|")[1] not in seen]
        seen.update(l.split("|")[1] for l in lines)
        if not lines and not tags:
            continue
        base = web(r)
        print(f"\n### {tilde(r)}  ({len(lines)} commits)  {base or 'no GitHub remote'}")
        for t in tags:
            name, d = t.split("|")
            print(f"  TAG {d} {name}  {base + '/releases/tag/' + name if base else ''}")
        for ln in lines[:40]:
            short, full, d, s = ln.split("|", 3)
            print(f"  {d} {s[:100]}  {f'{base}/commit/{full}' if base else f'{tilde(r)} {short}'}")
        if len(lines) > 40:
            print(f"  … {len(lines) - 40} more")
    return 0


TURN_RE = re.compile(r'"type":\s*"(?:user|assistant)"')
NOISE = ("Another Claude session sent", "Base directory for this skill", "[Request interrupted",
         "# Claude in Chrome", "[Image #")


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return ""


def local(ts):
    """A transcript's UTC timestamp as local time, `YYYY-MM-DDTHH:MM:SS`."""
    try:
        d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone().strftime("%Y-%m-%dT%H:%M:%S")


def read_session(path, a, hi):
    """(cwd, title, first ts, last ts, prompts, last words) of one transcript, or None."""
    s = {"cwd": "", "title": "", "first": None, "last": None, "prompts": [], "said": ""}
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    with fh:
        for l in fh:
            if '"custom-title"' in l or '"customTitle"' in l:
                with contextlib.suppress(ValueError):
                    s["title"] = json.loads(l).get("customTitle") or s["title"]
                continue
            if not TURN_RE.search(l):
                continue
            try:
                d = json.loads(l)
            except ValueError:
                continue
            if not isinstance(d, dict) or d.get("isSidechain"):
                continue
            ts = local(d.get("timestamp", ""))
            if not (a <= ts[:10] and ts <= hi):
                continue
            c = text_of((d.get("message") or {}).get("content")).strip()
            if d.get("type") == "assistant":
                if c and s["first"]:
                    s["said"] = c
                continue
            if not c or c.startswith("<") or "Caveat:" in c[:20] or c.startswith(NOISE):
                continue
            s["cwd"] = s["cwd"] or d.get("cwd", "")
            s["first"] = min(s["first"] or ts, ts)
            s["last"] = max(s["last"] or ts, ts)
            s["prompts"].append(c.replace("\n", " ")[:220])
    return s if s["prompts"] else None


def cmd_sessions(a, b, root, out):
    hi = b + "T23:59:59"
    root = os.path.expanduser(root or "~/.claude/projects")
    since = time.mktime(time.strptime(a, "%Y-%m-%d")) - 86400
    found = []
    for f in glob.glob(os.path.join(glob.escape(root), "**", "*.jsonl"), recursive=True):
        if "-private-tmp-" in f or f"{os.sep}subagents{os.sep}" in f:
            continue
        try:
            if os.path.getmtime(f) < since:
                continue
        except OSError:
            continue
        s = read_session(f, a, hi)
        if s and not s["prompts"][0].startswith((SWEEP_MARK, PROBE_PROMPT)):
            found.append((f, s))
    lines = []
    for f, s in sorted(found, key=lambda kv: kv[1]["first"]):
        title = f"  “{s['title']}”" if s["title"] else ""
        lines.append(f"\n### {s['first'][:16]} → {s['last'][:16]}  {tilde(s['cwd'])}{title}  ({len(s['prompts'])} prompts)")
        lines.append(f"  {tilde(f)}")
        lines += [f"  > {p}" for p in s["prompts"][:4]]
        if s["said"]:
            said = re.sub(r"\s+", " ", s["said"])
            lines.append(f"  last words: {said[:900]}{' …' if len(said) > 900 else ''}")
    text = "\n".join(lines) + "\n"
    if out:
        guard(out, "--out")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{len(found)} sessions from {a} to {b} written to {out}")
    else:
        sys.stdout.write(text)
    return 0


RECORD_FILES = ("SPEC.md", "progress.txt", "CLAUDE.local.md")


def cmd_records(a, b, roots):
    roots = [os.path.expanduser(r) for r in roots]
    if not roots:
        print("give --root DIR (repeatable): the folders that hold task records", file=sys.stderr)
        return 2
    lo = time.mktime(time.strptime(a, "%Y-%m-%d"))
    hi = time.mktime(time.strptime(b, "%Y-%m-%d")) + 86400
    hits = {}
    for root in roots:
        for dp, dns, fns in walk(root):
            for fn in fns:
                if fn not in RECORD_FILES:
                    continue
                p = os.path.join(dp, fn)
                try:
                    m = os.path.getmtime(p)
                except OSError:
                    continue
                if lo <= m < hi and os.path.getsize(p) > 0:
                    hits.setdefault(dp, []).append((fn, m))
    for dp in sorted(hits):
        print(f"\n### {tilde(dp)}")
        for fn, m in sorted(hits[dp]):
            head = ""
            with contextlib.suppress(OSError):
                with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as f:
                    for l in f:
                        if l.strip():
                            head = l.strip()[:120]
                            break
            print(f"  {fn}  {time.strftime('%Y-%m-%d', time.localtime(m))}  {head}")
    print(f"\n{len(hits)} folders with task records changed from {a} to {b}")
    return 0


def cmd_dated(path, a, b):
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        print(f"no file at {path}", file=sys.stderr)
        return 1
    heading, n = None, 0
    with open(path, encoding="utf-8") as f:
        for l in f:
            if l.startswith("## "):
                heading = l.strip()
                continue
            m = DATED_RE.match(l)
            if m and a <= m.group(1) <= b:
                if heading:
                    print(f"\n{heading}")
                    heading = None
                print(l.rstrip("\n"))
                n += 1
    print(f"\n{n} lines dated {a} to {b}")
    return 0


# ---- command line ----------------------------------------------------------------------------

def main(argv=None):
    global LOG
    p = argparse.ArgumentParser(prog="worklog.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    logp = argparse.ArgumentParser(add_help=False)
    logp.add_argument("--log", required=True, help="the work log's path")
    pl = s.add_parser("plan")
    pl.add_argument("date", nargs="?")
    g = pl.add_mutually_exclusive_group()
    g.add_argument("--month"); g.add_argument("--quarter"); g.add_argument("--year")
    m = s.add_parser("merge", parents=[logp]); m.add_argument("file")
    kp = s.add_parser("keep", parents=[logp]); kp.add_argument("note")
    pr = s.add_parser("praise", parents=[logp]); pr.add_argument("who"); pr.add_argument("quote")
    pr.add_argument("link"); pr.add_argument("--date")
    c = s.add_parser("check", parents=[logp])
    c.add_argument("--from", dest="a", required=True); c.add_argument("--to", dest="b", required=True)
    e = s.add_parser("entries", parents=[logp])
    e.add_argument("--from", dest="a", required=True); e.add_argument("--to", dest="b", required=True)
    s.add_parser("public", parents=[logp])
    cm = s.add_parser("commits"); cm.add_argument("a"); cm.add_argument("b")
    cm.add_argument("--root", action="append", default=[]); cm.add_argument("--author")
    se = s.add_parser("sessions"); se.add_argument("a"); se.add_argument("b")
    se.add_argument("--root"); se.add_argument("--out")
    rc = s.add_parser("records"); rc.add_argument("a"); rc.add_argument("b")
    rc.add_argument("--root", action="append", default=[])
    dd = s.add_parser("dated"); dd.add_argument("file"); dd.add_argument("a"); dd.add_argument("b")
    a = p.parse_args(argv)
    try:
        if getattr(a, "log", None):
            LOG = os.path.abspath(os.path.expanduser(a.log))
            pinned = os.environ.get("SHOKI_LOG")
            if pinned and os.path.realpath(LOG) != os.path.realpath(os.path.expanduser(pinned)):
                raise Refused(f"--log {a.log} is not the log this run keeps, {pinned}")
        if a.cmd == "plan":
            if not (a.date or a.month or a.quarter or a.year):
                print("give a DATE, or one of --month, --quarter, --year", file=sys.stderr)
                return 2
            return cmd_plan(a.date, a.month, a.quarter, a.year)
        if a.cmd == "merge":
            return cmd_merge(a.file)
        if a.cmd == "keep":
            return cmd_keep(a.note)
        if a.cmd == "praise":
            return cmd_praise(a.who, a.quote, a.link, a.date)
        if a.cmd == "check":
            return cmd_check(a.a, a.b)
        if a.cmd == "entries":
            return cmd_entries(a.a, a.b)
        if a.cmd == "public":
            return cmd_public()
        if a.cmd == "commits":
            return cmd_commits(a.a, a.b, a.root, a.author)
        if a.cmd == "sessions":
            return cmd_sessions(a.a, a.b, a.root, a.out)
        if a.cmd == "records":
            return cmd_records(a.a, a.b, a.root)
        if a.cmd == "dated":
            return cmd_dated(a.file, a.a, a.b)
    except Refused as e:
        print(f"Refused, nothing written: {e}.", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"bad value: {e}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
