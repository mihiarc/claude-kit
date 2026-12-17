"""projects.py: the board's deadlines, waiting lines, Resume notes, parked-list reflections and
sessions reach the start pass with the right line numbers, set-aside topics stay off it, a task
with no topic is listed to be placed and kept off the rest, the calendar view matches the Due
lines, and a progress record is cut to what a check needs, its why and checks against it included."""
import contextlib
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/sanbo/scripts"
SAMPLE = Path(__file__).resolve().parent / "sample/board.md"
TEMPLATE = SCRIPTS.parent / "assets/board-template.md"
os.environ.setdefault("COS_BOARD", os.path.join(tempfile.mkdtemp(), "board.md"))
sys.path.insert(0, str(SCRIPTS))
import projects  # noqa: E402

TODAY = dt.date(2026, 12, 8)


def run(text: str, agents=None, today=TODAY) -> str:
    return projects.brief(Path("/tmp/board.md"), text, today, agents)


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
        self.assertIn("- Thu Dec 10: Example paper: methods section to the co-author (L16)", due)
        self.assertIn("- Mon Dec 14: Example service: release 1.2 (L28)", due)
        self.assertNotIn("Dec 21", due)  # after the window
        self.assertNotIn("[cal]", self.out)

    def test_past_due_is_never_shown_as_due(self):
        self.assertIn("Fri Dec 4 · Example service: health route live on staging (L27)", part(self.out, "Past due"))
        self.assertNotIn("Dec 4", part(self.out, "Due in the window"))

    def test_a_quiet_topic_shows_its_next_deadline(self):
        self.assertIn("- Example app: Fri Jan 15, settings page out of beta (L39)", part(self.out, "Next deadline"))

    def test_a_topic_with_no_date_is_fine(self):
        self.assertNotIn("Example garden", part(self.out, "Next deadline"))
        self.assertNotIn("no dated deadline", self.out)
        self.assertIn("Example garden · You: order the spring seeds", part(self.out, "Waiting on the user"))

    def test_waiting_on_the_user_soonest_topic_deadline_first(self):
        waits = part(self.out, "Waiting on the user")
        topics = [re.match(r"- (.+?) ·", l).group(1) for l in waits.splitlines() if l.startswith("- ")]
        # Example service has a past-due date, Example paper Dec 10, Example garden none
        self.assertEqual(topics, ["Example service"] * 2 + ["Example paper"] * 2 + ["Example garden"] + ["Example admin"] * 2)
        self.assertEqual(re.findall(r"· (You|Decide|Run):", waits), ["You", "Run", "You", "Decide", "You", "You", "You"])

    def test_a_decision_is_one_line_pointing_at_its_record(self):
        waits = part(self.out, "Waiting on the user")
        self.assertIn("(b) 2020 layer, matches the published numbers, misses 40 plots. Lean (a). (L19)"
                      " · record: ~/work/example-paper/.claude/worktrees/methods", waits)

    def test_waiting_on_others_only_once_the_check_date_comes(self):
        self.assertIn("Example paper · Dana: the field plot export", part(self.out, "Waiting on others"))
        self.assertNotIn("design team", part(self.out, "Waiting on others"))
        self.assertIn("1 more waiting on others", self.out)

    def test_resume_notes_newest_first_with_thread_and_next(self):
        notes = part(self.out, "Resume notes")
        self.assertIn("- Example paper, 2026-12-07 17:30 (L11-13)\n  - Thread: the baseline year", notes)
        self.assertLess(notes.index("Example paper"), notes.index("Example app, 2026-12-01 09:10"))
        self.assertIn("  - Next: nothing until the design team answers.", notes)
        self.assertNotIn("carried twice", self.out)

    def test_someday_topics_stay_off_the_brief_and_the_calendar(self):
        self.assertNotIn("archive", self.out.split("\n", 1)[1])
        self.assertNotIn("2027-03-01", json.dumps(projects.calendar(self.text)))
        self.assertIn("5 active topics and 1 set aside", self.out)

    def test_a_task_with_no_topic_is_listed_to_be_placed(self):
        self.assertIn("1 waiting for a topic", self.out)
        self.assertIn("- Example photo sort (L59-62) · session: photo-sort · record: ~/claude-tasks/photo-sort",
                      part(self.out, "Waiting for a topic"))

    def test_a_task_with_no_topic_stays_off_the_rest_of_the_pass(self):
        rest = self.out.split("## Due in the window", 1)[1]
        self.assertNotIn("photo", rest.split("## Sessions", 1)[0])
        self.assertNotIn("Dec 9", part(self.out, "Due in the window"))
        self.assertNotIn("2026-12-09", json.dumps(projects.calendar(self.text)))

    def test_a_clean_list_has_no_flags(self):
        self.assertNotIn("over 400", self.out)
        self.assertNotIn("can't read", self.out)


