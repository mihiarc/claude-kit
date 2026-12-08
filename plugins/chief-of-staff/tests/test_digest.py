"""digest.py: the start-pass digest points at the right lines, stays under its budget, flags lines
over the cap, lists only live sessions, and cuts a progress record to what a check needs."""
import contextlib
import datetime as dt
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/chief-of-staff/scripts"
SAMPLE = Path(__file__).resolve().parent / "sample/questions.md"
os.environ.setdefault("COS_QUESTIONS", os.path.join(tempfile.mkdtemp(), "questions.md"))
sys.path.insert(0, str(SCRIPTS))
import digest  # noqa: E402

TODAY = dt.date(2026, 12, 4)
SRC = Path("/tmp/questions.md")


def run(text: str, agents=None) -> str:
    return digest.digest(SRC, text, TODAY, agents)


def big_file() -> str:
    """A file several times the size of a busy real one."""
    long = "word " * 70
    types = "".join(f"### Type{t} (things)\n\n" + "".join(f"- **Item {t}-{i} {long[:80]}.** {long} Proj{i}.\n" for i in range(40)) + "\n" for t in range(6))
    projects = "".join(f"### Project {p}\n\n- **Status:** Waiting on you: {long}\n- **Now:** {long}\n- **Next:** {long}\n"
                       + "".join(f"- ref {r} {long}\n" for r in range(10)) + "\n" for p in range(40))
    open_q = "".join(f"### {n}. [type0] Project {n}: decision {n} {long[:60]}?\n\nWhy.\n\n**Rank:** {long}\n\n" for n in range(1, 31))
    tagged = "".join(f"- [type1] **Waiting item {i}.** {long} Proj.\n" for i in range(60))
    done = "".join(f"- [type0, done 2026-12-0{i % 4 + 1}] **Done item {i}.** {long} Proj.\n" for i in range(200))
    answered = "".join(f"### {n}. Project: q {n}?\n\n**Answered** 2026-12-02 by you: {long}\n\n" for n in range(100, 400))
    return (f"# Q\n\nNext free number: 400 · Next command: C1\n\n## By work type\n\n{types}## Where things stand\n\n{projects}"
            f"## Open, by rank\n\n{open_q}## Waiting on others\n\n{tagged}\n## Someday\n\n{tagged}\n"
            f"## PRs ready to merge\n\n| PR | What |\n|---|---|\n| repo #1 | {long} |\n\n## Commands for you to run\n\n"
            f"## Done\n\n{done}\n## Answered\n\n{answered}")


class Sample(unittest.TestCase):
    text = SAMPLE.read_text()
    lines = text.split("\n")

    def test_line_numbers_point_at_what_they_name(self):
        out = run(self.text)
        refs = re.findall(r"^- (?:\[\w+\] )?(\d+\. )?(.+?)(?: \([^)]*\))? · L(\d+)", out, flags=re.M)
        self.assertGreater(len(refs), 8)
        for _, title, n in refs:
            words = re.sub(r"^\[\w+\] |^\d{4}-\d\d-\d\d \w+: ", "", title.replace("**", "")).split(" · ")[0]
            self.assertIn(words.rstrip("…").split(":")[-1].strip()[:20], self.lines[int(n) - 1], (title, n))

    def test_holds_the_parts_a_start_pass_needs(self):
        out = run(self.text)
        for want in ("Next free number: 6", "1. [services] Example service: which database for the cache?",
                     "Rank: blocks the deploy", "**Example service**", "Now (L36):", "example-repo #13",
                     "Renew the demo domain", "4. [apps] Example app", "Write up the onboarding notes",
                     "Archive due", "2099-01-01 answered"):
            self.assertIn(want, out)
        self.assertNotIn("2000-01-01", out)  # closed more than a week ago
        self.assertNotIn("Live sessions", out)  # not asked for
        self.assertNotIn("Over the", out)

    def test_writes_nothing_beside_the_file(self):
        run(self.text)
        self.assertEqual(list(Path(os.environ["COS_QUESTIONS"]).parent.iterdir()), [])


class Cap(unittest.TestCase):
    def test_only_long_lines_in_live_sections_count(self):
        long, edge = "x" * (digest.CAP + 1), "y" * digest.CAP
        text = (f"## By work type\n\n### Admin\n\n- **A.** {long}\n- {edge[:-2]}\n\n## Where things stand\n\n### P\n\n"
                f"- **Now:** {long}\n\n## PRs ready to merge\n\n| {long} |\n\n## Commands for you to run\n\n### C1. x\n\n"
                f"```\n{long}\n```\n\n## Done\n\n- [admin, done 2026-12-01] **D.** {long}\n\n## Answered\n\n### 1. q\n\n{long}\n")
        out = run(text)
        self.assertIn(f"Over the {digest.CAP}-character cap (2 lines)", out)
        self.assertRegex(out, r"- L5 \(By work type, 4\d\d chars\)")
        self.assertRegex(out, r"- L12 \(Where things stand, 4\d\d chars\)")


