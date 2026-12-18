"""worklog.py, shoki's work-log script: the merge, praise, check and public commands, the weekly review
(review, confirm, fix, drop: the user's word is required), the sweep's sources (results, commits,
sessions), the view of finished work, and the lock and backups every write takes."""
import contextlib
import fcntl
import io
import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/shoki/scripts/worklog.py"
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


def run(*argv, env=None):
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
        self.saved = {k: os.environ.get(k) for k in os.environ if k.startswith("COS_")}
        for k in self.saved:
            os.environ.pop(k, None)
        os.environ["COS_WORKLOG"] = str(self.log)
        os.environ["COS_BOARD"] = str(self.dir / "board.md")
        os.environ["COS_NOW"] = "2026-12-18 15:00"
        self.sweep = self.dir / "sweep.md"
        self.sweep.write_text(SWEEP)

    def tearDown(self):
        for k in [k for k in os.environ if k.startswith("COS_")]:
            os.environ.pop(k)
        os.environ.update({k: v for k, v in self.saved.items() if v is not None})

    def merge(self, text=SWEEP):
        self.sweep.write_text(text)
        res = run("merge", str(self.sweep))
        if self.log.exists() and "- [draft] [internal] **Old item.**" in self.text():
            # a merge only adds drafts: the confirmed entry is the review's doing
            self.log.write_text(self.text().replace("- [draft] [internal] **Old item.**", "- [confirmed] [internal] **Old item.**"))
        return res

    def text(self):
        return self.log.read_text()


class Merge(Base):
    def test_a_new_log_gets_the_generic_header_and_weeks_in_order(self):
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
        self.assertEqual(self.text(), again)

    def test_malformed_lines_and_non_mondays_are_rejected(self):
        code, out, _ = self.merge("## Week of 2026-12-15\n" + E1 + "\n## Week of 2026-12-14\n- [draft] nonsense\n"
                                  "- [draft] [internal] **x.** Role: boss. Evidence: https://e.com/z\n" + E3 + "\n")
        self.assertEqual(code, 1)
        self.assertIn("rejected 4", out)
        self.assertIn("not a Monday", out)
        self.assertIn("added 1", out)

    def test_skipped_lines_are_named_and_a_skipped_closing_entry_fails(self):
        self.merge()
        code, out, _ = self.merge("## Week of 2026-12-14\n" + E1 + "\n")
        self.assertEqual(code, 0)
        self.assertIn("skipped, first link already in the log: https://example.com/a", out)
        closing = ("- [draft] [internal] **Closed: Example project.** Role: led. Outcome: shipped. "
                   "Evidence: https://example.com/a")
        code, out, _ = self.merge("## Week of 2026-12-14\n" + closing + "\n")
        self.assertEqual(code, 1)
        self.assertIn("a closing entry (**Closed:) was skipped", out)
        code, out, _ = self.merge("## Week of 2026-12-14\n" + closing.replace("/a", "/zz") + "\n")
        self.assertEqual(code, 0)
        self.assertIn("added 1", out)

    def test_merge_rejects_anything_but_a_draft(self):
        code, out, _ = self.merge("## Week of 2026-12-14\n" + E1.replace("[draft]", "[confirmed]") + "\n" + E3 + "\n")
        self.assertEqual(code, 1)
        self.assertIn("rejected 1", out)
        self.assertIn("not a [draft] entry", out)
        self.assertIn("added 1", out)
        self.assertNotIn("Wrote the review", self.text())

    def test_an_identical_closing_entry_already_in_the_log_is_a_retry(self):
        closing = ("- [draft] [internal] **Closed: Example project.** Role: led. Outcome: shipped. "
                   "Evidence: https://example.com/cl")
        self.assertEqual(self.merge("## Week of 2026-12-14\n" + closing + "\n")[0], 0)
        code, out, _ = self.merge("## Week of 2026-12-14\n" + closing + "\n")
        self.assertEqual(code, 0)
        self.assertIn("already in the log: https://example.com/cl", out)
        # once confirmed, the same line is still the same entry
        self.log.write_text(self.text().replace("- [draft] [internal] **Closed", "- [confirmed] [internal] **Closed"))
        self.assertEqual(self.merge("## Week of 2026-12-14\n" + closing + "\n")[0], 0)
        other = closing.replace("shipped", "shipped late")
        self.assertEqual(self.merge("## Week of 2026-12-14\n" + other + "\n")[0], 1)

    def test_merge_reads_stdin_for_a_dash(self):
        old = sys.stdin
        sys.stdin = io.StringIO(SWEEP)
        try:
            code, out, _ = run("merge", "-")
        finally:
            sys.stdin = old
        self.assertEqual(code, 0)
        self.assertIn("added 4", out)
        self.assertIn("Wrote the review", self.text())

    def test_an_entry_before_any_heading_is_rejected(self):
        code, out, _ = self.merge(E1 + "\n")
        self.assertEqual(code, 1)
        self.assertIn("entry before any week heading", out)

    def test_an_existing_preamble_is_never_rewritten(self):
        self.log.write_text("# My log\n\nmy own words\n\n## Praise\n")
        self.merge()
        self.assertTrue(self.text().startswith("# My log\n\nmy own words\n\n## Week"))


