#!/usr/bin/env python3
"""Keep the user's private work log: the record of their finished work, kept by shoki.

The log is a Markdown file that stays on this machine: $COS_WORKLOG, else work-log.md beside the
board ($COS_BOARD's folder, else ~/.claude/sanbo/). Every write takes a lock (<log>.lock) for the
whole read-change-write, keeps a backup in .work-log-backups/ (the newest 20) and replaces the file
whole. Entry format:

  - [draft|confirmed] [public|internal] **What.** Role: led|co-led|contributed|supported. Serves: <objective>[; <objective>]. Outcome: ... Evidence: <link>[; <link>]

`Serves:` is optional (older entries have none) and may name several objectives, separated by `; `.

The weekly review has a start week, one line in the log's preamble: `Weekly review since: YYYY-MM-DD`
(a Monday). The first `confirm` adds it, set to the Monday of the newest week heading in the log
(so confirming an old week on request doesn't pull every later week into the review), and nothing
moves it. Drafts in weeks before it are counted, never shown, unless `review --week` asks for them.

Subcommands:
  merge FILE            Add the entries in FILE (## Week of YYYY-MM-DD headings + entry lines) to the
                        log; FILE `-` reads them from stdin. Creates missing week headings in date
                        order, skips an entry whose first evidence link is already in the log,
                        rejects malformed lines and any entry that is not a [draft] (confirming is
                        the review's). A skipped `**Closed:` entry exits 1, unless its identical line
                        is already in the log (a retry), which exits 0.
  praise WHO QUOTE LINK [--date YYYY-MM-DD]
                        Append one line to ## Praise (date defaults to today).
  check --from D --to D Report Mondays in the range with no heading, and entries with no link (only
                        in the weeks of the range).
  public                Print the [public] entries, with their week.
  review [--week D]     Print one week's entries, numbered, with their status. With no --week: the
                        oldest week on or after the review's start week that holds a draft (the
                        newest week that holds a draft when there is no start week yet). Ends with
                        a count of the weeks before the start week that still hold drafts.
                        --week D shows any week. Read-only.
  confirm --week D --word "<the user's words>"
  confirm --entry LINK --word "..."
                        Mark every draft of a week, or the one entry whose first evidence link is
                        LINK, [confirmed]. Refused without --word: a confirmation is the user's word.
                        Adds the `Weekly review since:` line when the log has none (the Monday of
                        the log's newest week).
  fix --entry LINK [--what T] [--role R] [--mark public|internal] [--serves "A; B"]
                      [--outcome T] [--confirm] --word "..."
                        Rewrite fields of one entry. It stays a draft unless --confirm. Refused
                        without --word: every change is the user's call.
  drop --entry LINK --word "..."
                        Remove the entry. Refused without --word.
  results FROM TO       Print the progress list's `Result:` lines dated in the range
                        ($COS_PROGRESS, else progress.md beside the board).
  commits FROM TO [--root DIR]... [--author REGEX]
                        List the user's commits and tags in the range across local clones. Roots:
                        --root, else $COS_REPO_ROOTS (colon-separated). Author: --author, else
                        $COS_GIT_AUTHOR, else git config --global user.email.
  sessions FROM TO      Summarize the Claude Code sessions with user prompts in the range
                        ($COS_TRANSCRIPTS, else ~/.claude/projects).
  view [--objectives FILE] [--out PATH]
                        Write one self-contained local HTML page of finished work by objective and
                        print its path (default work-view.html beside the log; --out must end in
                        .html and is refused when it is the log, its lock or backups, or a record file). FILE holds one
                        objective per line: `Name | Measure | Source`. Nothing loads from the network.

The log never leaves this machine. Dates are YYYY-MM-DD. Exit codes: 0 done, 1 refused or nothing
matched (nothing written), 2 usage or a missing word.
"""
import argparse
import contextlib
import datetime as dt
import glob
import html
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
ROLES = ("led", "co-led", "contributed", "supported")
MARKS = ("public", "internal")
SWEEP_PROMPT = "Use the shoki skill. This is the unattended weekly sweep"
PROBE_PROMPT = "Reply with the single word OK."


def board_dir():
    board = os.environ.get("COS_BOARD") or os.environ.get("COS_PROJECTS") or "~/.claude/sanbo/board.md"
    return os.path.dirname(os.path.expanduser(board))


def log_path():
    return os.path.expanduser(os.environ.get("COS_WORKLOG") or os.path.join(board_dir(), "work-log.md"))


