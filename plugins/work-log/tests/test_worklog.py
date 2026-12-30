"""worklog.py, shoki's script: the periods (plan), the log's writers (merge, praise) and readers
(check, entries, public), the sweep's sources (commits, sessions, records, dated), and the lock and
backups every write takes."""
import contextlib
import fcntl
import io
import json
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/worklog.py"
sys.path.insert(0, str(SCRIPT.parent))
import worklog  # noqa: E402

E1 = ("- [draft] [internal] **Wrote the review.** Role: led. Outcome: sent to Dana. "
      "Evidence: https://example.com/a")
E2 = ("- [draft] [public] **Released the tool.** Role: co-led. Serves: Garden; Writing. "
      "Outcome: v1 out. Evidence: https://example.com/b; https://example.com/b2")
E3 = ("- [draft] [public] **Gave a talk.** Role: contributed. Serves: Writing. Outcome: 30 people. "
      "Evidence: https://example.com/c")
E4 = ("- [draft] [internal] **Old item.** Role: supported. Outcome: fine. "
      "Evidence: https://example.com/d")
SWEEP = f"""## Week of 2026-12-14

<!-- not swept: Slack -->
{E1}
{E2}

## Week of 2026-11-30

{E3}
{E4}
"""


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = worklog.main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.log = self.dir / "work-log.md"
        self.sweep = self.dir / "sweep.md"

    def on_log(self, *argv):
        return run(*argv, "--log", str(self.log))

    def merge(self, text=SWEEP):
        self.sweep.write_text(text)
        return self.on_log("merge", str(self.sweep))

    def text(self):
        return self.log.read_text()


class Plan(unittest.TestCase):
    def test_a_monday_sweeps_the_week_before_and_names_the_note(self):
        code, out, _ = run("plan", "2026-12-21")
        self.assertEqual(code, 0)
        self.assertIn("week: 2026-12-14 to 2026-12-20", out)
        self.assertIn("note: work-log_monday-note_2026-12-21.md", out)
        self.assertIn("rollups due: none", out)

    def test_any_day_of_a_week_sweeps_the_last_whole_week(self):
        self.assertIn("week: 2026-12-14 to 2026-12-20", run("plan", "2026-12-24")[1])
        self.assertIn("note: work-log_monday-note_2026-12-21.md", run("plan", "2026-12-27")[1])

    def test_a_week_belongs_to_the_month_of_its_thursday(self):
        # The week of Nov 23 is November's last (Thursday Nov 26); the week of Nov 30 is December's
        # (Thursday Dec 3), so the run on Nov 30 writes November.
        out = run("plan", "2026-11-30")[1]
        self.assertIn("month 2026-11: work-log_month_2026-11.md", out)
        self.assertIn("weeks: 2026-11-02, 2026-11-09, 2026-11-16, 2026-11-23\n", out)
        self.assertIn("days: 2026-11-02 to 2026-11-29", out)
        self.assertNotIn("quarter", out)
        self.assertIn("rollups due: none", run("plan", "2026-11-23")[1])

    def test_the_last_week_of_the_year_completes_month_quarter_and_year(self):
        out = run("plan", "2027-01-04")[1]
        self.assertIn("week: 2026-12-28 to 2027-01-03", out)
        for name in ("work-log_month_2026-12.md", "work-log_quarter_2026-Q4.md", "work-log_year_2026.md"):
            self.assertIn(name, out)
        self.assertIn("days: 2025-12-29 to 2027-01-03", out)  # ISO 8601's 2026

    def test_every_week_of_a_year_is_in_exactly_one_month_and_one_quarter(self):
        for y in (2025, 2026, 2027):
            year = worklog.year_weeks(y)
            months = [w for m in range(1, 13) for w in worklog.month_weeks(y, m)]
            quarters = [w for q in range(1, 5) for w in worklog.quarter_weeks(y, q)]
            self.assertEqual(months, year)
            self.assertEqual(quarters, year)
            self.assertTrue(all(w.weekday() == 0 for w in year))
            self.assertIn(len(year), (52, 53))

    def test_each_week_completes_its_month_exactly_once(self):
        d = worklog.dt.date(2026, 1, 5)
        due = []
        while d < worklog.dt.date(2027, 1, 11):
            due += [l for l in run("plan", d.isoformat())[1].splitlines() if l.strip().startswith("month ")]
            d += worklog.dt.timedelta(days=7)
        self.assertEqual(len(due), 12)
        self.assertEqual(len(set(due)), 12)

    def test_a_rollup_on_request(self):
        out = run("plan", "--quarter", "2026-Q2")[1]
        self.assertIn("quarter 2026-Q2: work-log_quarter_2026-Q2.md", out)
        self.assertIn("days: 2026-03-30 to 2026-06-28", out)
        self.assertIn("days: 2026-11-02 to 2026-11-29", run("plan", "--month", "2026-11")[1])
        self.assertEqual(run("plan", "--quarter", "2026-5")[0], 2)
        self.assertEqual(run("plan")[0], 2)
        self.assertEqual(run("plan", "--month", "2026-13")[0], 2)
        self.assertEqual(run("plan", "not-a-date")[0], 2)