class Due(unittest.TestCase):
    """Lines due or stale: a weekday-plus-date on or before today, or a newest `checked` before it."""

    def flagged(self, text: str, today=dt.date(2026, 12, 8)) -> dict:
        secs = [digest.Section(n, l, s) for n, l, s in digest.questions.split_file(text)]
        return {n: why for n, _, why, _ in digest.due_or_stale(secs, today)}

    def one(self, line: str, today=dt.date(2026, 12, 8)) -> "str | None":
        return self.flagged(f"## By work type\n\n- {line}\n", today).get(3)

    def test_year_less_dates_with_their_weekday(self):
        self.assertEqual(self.one("**Prep the call.** It is Mon Dec 7, 11:30 am."), "names Mon Dec 7")
        self.assertEqual(self.one("**Send the draft** by Tuesday, December 8."), "names today")
        self.assertEqual(self.one("**Send the draft** on Tue 2026-12-08."), "names today")
        self.assertEqual(self.one("**Old.** Due Fri Dec 4, 2026, then Wed Dec 9."), "names Fri Dec 4")

    def test_a_future_or_bare_date_is_not_flagged(self):
        for line in ("**Prep the call.** It is Wed Dec 9.", "**Sent the draft** on Dec 7.", "Merged 2026-12-01.",
                     "Sent Dec 4 12:12; next Thu Dec 10 at 1:00 pm.", "Over the month Dec 4 to Dec 7."):
            self.assertIsNone(self.one(line), line)

    def test_checked_before_today_is_stale_and_today_is_not(self):
        self.assertEqual(self.one("**Merge #4.** Checks pass; checked Dec 4."), "checked Dec 4")
        self.assertEqual(self.one("**Merge #4.** Head (checked on GitHub Dec 3)."), "checked Dec 3")
        self.assertEqual(self.one("**Merge #4.** Checked 2026-12-07."), "checked Dec 7")
        self.assertIsNone(self.one("**Merge #4.** Checks pass; checked Dec 8."))
        self.assertIsNone(self.one("**Merge #4.** Checked Dec 4, then checked Dec 8."))  # the newest counts
        self.assertEqual(self.one("**Call.** Mon Dec 7; checked Dec 4."), "names Mon Dec 7, checked Dec 4")
        for line in ("Checked: Dec 4.", "Heads (checked Dec 4).", "checked in Slack and mail Dec 4."):
            self.assertEqual(self.one(line), "checked Dec 4", line)

    def test_a_checked_date_is_always_past_and_never_due(self):
        self.assertEqual(self.one("**Someday.** Checked Mar 1."), "checked Mar 1")  # not next March
        self.assertIsNone(self.one("**Call Dana.** checked Tue Dec 8."))
        self.assertEqual(self.one("**Call Dana.** checked Mon Dec 7."), "checked Dec 7")

    def test_the_weekday_picks_the_year(self):
        self.assertEqual(self.one("**Promised** Mon Jun 1."), "names Mon Jun 1")  # 2026-06-01 is a Monday
        self.assertIsNone(self.one("**Promised** Tue Jun 1."))  # 2027-06-01 is a Tuesday

    def test_the_year_boundary(self):
        jan, dec = dt.date(2027, 1, 2), dt.date(2026, 12, 30)
        self.assertEqual(self.one("**Book it** by Thu Dec 31.", jan), "names Thu Dec 31, 2026")
        self.assertEqual(self.one("**Merge.** checked Dec 30.", jan), "checked Dec 30, 2026")
        self.assertIsNone(self.one("**Kickoff** on Mon Jan 4.", dec))  # next month, not last January
        self.assertEqual(self.one("**Kickoff** on Sun Jan 4, 2026.", dec), "names Sun Jan 4")
        self.assertIsNone(self.one("**Plant** Wed Dec 9, 1500 trees."))  # 1500 is a count, not a year
        self.assertIsNone(self.one("**Leap** on Mon Feb 29."))  # no such day near 2026: no date, no flag

    def test_done_answered_and_fenced_code_are_skipped(self):
        text = ("## Waiting on others\n\n- [data] **Plots.** Due Mon Dec 7.\n\n```\nrun Mon Dec 7\n```\n\n"
                "## Done\n\n- [data, done 2026-12-07] **Plots.** Sent Mon Dec 7; checked Dec 1.\n\n"
                "## Answered\n\n### 1. Q?\n\n**Answered** 2026-12-07 by you: yes, from Mon Dec 7; checked Dec 1.\n")
        self.assertEqual(self.flagged(text), {3: "names Mon Dec 7"})

    def test_the_sample_points_at_the_right_lines(self):
        out = run(SAMPLE.read_text())
        lines = SAMPLE.read_text().split("\n")
        part = out.split("## Due or stale (3)", 1)[1].split("\n## ", 1)[0]
        refs = re.findall(r"^- L(\d+) \(([^)]+)\) ([^:]+): (.{12})", part, flags=re.M)
        self.assertEqual([(n, s, w) for n, s, w, _ in refs], [
            ("11", "By work type", "names Mon Nov 30"), ("15", "By work type", "checked Nov 28"),
            ("79", "Waiting on others", "names today")])
        for n, _, _, text in refs:
            self.assertIn(text.replace("**", "")[:10], lines[int(n) - 1].replace("**", ""))

    def test_many_due_lines_are_capped_and_fit(self):
        items = "".join(f"- **Item {i}.** Due Mon Nov 30; {'word ' * 60}\n" for i in range(200))
        text = big_file().replace("### Type0 (things)\n\n", "### Type0 (things)\n\n" + items, 1)
        out = run(text, [{"id": "a1", "name": "s", "state": "busy"}])
        self.assertLess(len(out.encode()), digest.BUDGET)
        self.assertIn("## Due or stale (200)", out)
        self.assertNotIn("Digest cut", out)
        self.assertIn(", L207", out)  # the last of the 200, still listed by number


