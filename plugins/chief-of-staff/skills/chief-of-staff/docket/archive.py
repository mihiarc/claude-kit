#!/usr/bin/env python3
"""Move closed records that have left Docket's window into monthly archive files.

Done items (`- [<type>, done <YYYY-MM-DD>] …`) and Answered records (`### <n>. …` with an
`**Answered**`, `**Settled**` or `**Dropped**` <YYYY-MM-DD> line) that closed before Docket's
window (the last 7 days, or --days) move from the questions file to `<stem>.archive-<YYYY-MM>.md`
beside it, by the month they closed, newest first. Nothing is deleted. Before it writes, the
script checks that every record is still present, that no archived record is left in the file,
and that every other section is unchanged. It backs the questions file up first and refuses to
write if the file changed while it ran. Records with no YYYY-MM-DD close date stay where they are
and are listed, so the session can fix their dates.

The questions file is $COS_QUESTIONS, or ~/.claude/chief-of-staff/questions.md.

Usage: python3 -I archive.py [--days N] [--apply]
Without --apply it is a dry run that writes nothing.
"""
import argparse
import datetime as dt
import os
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

os.environ.pop("COS_GITHUB_ORG", None)  # nothing here links PRs, so build.py makes no gh call
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  Docket's parser: the same window and the same close-date rule

H2 = re.compile(r"^## (.+)")
H3 = re.compile(r"^### (.+)")
DONE_ITEM = re.compile(r"^- \[[^\],]+,\s*done\s+(\d{4}-\d{2}-\d{2})\]")
ARCHIVED = ("Done", "Answered")


class Rec:
    """One Done item (with its indented continuation lines) or one Answered record."""

    def __init__(self, kind: str, lines: list, lineno: int):
        self.kind, self.lines, self.lineno = kind, lines, lineno

    @property
    def date(self) -> str:
        if self.kind == "done":
            return DONE_ITEM.match(self.lines[0]).group(1)
        return build.closed_on("\n".join(self.lines[1:]))

    @property
    def text(self) -> str:
        return "\n".join(self.lines).rstrip()


def split_file(text: str) -> list:
    """[(section, lines, first line number)], `_head` first; each section after it starts with its
    `## ` line. Joining every section's lines with newlines gives back the text exactly."""
    out, name, buf, start = [], "_head", [], 1
    for n, line in enumerate(text.split("\n"), 1):
        m = H2.match(line)
        if m:
            out.append((name, buf, start))
            name, buf, start = m.group(1).strip(), [line], n
        else:
            buf.append(line)
    out.append((name, buf, start))
    return out


def parse_section(name: str, lines: list, start: int) -> list:
    """A Done or Answered section as a list of plain lines and Rec objects, in order."""
    out, cur = [], None
    for i, line in enumerate(lines):
        if name == "Done" and DONE_ITEM.match(line):
            cur = Rec("done", [line], start + i)
            out.append(cur)
        elif name == "Done" and cur is not None and line[:1] in (" ", "\t") and line.strip():
            cur.lines.append(line)
        elif name == "Answered" and H3.match(line):
            cur = Rec("answered", [line], start + i)
            out.append(cur)
        elif name == "Answered" and cur is not None:
            cur.lines.append(line)
        else:
            cur = None
            out.append(line)
    return out


def records(text: str) -> list:
    """Every dated Done item and every Answered record in a file, as Rec objects."""
    recs = []
    for name, lines, start in split_file(text):
        if name in ARCHIVED:
            recs += [p for p in parse_section(name, lines, start) if isinstance(p, Rec)]
    return recs


def collapse_blank(lines: list) -> list:
    out = []
    for line in lines:
        if line.strip() or not (out and not out[-1].strip()):
            out.append(line)
    return out


def render(parts: list) -> list:
    return [l for p in parts for l in (p.lines if isinstance(p, Rec) else [p])]