class PraiseCheckPublic(Base):
    def test_praise_is_recorded_once_and_sorted(self):
        self.merge()
        self.assertIn("praise recorded", run("praise", "Dana", '"Great work"', "https://e.com/p", "--date", "2026-12-02")[1])
        self.assertIn("already recorded", run("praise", "Dana", "again", "https://e.com/p")[1])
        run("praise", "Robin Ames", "Thanks", "https://e.com/q", "--date", "2026-12-01")
        tail = self.text().split("## Praise")[1]
        self.assertLess(tail.index("2026-12-01"), tail.index("2026-12-02"))
        self.assertIn('- 2026-12-02 · Dana · "Great work" · https://e.com/p', tail)

    def test_check_reports_missing_weeks_and_entries_without_a_link(self):
        self.merge()
        code, out, _ = run("check", "--from", "2026-11-30", "--to", "2026-12-21")
        self.assertEqual(code, 1)
        self.assertIn("weeks missing: ['2026-12-07', '2026-12-21']", out)
        code, out, _ = run("check", "--from", "2026-12-14", "--to", "2026-12-18")
        self.assertEqual(code, 0)

    def test_check_scans_for_missing_links_only_in_the_range(self):
        self.merge()
        t = self.text().replace("## Week of 2026-11-30\n", "## Week of 2026-11-30\n\n- [draft] [internal] **No link.** Role: led. Outcome: x.\n", 1)
        self.log.write_text(t)
        self.assertEqual(run("check", "--from", "2026-12-14", "--to", "2026-12-18")[0], 0)
        code, out, _ = run("check", "--from", "2026-11-30", "--to", "2026-12-18")
        self.assertEqual(code, 1)
        self.assertIn("entries with no evidence link: 1", out)

    def test_public_lists_only_public_entries(self):
        self.merge()
        out = run("public")[1]
        self.assertIn("Released the tool", out)
        self.assertIn("Gave a talk", out)
        self.assertNotIn("Wrote the review", out)


class Entries(Base):
    def test_serves_with_two_objectives_and_old_entries_parse(self):
        e = worklog.parse_entry(E2)
        self.assertEqual(e["serves"], ["Garden", "Writing"])
        self.assertEqual(e["links"], ["https://example.com/b", "https://example.com/b2"])
        self.assertEqual(e["outcome"], "v1 out.")
        old = worklog.parse_entry(E1)
        self.assertEqual(old["serves"], [])
        self.assertEqual(old["role"], "led")
        self.assertTrue(worklog.ENTRY_RE.match(E2) and worklog.ENTRY_RE.match(E1))