class Calendar(unittest.TestCase):
    def test_each_due_line_becomes_one_titled_event(self):
        events = projects.calendar(SAMPLE.read_text())
        self.assertEqual([e["date"] for e in events], ["2026-12-10", "2026-12-21", "2026-12-04", "2026-12-14", "2027-01-15"])
        self.assertEqual(events[0]["title"], "Due: Example paper – methods section to the co-author")
        self.assertEqual([e["on_calendar"] for e in events], [False] * 5)

    def test_a_cal_mark_is_read_and_kept_out_of_the_title(self):
        events = projects.calendar("# Board\n\n## P\n- Due 2026-12-11: the poster [cal]\n")
        self.assertEqual(events, [{"date": "2026-12-11", "title": "Due: P – the poster", "line": 4, "on_calendar": True}])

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

    def test_a_task_with_no_topic_shows_what_waits_in_it(self):
        out = run("# Board\n\n## P\n- Where: x\n\n# No topic\n\n## Orphan\n- Due 2026-12-07: the draft\n"
                  "- You: read it\n- Decide: keep it? (a) yes · (b) no. Lean (a). Record: ~/t/orphan\n")
        waiting = part(out, "Waiting for a topic")
        self.assertIn("  - Due 2026-12-07 (past due): the draft (L9)", waiting)
        self.assertIn("  - You: read it (L10)", waiting)
        self.assertIn("  - Decide: keep it? (a) yes · (b) no. Lean (a). (L11)", waiting)
        self.assertNotIn("Orphan", part(out, "Waiting on the user"))

    def test_a_board_without_a_no_topic_heading_says_nothing_of_it(self):
        out = run("# Board\n\n## P\n- Where: x\n")
        self.assertNotIn("waiting for a topic", out)
        self.assertNotIn("Waiting for a topic", out)

    def test_only_a_top_level_someday_sets_topics_aside(self):
        out = run("# Projects\n\n## Someday project\n- Where: x\n\n## Beta\n- Due 2026-12-09: the thing\n")
        self.assertIn("2 active topics and 0 set aside", out)
        self.assertIn("- Wed Dec 9: Beta: the thing (L7)", out)

    def test_waiting_on_without_a_check_date_is_listed(self):
        out = run("# Projects\n\n## P\n- Due 2026-12-09: x\n- Waiting on Lee: the keys\n")
        self.assertIn("- P · Lee: the keys (L5)", part(out, "Waiting on others with no check date"))
        self.assertNotIn("more waiting on others", out)

    def test_the_older_waiting_on_form_still_reads(self):
        out = run("# Board\n\n## P\n- Waiting on Lee: the keys, check 2026-12-08\n")
        self.assertIn("- P · Lee: the keys, check 2026-12-08 (L4)", part(out, "Waiting on others, check date come"))

    def test_a_check_date_in_the_future_waits(self):
        out = run("# Board\n\n## P\n- Waiting on Lee (check 2026-12-09): the keys\n")
        self.assertIn("1 more waiting on others", out)
        self.assertNotIn("Lee", out)

    def test_a_topic_without_a_deadline_is_not_asked_for_one(self):
        out = run("# Board\n## Q\n- Where: here\n")
        self.assertNotIn("Q", out.split("\n", 1)[1].split("## Topics that don't")[0])
        self.assertNotIn("can't read", out)

    def test_a_next_carried_twice_is_a_step_too_big(self):
        out = run("# Board\n\n## P\n- Resume (2026-12-01):\n  - Thread: t\n"
                  "  - Next: draft the intro (carried 2026-12-04) (carried 2026-12-08)\n")
        self.assertIn("- P (L4-6)", part(out, "Next actions carried twice"))
        once = run("# Board\n\n## P\n- Resume (2026-12-01):\n  - Next: draft the intro (carried 2026-12-04)\n")
        self.assertNotIn("carried twice", once)

    def test_a_resume_note_without_a_date_is_flagged(self):
        self.assertIn("- L4:", part(run("# Board\n\n## P\n- Resume (soon):\n  - Next: x\n"), "Lines this script can't read"))

    def test_the_template_reads(self):
        out = run(TEMPLATE.read_text())
        self.assertIn("1 active topics and 1 set aside", out)
        self.assertIn("· Decide:", out)
        self.assertIn("monthly reflection", out)