def archive_head(month: str, stem: str) -> str:
    name = dt.date.fromisoformat(month + "-01").strftime("%B %Y")
    return (f"# Archive: closed in {name}\n\nDone items and answered questions from {stem}.md that "
            f"closed in {name}, moved here by archive.py once they left Docket's window. Newest "
            "first. Nothing is deleted.\n")


def merge_archive(old: str, moved: list, month: str, stem: str) -> str:
    """The archive's text with `moved` added to its Done and Answered sections, newest first.
    A moved record already in the archive (from an interrupted earlier run) is not added twice.
    Anything else in the archive is kept as it is."""
    text = old if old.strip() else archive_head(month, stem) + "\n## Done\n\n## Answered\n"
    secs = split_file(text)
    if not any(n == "Done" for n, _, _ in secs):
        secs.append(("Done", ["## Done", ""], 0))
    if not any(n == "Answered" for n, _, _ in secs):
        secs.append(("Answered", ["## Answered", ""], 0))
    out = []
    for name, lines, start in secs:
        if name not in ARCHIVED:
            out += lines
            continue
        parts = parse_section(name, lines, start)
        plain = [p for p in parts if not isinstance(p, Rec)]
        kind = "done" if name == "Done" else "answered"
        recs = [p for p in parts if isinstance(p, Rec)]
        have = {r.text for r in recs}
        for r in moved:
            if r.kind == kind and r.text not in have:
                recs.append(r)
                have.add(r.text)
        recs.sort(key=lambda r: r.date, reverse=True)  # stable: equal dates keep their order
        while plain and not plain[-1].strip():
            plain.pop()
        joiner = "\n" if kind == "done" else "\n\n"
        body = joiner.join(r.text for r in recs)
        out += plain + ([""] + body.split("\n") if body else []) + [""]
    return "\n".join(out).rstrip("\n") + "\n"


class Plan:
    def __init__(self, old_text: str, new_text: str, archives: dict, moved: dict, undated: list, since: str):
        self.old_text, self.new_text, self.archives = old_text, new_text, archives
        self.moved, self.undated, self.since = moved, undated, since

    @property
    def count(self) -> Counter:
        return Counter(r.kind for recs in self.moved.values() for r in recs)


def plan(text: str, archives: dict, today: dt.date, days: int = build.DONE_DAYS, stem: str = "questions") -> Plan:
    """What an archive run would write. `archives` maps a month (YYYY-MM) to the archive file's
    current text, or "" when there is none. Raises SystemExit if a check fails."""
    since = (today - dt.timedelta(days=days)).isoformat()
    out, moved, undated = [], {}, []
    for name, lines, start in split_file(text):
        if name not in ARCHIVED:
            out += lines
            continue
        parts, kept = parse_section(name, lines, start), []
        for p in parts:
            if isinstance(p, Rec) and not p.date:
                undated.append(p)
            if isinstance(p, Rec) and p.date and p.date < since:
                moved.setdefault(p.date[:7], []).append(p)
            else:
                kept.append(p)
        new_lines = render(kept)
        if len(kept) != len(parts):
            new_lines = collapse_blank(new_lines)
            if lines[-1:] == [""] and new_lines[-1:] != [""]:
                new_lines.append("")  # keep the blank line before the next section
        out += new_lines
    new_text = "\n".join(out)
    if text.endswith("\n") and not new_text.endswith("\n"):
        new_text += "\n"
    new_archives = {m: merge_archive(archives.get(m, ""), recs, m, stem) for m, recs in moved.items()}
    check(text, new_text, {m: archives.get(m, "") for m in moved}, new_archives, since)
    return Plan(text, new_text, new_archives, moved, undated, since)