class Sessions(unittest.TestCase):
    def test_only_live_sessions_with_their_ids(self):
        agents = [{"id": "a1", "name": "repo--task", "state": "busy", "kind": "background", "cwd": "/w/t"},
                  {"id": "a2", "name": "old--task", "state": "done"}, {"id": "a3", "name": "gone", "state": "stopped"},
                  {"id": "a4", "name": "broke", "state": "failed", "kind": "background", "cwd": "/w/b"}]
        out = run(SAMPLE.read_text(), agents)
        self.assertIn("Live sessions (2 of 4", out)
        self.assertIn("- repo--task · busy · background · id a1 · /w/t", out)
        self.assertIn("broke · failed", out)
        self.assertNotIn("old--task", out)


class Budget(unittest.TestCase):
    def test_a_huge_file_stays_under_budget_and_keeps_the_essentials(self):
        text = big_file()
        self.assertGreater(len(text), 300_000)
        out = run(text, [{"id": "a1", "name": "s", "state": "busy"}])
        self.assertLess(len(out.encode()), digest.BUDGET)
        for want in ("Next free number: 400", "## Open, by rank (30)", "## Live sessions", "## Over the", "Someday: left out"):
            self.assertIn(want, out)

    def test_parts_are_trimmed_in_order(self):
        parts = [digest.part(k, k, ["x" * 900], f"{k}: left out", ["short"] if k in ("projects", "types") else None)
                 for k in ("open", "projects", "types", "waiting", "closed", "someday")]
        out = digest.fit(parts, 3_000)  # needs someday and closed dropped, then projects cut short
        self.assertIn("someday: left out", out)
        self.assertIn("closed: left out", out)
        self.assertIn("## projects\nshort", out)
        self.assertIn("## waiting\nxxx", out)
        self.assertIn("## open\nxxx", out)


class Record(unittest.TestCase):
    def write(self, body: str) -> Path:
        d = Path(tempfile.mkdtemp())
        (d / "CLAUDE.local.md").write_text(body)
        return d

    def test_keeps_task_next_questions_branch_and_end_of_done(self):
        done = "\n".join(f"- step {i} done." for i in range(1, 41))
        d = self.write("# Notes\n\nkeep me out\n\n## Progress\n\nTask: build the thing.\n\n### Settled\n\n- a rule.\n\n"
                       f"### Done when\n\n- tests pass.\n\n### Open questions for the user\n\n1. Which colour?\n\n### Done\n\n{done}\n\n"
                       "### Next\n\n- write the docs.\n\n### Branch\n\n- `feature`, 2 commits.\n")
        out = digest.record(d)
        for want in ("Task: build the thing.", "Which colour?", "- step 40 done.", "- step 36 done.",
                     "write the docs.", "`feature`, 2 commits.", "Other sections: Settled L", "Done when L"):
            self.assertIn(want, out)
        for absent in ("- step 35 done.", "keep me out", "- a rule.", "tests pass."):
            self.assertNotIn(absent, out)

    def test_a_huge_record_stays_under_its_budget(self):
        long = "word " * 100
        d = self.write("## Progress\n\n" + long + "\n\n### Next\n\n" + "\n".join(f"- {long}" for _ in range(40))
                       + "\n\n### Done\n\n" + "\n".join(f"- {long}" for _ in range(400)) + "\n")
        self.assertLess(len(digest.record(d).encode()), digest.RECORD_BUDGET)

    def test_no_progress_section(self):
        self.assertIn("No `## Progress` section", digest.record(self.write("# Notes\n")))