class Review(Base):
    def setUp(self):
        super().setUp()
        self.merge()

    def test_review_prints_the_newest_week_with_drafts_numbered(self):
        code, out, _ = run("review")
        self.assertEqual(code, 0)
        self.assertIn("Week of 2026-12-14: 2 entries, 2 draft", out)
        self.assertIn("1. [draft] [internal] **Wrote the review.**", out)
        self.assertIn("2. [draft] [public] **Released the tool.**", out)
        self.assertIn("<!-- not swept: Slack -->", out)
        self.assertIn("1 earlier weeks hold drafts.", out)
        self.assertNotIn("before the review began", out)
        self.assertNotIn("Gave a talk", out)

    def test_review_week_shows_any_week_and_a_missing_week_is_an_error(self):
        out = run("review", "--week", "2026-11-30")[1]
        self.assertIn("1. [draft] [public] **Gave a talk.**", out)
        self.assertIn("2. [confirmed]", out)
        self.assertEqual(run("review", "--week", "2026-01-05")[0], 1)

    def test_review_is_read_only(self):
        before = self.text()
        run("review")
        run("review", "--week", "2026-11-30")
        self.assertEqual(self.text(), before)

    def test_review_without_a_start_line_shows_the_newest_draft_week(self):
        self.assertNotIn("Weekly review since", self.text())
        self.assertIn("Week of 2026-12-14", run("review")[1])

    def test_review_with_a_start_line_shows_the_oldest_week_from_it_and_counts_the_earlier(self):
        # the line belongs in the preamble, above the first week
        self.log.write_text(self.text().replace("\n## Week of", "\nWeekly review since: 2026-12-07\n\n## Week of", 1))
        self.assertEqual(worklog.start_week(worklog.split(self.text())[0]), "2026-12-07")
        # add a second, later draft week to see the oldest-first order
        self.merge("## Week of 2026-12-07\n- [draft] [internal] **Mid.** Role: led. Outcome: x. Evidence: https://example.com/m\n")
        out = run("review")[1]
        self.assertIn("Week of 2026-12-07:", out)
        self.assertNotIn("Gave a talk", out)  # before the start week: counted, not shown
        self.assertIn("1 weeks from before the review began still hold drafts; reviewed only on request.", out)
        run("confirm", "--week", "2026-12-07", "--word", "ok")
        self.assertIn("Week of 2026-12-14:", run("review")[1])
        run("confirm", "--week", "2026-12-14", "--word", "ok")
        out = run("review")
        self.assertEqual(out[0], 0)
        self.assertIn("No week in the review holds drafts.", out[1])
        self.assertIn("1 weeks from before the review began", out[1])

    def test_confirm_adds_the_start_line_once_and_never_moves_it(self):
        run("confirm", "--week", "2026-11-30", "--word", "ok")
        pre = worklog.split(self.text())[0]
        self.assertEqual(worklog.start_week(pre), "2026-12-14")
        self.assertEqual(self.text().count("Weekly review since:"), 1)
        self.merge("## Week of 2026-12-21\n- [draft] [internal] **Later.** Role: led. Outcome: x. Evidence: https://example.com/l\n")
        run("confirm", "--week", "2026-12-21", "--word", "ok")
        self.assertEqual(self.text().count("Weekly review since:"), 1)
        self.assertEqual(worklog.start_week(worklog.split(self.text())[0]), "2026-12-14")

    def test_the_start_line_is_the_newest_week_even_when_an_old_week_is_confirmed(self):
        run("confirm", "--entry", "https://example.com/c", "--word", "ok")
        self.assertEqual(worklog.start_week(worklog.split(self.text())[0]), "2026-12-14")
        run("confirm", "--week", "2026-11-30", "--word", "ok")
        self.assertIn("Week of 2026-12-14", run("review")[1])