class Serves(unittest.TestCase):
    """A topic's kind and the goal it serves (`Serves:`), and a project's outcome and end (`Outcome:`)."""

    def setUp(self):
        self.text = SAMPLE.read_text()
        self.topics = {p["name"]: p for p in projects.parse(self.text)["topics"]}
        self.out = run(self.text)

    def test_the_serves_line_is_read(self):
        s = self.topics["Example paper"]["serves"]
        self.assertEqual((s["goal"], s["type"], s["shown"], s["line"]),
                         ("publish the science", "project", "the paper's acceptance", 8))
        self.assertEqual(self.topics["Example service"]["serves"]["type"], "area")
        self.assertIsNone(self.topics["Example garden"]["serves"])

    def test_the_outcome_line_is_read_with_its_end(self):
        paper = [i for i in self.topics["Example paper"]["items"] if i["kind"] == "Outcome"][0]
        self.assertEqual((paper["text"], paper["ends"], paper["date"], paper["project"]),
                         ("the paper accepted by the journal", "when the journal accepts it", None, ""))
        release = [i for i in self.topics["Example service"]["items"] if i["kind"] == "Outcome"][0]
        self.assertEqual((release["project"], release["date"]), ("release 1.2", dt.date(2026, 12, 14)))

    def test_topics_that_dont_say_what_they_serve_are_listed(self):
        rows = part(self.out, "Topics that don't yet say what they serve")
        self.assertIn("- No Serves line (1): Example garden (L42)", rows)
        self.assertIn("- Projects with no Outcome line: Example app (L32)", rows)
        self.assertNotIn("Example paper", rows)
        self.assertNotIn("archive", rows)  # Someday
        self.assertNotIn("photo", rows)  # no topic yet

    def test_a_serves_line_without_a_kind_is_listed(self):
        rows = part(run("# Board\n\n## P\n- Serves: open tools\n"), "Topics that don't yet say what they serve")
        self.assertIn("- A Serves line with no (project) or (area): P (L4)", rows)

    def test_shown_by_without_a_kind_keeps_the_goal_clean(self):
        s = projects.parse("# Board\n\n## P\n- Serves: open tools · shown by downloads\n")["topics"][0]["serves"]
        self.assertEqual((s["goal"], s["type"], s["shown"]), ("open tools", "", "downloads"))

    def test_a_plural_kind_and_a_bare_evidence_read(self):
        s = projects.parse("# Board\n\n## P\n- Serves: open tools (Areas) · downloads\n")["topics"][0]["serves"]
        self.assertEqual((s["goal"], s["type"], s["shown"]), ("open tools", "area", "downloads"))

    def test_an_outcome_with_no_readable_end_is_listed(self):
        out = run("# Board\n\n## P\n- Serves: x (project)\n- Outcome: the poster shown, ends soon\n")
        self.assertIn("- Outcome lines with no `· ends <date or event>`: P (L5)",
                      part(out, "Topics that don't yet say what they serve"))
        self.assertNotIn("Projects with no Outcome line", out)

    def test_every_topic_stating_it_adds_nothing(self):
        out = run("# Board\n\n## P\n- Serves: open tools (area) · shown by downloads\n- You: x\n")
        self.assertNotIn("Topics that don't", out)
        self.assertNotIn("can't read", out)

    def test_the_new_lines_are_not_tasks_or_flags(self):
        self.assertNotIn("Serves", part(self.out, "Waiting on the user"))
        self.assertNotIn("Outcome", self.out.split("## Topics that don't")[0])
        self.assertNotIn("can't read", self.out)

    def test_a_project_past_its_end_is_asked_about(self):
        ended = part(run(self.text, today=dt.date(2026, 12, 15)), "Projects past their end")
        self.assertEqual(ended, "- Mon Dec 14 · Example service · release 1.2: "
                                "the client runs release 1.2 in production (L24)\n\n")
        self.assertNotIn("Projects past their end", self.out)  # before its end
        self.assertNotIn("Projects past their end", run(self.text, today=dt.date(2026, 12, 14)))  # on its end day

    def test_an_end_that_is_an_event_is_never_listed_as_past(self):
        ended = part(run(self.text, today=dt.date(2030, 1, 1)), "Projects past their end")
        self.assertIn("release 1.2", ended)  # the part is there, with the dated end
        self.assertNotIn("journal", ended)

    def test_a_set_aside_project_past_its_end_stays_off_the_pass(self):
        board = "## P\n- Serves: x (project)\n- Outcome: the poster shown · ends 2026-11-01\n"
        self.assertIn("the poster shown", part(run("# Board\n\n" + board), "Projects past their end"))
        self.assertNotIn("Projects past their end", run("# Board\n\n# Someday\n\n" + board))

    def test_overhead_is_counted_with_its_oldest(self):
        self.assertEqual(part(self.out, "Overhead waiting on the user"),
                         "- 3 actions at L30, L48, L49; the oldest waiting since Tue Nov 24, 14 days; 1 with no date.\n\n")
        waits = part(self.out, "Waiting on the user")
        self.assertIn("(L30) · overhead", waits)  # marked on its line
        self.assertIn("mark the finished items done (L49) · overhead", waits)  # in an overhead topic
        self.assertNotIn("results figures (sent by mail Dec 5) (L18) · overhead", waits)

    def test_the_overhead_mark_leaves_the_rest_of_the_line_as_it_was(self):
        topics = projects.parse("# Board\n\n## P\n- Due 2026-12-10 (overhead since 2026-12-01): renew the sign-in\n"
                                "- Waiting on Dana (check 2026-12-09) (overhead): the invoice\n")["topics"]
        due, wait = topics[0]["items"]
        self.assertEqual((due["date"], due["text"], due["overhead"], due["since"]),
                         (dt.date(2026, 12, 10), "renew the sign-in", True, dt.date(2026, 12, 1)))
        self.assertEqual((wait["who"], wait["date"], wait["overhead"], wait["since"]),
                         ("Dana", dt.date(2026, 12, 9), True, None))

    def test_overhead_not_waiting_on_the_user_is_not_counted(self):
        out = run("# Board\n\n## P\n- Serves: overhead (area)\n- Waiting on Dana (check 2026-12-20): the invoice\n"
                  "- Due 2026-12-20 (overhead): renew the sign-in\n")
        self.assertNotIn("Overhead waiting", out)

    def test_a_future_or_impossible_since_date_is_flagged_and_counted_as_undated(self):
        out = run("# Board\n\n## P\n- Serves: x (area)\n- You (overhead since 2026-12-20): a\n"
                  "- You (overhead since 2026-13-45): b\n")
        self.assertEqual(part(out, "Overhead waiting on the user"), "- 2 actions at L5, L6; 2 with no date.\n\n")
        flagged = part(out, "Lines this script can't read")
        self.assertIn("- L5:", flagged)
        self.assertIn("- L6:", flagged)
        self.assertNotIn("-12 days", out)

    def test_one_undated_action(self):
        out = run("# Board\n\n## P\n- Serves: open tools (area)\n- Run (overhead): `! example-cli login`\n")
        self.assertEqual(part(out, "Overhead waiting on the user"), "- 1 action at L5; 1 with no date.\n\n")

    def test_a_board_without_them_reads_as_before(self):
        """The old script's output on the sample before these lines existed is the oracle: the new
        script prints the same, plus only the part listing the topics that don't say what they serve
        the touch-list part, which a board with no `Touch` line reads as the day's first start, and
        the staff checks part, which every board gets."""
        before = SAMPLE.with_name("board-before.md").read_text()
        out = run(before)
        checks = re.search(r"\n## Staff checks[^\n]*\n(?:- [^\n]*\n)+", out).group(0)
        self.assertIn("- fukukan: no check yet: stale; ask fukukan for one", checks)
        out = out.replace(checks, "", 1)
        old, added = out.split("\n## Topics that don't yet say what they serve")
        touch = "\n## Touch list\n" + part(old, "Touch list")
        self.assertIn("No `Touch` line yet", touch)
        self.assertRegex(old, r"\n## Touch list\n- [^\n]*\n\n## Sessions\n")  # one line, just above Sessions
        self.assertEqual(old.replace(touch, "\n"), SAMPLE.with_name("brief-before.txt").read_text())
        self.assertEqual(added.split("\n")[1:],
                         ["- No Serves line (4): Example paper (L7), Example service (L20), Example app (L28), "
                          "Example garden (L37)", ""])
        # the new lines add no deadline: the calendar view differs only in line numbers
        strip = lambda evs: [(e["date"], e["title"], e["on_calendar"]) for e in evs]
        self.assertEqual(strip(projects.calendar(before)), strip(projects.calendar(self.text)))