class Merge(Base):
    def test_a_new_log_gets_the_header_and_weeks_in_order(self):
        code, out, _ = self.merge()
        self.assertEqual(code, 0)
        self.assertIn("added 4, skipped 0", out)
        t = self.text()
        self.assertTrue(t.startswith("# Work log\n"))
        self.assertIn("Kept by shoki", t)
        self.assertLess(t.index("## Week of 2026-11-30"), t.index("## Week of 2026-12-14"))
        self.assertTrue(t.rstrip().endswith("## Praise"))
        self.assertIn("<!-- not swept: Slack -->", t)

    def test_a_second_merge_dedupes_by_first_evidence_link(self):
        self.merge()
        again = self.text()
        code, out, _ = self.merge()
        self.assertIn("added 0, skipped 4", out)
        self.assertIn("skipped, first link already in the log: https://example.com/a", out)
        self.assertEqual(self.text(), again)

    def test_the_first_link_is_a_markdown_target_a_url_or_a_whole_path(self):
        base = "- [draft] [internal] **Did it.** Role: led. Outcome: done. Evidence: "
        for ev, want in [
            ("[PR 1](https://example.com/pull/1)", "https://example.com/pull/1"),
            ("https://example.com/a (merged); https://example.com/b", "https://example.com/a"),
            ("~/My Files/one note.md; https://example.com/b", "~/My Files/one note.md"),
            ("https://example.com/a.", "https://example.com/a"),
        ]:
            self.assertEqual(worklog.first_link(base + ev), want)
        text = "## Week of 2026-12-14\n" + "".join(
            f"{base}{ev}\n" for ev in ("[PR 1](https://example.com/1)", "[PR 2](https://example.com/2)",
                                       "~/My Files/one.md", "~/My Files/two.md"))
        code, out, _ = self.merge(text)
        self.assertEqual(code, 0)
        self.assertIn("added 4, skipped 0", out)
        self.assertIn("added 0, skipped 4", self.merge(text)[1])

    def test_a_heading_that_is_not_a_week_takes_its_entries_with_it(self):
        code, out, _ = self.merge(f"## Week of 2026-12-07\n{E1}\n## Week of 2026-12-14 (holiday)\n{E2}\n")
        self.assertEqual(code, 1)
        self.assertIn("added 1, skipped 0 already in the log, rejected 2", out)
        self.assertNotIn("Released the tool", self.text())

    def test_malformed_lines_and_non_mondays_are_rejected(self):
        code, out, _ = self.merge("## Week of 2026-12-15\n" + E1 + "\n## Week of 2026-12-14\n- [draft] nonsense\n"
                                  "- [draft] [internal] **x.** Role: boss. Evidence: https://e.com/z\n" + E3 + "\n")
        self.assertEqual(code, 1)
        self.assertIn("rejected 4", out)
        self.assertIn("not a Monday", out)
        self.assertIn("added 1", out)

    def test_merge_rejects_anything_but_a_draft(self):
        code, out, _ = self.merge("## Week of 2026-12-14\n" + E1.replace("[draft]", "[confirmed]") + "\n" + E3 + "\n")
        self.assertEqual(code, 1)
        self.assertIn("not a [draft] entry", out)
        self.assertNotIn("Wrote the review", self.text())

    def test_merge_reads_stdin_for_a_dash(self):
        old = sys.stdin
        sys.stdin = io.StringIO(SWEEP)
        try:
            code, out, _ = self.on_log("merge", "-")
        finally:
            sys.stdin = old
        self.assertEqual(code, 0)
        self.assertIn("added 4", out)

    def test_an_indented_entry_is_rejected_not_dropped(self):
        code, out, _ = self.merge("## Week of 2026-12-14\n  " + E1 + "\n" + E3 + "\nSome prose line.\n")
        self.assertEqual(code, 1)
        self.assertIn("an entry must start with '- '", out)
        self.assertIn("added 1", out)
        self.assertIn("rejected 1", out)

    def test_an_entry_before_any_heading_is_rejected(self):
        code, out, _ = self.merge(E1 + "\n")
        self.assertEqual(code, 1)
        self.assertIn("entry before any week heading", out)

    def test_an_existing_preamble_is_never_rewritten(self):
        self.log.write_text("# My log\n\nmy own words\n\n## Praise\n")
        self.merge()
        self.assertTrue(self.text().startswith("# My log\n\nmy own words\n\n## Week"))

    def test_every_log_command_needs_the_log(self):
        for argv in (["merge", "x"], ["check", "--from", "2026-12-01", "--to", "2026-12-07"], ["public"],
                     ["entries", "--from", "2026-12-01", "--to", "2026-12-07"], ["praise", "a", "b", "c"]):
            self.assertEqual(run(*argv)[0], 2, argv)


