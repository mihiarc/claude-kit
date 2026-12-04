"""archive.py: records closed more than a week ago move to monthly archives, nothing is lost or
duplicated, the rest of the file is untouched, and the digest lists the same closed records
afterwards."""
import contextlib
import datetime as dt
import io
import os
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/chief-of-staff/scripts"
SAMPLE = Path(__file__).resolve().parent / "sample/questions.md"
os.environ.setdefault("COS_QUESTIONS", os.path.join(tempfile.mkdtemp(), "questions.md"))
sys.path.insert(0, str(SCRIPTS))
import archive  # noqa: E402
import digest  # noqa: E402
import questions  # noqa: E402

TODAY = dt.date(2026, 12, 4)
SINCE = (TODAY - dt.timedelta(days=questions.RECENT_DAYS)).isoformat()  # 2026-11-27


def day(n: int) -> str:
    return (TODAY - dt.timedelta(days=n)).isoformat()


def qfile(done: list, answered: list, extra: str = "") -> str:
    """A questions file with the given Done item lines and Answered record texts."""
    return ("# Questions waiting on you\n\nNext free number: 50 · Next command: C1\n\n## By work type\n\n"
            "### Admin (access)\n\n- **Renew the domain.** Due soon. Demo site.\n\n"
            "## Where things stand\n\n### Demo site\n\n- **Status:** Quiet\n\n## Open, by rank\n\n"
            f"{extra}## Waiting on others\n\n## Done\n\nClosed items, newest first.\n\n" + "\n".join(done)
            + "\n\n## Answered\n\n" + "\n\n".join(answered) + "\n")


def item(d: str, title: str) -> str:
    return f"- [admin, done {d}] **{title}.** Closed. Demo site."


def rec(n: int, d: str, how: str = "Answered") -> str:
    return f"### {n}. [admin] Demo site: question {n}?\n\nWhy now.\n\n**{how}** {d} by you: yes."


def closed_this_week(text: str) -> list:
    """What the digest lists as closed this week, read by its own code rather than archive.py's,
    without the line numbers (they shift when records move)."""
    out = digest.digest(Path("/tmp/questions.md"), text, TODAY, None)
    part = out.split("\n## Closed since", 1)[1].split("\n## ", 1)[0]
    return sorted(re.sub(r" · L\d+(-\d+)?$", "", line) for line in part.splitlines() if line.startswith("- "))


class Moves(unittest.TestCase):
    def test_only_records_before_the_window_move(self):
        text = qfile([item(day(0), "Today"), item(day(7), "Edge"), item(day(8), "Old"), item(day(40), "Older")],
                     [rec(1, day(1)), rec(2, day(7)), rec(3, day(8), "Settled"), rec(4, day(9), "Dropped")])
        p = archive.plan(text, {}, TODAY)
        self.assertEqual(p.count, {"done": 2, "answered": 2})
        self.assertEqual(sorted(p.moved), ["2026-10", "2026-11"])
        for kept in ("Today", "Edge", "question 1?", "question 2?"):
            self.assertIn(kept, p.new_text)
        for gone in ("**Old.**", "**Older.**", "question 3?", "question 4?"):
            self.assertNotIn(gone, p.new_text)
        self.assertIn("question 3?", p.archives["2026-11"])
        self.assertIn("**Older.**", p.archives["2026-10"])

    def test_the_digest_lists_the_same_closed_records_afterwards(self):
        text = qfile([item(day(n), f"Item {n}") for n in (0, 3, 7, 8, 30)], [rec(n, day(n)) for n in (1, 6, 7, 8, 20)])
        p = archive.plan(text, {}, TODAY)
        self.assertEqual(len(closed_this_week(text)), 6)
        self.assertEqual(closed_this_week(p.new_text), closed_this_week(text))
        sample = SAMPLE.read_text()
        self.assertEqual(closed_this_week(archive.plan(sample, {}, TODAY).new_text), closed_this_week(sample))

    def test_other_sections_are_unchanged(self):
        text = qfile([item(day(9), "Old")], [rec(1, day(9))], extra="### 7. [admin] Demo site: open one?\n\nWhy.\n\n")
        p = archive.plan(text, {}, TODAY)
        old, new = ({n: "\n".join(ls) for n, ls, _ in questions.split_file(t)} for t in (text, p.new_text))
        self.assertEqual({k: v for k, v in old.items() if k not in ("Done", "Answered")},
                         {k: v for k, v in new.items() if k not in ("Done", "Answered")})
        self.assertIn("Closed items, newest first.", new["Done"])
        self.assertTrue(p.new_text.endswith("\n"))

    def test_records_without_an_iso_date_stay(self):
        loose = "### 9. [admin] Demo site: loose date?\n\n**Answered** Nov 23 by you: yes."
        p = archive.plan(qfile([], [loose, rec(1, day(9))]), {}, TODAY)
        self.assertIn("loose date?", p.new_text)
        self.assertEqual([r.lines[0] for r in p.undated], ["### 9. [admin] Demo site: loose date?"])

    def test_continuation_lines_move_with_their_item(self):
        text = qfile([item(day(9), "Old") + "\n  carried on here.", item(day(0), "New")], [])
        p = archive.plan(text, {}, TODAY)
        self.assertNotIn("carried on", p.new_text)
        self.assertIn("**Old.** Closed. Demo site.\n  carried on here.", p.archives["2026-11"])

    def test_archive_is_newest_first_and_merges(self):
        existing = archive.merge_archive("", [r for r in archive.records(qfile([item("2026-11-20", "Mid")], [rec(5, "2026-11-20")]))], "2026-11", "questions")
        text = qfile([item("2026-11-25", "Late"), item("2026-11-02", "Early")], [rec(6, "2026-11-25"), rec(4, "2026-11-02")])
        out = archive.plan(text, {"2026-11": existing}, TODAY).archives["2026-11"]
        self.assertLess(out.index("**Late.**"), out.index("**Mid.**"))
        self.assertLess(out.index("**Mid.**"), out.index("**Early.**"))
        self.assertLess(out.index("### 6."), out.index("### 5."))
        self.assertLess(out.index("### 5."), out.index("### 4."))
        self.assertTrue(out.startswith("# Archive: closed in November 2026"))

    def test_a_record_already_archived_is_not_added_twice(self):
        text = qfile([item(day(9), "Old")], [rec(1, day(9))])
        first = archive.plan(text, {}, TODAY).archives["2026-11"]
        again = archive.plan(text, {"2026-11": first}, TODAY)  # an interrupted run left both copies
        self.assertEqual(again.archives["2026-11"], first)
        self.assertNotIn("question 1?", again.new_text)