class Parked(unittest.TestCase):
    def reflect(self, line: str, today=TODAY) -> str:
        return part(run(f"# Board\n\n{line}\n\n## P\n- Where: x\n", today=today), "Parked list")

    def test_the_first_start_of_a_month_offers_the_monthly(self):
        self.assertIn("monthly reflection once this session (last: 2026-11-30; L3)",
                      self.reflect("Parked: weekly 2026-11-30 · monthly 2026-11-30"))

    def test_a_week_since_the_last_offers_the_weekly(self):
        self.assertIn("weekly reflection once this session (last: 2026-12-01",
                      self.reflect("Parked: weekly 2026-12-01 · monthly 2026-12-01"))

    def test_within_the_week_and_the_month_offers_nothing(self):
        self.assertEqual("", self.reflect("Parked: weekly 2026-12-02 · monthly 2026-12-01"))

    def test_none_yet_offers_the_monthly(self):
        self.assertIn("monthly reflection", self.reflect("Parked: weekly none · monthly none"))

    def test_a_board_without_the_line_says_so(self):
        self.assertIn("No `Parked:` line", part(run("# Board\n\n## P\n- Where: x\n"), "Parked list"))


class Touch(unittest.TestCase):
    def touch(self, line, today=TODAY):
        return part(run(f"# Board\n\nParked: weekly none · monthly none\n{line}\n\n## P\n- Where: x\n", today=today),
                    "Touch list")

    def test_a_board_without_the_line_is_the_days_first_start(self):
        self.assertIn("the day's first start", self.touch(""))

    def test_a_list_from_an_earlier_day_is_the_first_start_and_asks_what_got_checked(self):
        out = self.touch("Touch 2026-12-07: Example paper · Example service")
        self.assertIn("The day's first start", out)
        self.assertIn("Last list, Mon Dec 7: Example paper · Example service. Not closed: ask once", out)
        self.assertIn("rewrite L4", out)

    def test_a_closed_list_is_not_asked_about(self):
        out = self.touch("Touch 2026-12-07: Example paper · Example service · closed")
        self.assertIn("Last list, Mon Dec 7: Example paper · Example service.\n", out)
        self.assertNotIn("Not closed", out)

    def test_todays_list_makes_the_start_a_return(self):
        out = self.touch("Touch 2026-12-08: Example paper · Example service")
        self.assertIn("Today's list (L4): Example paper · Example service. A return", out)
        self.assertNotIn("first start", out)

    def test_a_date_still_to_come_is_a_first_start_not_a_return(self):
        out = self.touch("Touch 2026-12-18: Example paper")
        self.assertIn("The day's first start", out)
        self.assertIn("a day still to come", out)
        self.assertNotIn("A return", out)

    def test_an_empty_list_asks_about_nothing(self):
        out = self.touch("Touch 2026-12-07:   ")
        self.assertIn("named no topics", out)
        self.assertNotIn("ask once", out)

    def test_closed_is_a_mark_only_after_a_spaced_dot(self):
        self.assertIn("Last list, Mon Dec 7: Closed deals · A·closed. Not closed", self.touch("Touch 2026-12-07: Closed deals · A·closed  "))

    def test_a_touch_line_that_isnt_used_is_flagged(self):
        board = "# Board\n\n{}\n\n## P\n- Where: x\n"
        bad = run(board.format("Touch 2026-13-40: P"))
        self.assertIn("No `Touch` line yet", part(bad, "Touch list"))
        self.assertIn("L3: Touch 2026-13-40", part(bad, "Lines this script can't read"))
        two = run(board.format("Touch 2026-12-07: P\nTouch 2026-12-08: P"))
        self.assertIn("Last list, Mon Dec 7", part(two, "Touch list"))
        self.assertIn("L4: Touch 2026-12-08", part(two, "Lines this script can't read"))
        after = run("# Board\n\n## P\n- Where: x\nTouch 2026-12-08: P\n")
        self.assertIn("L5: Touch 2026-12-08", part(after, "Lines this script can't read"))

    def test_the_line_is_not_a_topic_line_or_a_flag(self):
        out = run("# Board\n\nTouch 2026-12-08: P\n\n## P\n- Where: x\n")
        self.assertNotIn("can't read", out)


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
        self.assertNotIn("someone-chatting", out)  # an interactive session no topic names
        self.assertIn("Named on the board but not running: example-service--health (Example service)"
                      " · record ~/work/example-service/.claude/worktrees/health", out)
        self.assertIn("photo-sort (Example photo sort) · record ~/claude-tasks/photo-sort", out)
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

    def test_record_shows_what_waits_on_the_user(self):
        d = self.write("## Progress\n\nTask.\n\n### Waiting on the user\n1. Which baseline year? Lean (a).\n\n### Done\n- x\n")
        out = projects.record(d)
        self.assertIn("### Waiting on the user", out)
        self.assertIn("1. Which baseline year? Lean (a).", out)

    def test_record_shows_the_why_and_the_latest_checks_against_it(self):
        checks = "".join(f"- 2026-12-0{i}: check {i}\n" for i in range(1, 6))
        d = self.write("## Progress\n\nWhy: finish the thesis by May.\nTask: fix the figures.\n\n"
                       f"### Check against the why\n{checks}\n### Next\n- go\n")
        out = projects.record(d)
        self.assertIn("Why: finish the thesis by May.", out)
        self.assertIn("### Check against the why (last 3 of 5 lines)", out)
        self.assertIn("check 5", out)
        self.assertNotIn("check 2", out)

    def test_an_empty_check_against_the_why_says_so(self):
        out = projects.record(self.write("## Progress\n\nWhy: w.\n\n### Check against the why\n\n### Next\n- go\n"))
        self.assertIn("(empty: no check against the why yet)", out)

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
    def test_a_missing_board_points_at_the_template(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(projects.main(["--no-sessions"]), 1)
        self.assertIn("board-template.md", err.getvalue())

    def test_an_old_project_list_is_read_until_moved(self):
        d = Path(tempfile.mkdtemp())
        (d / "projects.md").write_text("# Projects\n\n## P\n- Due 2026-12-09: the thing\n")
        old = projects.SOURCE
        projects.SOURCE = d / "board.md"
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(projects.main(["--no-sessions"]), 0)
        finally:
            projects.SOURCE = old
        self.assertIn("No board yet: reading the project list", out.getvalue())
        self.assertIn("P: the thing", out.getvalue())

    def test_main_reads_the_list_and_writes_nothing(self):
        d = Path(tempfile.mkdtemp())
        src = d / "board.md"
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
        self.assertEqual([p.name for p in d.iterdir()], ["board.md"])
        self.assertEqual(src.read_text(), SAMPLE.read_text())


class OldFolder(unittest.TestCase):
    """An install from before the skill was renamed: its board is still under the old name."""

    def start(self, files: list, new_dir: bool = False):
        h = Path(tempfile.mkdtemp())
        old, new = h / ".claude" / projects.FORMER, h / ".claude" / "sanbo"
        for name in files:
            old.mkdir(parents=True, exist_ok=True)
            (old / name).write_text(SAMPLE.read_text())
        if new_dir:
            new.mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if k not in ("COS_BOARD", "COS_PROJECTS")}
        env["HOME"] = str(h)
        r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "projects.py"), "--no-sessions"],
                           env=env, capture_output=True, text=True)
        return r, old, new

    def test_the_old_folder_is_named_for_the_move_and_nothing_is_created(self):
        for name in ("board.md", "projects.md"):
            r, old, new = self.start([name])
            self.assertEqual((r.returncode, r.stdout), (1, ""))
            self.assertEqual(r.stderr.count("\n"), 1, r.stderr)
            self.assertIn("`mv ~/.claude/chief-of-staff ~/.claude/sanbo`", r.stderr)
            self.assertNotIn("board-template.md", r.stderr)
            self.assertIn("references/migration.md", r.stderr)
            self.assertFalse(new.exists())
            self.assertEqual([p.name for p in old.iterdir()], [name])

    def test_a_new_folder_already_there_takes_the_files_not_the_folder(self):
        r, _, _ = self.start(["board.md"], new_dir=True)
        self.assertIn("`mv -n ~/.claude/chief-of-staff/* ~/.claude/sanbo/`, and merge by hand", r.stderr)

    def test_a_moved_board_or_no_old_board_starts_as_usual(self):
        r, _, _ = self.start([])
        self.assertIn("board-template.md", r.stderr)
        with tempfile.TemporaryDirectory() as d:
            for folder in (projects.FORMER, "sanbo"):
                (Path(d) / ".claude" / folder).mkdir(parents=True)
                (Path(d) / ".claude" / folder / "board.md").write_text(SAMPLE.read_text())
            r = subprocess.run([sys.executable, "-I", str(SCRIPTS / "projects.py"), "--no-sessions"],
                               env={"HOME": d, "PATH": os.environ["PATH"]}, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