class Changes(Base):
    def setUp(self):
        super().setUp()
        self.merge()

    def assertUntouched(self, argv, code):
        before = self.text()
        backups = list((self.dir / ".work-log-backups").glob("*")) if (self.dir / ".work-log-backups").exists() else []
        c, _, _ = run(*argv)
        self.assertEqual(c, code, argv)
        self.assertEqual(self.text(), before)
        after = list((self.dir / ".work-log-backups").glob("*")) if (self.dir / ".work-log-backups").exists() else []
        self.assertEqual(len(after), len(backups))

    def test_confirm_fix_and_drop_refuse_without_the_word(self):
        self.assertUntouched(["confirm", "--week", "2026-12-14"], 2)
        self.assertUntouched(["confirm", "--entry", "https://example.com/a"], 2)
        self.assertUntouched(["confirm", "--entry", "https://example.com/a", "--word", "  "], 2)
        self.assertUntouched(["fix", "--entry", "https://example.com/a", "--role", "co-led"], 2)
        self.assertUntouched(["fix", "--entry", "https://example.com/a", "--confirm"], 2)
        self.assertUntouched(["drop", "--entry", "https://example.com/a"], 2)

    def test_fix_serves_alone_on_a_draft_stays_a_draft_but_needs_the_word(self):
        self.assertUntouched(["fix", "--entry", "https://example.com/a", "--serves", "Orchard; Workshop"], 2)
        code, _, err = run("fix", "--entry", "https://example.com/a", "--serves", "Orchard; Workshop", "--word", "ok")
        self.assertEqual(code, 0, err)
        t = self.text()
        self.assertIn("- [draft] [internal] **Wrote the review.** Role: led. Serves: Orchard; Workshop. "
                      "Outcome: sent to Dana. Evidence: https://example.com/a", t)
        self.assertEqual(run("fix", "--entry", "https://example.com/a", "--serves", "Workshop", "--word", "ok")[0], 0)
        self.assertIn("Serves: Workshop. Outcome", self.text())
        self.assertEqual(run("fix", "--entry", "https://example.com/d", "--serves", "X", "--word", "yes")[0], 0)

    def test_fix_keeps_unlabelled_outcome_text_after_serves(self):
        self.merge("## Week of 2026-12-07\n- [draft] [public] **Shipped.** Role: led. Serves: Garden. Shipped it. "
                   "Evidence: https://example.com/u\n")
        e = worklog.parse_entry("- [draft] [public] **Shipped.** Role: led. Serves: Garden. Shipped it. Evidence: https://example.com/u")
        self.assertEqual(e["serves"], ["Garden"])
        self.assertEqual(e["outcome"], "Shipped it.")
        run("fix", "--entry", "https://example.com/u", "--serves", "Garden; Writing", "--word", "y")
        self.assertIn("Serves: Garden; Writing. Shipped it. Evidence: https://example.com/u", self.text())

    def test_fix_outcome_gets_a_final_period(self):
        run("fix", "--entry", "https://example.com/a", "--outcome", "Sent to Dana", "--word", "y")
        self.assertIn("Outcome: Sent to Dana. Evidence: https://example.com/a", self.text())

    def test_confirm_by_week_and_by_entry(self):
        code, out, _ = run("confirm", "--week", "2026-12-14", "--word", "ok")
        self.assertEqual((code, out.strip()), (0, "confirmed 2 entries in week of 2026-12-14"))
        self.assertNotIn("[draft] [internal] **Wrote", self.text())
        self.assertEqual(run("confirm", "--entry", "https://example.com/c", "--word", "ok")[0], 0)
        self.assertIn("- [confirmed] [public] **Gave a talk.**", self.text())

    def test_confirm_entry_needs_exactly_one_match(self):
        self.assertUntouched(["confirm", "--entry", "https://example.com/nope", "--word", "ok"], 1)
        t = self.text() + "\n"
        self.log.write_text(t.replace("## Praise", "## Week of 2026-11-23\n\n" + E1 + "\n\n## Praise", 1))
        self.assertUntouched(["confirm", "--entry", "https://example.com/a", "--word", "ok"], 1)

    def test_fix_rewrites_fields_and_validates(self):
        code, _, err = run("fix", "--entry", "https://example.com/a", "--what", "Wrote the full review",
                           "--role", "co-led", "--mark", "public", "--outcome", "Sent and accepted.",
                           "--confirm", "--word", "yes")
        self.assertEqual(code, 0, err)
        self.assertIn("- [confirmed] [public] **Wrote the full review.** Role: co-led. Outcome: Sent and accepted. "
                      "Evidence: https://example.com/a", self.text())
        self.assertUntouched(["fix", "--entry", "https://example.com/b", "--role", "boss", "--word", "y"], 2)
        self.assertUntouched(["fix", "--entry", "https://example.com/b", "--mark", "secret", "--word", "y"], 2)
        self.assertUntouched(["fix", "--entry", "https://example.com/b", "--word", "y"], 2)

    def test_fix_can_clear_serves(self):
        run("fix", "--entry", "https://example.com/b", "--serves", "", "--word", "y")
        self.assertIn("**Released the tool.** Role: co-led. Outcome: v1 out.", self.text())

    def test_drop_removes_the_entry(self):
        self.assertEqual(run("drop", "--entry", "https://example.com/b", "--word", "gone")[0], 0)
        self.assertNotIn("Released the tool", self.text())
        self.assertIn("Wrote the review", self.text())
        self.assertEqual(run("drop", "--entry", "https://example.com/b", "--word", "gone")[0], 1)