class Readers(Base):
    def test_praise_is_recorded_once_and_sorted(self):
        self.merge()
        self.assertIn("praise recorded", self.on_log("praise", "Dana", '"Great work"', "https://e.com/p", "--date", "2026-12-02")[1])
        self.assertIn("already recorded", self.on_log("praise", "Dana", "again", "https://e.com/p")[1])
        self.on_log("praise", "Robin Ames", "Thanks", "https://e.com/q", "--date", "2026-12-01")
        tail = self.text().split("## Praise")[1]
        self.assertLess(tail.index("2026-12-01"), tail.index("2026-12-02"))
        self.assertIn('- 2026-12-02 · Dana · "Great work" · https://e.com/p', tail)
        # a link that another link starts with is its own praise
        self.on_log("praise", "Dana", "Ten", "https://e.com/p/10")
        self.assertIn("praise recorded", self.on_log("praise", "Dana", "One", "https://e.com/p/1")[1])

    def test_praise_keeps_a_quote_on_one_line_and_a_section_below_it_as_it_was(self):
        self.log.write_text("# Work log\n\n## Praise\n\n## Ideas\n- zebra\n- apple\n")
        self.assertEqual(self.on_log("praise", "Dana", "Great\nwork", "https://example.com/p",
                                     "--date", "2026-12-15")[0], 0)
        self.assertIn('## Praise\n\n- 2026-12-15 · Dana · "Great work" · https://example.com/p\n'
                      "## Ideas\n- zebra\n- apple\n", self.text())

    def test_check_reports_missing_weeks_and_entries_without_a_link(self):
        self.merge()
        code, out, _ = self.on_log("check", "--from", "2026-11-30", "--to", "2026-12-21")
        self.assertEqual(code, 1)
        self.assertIn("weeks missing: ['2026-12-07', '2026-12-21']", out)
        self.assertEqual(self.on_log("check", "--from", "2026-12-14", "--to", "2026-12-18")[0], 0)
        t = self.text().replace("## Week of 2026-11-30\n", "## Week of 2026-11-30\n\n- [draft] [internal] **No link.** Role: led. Outcome: x.\n", 1)
        self.log.write_text(t)
        self.assertEqual(self.on_log("check", "--from", "2026-12-14", "--to", "2026-12-18")[0], 0)
        code, out, _ = self.on_log("check", "--from", "2026-11-30", "--to", "2026-12-18")
        self.assertEqual(code, 1)
        self.assertIn("entries with no evidence link: 1", out)

    def test_entries_prints_the_weeks_of_a_range_and_its_praise(self):
        self.merge()
        self.on_log("praise", "Dana", "Inside", "https://e.com/in", "--date", "2026-12-20")
        self.on_log("praise", "Dana", "Outside", "https://e.com/out", "--date", "2026-12-21")
        code, out, _ = self.on_log("entries", "--from", "2026-12-14", "--to", "2026-12-20")
        self.assertEqual(code, 0)
        self.assertIn("## Week of 2026-12-14  (2 entries)", out)
        self.assertIn("Wrote the review", out)
        self.assertIn("<!-- not swept: Slack -->", out)
        self.assertNotIn("Gave a talk", out)
        self.assertIn("Inside", out)
        self.assertNotIn("Outside", out)
        # a range that starts mid-week takes that week
        self.assertIn("Wrote the review", self.on_log("entries", "--from", "2026-12-16", "--to", "2026-12-20")[1])
        self.assertEqual(self.on_log("entries", "--from", "2027-01-04", "--to", "2027-01-10")[0], 1)

    def test_public_lists_only_public_entries(self):
        self.merge()
        out = self.on_log("public")[1]
        self.assertIn("Released the tool", out)
        self.assertIn("Gave a talk", out)
        self.assertNotIn("Wrote the review", out)


