"""projects.py: the project list's deadlines, waiting lines and sessions reach the brief with the
right line numbers, set-aside projects stay off it, the calendar view matches the Due lines, and a
progress record is cut to what a check needs."""
import contextlib
import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/chief-of-staff/scripts"
SAMPLE = Path(__file__).resolve().parent / "sample/projects.md"
TEMPLATE = SCRIPTS.parent / "assets/projects-template.md"
os.environ.setdefault("COS_PROJECTS", os.path.join(tempfile.mkdtemp(), "projects.md"))
sys.path.insert(0, str(SCRIPTS))
import projects  # noqa: E402

TODAY = dt.date(2026, 12, 8)


def run(text: str, agents=None, today=TODAY) -> str:
    return projects.brief(Path("/tmp/projects.md"), text, today, agents)


def part(out: str, title: str) -> str:
    """The lines of one `## ` part of the brief."""
    m = re.search(r"^## " + re.escape(title) + r"[^\n]*\n((?:(?!## ).*\n?)*)", out, flags=re.M)
    return m.group(1) if m else ""


class Sample(unittest.TestCase):
    def setUp(self):
        self.text = SAMPLE.read_text()
        self.lines = self.text.split("\n")
        self.out = run(self.text)

    def line_at(self, ref: str) -> str:
        return self.lines[int(re.match(r"L(\d+)", ref).group(1)) - 1]

    def test_every_line_number_names_its_line(self):
        refs = re.findall(r"\((L\d+(?:-\d+)?)\)", self.out)
        self.assertGreater(len(refs), 6)
        for ref, row in zip(refs, [l for l in self.out.split("\n") if re.search(r"\(L\d+", l)]):
            words = row.split(" (L")[0].replace("…", "").split()[-2:]  # the end of the line's own text
            for w in words:
                self.assertIn(w.strip(".,():"), self.line_at(ref), f"{row} -> {ref}")

    def test_due_in_the_window_by_day(self):
        due = part(self.out, "Due in the window")
        self.assertIn("- Thu Dec 10: Example paper: methods section to the co-author (L8)", due)
        self.assertIn("- Mon Dec 14: Example service: release 1.2 (L21)", due)
        self.assertNotIn("Dec 21", due)  # after the window
        self.assertNotIn("[cal]", self.out)

    def test_past_due_is_never_shown_as_due(self):
        self.assertIn("Fri Dec 4 · Example service: health route live on staging (L20)", part(self.out, "Past due"))
        self.assertNotIn("Dec 4", part(self.out, "Due in the window"))

    def test_a_quiet_project_shows_its_next_deadline(self):
        self.assertIn("- Example app: Fri Jan 15, settings page out of beta (L28)", part(self.out, "Next deadline"))

    def test_waiting_on_the_user_holds_you_decide_and_run(self):
        waits = part(self.out, "Waiting on the user")
        self.assertEqual(re.findall(r"· (You|Decide|Run):", waits), ["You", "Decide", "You", "Run"])
        self.assertIn("(L11-14)", waits)  # a decision spans its options and facts

    def test_waiting_on_others_only_once_the_check_date_comes(self):
        self.assertIn("Example paper · Dana: the field plot export", part(self.out, "Waiting on others"))
        self.assertNotIn("design team", self.out)
        self.assertIn("1 more waiting on others", self.out)

    def test_someday_projects_stay_off_the_brief_and_the_calendar(self):
        self.assertNotIn("archive", self.out.split("\n", 1)[1])
        self.assertNotIn("2027-03-01", json.dumps(projects.calendar(self.text)))
        self.assertIn("3 active and 1 set aside", self.out)

    def test_a_clean_list_has_no_flags(self):
        self.assertNotIn("over 400", self.out)
        self.assertNotIn("can't read", self.out)


class Calendar(unittest.TestCase):
    def test_each_due_line_becomes_one_titled_event(self):
        events = projects.calendar(SAMPLE.read_text())
        self.assertEqual([e["date"] for e in events], ["2026-12-10", "2026-12-21", "2026-12-04", "2026-12-14", "2027-01-15"])
        self.assertEqual(events[0]["title"], "Due: Example paper – methods section to the co-author")
        self.assertEqual([e["on_calendar"] for e in events], [True, False, False, False, False])

    def test_a_due_line_with_its_date_after_the_colon(self):
        events = projects.calendar("# Projects\n\n## P\n- Due: 2026-12-11, the poster\n")
        self.assertEqual(events, [{"date": "2026-12-11", "title": "Due: P – the poster", "line": 4, "on_calendar": False}])