class Sources(Base):
    def test_results_reads_result_lines_in_range(self):
        prog = self.dir / "progress.md"
        prog.write_text("## Topic\n- 2026-12-18 · Example paper · Result: example--x: methods merged (PR #7) · example--x\n"
                        "- 2026-12-10 · Example paper · Result: example--y: older\n"
                        "- 2026-12-17 · Example paper · Done: example--z\n"
                        "- 2026-12-19 · Example paper · Result: example--w: later\n")
        out = run("results", "2026-12-15", "2026-12-18")[1]
        self.assertIn("example--x: methods merged", out)
        for gone in ("example--y", "example--z", "example--w"):
            self.assertNotIn(gone, out)
        os.environ["COS_PROGRESS"] = str(self.dir / "other.md")
        self.assertIn("no progress list", run("results", "2026-12-15", "2026-12-18")[1])

    def test_commits_needs_roots_then_lists_commits(self):
        code, _, err = run("commits", "2026-12-01", "2026-12-31")
        self.assertEqual(code, 2)
        self.assertIn("COS_REPO_ROOTS", err)
        repo = self.dir / "code" / "proj"
        repo.mkdir(parents=True)
        env = {**os.environ, "GIT_AUTHOR_NAME": "Dana", "GIT_AUTHOR_EMAIL": "dana@example.com",
               "GIT_COMMITTER_NAME": "Dana", "GIT_COMMITTER_EMAIL": "dana@example.com",
               "GIT_AUTHOR_DATE": "2026-12-10T12:00:00", "GIT_COMMITTER_DATE": "2026-12-10T12:00:00"}
        for argv in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "first change"]):
            subprocess.run(["git", "-C", str(repo)] + argv, check=True, env=env)
        os.environ["COS_REPO_ROOTS"] = str(self.dir / "code")
        code, out, _ = run("commits", "2026-12-01", "2026-12-31", "--author", "dana@")
        self.assertEqual(code, 0)
        self.assertIn("first change", out)
        self.assertIn("(1 commits)", out)
        os.environ["COS_GIT_AUTHOR"] = "nobody@"
        self.assertNotIn("first change", run("commits", "2026-12-01", "2026-12-31")[1])

    def test_sessions_lists_prompts_and_skips_the_sweep(self):
        root = self.dir / "transcripts" / "proj"
        root.mkdir(parents=True)

        def line(text, ts="2026-12-10T10:00:00Z"):
            return json.dumps({"type": "user", "timestamp": ts, "cwd": "/work/x", "message": {"content": text}},
                              separators=(",", ":"))
        (root / "a.jsonl").write_text(line("Fix the plot axis") + "\n" + line("<command>x</command>") + "\n")
        (root / "b.jsonl").write_text(line("Use the shoki skill. This is the unattended weekly sweep for x") + "\n")
        (root / "c.jsonl").write_text(line("Reply with the single word OK.") + "\n")
        os.environ["COS_TRANSCRIPTS"] = str(self.dir / "transcripts")
        out = run("sessions", "2026-12-01", "2026-12-31")[1]
        self.assertIn("Fix the plot axis", out)
        self.assertIn("(1 prompts)", out)
        self.assertNotIn("unattended weekly sweep", out)
        self.assertNotIn("single word OK", out)