def git(repo, *argv, date="2026-12-10T12:00:00"):
    env = {**os.environ, "GIT_AUTHOR_NAME": "Dana", "GIT_AUTHOR_EMAIL": "dana@example.com",
           "GIT_COMMITTER_NAME": "Dana", "GIT_COMMITTER_EMAIL": "dana@example.com",
           "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
    subprocess.run(["git", "-C", str(repo), *argv], check=True, env=env, capture_output=True)


class Sources(Base):
    def test_commits_needs_roots_then_lists_commits_in_clones_and_worktrees(self):
        code, _, err = run("commits", "2026-12-01", "2026-12-31")
        self.assertEqual(code, 2)
        self.assertIn("--root", err)
        repo = self.dir / "code" / "proj"
        repo.mkdir(parents=True)
        git(repo, "init", "-q")
        git(repo, "commit", "-q", "--allow-empty", "-m", "first change")
        git(repo, "worktree", "add", "-q", "-b", "side", str(repo / ".claude" / "worktrees" / "side"))
        git(repo / ".claude" / "worktrees" / "side", "commit", "-q", "--allow-empty", "-m", "side change")
        (repo / "node_modules" / "dep").mkdir(parents=True)
        git(repo / "node_modules" / "dep", "init", "-q")
        git(repo / "node_modules" / "dep", "commit", "-q", "--allow-empty", "-m", "vendored change")
        code, out, _ = run("commits", "2026-12-01", "2026-12-31", "--root", str(self.dir / "code"), "--author", "dana@")
        self.assertEqual(code, 0)
        self.assertIn("first change", out)
        self.assertIn("side change", out)
        self.assertEqual(out.count("first change"), 1)  # the worktree shares the clone's commits
        self.assertNotIn("vendored change", out)
        self.assertNotIn("first change", run("commits", "2026-12-01", "2026-12-31", "--root",
                                             str(self.dir / "code"), "--author", "nobody@")[1])

    def test_sessions_give_prompts_and_last_words_and_skip_subagents_and_the_run(self):
        root = self.dir / "transcripts" / "proj"
        (root / "s1" / "subagents").mkdir(parents=True)

        def user(text, ts="2026-12-10T10:00:00Z", **kw):
            return json.dumps({"type": "user", "timestamp": ts, "cwd": "/work/x", "message": {"content": text}, **kw})

        def said(text, ts="2026-12-10T10:05:00Z"):
            return json.dumps({"type": "assistant", "timestamp": ts,
                               "message": {"content": [{"type": "text", "text": text}]}})
        (root / "a.jsonl").write_text("\n".join([
            json.dumps({"type": "custom-title", "customTitle": "plots"}),
            said("Before any prompt", "2026-12-10T09:00:00Z"),
            user("Fix the plot axis"), user("<command>x</command>"),
            said("Merged PR #7: https://github.com/o/r/pull/7"),
            user("side question", isSidechain=True)]) + "\n")
        (root / "s1" / "subagents" / "agent-x.jsonl").write_text(user("A subagent's brief") + "\n")
        (root / "b.jsonl").write_text(user("shoki: unattended Monday run. Date: 2026-12-14.") + "\n")
        (root / "c.jsonl").write_text(user("Reply with the single word OK.") + "\n")
        (root / "d.jsonl").write_text(user("Out of range", ts="2026-11-01T10:00:00Z") + "\n")
        code, out, _ = run("sessions", "2026-12-01", "2026-12-31", "--root", str(self.dir / "transcripts"))
        self.assertEqual(code, 0)
        self.assertIn("Fix the plot axis", out)
        self.assertIn("“plots”", out)
        self.assertIn("(1 prompts)", out)
        self.assertIn("last words: Merged PR #7: https://github.com/o/r/pull/7", out)
        for gone in ("Before any prompt", "side question", "A subagent's brief", "unattended Monday run",
                     "single word OK", "Out of range"):
            self.assertNotIn(gone, out)
        dest = self.dir / "s.txt"
        out = run("sessions", "2026-12-01", "2026-12-31", "--root", str(self.dir / "transcripts"), "--out", str(dest))[1]
        self.assertIn("1 sessions", out)
        self.assertIn("Fix the plot axis", dest.read_text())

    def test_sessions_out_makes_the_weeks_folder(self):
        out = self.dir / ".sweep/2026-12-14/sessions.txt"
        (self.dir / "projects").mkdir()
        code, said, _ = run("sessions", "2026-12-14", "2026-12-20", "--root", str(self.dir / "projects"),
                            "--out", str(out))
        self.assertEqual(code, 0, said)
        self.assertTrue(out.is_file())

    def test_sessions_are_bucketed_by_local_time(self):
        root = self.dir / "transcripts" / "proj"
        root.mkdir(parents=True)
        # Sunday 20:00 in New York is Monday 01:00 UTC.
        line = json.dumps({"type": "user", "timestamp": "2026-12-21T01:00:00.000Z", "cwd": "/w",
                           "message": {"content": "Sunday evening work"}})
        (root / "a.jsonl").write_text(line + "\n")
        old = os.environ.get("TZ")
        os.environ["TZ"] = "America/New_York"
        time.tzset()
        try:
            week = run("sessions", "2026-12-14", "2026-12-20", "--root", str(self.dir / "transcripts"))[1]
            nxt = run("sessions", "2026-12-21", "2026-12-27", "--root", str(self.dir / "transcripts"))[1]
        finally:
            if old is None:
                os.environ.pop("TZ")
            else:
                os.environ["TZ"] = old
            time.tzset()
        self.assertIn("Sunday evening work", week)
        self.assertIn("2026-12-20T20:00", week)
        self.assertNotIn("Sunday evening work", nxt)

    def test_records_lists_task_records_changed_in_range(self):
        new = self.dir / "work" / "repo" / ".claude" / "worktrees" / "task-a"
        old = self.dir / "work" / "old-task"
        hidden = self.dir / "work" / ".cache" / "t"
        for d in (new, old, hidden):
            d.mkdir(parents=True)
        (new / "SPEC.md").write_text("# Task A\n")
        (new / "progress.txt").write_text("Branch: a\n")
        (old / "CLAUDE.local.md").write_text("## Progress\n")
        (hidden / "SPEC.md").write_text("# Hidden\n")
        (self.dir / "work" / "empty").mkdir()
        (self.dir / "work" / "empty" / "SPEC.md").write_text("")
        t_old = time.mktime(time.strptime("2026-11-02", "%Y-%m-%d"))
        os.utime(old / "CLAUDE.local.md", (t_old, t_old))
        t_new = time.mktime(time.strptime("2026-12-16 12:00", "%Y-%m-%d %H:%M"))
        for f in (new / "SPEC.md", new / "progress.txt", hidden / "SPEC.md", self.dir / "work" / "empty" / "SPEC.md"):
            os.utime(f, (t_new, t_new))
        self.assertEqual(run("records", "2026-12-14", "2026-12-20")[0], 2)
        code, out, _ = run("records", "2026-12-14", "2026-12-20", "--root", str(self.dir / "work"))
        self.assertEqual(code, 0)
        self.assertIn("task-a", out)
        self.assertIn("SPEC.md  2026-12-16  # Task A", out)
        self.assertIn("progress.txt  2026-12-16  Branch: a", out)
        self.assertNotIn("old-task", out)
        self.assertNotIn("Hidden", out)
        self.assertIn("1 folders", out)

    def test_dated_prints_a_lists_lines_in_range_under_their_headings(self):
        lst = self.dir / "progress.md"
        lst.write_text("# Progress\n\n## Paper\n- 2026-12-18 · Paper · Result: methods merged\n"
                       "- 2026-12-10 · Paper · Done: older\n\n## Site\n- 2026-12-19 · Site · Done: launched\n"
                       "- 2026-12-21 · Site · Done: later\n")
        code, out, _ = run("dated", str(lst), "2026-12-14", "2026-12-20")
        self.assertEqual(code, 0)
        self.assertIn("## Paper\n- 2026-12-18 · Paper · Result: methods merged", out)
        self.assertIn("## Site\n- 2026-12-19 · Site · Done: launched", out)
        self.assertNotIn("older", out)
        self.assertNotIn("later", out)
        self.assertIn("2 lines dated", out)
        self.assertEqual(run("dated", str(self.dir / "none.md"), "2026-12-14", "2026-12-20")[0], 1)


def _merge_in_process(log, sweep, n):
    sys.stdout = io.StringIO()
    for i in range(n):
        Path(sweep + str(i)).write_text(f"## Week of 2026-12-14\n- [draft] [internal] **P{i}.** Role: led. "
                                        f"Outcome: x. Evidence: https://example.com/p{os.getpid()}-{i}\n")
        assert worklog.main(["merge", sweep + str(i), "--log", log]) == 0


class Pinned(Base):
    """Under $SHOKI_LOG, as the Monday job runs it, the script writes nothing outside the log's folder."""
    def setUp(self):
        super().setUp()
        os.environ["SHOKI_LOG"] = str(self.log)

    def tearDown(self):
        os.environ.pop("SHOKI_LOG", None)

    def test_another_log_is_refused(self):
        other = self.dir / "elsewhere" / "victim.txt"
        other.parent.mkdir()
        other.write_text("keep me")
        self.sweep.write_text(SWEEP)
        code, _, err = run("merge", str(self.sweep), "--log", str(other))
        self.assertEqual(code, 1)
        self.assertIn("not the log this run keeps", err)
        self.assertEqual(other.read_text(), "keep me")
        self.assertEqual(self.merge()[0], 0)

    def test_sessions_out_must_be_in_the_logs_folder(self):
        (self.dir / "t").mkdir()
        code, _, err = run("sessions", "2026-12-01", "2026-12-31", "--root", str(self.dir / "t"),
                           "--out", str(Path(tempfile.mkdtemp()) / "x.txt"))
        self.assertEqual(code, 1)
        self.assertIn("outside the log's folder", err)
        ok = self.dir / ".sweep" / "s.txt"
        ok.parent.mkdir()
        self.assertEqual(run("sessions", "2026-12-01", "2026-12-31", "--root", str(self.dir / "t"),
                             "--out", str(ok))[0], 0)

    def test_keep_copies_a_note_and_nothing_else(self):
        (self.dir / "notes").mkdir()
        note = self.dir / "notes" / "work-log_monday-note_2026-12-21.md"
        note.write_text("# Week\n")
        code, out, _ = self.on_log("keep", str(note))
        self.assertEqual(code, 0)
        self.assertEqual((self.dir / ".sweep" / "work-log_monday-note_2026-12-21.orig.md").read_text(), "# Week\n")
        self.assertEqual(self.on_log("keep", str(self.log))[0], 1)


class Writes(Base):
    def test_every_write_takes_the_lock_file(self):
        self.merge()
        self.assertTrue((self.dir / "work-log.md.lock").is_file())
        fd = os.open(self.dir / "work-log.md.lock", os.O_RDWR)
        fcntl.flock(fd, fcntl.LOCK_EX)
        p = subprocess.Popen([sys.executable, str(SCRIPT), "praise", "Dana", "q", "https://e.com/p", "--log", str(self.log)],
                             stdout=subprocess.PIPE, text=True)
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                p.communicate(timeout=1.5)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        out, _ = p.communicate(timeout=20)
        self.assertIn("praise recorded", out)

    def test_backups_keep_the_newest_twenty_and_copy_the_old_log(self):
        self.merge()
        before = self.text()
        self.on_log("praise", "Dana", "q", "https://e.com/p")
        newest = sorted((self.dir / ".work-log-backups").glob("work-log.md.*"))[-1]
        self.assertEqual(newest.read_text(), before)
        for i in range(25):
            self.on_log("praise", "Dana", f"q{i}", f"https://e.com/{i}")
        self.assertEqual(len(list((self.dir / ".work-log-backups").glob("work-log.md.*"))), worklog.BACKUPS)

    def test_a_write_that_changes_nothing_makes_no_backup(self):
        self.merge()
        self.on_log("praise", "Dana", "q", "https://e.com/p")
        n = len(list((self.dir / ".work-log-backups").glob("*")))
        before = self.text()
        self.merge()
        self.on_log("praise", "Dana", "q", "https://e.com/p")
        self.assertEqual(self.text(), before)
        self.assertEqual(len(list((self.dir / ".work-log-backups").glob("*"))), n)

    def test_two_processes_writing_at_once_lose_nothing(self):
        procs = [mp.Process(target=_merge_in_process, args=(str(self.log), str(self.dir / f"s{k}-"), 15)) for k in range(3)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(120)
            self.assertEqual(p.exitcode, 0)
        self.assertEqual(self.text().count("- [draft]"), 45)


class Help(unittest.TestCase):
    def test_the_docstring_is_the_help_and_runs_under_python3(self):
        out = subprocess.run([sys.executable, "-I", str(SCRIPT), "--help"], capture_output=True, text=True).stdout
        self.assertIn("Subcommands:", out)
        self.assertIn("ISO 8601", out)


if __name__ == "__main__":
    unittest.main()