class Review(unittest.TestCase):
    """Cases from the PR's independent review."""

    def test_many_open_questions_and_sessions_still_fit_every_part(self):
        long = "word " * 40
        opens = "".join(f"### {n}. [admin] Project {n}: decision {n} {long[:90]}?\n\nWhy.\n\n**Rank:** {long}\n\n" for n in range(1, 61))
        text = big_file().replace("## Open, by rank\n\n", "## Open, by rank\n\n" + opens, 1)
        agents = [{"id": f"a{i}", "name": f"repo-{i}--a-long-task-name", "state": "busy", "kind": "background",
                   "cwd": f"/work/repo-{i}/.claude/worktrees/a-long-task-name"} for i in range(40)]
        out = run(text, agents)
        self.assertLess(len(out.encode()), digest.BUDGET)
        self.assertNotIn("Digest cut", out)
        for want in ("## Open, by rank (90)", "## Live sessions (40", "PRs ready to merge", "Commands for you to run",
                     "Where things stand"):
            self.assertIn(want, out)

    def test_a_missing_section_gives_no_line_zero(self):
        self.assertNotIn("L0", run("# Q\n\nNext free number: 1\n"))

    def test_a_missing_record_says_so(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(digest.main(["record", "/nonexistent/folder"]), 1)
        self.assertIn("No progress record", err.getvalue())

    def test_the_first_archive_run_is_a_dry_run(self):
        d = Path(tempfile.mkdtemp())
        sample = SAMPLE.read_text()
        first = digest.digest(d / "questions.md", sample, TODAY, None)
        self.assertIn("first run", first)
        self.assertNotIn("--apply", first)
        (d / "questions.archive-2000-01.md").write_text("# Archive\n")
        self.assertIn("--apply", digest.digest(d / "questions.md", sample, TODAY, None))

    def test_home_is_replaced_only_at_a_folder_boundary(self):
        h = str(Path.home())
        self.assertEqual(digest.home(h + "/x"), "~/x")
        self.assertEqual(digest.home(h + "y/x"), h + "y/x")

    def test_a_failed_session_list_says_so(self):
        out = run(SAMPLE.read_text(), digest.UNAVAILABLE)
        self.assertIn("session list failed", out)
        self.assertNotIn("Live sessions (0", out)
        real = digest.questions.subprocess.run
        digest.questions.subprocess.run = lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("claude"))
        try:
            self.assertIsNone(digest.questions.agent_list())
        finally:
            digest.questions.subprocess.run = real

    def test_hundreds_of_sessions_leave_the_other_parts(self):
        agents = [{"id": f"a{i}", "name": f"repo-{i}--task-{i}", "state": "busy", "kind": "background",
                   "cwd": f"/work/repo-{i}/.claude/worktrees/task-{i}"} for i in range(300)]
        out = run(big_file(), agents)
        self.assertLess(len(out.encode()), digest.BUDGET)
        self.assertNotIn("Digest cut", out)
        for want in ("Live sessions (300", "## By work type", "## Waiting on others", "## Someday", "## Closed since"):
            self.assertIn(want, out)

    def test_parts_come_back_when_the_open_list_shrinks(self):
        opens = "".join(f"### {n}. [admin] Project {n}: decision {n}?\n\nWhy.\n\n**Rank:** {'word ' * 30}\n\n" for n in range(10, 409))
        text = SAMPLE.read_text().replace("## Open, by rank\n\n", "## Open, by rank\n\n" + opens, 1)
        out = run(text)
        self.assertLess(len(out.encode()), digest.BUDGET)
        for want in ("example-repo #13", "Renew the demo domain", "**Example service**", "Write up the onboarding notes"):
            self.assertIn(want, out)

    def test_tilde_fences_do_not_count_against_the_cap(self):
        text = f"## By work type\n\n### Admin\n\n~~~\n{'x' * (digest.CAP + 5)}\n~~~\n"
        self.assertNotIn("Over the", run(text))

    def test_the_printed_command_survives_a_space_in_the_path(self):
        d = Path(tempfile.mkdtemp()) / "my notes"
        d.mkdir()
        out = digest.digest(d / "questions.md", SAMPLE.read_text(), TODAY, None)
        self.assertIn(f"COS_QUESTIONS='{d}/questions.md'", out)


if __name__ == "__main__":
    unittest.main()