def check(old: str, new: str, old_arch: dict, new_arch: dict, since: str) -> None:
    """Nothing lost, nothing archived left behind, every other section unchanged."""
    def fail(why: str):
        raise SystemExit(f"archive.py: check failed, nothing written: {why}")
    before = Counter(r.text for t in [old, *old_arch.values()] for r in records(t))
    after = Counter(r.text for t in [new, *new_arch.values()] for r in records(t))
    if set(before) != set(after):
        fail(f"{len(set(before) - set(after))} records would be lost")
    if any(after[k] > before[k] for k in after):
        fail("a record would be duplicated")
    left = [r for r in records(new) if r.date and r.date < since]
    if left:
        fail(f"{len(left)} records from before {since} would stay in the file")
    olds, news = split_file(old), split_file(new)
    if [n for n, _, _ in olds] != [n for n, _, _ in news]:
        fail("the sections would change")
    for (name, a, _), (_, b, _) in zip(olds, news):
        if name not in ARCHIVED and a != b:
            fail(f"section {name} would change")
        if name in ARCHIVED:
            plain = lambda ls, s: [p for p in parse_section(name, ls, s) if isinstance(p, str) and p.strip()]
            if plain(a, 0) != plain(b, 0):
                fail(f"the text of section {name} outside its records would change")


def archive_path(source: Path, month: str) -> Path:
    return source.with_name(f"{source.stem}.archive-{month}.md")


def write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(text)
    if path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def backup_path(source: Path, today: dt.date) -> Path:
    base = source.with_name(f"{source.name}.bak-{today.isoformat()}-archive")
    path, n = base, 1
    while path.exists():
        n += 1
        path = base.with_name(f"{base.name}-{n}")
    return path


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def size(text: str) -> str:
    return f"{text.count(chr(10)):,} lines, {len(text.encode()) / 1024:,.0f} KB"


def main(argv: list = None) -> int:
    ap = argparse.ArgumentParser(description="Move closed records older than Docket's window into monthly archives.")
    ap.add_argument("--days", type=int, default=build.DONE_DAYS, help="keep records closed in the last N days (default: Docket's window)")
    ap.add_argument("--apply", action="store_true", help="write the archives and the questions file (default: dry run)")
    ap.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today(), help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    source = build.SOURCE
    text = source.read_text()
    months = {r.date[:7] for r in records(text) if r.date}
    current = {m: (archive_path(source, m).read_text() if archive_path(source, m).exists() else "") for m in months}
    p = plan(text, current, args.today, args.days, source.stem)
    print(f"{source.name}: {size(text)}. Docket's window starts {p.since} ({args.days} days back).")
    if not p.moved:
        print("Nothing to move.")
    else:
        verb = "Moved" if args.apply else "Would move"
        print(f"{verb} {plural(p.count['done'], 'Done item')} and {plural(p.count['answered'], 'Answered record')}:")
        for m in sorted(p.moved):
            c = Counter(r.kind for r in p.moved[m])
            state = "adds to it" if current.get(m, "").strip() else "new"
            print(f"- {archive_path(source, m).name} ({state}): {c['done']} Done, {c['answered']} Answered")
        print(f"The questions file {'is now' if args.apply else 'would be'} {size(p.new_text)}.")
    if p.undated:
        lines = ", ".join(f"L{r.lineno}" for r in p.undated[:12]) + (f" and {len(p.undated) - 12} more" if len(p.undated) > 12 else "")
        print(f"Left in place, with no YYYY-MM-DD close date (fix the date and rerun): {lines}.")
    if not p.moved:
        return 0
    if not args.apply:
        print("Dry run: nothing written. --apply backs the file up first, then writes.")
        return 0
    if source.read_text() != text:
        raise SystemExit("archive.py: the questions file changed while this ran; nothing written. Rerun.")
    backup = backup_path(source, args.today)
    shutil.copy2(source, backup)
    for m, t in p.archives.items():
        write_atomic(archive_path(source, m), t)
    if source.read_text() != text:
        raise SystemExit("archive.py: the questions file changed after the archives were written; it was left as it "
                         "is. Rerun: records already in an archive are not added twice.")
    write_atomic(source, p.new_text)
    print(f"Backup: {backup.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