def progress_path():
    return os.path.expanduser(os.environ.get("COS_PROGRESS") or os.path.join(board_dir(), "progress.md"))


HEADER = """# Work log

The private record of my finished work. It stays on this machine and is never posted or synced.
Kept by shoki (the `shoki` skill); I confirm each week's drafts in shoki's weekly review.

Entry format: `- [draft|confirmed] [public|internal] **What.** Role: led|co-led|contributed|supported. Serves: <objective>[; <objective>]. Outcome: … Evidence: <link>[; <link>]`
`Serves:` is optional and may name several objectives. Anything naming a client, a contract term or a dollar value is `internal`.
Public entries for a profile: `worklog.py public`

"""

WEEK_RE = re.compile(r"^## Week of (\d{4}-\d{2}-\d{2})\s*$")
SINCE_RE = re.compile(r"^Weekly review since: (\d{4}-\d{2}-\d{2})\s*$")
ENTRY_RE = re.compile(
    r"^- \[(draft|confirmed)\] \[(public|internal)\] \*\*.+?\*\* "
    r"Role: (led|co-led|contributed|supported)\. .*Evidence: (\S+)"
)
FIELDS_RE = re.compile(
    r"^- \[(draft|confirmed)\] \[(public|internal)\] \*\*(.+?)\*\* "
    r"Role: (led|co-led|contributed|supported)\. (.*)$"
)
SERVES_RE = re.compile(r"^(?:Serves: ((?:(?!\. ).)*)\. )?(.*)$")  # Serves ends at the first ". "


class Refused(Exception):
    """A change the log's rules refuse. Nothing was written."""


# ---- reading and writing the log -------------------------------------------------------------

def read_log():
    path = log_path()
    if not os.path.exists(path):
        return HEADER + "## Praise\n"
    with open(path, encoding="utf-8") as f:
        return f.read()