class Format(unittest.TestCase):
    def test_bad_dates_and_stray_lines_are_flagged(self):
        out = run("# Projects\n\n## P\n- Due 2026-13-01: never\n- Due soon: the draft\n- a stray note\n")
        flagged = part(out, "Lines this script can't read")
        for n in ("L4", "L5", "L6"):
            self.assertIn(f"- {n}:", flagged)

    def test_long_lines_are_listed(self):
        out = run("# Projects\n\n## P\n- Due 2026-12-09: x\n- You: " + "word " * 100 + "\n")
        self.assertIn("L5 (", part(out, "Lines over 400"))

    def test_code_fences_and_bold_labels(self):
        text = "# Projects\n\n## P\n- **Due 2026-12-09:** the slides\n```\n- Due 2026-12-08: in a fence\n## Not a project\n```\n"
        out = run(text)
        self.assertIn("- Wed Dec 9: P: the slides (L4)", out)
        self.assertNotIn("in a fence", out)
        self.assertNotIn("Not a project", out)

    def test_only_a_top_level_someday_sets_projects_aside(self):
        out = run("# Projects\n\n## Someday project\n- Where: x\n\n## Beta\n- Due 2026-12-09: the thing\n")
        self.assertIn("2 active and 0 set aside", out)
        self.assertIn("- Wed Dec 9: Beta: the thing (L7)", out)

    def test_waiting_on_without_a_check_date_is_listed(self):
        out = run("# Projects\n\n## P\n- Due 2026-12-09: x\n- Waiting on Lee: the keys\n")
        self.assertIn("- P · Lee: the keys (L5)", part(out, "Waiting on others with no check date"))
        self.assertNotIn("more waiting on others", out)

    def test_a_project_without_a_deadline_is_asked_for_one(self):
        self.assertIn("- Q: no dated deadline (L2); ask the user for one", run("# Projects\n## Q\n- Where: here\n"))

    def test_the_template_reads(self):
        out = run(TEMPLATE.read_text())
        self.assertIn("1 active and 1 set aside", out)
        self.assertIn("· Decide:", out)


class Sessions(unittest.TestCase):
    AGENTS = [
        {"name": "example-paper--methods", "state": "working", "id": "aa11", "cwd": "", "kind": "background"},
        {"name": "old-task", "state": "stopped", "id": "bb22", "cwd": "", "kind": "background"},
        {"name": "someone-chatting", "status": "idle", "id": "cc33", "cwd": "", "kind": "interactive"},
    ]

    def test_live_sessions_with_their_project_and_the_missing_ones(self):
        out = part(run(SAMPLE.read_text(), self.AGENTS), "Sessions")
        self.assertIn("- example-paper--methods (aa11, working) · Example paper", out)
        self.assertNotIn("old-task", out)
        self.assertNotIn("someone-chatting", out)  # an interactive session no project names
        self.assertIn("Named on the list but not running: example-service--health (Example service)", out)
        self.assertNotIn("none", out)

    def test_a_record_next_line_is_shown(self):
        d = Path(tempfile.mkdtemp())
        (d / "CLAUDE.local.md").write_text("## Progress\n\nTask.\n\n### Next\n#14 first. Rerun the zonal statistics.\n")
        agents = [dict(self.AGENTS[0], cwd=str(d))]
        self.assertIn("record's Next: #14 first. Rerun the zonal statistics.", run(SAMPLE.read_text(), agents))

    def test_a_session_name_in_backticks_matches(self):
        text = SAMPLE.read_text().replace("- Session: example-paper--methods", "- Session: `example-paper--methods`,")
        self.assertIn("· Example paper", part(run(text, self.AGENTS), "Sessions"))

    def test_unavailable_and_skipped(self):
        self.assertIn("failed or timed out", run(SAMPLE.read_text(), "unavailable"))
        self.assertIn("Not read", run(SAMPLE.read_text(), None))


class Record(unittest.TestCase):
    def write(self, text: str) -> Path:
        d = Path(tempfile.mkdtemp())
        (d / "CLAUDE.local.md").write_text(text)
        return d

    def test_record_shows_next_branch_and_the_end_of_done(self):
        done = "".join(f"- step {i}\n" for i in range(9))
        d = self.write(f"## Progress\n\nTask: do it.\n\n### Settled\n- a\n\n### Done\n{done}\n### Next\n- go\n\n"
                       "### Branch\n- b at 123\n\n## Notes\nmine\n")
        out = projects.record(d)
        self.assertIn("Task: do it.", out)
        self.assertIn("- step 8", out)
        self.assertNotIn("- step 3", out)
        self.assertIn("### Next", out)
        self.assertIn("- b at 123", out)
        self.assertIn("Other sections: Settled L5-7", out)
        self.assertNotIn("mine", out)

    def test_a_huge_record_stays_under_its_budget(self):
        d = self.write("## Progress\n\n### Next\n" + "".join(f"- {'x' * 290}\n" for i in range(40)))
        self.assertLessEqual(len(projects.record(d).encode()), projects.RECORD_BUDGET)

    def test_no_progress_section(self):
        self.assertIn("No `## Progress` section", projects.record(self.write("# Notes\n")))

    def test_a_missing_record_says_so(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(projects.main(["record", "/nonexistent/folder"]), 1)
        self.assertIn("No progress record", err.getvalue())


class Main(unittest.TestCase):
    def test_a_missing_list_points_at_the_template(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(projects.main(["--no-sessions"]), 1)
        self.assertIn("projects-template.md", err.getvalue())

    def test_main_reads_the_list_and_writes_nothing(self):
        d = Path(tempfile.mkdtemp())
        src = d / "projects.md"
        src.write_text(SAMPLE.read_text())
        old = projects.SOURCE
        projects.SOURCE = src
        os.environ["COS_TODAY"] = "2026-12-08"
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(projects.main(["brief", "--days", "3", "--no-sessions"]), 0)
            self.assertIn("the window ends Thu Dec 10", out.getvalue())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(projects.main(["calendar"]), 0)
        finally:
            projects.SOURCE = old
            del os.environ["COS_TODAY"]
        self.assertEqual([p.name for p in d.iterdir()], ["projects.md"])
        self.assertEqual(src.read_text(), SAMPLE.read_text())


if __name__ == "__main__":
    unittest.main()