class Review(unittest.TestCase):
    """Cases from the PR's independent review."""

    def test_an_impossible_or_loose_date_stays_and_is_listed(self):
        loose_done = "- [admin, done 2026-1-5] **Loose.** Closed. Demo site."
        text = qfile([item("2025-13-01", "Bad month"), loose_done, item(day(9), "Old")],
                     [rec(1, "2025-02-30"), rec(2, day(9))])
        p = archive.plan(text, {}, TODAY)
        for kept in ("Bad month", "**Loose.**", "question 1?"):
            self.assertIn(kept, p.new_text)
        self.assertEqual(len(p.undated), 3)
        self.assertEqual(p.count, {"done": 1, "answered": 1})

    def test_a_second_paragraph_moves_with_its_item(self):
        text = qfile([item(day(9), "Two") + "\n\n  second para.", item(day(0), "New")], [])
        p = archive.plan(text, {}, TODAY)
        self.assertNotIn("second para.", p.new_text)
        self.assertIn("**Two.** Closed. Demo site.\n\n  second para.", p.archives["2026-11"])
        self.assertIn("**New.**", p.new_text)

    def test_an_unindented_line_after_a_moved_item_stays_and_is_listed(self):
        """In a real file this was the section's intro, left between two items."""
        text = qfile([item(day(0), "New"), item(day(9), "Old"), "A loose note.", item(day(10), "Older")], [])
        p = archive.plan(text, {}, TODAY)
        self.assertIn("**New.** Closed. Demo site.\nA loose note.\n", p.new_text)
        lines = text.split("\n")
        self.assertEqual([lines[n - 1] for n in p.loose], ["A loose note."])
        self.assertEqual(p.count, {"done": 2})

    def test_a_heading_inside_a_fence_stays_in_its_record(self):
        fenced = rec(3, day(9)).replace("Why now.", "Why now.\n\n```markdown\n### Install\n## Setup\n```")
        kept = rec(4, day(1)).replace("Why now.", "Why now.\n\n```\n### Kept heading\n```")
        p = archive.plan(qfile([], [kept, fenced]), {}, TODAY)
        self.assertNotIn("question 3?", p.new_text)
        self.assertNotIn("### Install", p.new_text)
        self.assertIn("### Kept heading", p.new_text)
        self.assertEqual(p.count, {"answered": 1})
        self.assertIn(fenced, p.archives["2026-11"])

    def test_identical_records_are_all_kept(self):
        p = archive.plan(qfile([item(day(9), "Same"), item(day(9), "Same")], []), {}, TODAY)
        self.assertEqual(p.archives["2026-11"].count("**Same.**"), 2)

    def test_a_double_blank_line_in_a_kept_record_does_not_block_the_run(self):
        kept = rec(1, day(1)) + "\n\n\nA later note."
        p = archive.plan(qfile([], [kept, rec(2, day(9))]), {}, TODAY)
        self.assertIn(kept, p.new_text)
        self.assertNotIn("question 2?", p.new_text)

    def test_a_record_already_in_the_archive_is_reported(self):
        """Left by an interrupted run, or an exact duplicate: kept once, and the run says so."""
        text = qfile([item(day(9), "Old"), item(day(10), "Fresh")], [])
        first = archive.plan(qfile([item(day(9), "Old")], []), {}, TODAY).archives["2026-11"]
        p = archive.plan(text, {"2026-11": first}, TODAY)
        self.assertEqual([r.lines[0] for r in p.already], [item(day(9), "Old")])
        self.assertEqual(p.archives["2026-11"].count("**Old.**"), 1)
        self.assertEqual(p.archives["2026-11"].count("**Fresh.**"), 1)