def split(text):
    """Return (preamble, {week: [lines]}, praise_lines)."""
    lines = text.splitlines()
    pre, weeks, praise = [], {}, []
    cur = None  # None = preamble, "praise", or week date
    for ln in lines:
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
        body = [l for l in weeks[w]]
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
    path = log_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fd = os.open(path + ".lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def write_log(text):
    """Keep a backup of the log as it was, then write a temporary file and rename it over the log."""
    path = log_path()
    folder = os.path.dirname(path) or "."
    name = os.path.basename(path)
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return  # nothing changed: no backup, no rewrite
    if os.path.isfile(path):
        keep = os.path.join(folder, ".work-log-backups")
        os.makedirs(keep, mode=0o700, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        shutil.copy2(path, os.path.join(keep, f"{name}.{stamp}"))
        for old in sorted(glob.glob(os.path.join(glob.escape(keep), glob.escape(name) + ".*")))[:-BACKUPS]:
            with contextlib.suppress(OSError):
                os.unlink(old)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=f".{name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o600)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def first_link(line):
    m = re.search(r"Evidence: (\S+)", line)
    return m.group(1).rstrip(".,;") if m else None


def is_entry(line):
    return line.startswith("- [")


def start_week(pre):
    """The `Weekly review since:` date in the preamble, or None."""
    for l in pre:
        m = SINCE_RE.match(l)
        if m:
            return m.group(1)
    return None


def with_start(pre, week):
    """The preamble with the review's start line added (the Monday of `week`, the log's newest) when it has none."""
    if start_week(pre):
        return pre
    mon = monday(dt.date.fromisoformat(week)).isoformat()
    pre = list(pre)
    while pre and not pre[-1].strip():
        pre.pop()
    return pre + ["", f"Weekly review since: {mon}"]


# ---- merge, praise, check, public ------------------------------------------------------------

def cmd_merge(path):
    with locked():
        pre, weeks, praise = split(read_log())
        existing = set()
        have = set()  # the entry lines already in the log, whatever their status
        for ls in weeks.values():
            for l in ls:
                k = first_link(l)
                if k:
                    existing.add(k)
                if is_entry(l):
                    have.add(re.sub(r"^- \[(?:draft|confirmed)\]", "", l))
        added = skipped = 0
        bad = []
        skips = []
        closing_skipped = False
        already = []
        cur = None
        with contextlib.nullcontext(sys.stdin) if path == "-" else open(path, encoding="utf-8") as src:
            for n, ln in enumerate(src, 1):
                ln = ln.rstrip("\n")
                m = WEEK_RE.match(ln)
                if m:
                    cur = m.group(1)
                    d = dt.date.fromisoformat(cur)
                    if d.weekday() != 0:
                        bad.append(f"line {n}: {cur} is not a Monday")
                        cur = None
                        continue
                    weeks.setdefault(cur, [])
                    continue
                if not ln.strip():
                    continue
                if ln.startswith("<!--") and cur:
                    if ln not in weeks[cur]:
                        weeks[cur].append(ln)
                    continue
                if not ln.startswith("- "):
                    continue
                if cur is None:
                    bad.append(f"line {n}: entry before any week heading")
                    continue
                if not ENTRY_RE.match(ln):
                    bad.append(f"line {n}: malformed entry: {ln[:120]}")
                    continue
                if not ln.startswith("- [draft] "):
                    bad.append(f"line {n}: not a [draft] entry (confirming is the weekly review's): {ln[:120]}")
                    continue
                k = first_link(ln)
                if k in existing:
                    skipped += 1
                    skips.append(k)
                    if "**Closed:" in ln:
                        if re.sub(r"^- \[draft\]", "", ln) in have:
                            already.append(k)
                        else:
                            closing_skipped = True
                    continue
                existing.add(k)
                weeks[cur].append(ln)
                added += 1
        write_log(join(pre, weeks, praise))
    print(f"added {added}, skipped {skipped} already in the log, rejected {len(bad)}")
    for k in skips:
        print(f"  skipped, first link already in the log: {k}")
    for k in already:
        print(f"  already in the log: {k}")
    for b in bad:
        print("  " + b)
    if closing_skipped:
        print("  a closing entry (**Closed:) was skipped: its first evidence link is already in the log under "
              "another entry. Give the closing entry its own first link, or confirm the existing entry covers it.")
    return 1 if bad or closing_skipped else 0


def cmd_praise(who, quote, link, date):
    date = date or dt.date.today().isoformat()
    with locked():
        pre, weeks, praise = split(read_log())
        if any(link in l for l in praise if link):
            print("already recorded")
            return 0
        quote = quote.strip().strip('"“”')
        praise = [l for l in praise if l.strip()] + [f'- {date} · {who} · "{quote}" · {link}']
        praise.sort()
        write_log(join(pre, weeks, praise))
    print(f"praise recorded: {date} · {who}")
    return 0


def cmd_check(a, b):
    _, weeks, _ = split(read_log())
    d = monday(dt.date.fromisoformat(a))
    end = dt.date.fromisoformat(b)
    missing = []
    while d <= end:
        if d.isoformat() not in weeks:
            missing.append(d.isoformat())
        d += dt.timedelta(days=7)
    lo = monday(dt.date.fromisoformat(a)).isoformat()
    nolink = [(w, l) for w, ls in weeks.items() if lo <= w <= b for l in ls if l.startswith("- ") and not first_link(l)]
    empty = [w for w, ls in weeks.items() if a <= w <= b and not any(l.startswith("- ") for l in ls)]
    print(f"weeks missing: {missing or 'none'}")
    print(f"weeks with no entries: {empty or 'none'}")
    print(f"entries with no evidence link: {len(nolink)}")
    for w, l in nolink:
        print(f"  {w}: {l[:100]}")
    return 1 if missing or nolink else 0


def cmd_public():
    _, weeks, _ = split(read_log())
    for w in sorted(weeks):
        for l in weeks[w]:
            if "] [public] " in l:
                print(f"{w} {l}")
    return 0


# ---- the weekly review: review, confirm, fix, drop -------------------------------------------

def entries_of(lines):
    return [l for l in lines if is_entry(l)]


def cmd_review(week):
    pre, weeks, _ = split(read_log())
    since = start_week(pre)
    drafts = {w for w, ls in weeks.items() if any(l.startswith("- [draft]") for l in ls)}
    if week is None:
        if since:
            inside = sorted(w for w in drafts if w >= since)
            if not inside:
                print("No week in the review holds drafts.")
                print(review_tail(drafts, since, True))
                return 0
            week = inside[0]  # the oldest first, so the review catches up in order
        else:
            if not drafts:
                print("No week in the review holds drafts.")
                return 0
            week = max(drafts)
    elif week not in weeks:
        print(f"no week {week}")
        return 1
    ls = weeks[week]
    ents = entries_of(ls)
    nd = sum(1 for l in ents if l.startswith("- [draft]"))
    print(f"Week of {week}: {len(ents)} entries, {nd} draft")
    n = 0
    for l in ls:
        if is_entry(l):
            n += 1
            print(f"{n}. {l[2:]}")
        elif l.startswith("<!--"):
            print(f"   {l}")
    print(review_tail(drafts, since or week, bool(since)))
    return 0


def review_tail(drafts, boundary, started=True):
    n = len([w for w in drafts if w < boundary])
    if not started:
        return f"{n} earlier weeks hold drafts."
    return f"{n} weeks from before the review began still hold drafts; reviewed only on request."


def need_word(word, what):
    if not (word or "").strip():
        print(f"Refused, nothing written: {what} needs --word \"<the user's words>\": it is the user's call.",
              file=sys.stderr)
        sys.exit(2)


def find_entry(weeks, link):
    key = link.strip().rstrip(".,;")
    hits = [(w, i) for w, ls in weeks.items() for i, l in enumerate(ls) if is_entry(l) and first_link(l) == key]
    if len(hits) != 1:
        raise Refused(f"the link {link!r} matches {len(hits)} entries; it must match exactly one "
                      "(give the entry's first evidence link)")
    return hits[0]


def cmd_confirm(week, entry, word):
    if bool(week) == bool(entry):
        print("give one of --week or --entry", file=sys.stderr)
        return 2
    need_word(word, "a confirmation")
    with locked():
        pre, weeks, praise = split(read_log())
        if entry:
            w, i = find_entry(weeks, entry)
            l = weeks[w][i]
            if not l.startswith("- [draft]"):
                print("already confirmed")
                return 0
            weeks[w][i] = "- [confirmed]" + l[len("- [draft]"):]
            write_log(join(with_start(pre, max(weeks)), weeks, praise))
            print(f"confirmed 1 entry in week of {w}")
            return 0
        if week not in weeks:
            print(f"no week {week}")
            return 1
        n = 0
        for i, l in enumerate(weeks[week]):
            if l.startswith("- [draft]"):
                weeks[week][i] = "- [confirmed]" + l[len("- [draft]"):]
                n += 1
        write_log(join(with_start(pre, max(weeks)), weeks, praise))
    print(f"confirmed {n} entries in week of {week}")
    return 0


def norm_serves(text):
    return "; ".join(p.strip().rstrip(".") for p in text.split(";") if p.strip().rstrip("."))


def one_line(text, what):
    text = text.strip()
    if not text or "\n" in text:
        raise Refused(f"{what} must be one non-empty line")
    return text


def cmd_fix(a):
    if a.role is not None and a.role not in ROLES:
        print(f"role must be one of {', '.join(ROLES)}", file=sys.stderr)
        return 2
    if a.mark is not None and a.mark not in MARKS:
        print(f"mark must be one of {', '.join(MARKS)}", file=sys.stderr)
        return 2
    if all(v is None for v in (a.what, a.role, a.mark, a.serves, a.outcome)) and not a.confirm:
        print("nothing to change: give --what, --role, --mark, --serves, --outcome or --confirm", file=sys.stderr)
        return 2
    with locked():
        pre, weeks, praise = split(read_log())
        w, i = find_entry(weeks, a.entry)
        line = weeks[w][i]
        m = FIELDS_RE.match(line)
        if not m:
            raise Refused("that entry doesn't parse; fix it by hand")
        status, mark, what, role, rest = m.groups()
        need_word(a.word, "changing an entry")
        sm = SERVES_RE.match(rest)
        serves, tail = sm.group(1), sm.group(2)
        k = tail.find("Evidence: ")
        outcome_raw, evidence = (tail[:k], tail[k:]) if k >= 0 else (tail, "")
        if a.what is not None:
            what = one_line(a.what, "--what")
            if "**" in what:
                raise Refused("--what holds no ** marks")
            if not re.search(r"[.!?]$", what):
                what += "."
        if a.role is not None:
            role = a.role
        if a.mark is not None:
            mark = a.mark
        if a.serves is not None:
            serves = norm_serves(a.serves) or None
        if a.outcome is not None:
            outcome = one_line(a.outcome, "--outcome")
            if not re.search(r"[.!?]$", outcome):
                outcome += "."
            outcome_raw = "Outcome: " + outcome + " "
        if a.confirm:
            status = "confirmed"
        new = (f"- [{status}] [{mark}] **{what}** Role: {role}. "
               + (f"Serves: {serves}. " if serves else "") + outcome_raw + evidence)
        if not ENTRY_RE.match(new) or first_link(new) != first_link(line):
            raise Refused("the change would break the entry's format or its evidence link; nothing written")
        weeks[w][i] = new
        write_log(join(pre, weeks, praise))
    print(f"fixed 1 entry in week of {w}: {new[:140]}")
    return 0


def cmd_drop(entry, word):
    need_word(word, "dropping an entry")
    with locked():
        pre, weeks, praise = split(read_log())
        w, i = find_entry(weeks, entry)
        gone = weeks[w].pop(i)
        write_log(join(pre, weeks, praise))
    print(f"dropped 1 entry from week of {w}: {gone[:140]}")
    return 0


# ---- sources for the sweep: results, commits, sessions ---------------------------------------

def cmd_results(a, b):
    path = progress_path()
    if not os.path.isfile(path):
        print(f"no progress list at {path}")
        return 0
    rx = re.compile(r"^- (\d{4}-\d{2}-\d{2}) · [^·]+ · Result: ")
    n = 0
    with open(path, encoding="utf-8") as f:
        for l in f:
            m = rx.match(l)
            if m and a <= m.group(1) <= b:
                print(l.rstrip("\n"))
                n += 1
    if not n:
        print("no Result lines in range")
    return 0


SKIP_DIRS = {"node_modules", ".venv", "worktrees", ".claude"}


def repos(roots):
    for root in roots:
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            if ".git" in dns or ".git" in fns:
                yield dp
                dns[:] = [d for d in dns if d != ".git"]
            if dp.count(os.sep) - root.count(os.sep) >= 5:
                dns[:] = []


def web(repo):
    try:
        url = subprocess.run(["git", "-C", repo, "remote", "get-url", "origin"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return None
    m = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url)
    return f"https://github.com/{m.group(1)}" if m else None


def cmd_commits(a, b, roots, author):
    roots = [os.path.expanduser(r) for r in (roots or [r for r in os.environ.get("COS_REPO_ROOTS", "").split(":") if r])]
    if not roots:
        print("No repo roots. Give --root DIR (repeatable) or set COS_REPO_ROOTS=dir1:dir2 "
              "(in the env block of ~/.claude/settings.json).", file=sys.stderr)
        return 2
    author = author or os.environ.get("COS_GIT_AUTHOR")
    if not author:
        author = subprocess.run(["git", "config", "--global", "user.email"],
                                capture_output=True, text=True).stdout.strip()
    if not author:
        print("No author. Give --author REGEX, set COS_GIT_AUTHOR, or set git config --global user.email.",
              file=sys.stderr)
        return 2
    home = os.path.expanduser("~")
    seen = set()  # the same commit in a second clone or worktree prints once
    for r in sorted(set(repos([x for x in roots if os.path.isdir(x)]))):
        out = subprocess.run(
            ["git", "-C", r, "log", "--all", "--no-merges", "-i", f"--author={author}",
             f"--since={a} 00:00", f"--until={b} 23:59", "--date=short", "--format=%h|%H|%ad|%s"],
            capture_output=True, text=True, timeout=60).stdout.strip()
        tags = subprocess.run(
            ["git", "-C", r, "for-each-ref", "refs/tags", "--format=%(refname:short)|%(creatordate:short)"],
            capture_output=True, text=True, timeout=30).stdout.strip()
        tags = [t for t in tags.splitlines() if "|" in t and a <= t.split("|")[1] <= b]
        if not out and not tags:
            continue
        base = web(r)
        lines = [l for l in (out.splitlines() if out else []) if l.split("|")[1] not in seen]
        seen.update(l.split("|")[1] for l in lines)
        if not lines and not tags:
            continue
        print(f"\n### {r.replace(home, '~')}  ({len(lines)} commits)  {base or 'no GitHub remote'}")
        for t in tags:
            name, d = t.split("|")
            print(f"  TAG {d} {name}  {base + '/releases/tag/' + name if base else ''}")
        for ln in lines[:40]:
            short, full, d, s = ln.split("|", 3)
            link = f"{base}/commit/{full}" if base else f"{r} {short}"
            print(f"  {d} {s[:100]}  {link}")
        if len(lines) > 40:
            print(f"  … {len(lines) - 40} more")
    return 0


NOISE = ("Another Claude session sent", "Base directory for this skill", "[Request interrupted",
         "# Claude in Chrome", "[Image #")


def cmd_sessions(a, b):
    hi = b + "T23:59:59"
    root = os.path.expanduser(os.environ.get("COS_TRANSCRIPTS") or "~/.claude/projects")
    home = os.path.expanduser("~")
    since = time.mktime(time.strptime(a, "%Y-%m-%d"))
    sessions = {}
    for f in glob.glob(os.path.join(glob.escape(root), "**", "*.jsonl"), recursive=True):
        if "-private-tmp-" in f:
            continue
        try:
            if os.path.getmtime(f) < since:
                continue
            fh = open(f, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for l in fh:
                if '"type":"user"' not in l:
                    continue
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if not isinstance(d, dict):
                    continue
                ts = d.get("timestamp", "")
                if not (a <= ts[:10] and ts <= hi):
                    continue
                c = (d.get("message") or {}).get("content")
                if isinstance(c, list):
                    c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                if (not isinstance(c, str) or not c.strip() or c.lstrip().startswith("<")
                        or "Caveat:" in c[:20] or c.startswith(NOISE)):
                    continue
                s = sessions.setdefault(f, {"cwd": d.get("cwd", ""), "first": ts, "last": ts, "prompts": []})
                s["first"] = min(s["first"], ts)
                s["last"] = max(s["last"], ts)
                s["prompts"].append(c.strip().replace("\n", " ")[:220])
    for f, s in sorted(sessions.items(), key=lambda kv: kv[1]["first"]):
        if s["prompts"] and s["prompts"][0].startswith((SWEEP_PROMPT, PROBE_PROMPT)):
            continue  # shoki's own unattended sweep, and its sign-in probe
        print(f"\n### {s['first'][:16]} → {s['last'][:16]}  {s['cwd'].replace(home, '~')}  ({len(s['prompts'])} prompts)")
        print(f"  {f.replace(home, '~')}")
        for p in s["prompts"][:4]:
            print(f"  > {p}")
    return 0


# ---- the view of finished work ---------------------------------------------------------------

def parse_entry(line):
    """The fields of an entry line, or None."""
    m = FIELDS_RE.match(line)
    if not m:
        return None
    status, mark, what, role, rest = m.groups()
    sm = SERVES_RE.match(rest)
    serves = [p.strip() for p in (sm.group(1) or "").split(";") if p.strip()]
    tail = sm.group(2)
    k = tail.find("Evidence: ")
    outcome, evidence = (tail[:k], tail[k + len("Evidence: "):]) if k >= 0 else (tail, "")
    outcome = re.sub(r"^Outcome:\s*", "", outcome.strip())
    links = [x.rstrip(";,.") for x in evidence.split() if x.rstrip(";,.")]
    return {"status": status, "mark": mark, "what": what, "role": role, "serves": serves,
            "outcome": outcome, "links": links}


def read_objectives(path):
    objs = []
    with open(os.path.expanduser(path), encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            parts = [p.strip() for p in ln.split("|")]
            objs.append((parts[0], parts[1] if len(parts) > 1 else "", parts[2] if len(parts) > 2 else ""))
    return objs


CSS = """
:root{color-scheme:light dark;--bg:#fafaf8;--fg:#1d1d1b;--mute:#66665f;--line:#d9d9d2;--card:#fff;--acc:#1f6f43;--warn:#9a5b00}
@media (prefers-color-scheme:dark){:root{--bg:#161715;--fg:#e8e8e3;--mute:#9a9a92;--line:#33342f;--card:#1f201d;--acc:#6cc58f;--warn:#e0a84a}}
body{font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--fg);max-width:60rem;margin:0 auto;padding:1.5rem}
h1{font-size:1.6rem;margin:0 0 .2rem}h2{font-size:1.2rem;margin:2rem 0 .3rem;border-bottom:1px solid var(--line);padding-bottom:.2rem}
h3{font-size:.95rem;color:var(--mute);margin:1rem 0 .3rem}
.meta,.measure{color:var(--mute);font-size:.9rem;margin:.1rem 0}
.counts{font-size:.9rem;margin:.3rem 0 .6rem}
ul{list-style:none;padding:0;margin:0}
li.entry{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:.5rem .7rem;margin:.35rem 0}
.what{font-weight:600}.tag{display:inline-block;font-size:.75rem;border:1px solid var(--line);border-radius:999px;padding:0 .5rem;margin-right:.3rem;color:var(--mute)}
.draft{color:var(--warn);border-color:var(--warn)}.confirmed{color:var(--acc);border-color:var(--acc)}
.also,.ev{font-size:.85rem;color:var(--mute)}
a{color:var(--acc)}details{margin-top:2rem}summary{cursor:pointer;font-size:1.2rem;font-weight:600}
"""


def esc(s):
    return html.escape(s, quote=True)


def link_html(x):
    if re.match(r"^(https?|file)://", x, re.I):
        return f'<a href="{esc(x)}">{esc(x)}</a>'
    return f"<code>{esc(x)}</code>"


def entry_html(e, w, here=None):
    others = [s for s in e["serves"] if here is None or s.casefold() != here.casefold()]
    h = ['<li class="entry">',
         f'<span class="what">{esc(e["what"])}</span><br>',
         f'<span class="tag {esc(e["status"])}">{esc(e["status"])}</span>'
         f'<span class="tag">{esc(e["mark"])}</span><span class="tag">{esc(e["role"])}</span>'
         f'<span class="ev">week of {esc(w)}</span>']
    if e["outcome"]:
        h.append(f'<div>{esc(e["outcome"])}</div>')
    if e["links"]:
        h.append('<div class="ev">Evidence: ' + "; ".join(link_html(x) for x in e["links"]) + "</div>")
    if here is not None and others:
        h.append(f'<div class="also">also serves: {esc("; ".join(others))}</div>')
    h.append("</li>")
    return "\n".join(h)


def counts_html(es):
    roles = {}
    for e in es:
        roles[e["role"]] = roles.get(e["role"], 0) + 1
    conf = sum(1 for e in es if e["status"] == "confirmed")
    pub = sum(1 for e in es if e["mark"] == "public")
    by = ", ".join(f"{n} {esc(r)}" for r, n in sorted(roles.items())) or "none"
    return (f'<div class="counts">{len(es)} entries: {conf} confirmed, {len(es) - conf} draft · '
            f"{pub} public · by role: {by}</div>")


def weeks_html(items, here=None):
    """items: [(week, entry)] in log order; weeks newest first."""
    out = []
    for w in sorted({w for w, _ in items}, reverse=True):
        out.append(f"<h3>Week of {esc(w)}</h3><ul>")
        out += [entry_html(e, w, here) for ww, e in items if ww == w]
        out.append("</ul>")
    return out


def build_view(objectives, drawn):
    _, weeks, praise = split(read_log())
    items = []  # (week, entry) in log order
    for w in sorted(weeks):
        for l in weeks[w]:
            if is_entry(l):
                e = parse_entry(l)
                if e:
                    items.append((w, e))
    if objectives is None:
        names = []
        for _, e in items:
            for s in e["serves"]:
                if s.casefold() not in [n.casefold() for n in names]:
                    names.append(s)
        objectives = [(n, "", "") for n in names]
    listed = {n.casefold() for n, _, _ in objectives}
    body = ["<h1>Finished work</h1>",
            f'<p class="meta">Drawn {esc(drawn)} from {esc(os.path.basename(log_path()))}. '
            "A local page: the log stays on this machine.</p>"]
    for name, measure, source in objectives:
        mine = [(w, e) for w, e in items if name.casefold() in [s.casefold() for s in e["serves"]]]
        body.append(f"<h2>{esc(name)}</h2>")
        if measure:
            body.append(f'<p class="measure">Measure: {esc(measure)}</p>')
        if source:
            body.append(f'<p class="measure">Source: {esc(source)}</p>')
        body.append(counts_html([e for _, e in mine]))
        body += weeks_html(mine, here=name) if mine else ['<p class="meta">Nothing logged yet.</p>']
    unplaced = [(w, e) for w, e in items if not any(s.casefold() in listed for s in e["serves"])]
    body.append(f"<details><summary>Not placed ({len(unplaced)})</summary>")
    body.append('<p class="meta">Entries with no Serves, or naming no listed objective.</p>')
    body += weeks_html(unplaced)
    body.append("</details>")
    body.append("<h2>Praise</h2>")
    pl = [l[2:] for l in praise if l.startswith("- ")]
    if pl:
        body.append("<ul>")
        for l in pl:
            parts = l.split(" · ")
            tail = parts[-1] if len(parts) > 1 else ""
            text = " · ".join(parts[:-1]) if tail else l
            body.append(f'<li class="entry">{esc(text)}' + (f" · {link_html(tail)}" if tail else "") + "</li>")
        body.append("</ul>")
    else:
        body.append('<p class="meta">None yet.</p>')
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Finished work</title><style>{CSS}</style></head><body>\n"
            + "\n".join(body) + "\n</body></html>\n")


def protected_files():
    """The log, its lock and the record files (same resolution as projects.py's record_paths)."""
    near = board_dir()
    env = os.environ.get
    board = os.path.expanduser(env("COS_BOARD") or env("COS_PROJECTS") or "~/.claude/sanbo/board.md")
    log = log_path()
    return [log, log + ".lock", board,
            os.path.expanduser(env("COS_PROGRESS") or os.path.join(near, "progress.md")),
            os.path.expanduser(env("COS_PARKED") or os.path.join(near, "parked.md")),
            os.path.expanduser(env("COS_MAIL_RULES") or os.path.join(near, "mail-rules.md")),
            os.path.expanduser(env("COS_CATCHUP") or os.path.join(near, "catch-up.md")),
            os.path.join(near, ".record.lock")]


def cmd_view(objectives_file, out):
    objectives = read_objectives(objectives_file) if objectives_file else None
    drawn = os.environ.get("COS_NOW") or dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    page = build_view(objectives, drawn)
    out = os.path.expanduser(out) if out else os.path.join(os.path.dirname(log_path()), "work-view.html")
    if not out.lower().endswith(".html"):
        raise Refused("--out must be a .html file")
    real = os.path.realpath(out)
    log = log_path()
    keep = os.path.realpath(os.path.join(os.path.dirname(log) or ".", ".work-log-backups"))
    if real == keep or real.startswith(keep + os.sep) or real in {os.path.realpath(p) for p in protected_files()}:
        raise Refused("--out would overwrite the log, its lock or backups, or a record file")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(out) or ".", prefix=".work-view.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(page)
    os.chmod(tmp, 0o600)
    os.replace(tmp, out)
    print(out)
    return 0


# ---- command line ----------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(prog="worklog.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    m = s.add_parser("merge"); m.add_argument("file")
    pr = s.add_parser("praise"); pr.add_argument("who"); pr.add_argument("quote"); pr.add_argument("link")
    pr.add_argument("--date")
    c = s.add_parser("check"); c.add_argument("--from", dest="a", required=True); c.add_argument("--to", dest="b", required=True)
    s.add_parser("public")
    rv = s.add_parser("review"); rv.add_argument("--week")
    cf = s.add_parser("confirm"); cf.add_argument("--week"); cf.add_argument("--entry"); cf.add_argument("--word", default="")
    fx = s.add_parser("fix"); fx.add_argument("--entry", required=True)
    for k in ("what", "role", "mark", "serves", "outcome"):
        fx.add_argument("--" + k, default=None)
    fx.add_argument("--confirm", action="store_true"); fx.add_argument("--word", default="")
    dr = s.add_parser("drop"); dr.add_argument("--entry", required=True); dr.add_argument("--word", default="")
    rs = s.add_parser("results"); rs.add_argument("a"); rs.add_argument("b")
    cm = s.add_parser("commits"); cm.add_argument("a"); cm.add_argument("b")
    cm.add_argument("--root", action="append", default=[]); cm.add_argument("--author")
    se = s.add_parser("sessions"); se.add_argument("a"); se.add_argument("b")
    vw = s.add_parser("view"); vw.add_argument("--objectives"); vw.add_argument("--out")
    a = p.parse_args(argv)
    try:
        if a.cmd == "merge":
            return cmd_merge(a.file)
        if a.cmd == "praise":
            return cmd_praise(a.who, a.quote, a.link, a.date)
        if a.cmd == "check":
            return cmd_check(a.a, a.b)
        if a.cmd == "public":
            return cmd_public()
        if a.cmd == "review":
            return cmd_review(a.week)
        if a.cmd == "confirm":
            return cmd_confirm(a.week, a.entry, a.word)
        if a.cmd == "fix":
            return cmd_fix(a)
        if a.cmd == "drop":
            return cmd_drop(a.entry, a.word)
        if a.cmd == "results":
            return cmd_results(a.a, a.b)
        if a.cmd == "commits":
            return cmd_commits(a.a, a.b, a.root, a.author)
        if a.cmd == "sessions":
            return cmd_sessions(a.a, a.b)
        if a.cmd == "view":
            return cmd_view(a.objectives, a.out)
    except Refused as e:
        print(f"Refused, nothing written: {e}.", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