class View(Base):
    def setUp(self):
        super().setUp()
        self.merge()
        self.obj = self.dir / "objectives.txt"
        self.obj.write_text("Orchard | Jars preserved | the pantry list\n"
                            "Garden | Beds planted | the notebook\n"
                            "Writing | Pieces published | the blog\n"
                            "Workshop | Tools repaired | the shed log\n")

    def page(self, *extra):
        code, out, err = run("view", "--objectives", str(self.obj), *extra)
        self.assertEqual(code, 0, err)
        path = Path(out.strip())
        self.assertTrue(path.is_file())
        return path, path.read_text()

    def test_default_path_is_beside_the_log(self):
        path, _ = self.page()
        self.assertEqual(path, self.dir / "work-view.html")
        self.assertEqual(self.page("--out", str(self.dir / "x" / "v.html"))[0], self.dir / "x" / "v.html")

    def test_nothing_loads_from_the_network(self):
        _, page = self.page()
        for bad in ("src=", "stylesheet", "@import", "url(http", "<script", "<img", "<link", "@font-face"):
            self.assertNotIn(bad, page, bad)
        self.assertIn("prefers-color-scheme:dark", page)
        self.assertNotRegex(page, r"""(?i)\burl\(""")

    def test_log_text_is_escaped(self):
        self.merge("## Week of 2026-12-14\n- [draft] [internal] **<script>alert(1)</script> & more.** Role: led. "
                   "Serves: Writing. Outcome: <b>bold</b>. Evidence: https://example.com/x\"onclick=\"y\n")
        _, page = self.page()
        self.assertNotIn("<script", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; more.", page)
        self.assertNotIn("<b>bold", page)
        self.assertNotIn('"onclick="', page)

    def test_a_two_objective_entry_appears_under_both_and_marks_the_other(self):
        _, page = self.page()
        open_tools = page[page.index("<h2>Garden</h2>"):page.index("<h2>Writing</h2>")]
        publish = page[page.index("<h2>Writing</h2>"):page.index("<h2>Workshop</h2>")]
        self.assertIn("Released the tool", open_tools)
        self.assertIn("Released the tool", publish)
        self.assertIn("also serves: Writing", open_tools)
        self.assertIn("also serves: Garden", publish)
        self.assertIn("Gave a talk", publish)
        self.assertNotIn("Gave a talk", open_tools)

    def test_sections_in_file_order_with_measure_source_and_counts(self):
        _, page = self.page()
        order = [page.index(f"<h2>{n}</h2>") for n in ("Orchard", "Garden", "Writing", "Workshop")]
        self.assertEqual(order, sorted(order))
        self.assertIn("Measure: Beds planted", page)
        self.assertIn("Source: the notebook", page)
        self.assertIn("1 entries: 0 confirmed, 1 draft · 1 public · by role: 1 co-led", page)
        self.assertIn("0 entries: 0 confirmed, 0 draft", page)
        self.assertIn("Drawn 2026-12-18 15:00", page)

    def test_weeks_newest_first(self):
        self.merge("## Week of 2026-11-30\n- [draft] [public] **Early talk.** Role: led. Serves: Writing. Outcome: x. "
                   "Evidence: https://example.com/e\n")
        _, page = self.page()
        publish = page[page.index("<h2>Writing</h2>"):page.index("<h2>Workshop</h2>")]
        self.assertLess(publish.index("Week of 2026-12-14"), publish.index("Week of 2026-11-30"))

    def test_not_placed_is_collapsed_and_counted_and_evidence_links_are_anchors(self):
        _, page = self.page()
        self.assertIn("<details><summary>Not placed (2)</summary>", page)
        un = page[page.index("<details>"):page.index("</details>")]
        self.assertIn("Wrote the review", un)
        self.assertIn("Old item", un)
        self.assertNotIn("Released the tool", un)
        self.assertIn('<a href="https://example.com/b2">', page)
        self.assertLess(page.index("</details>"), page.index("<h2>Praise</h2>"))

    def test_without_an_objectives_file_it_groups_by_every_serves_name_in_first_seen_order(self):
        code, out, _ = run("view")
        page = Path(out.strip()).read_text()
        names = re.findall(r"<h2>([^<]+)</h2>", page)
        # the log is read oldest week first, so the talk's objective is seen before the release's
        self.assertEqual([n for n in names if n != "Praise"], ["Writing", "Garden"])

    def test_the_page_carries_a_content_security_policy(self):
        _, page = self.page()
        self.assertIn('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">', page)

    def test_out_is_refused_when_it_would_overwrite_the_log_or_a_record_file(self):
        self.merge()
        (self.dir / "board.md").write_text("# Board\n")
        before = self.text()
        for target in (self.log, self.dir / "work-log.md.lock", self.dir / "board.md", self.dir / "progress.md",
                       self.dir / "parked.md", self.dir / "mail-rules.md", self.dir / ".work-log-backups" / "x.html",
                       self.dir / "notes.txt", self.dir / "view"):
            code, _, err = run("view", "--objectives", str(self.obj), "--out", str(target))
            self.assertEqual(code, 1, target)
            self.assertIn("Refused", err)
        link = self.dir / "link.html"
        link.symlink_to(self.log)
        self.assertEqual(run("view", "--objectives", str(self.obj), "--out", str(link))[0], 1)
        self.assertEqual(self.text(), before)
        self.assertEqual((self.dir / "board.md").read_text(), "# Board\n")
        self.assertEqual(run("view", "--objectives", str(self.obj), "--out", str(self.dir / "ok.html"))[0], 0)

    def test_praise_is_listed(self):
        run("praise", "Dana", "Lovely <work>", "https://e.com/p", "--date", "2026-12-02")
        _, page = self.page()
        self.assertIn("Lovely &lt;work&gt;", page)
        self.assertIn('<a href="https://e.com/p">', page)


def _merge_in_process(log, sweep, n):
    os.environ["COS_WORKLOG"] = log
    sys.stdout = io.StringIO()
    for i in range(n):
        Path(sweep + str(i)).write_text(f"## Week of 2026-12-14\n- [draft] [internal] **P{i}.** Role: led. "
                                        f"Outcome: x. Evidence: https://example.com/p{os.getpid()}-{i}\n")
        assert worklog.main(["merge", sweep + str(i)]) == 0


class Writes(Base):
    def test_every_write_takes_the_lock_file_and_keeps_backups(self):
        self.merge()
        self.assertTrue((self.dir / "work-log.md.lock").is_file())
        # a held lock blocks a writer until it is released
        fd = os.open(self.dir / "work-log.md.lock", os.O_RDWR)
        fcntl.flock(fd, fcntl.LOCK_EX)
        p = subprocess.Popen([sys.executable, str(SCRIPT), "praise", "Dana", "q", "https://e.com/p"],
                             env={**os.environ}, stdout=subprocess.PIPE, text=True)
        try:
            with self.assertRaises(subprocess.TimeoutExpired):
                p.communicate(timeout=1.5)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        out, _ = p.communicate(timeout=20)
        self.assertIn("praise recorded", out)

    def test_backups_keep_the_newest_twenty(self):
        self.merge()
        for i in range(25):
            run("praise", "Dana", f"q{i}", f"https://e.com/{i}")
        keep = list((self.dir / ".work-log-backups").glob("work-log.md.*"))
        self.assertEqual(len(keep), worklog.BACKUPS)

    def test_a_write_that_changes_nothing_makes_no_backup(self):
        self.merge()
        run("praise", "Dana", "q", "https://e.com/p")
        n = len(list((self.dir / ".work-log-backups").glob("*")))
        before = self.text()
        self.merge()  # the same sweep again: nothing changes
        run("praise", "Dana", "q", "https://e.com/p")  # already recorded
        self.assertEqual(self.text(), before)
        self.assertEqual(len(list((self.dir / ".work-log-backups").glob("*"))), n)

    def test_the_old_log_is_copied_before_a_write(self):
        self.merge()
        before = self.text()
        run("praise", "Dana", "q", "https://e.com/p")
        newest = sorted((self.dir / ".work-log-backups").glob("work-log.md.*"))[-1]
        self.assertEqual(newest.read_text(), before)

    def test_two_processes_writing_at_once_lose_nothing(self):
        procs = [mp.Process(target=_merge_in_process, args=(str(self.log), str(self.dir / f"s{k}-"), 15)) for k in range(3)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(120)
            self.assertEqual(p.exitcode, 0)
        self.assertEqual(self.text().count("- [draft]"), 45)


class Help(Base):
    def test_the_docstring_is_the_help_and_runs_under_python3(self):
        out = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True).stdout
        self.assertIn("Subcommands:", out)
        self.assertIn("Weekly review since:", out)


if __name__ == "__main__":
    unittest.main()