class Property(unittest.TestCase):
    def test_nothing_is_lost_and_a_second_run_moves_nothing(self):
        for seed in range(60):
            rnd = random.Random(seed)
            done = [item(day(rnd.randint(0, 90)), f"Item {i}") + ("\n  more." if rnd.random() < 0.2 else "")
                    for i in range(rnd.randint(0, 12))]
            answered = [rec(i, day(rnd.randint(0, 90)), rnd.choice(["Answered", "Settled", "Dropped"]))
                        + ("\n\n- a fact." if rnd.random() < 0.3 else "") for i in range(rnd.randint(0, 12))]
            if rnd.random() < 0.3:
                answered.append("### 99. [admin] Demo site: no date yet?\n\nWhy.")
            text = qfile(done, answered)
            p = archive.plan(text, {}, TODAY)  # plan() itself raises if a record is lost
            before = sorted(r.text for r in archive.records(text))
            after = sorted(r.text for t in [p.new_text, *p.archives.values()] for r in archive.records(t))
            self.assertEqual(before, after, seed)
            again = archive.plan(p.new_text, p.archives, TODAY)
            self.assertEqual((again.moved, again.new_text), ({}, p.new_text), seed)


class Main(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.src = self.dir / "questions.md"
        self.text = qfile([item(day(9), "Old"), item(day(1), "New")], [rec(1, day(9)), rec(2, day(1))])
        self.src.write_text(self.text)
        self.old_source, archive.SOURCE = archive.SOURCE, self.src

    def tearDown(self):
        archive.SOURCE = self.old_source

    def run_main(self, *args) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            archive.main(["--today", TODAY.isoformat(), *args])
        return out.getvalue()

    def test_dry_run_writes_nothing(self):
        out = self.run_main()
        self.assertIn("Would move 1 Done item and 1 Answered record", out)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["questions.md"])
        self.assertEqual(self.src.read_text(), self.text)

    def test_apply_backs_up_and_writes_and_a_rerun_does_nothing(self):
        self.run_main("--apply")
        names = sorted(p.name for p in self.dir.iterdir())
        self.assertEqual(names, ["questions.archive-2026-11.md", "questions.md", f"questions.md.bak-{TODAY}-archive"])
        self.assertEqual((self.dir / names[2]).read_text(), self.text)
        self.assertNotIn("**Old.**", self.src.read_text())
        self.assertIn("**Old.**", (self.dir / names[0]).read_text())
        self.assertIn("Nothing to move.", self.run_main("--apply"))
        self.assertEqual(len(list(self.dir.iterdir())), 3)

    def test_a_change_during_the_run_leaves_the_file_alone(self):
        real = archive.backup_path

        def edit_then_backup(source, today):  # the session edits the file mid-run
            source.write_text(source.read_text().replace("Next free number: 50", "Next free number: 51"))
            return real(source, today)
        archive.backup_path = edit_then_backup
        try:
            with self.assertRaises(SystemExit):
                self.run_main("--apply")
        finally:
            archive.backup_path = real
        now = self.src.read_text()
        self.assertIn("Next free number: 51", now)
        self.assertIn("**Old.**", now)  # left in place; the archive holds a copy
        self.run_main("--apply")  # the rerun moves it without a duplicate
        arch = (self.dir / "questions.archive-2026-11.md").read_text()
        self.assertEqual(arch.count("**Old.**"), 1)
        self.assertNotIn("**Old.**", self.src.read_text())

    def test_a_symlinked_file_keeps_its_link(self):
        real = self.dir / "real.md"
        self.src.rename(real)
        self.src.symlink_to(real)
        self.run_main("--apply")
        self.assertTrue(self.src.is_symlink())
        self.assertNotIn("**Old.**", real.read_text())

    def test_crlf_line_endings_are_kept(self):
        self.src.write_bytes(self.text.replace("\n", "\r\n").encode())
        self.run_main("--apply")
        self.assertIn(b"\r\n", self.src.read_bytes())
        self.assertNotIn(b"\n", self.src.read_bytes().replace(b"\r\n", b""))
        self.assertIn(b"\r\n", (self.dir / "questions.archive-2026-11.md").read_bytes())


if __name__ == "__main__":
    unittest.main()
