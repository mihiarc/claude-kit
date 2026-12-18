"""The writer (`projects.py write`): four processes writing at once lose no edit, a kind the writer
doesn't own is refused and nothing is written, the user's word and a task session's own line are
the only exceptions, the anchor must occur once, each write keeps a backup, the owner table
matches board.md, and the brief reads the lines the writer adds (`Checked`, `Owed to`, a closed
task, a citation)."""
import contextlib
import datetime as dt
import io
import multiprocessing as mp
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/sanbo/scripts"
SAMPLE = Path(__file__).resolve().parent / "sample/board.md"
BOARD_MD = SCRIPTS.parent / "references/board.md"
# Isolation: a test never reads the user's real board. The shell may export these, so force them.
os.environ["COS_BOARD"] = os.path.join(tempfile.mkdtemp(), "board.md")
for _k in ("COS_PROJECTS", "COS_PROGRESS", "COS_PARKED", "COS_CATCHUP", "COS_TRANSCRIPTS", "COS_MAIL_RULES"):
    os.environ.pop(_k, None)
sys.path.insert(0, str(SCRIPTS))
import projects  # noqa: E402

N, K = 4, 200


def call(argv: list, stdin: str = "") -> "tuple[int, str, str]":
    out, err = io.StringIO(), io.StringIO()
    old = sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = projects.main(["write"] + argv)
    finally:
        sys.stdin = old
    return code, out.getvalue(), err.getvalue()


def hammer(board: str, who: str, slow: bool) -> None:
    """One of N processes: K writes to the board and K to the progress list, through the writer."""
    projects.SOURCE = Path(board)
    if slow:  # without the lock, widen the gap between read and write, as the design's test does
        projects.locked = lambda lock: contextlib.nullcontext()
        real = projects.commit
        projects.commit = lambda path, text: (time.sleep(0.0005), real(path, text))
    with contextlib.redirect_stdout(io.StringIO()):
        for i in range(K):
            assert projects.main(["write", "--as", "fukukan", "add", "Example garden", f"- You: item {who} {i}"]) == 0
            assert projects.main(["write", "--as", "fukukan", "log", "Example garden", f"{who} {i}", "--kind", "Done"]) == 0


class Scratch(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.board = self.dir / "board.md"
        self.board.write_text(SAMPLE.read_text())
        self.old = projects.SOURCE
        projects.SOURCE = self.board
        os.environ["COS_TODAY"] = "2026-12-08"
        os.environ["COS_NOW"] = "2026-12-08 10:00"
        for k in ("COS_PROGRESS", "COS_PARKED", "COS_FRESH"):
            os.environ.pop(k, None)

    def tearDown(self):
        projects.SOURCE = self.old
        for k in ("COS_TODAY", "COS_NOW", "COS_FRESH"):
            os.environ.pop(k, None)

    def text(self) -> str:
        return self.board.read_text()


class Contention(Scratch):
    def run_four(self, slow: bool) -> "tuple[int, int]":
        ctx = mp.get_context("fork")
        ps = [ctx.Process(target=hammer, args=(str(self.board), w, slow)) for w in "ABCD"]
        [p.start() for p in ps]
        [p.join() for p in ps]
        self.assertEqual([p.exitcode for p in ps], [0] * N)
        board = sum(1 for l in self.text().split("\n") if re.match(r"- You: item [ABCD] \d+$", l))
        prog = sum(1 for l in (self.dir / "progress.md").read_text().split("\n") if " · Done: " in l)
        return board, prog

    @unittest.skipUnless(sys.platform != "win32", "flock")
    def test_four_writers_at_once_lose_no_edit(self):
        self.assertEqual(self.run_four(slow=False), (N * K, N * K))
        self.assertEqual(projects.parse(self.text())["unread"], [])
        self.assertEqual(list(self.dir.glob(".*.tmp")), [])
        self.assertEqual(len(list((self.dir / ".record-backups").glob("board.md.*"))), projects.BACKUPS)

    @unittest.skipUnless(sys.platform != "win32", "fork")
    def test_without_the_lock_edits_are_lost(self):
        """The control: the same run with the lock taken out loses edits, so the test above can see a loss."""
        board, prog = self.run_four(slow=True)
        self.assertLess(board, N * K)


class Owners(Scratch):
    def test_a_kind_the_writer_doesnt_own_is_refused_and_nothing_written(self):
        before = self.text()
        code, out, err = call(["--as", "sanbo", "set", "order the spring seeds", "- You: order the bulbs"])
        self.assertEqual(code, 3)
        self.assertIn("sanbo doesn't own `You` lines; fukukan does", err)
        self.assertEqual(self.text(), before)
        self.assertFalse((self.dir / ".record-backups").exists())
        code, _, err = call(["--as", "fukukan", "add", "Example paper", "- Due 2026-12-30: the poster"])
        self.assertEqual(code, 3)
        self.assertIn("fukukan doesn't own `Due` lines; hisho does", err)
        self.assertEqual(self.text(), before)

    def test_changing_a_line_into_a_kind_the_writer_doesnt_own_is_refused(self):
        code, _, err = call(["--as", "fukukan", "set", "order the spring seeds", "- Due 2026-12-30: the seeds"])
        self.assertEqual(code, 3)
        self.assertIn("`Due`", err)

    def test_the_owner_writes(self):
        code, out, _ = call(["--as", "fukukan", "set", "order the spring seeds", "- You: order the bulbs"])
        self.assertEqual(code, 0, out)
        self.assertIn("- You: order the bulbs\n", self.text())
        self.assertNotIn("spring seeds", self.text())
        self.assertEqual(len(list((self.dir / ".record-backups").glob("board.md.*"))), 1)

    def test_the_users_word_writes_any_kind_and_is_cited(self):
        code, out, err = call(["--as", "sanbo", "--word", 'move the seeds to the "bulbs" line', "--user", "Ana",
                               "set", "order the spring seeds", "- You: order the bulbs"])
        self.assertEqual(code, 0, err)
        self.assertIn("- You: order the bulbs (Ana, \"move the seeds to the 'bulbs' line\")\n", self.text())
        item = [i for p in projects.parse(self.text())["topics"] for i in p["items"] if "bulbs" in i["text"]][0]
        self.assertEqual((item["text"], item["word"]), ("order the bulbs", ("Ana", "move the seeds to the 'bulbs' line")))

    def test_a_citation_after_a_record_keeps_the_record(self):
        code, _, err = call(["--word", "start the rerun", "add", "Example app",
                             "- Session: example-app--rerun · Record: ~/work/example-app/.claude/worktrees/rerun"])
        self.assertEqual(code, 0, err)
        item = [i for p in projects.parse(self.text())["topics"] for i in p["items"]
                if i["kind"] == "Session" and "rerun" in i["text"]][0]
        self.assertEqual(item["record"], "~/work/example-app/.claude/worktrees/rerun")
        self.assertEqual(item["word"], ("user", "start the rerun"))

    def test_a_checked_line_is_only_its_own_personas(self):
        for argv in (["--as", "sanbo", "check", "GitHub"], ["--word", "check it", "check", "GitHub"],
                     ["--as", "sanbo", "--word", "check it", "set", "Parked:", "Checked fukukan: 2026-12-08 09:00 · x"]):
            code, _, err = call(argv)
            self.assertEqual(code, 3, argv)
        code, out, _ = call(["--as", "fukukan", "check", "GitHub, sessions"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Checked fukukan: 2026-12-08 10:00 · GitHub, sessions")
        lines = self.text().split("\n")
        self.assertEqual(lines.index("Checked fukukan: 2026-12-08 10:00 · GitHub, sessions"),
                         lines.index("Parked: weekly 2026-11-30 · monthly 2026-11-02") + 1)
        os.environ["COS_NOW"] = "2026-12-08 11:30"
        self.assertEqual(call(["--as", "fukukan", "check", "GitHub"])[0], 0)
        self.assertEqual(self.text().count("Checked fukukan:"), 1)
        self.assertIn("Checked fukukan: 2026-12-08 11:30 · GitHub", self.text())

    def test_no_writer_named_is_refused(self):
        code, _, err = call(["add", "Example app", "- You: x"])
        self.assertEqual(code, 3)
        self.assertIn("say who writes", err)


class TaskLines(Scratch):
    def test_a_task_writes_its_own_session_line(self):
        code, _, err = call(["--task", "photo-sort", "set", "Session: photo-sort",
                             "- Session: photo-sort · Record: ~/claude-tasks/photo-sort-2"])
        self.assertEqual(code, 0, err)
        self.assertIn("- Session: photo-sort · Record: ~/claude-tasks/photo-sort-2\n", self.text())

    def test_a_task_may_not_write_another_tasks_line_or_another_kind(self):
        for argv in (["--task", "photo-sort", "set", "Session: example-paper--methods", "- Session: photo-sort"],
                     ["--task", "photo-sort", "set", "Session: photo-sort", "- Session: someone-else"],
                     ["--task", "photo-sort", "add", "Example photo sort", "- You: look at it"]):
            code, _, err = call(argv)
            self.assertEqual(code, 3, argv)

    def test_a_tasks_own_progress_line_has_no_kind(self):
        for argv in (["--task", "photo-sort", "log", "Example photo sort", "x", "--kind", "Decided"],
                     ["--task", "photo-sort", "log", "Example photo sort", "Result: photo-sort: done"]):
            code, _, err = call(argv)
            self.assertEqual(code, 3, argv)
        self.assertFalse((self.dir / "progress.md").exists())

    def test_a_tasks_progress_line_is_stamped_with_its_name(self):
        code, out, err = call(["--task", "photo-sort", "log", "Example photo sort", "first pass done"])
        self.assertEqual(code, 0, err)
        self.assertEqual((self.dir / "progress.md").read_text(),
                         "- 2026-12-08 · Example photo sort · first pass done · photo-sort\n")

    def test_any_session_logs_its_own_progress_line_under_any_topic(self):
        # A project session with no Session line on the board still reports its own milestones.
        code, _, err = call(["--task", "not-on-the-board", "log", "Example garden", "beds turned"])
        self.assertEqual(code, 0, err)
        self.assertEqual((self.dir / "progress.md").read_text(),
                         "- 2026-12-08 · Example garden · beds turned · not-on-the-board\n")


class Guards(Scratch):
    def test_a_second_session_line_for_one_name_is_refused(self):
        before = self.text()
        code, _, err = call(["--as", "fukukan", "add", "Example garden", "- Session: photo-sort · Record: /x"])
        self.assertEqual(code, 3)
        self.assertIn("already has a `Session: photo-sort` line", err)
        self.assertEqual(self.text(), before)
        self.assertEqual(call(["--as", "fukukan", "add", "Example garden", "- Session: none"])[0], 0)

    def test_a_missing_folder_is_refused_without_a_traceback(self):
        env = {**os.environ, "COS_BOARD": str(self.dir / "gone" / "board.md")}
        p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "projects.py"), "write", "--as", "sanbo", "park", "x"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertNotIn("Traceback", p.stderr)


class Anchors(Scratch):
    def test_an_anchor_that_occurs_twice_is_refused(self):
        before = self.text()
        code, _, err = call(["--as", "fukukan", "set", "Session:", "- Session: none"])
        self.assertEqual(code, 3)
        self.assertIn("occurs 4 times on the board", err)
        self.assertEqual(self.text(), before)

    def test_a_topic_narrows_the_anchor(self):
        code, out, err = call(["--as", "fukukan", "set", "Session:", "- Session: none", "--topic", "Example paper"])
        self.assertEqual(code, 0, err)
        self.assertIn("## Example paper", self.text())
        self.assertNotIn("example-paper--methods", self.text())

    def test_set_replaces_a_resume_note_with_its_indented_lines(self):
        note = "- Resume (2026-12-08 10:00):\n  - Thread: the rerun is settled.\n  - Next: send the methods section."
        code, _, err = call(["--as", "sanbo", "set", "Resume (2026-12-07 17:30)", "-"], stdin=note)
        self.assertEqual(code, 0, err)
        self.assertIn(note + "\n- Where:", self.text())
        self.assertNotIn("baseline year decides", self.text())

    def test_remove_takes_the_line_and_its_indented_lines(self):
        code, _, err = call(["--as", "sanbo", "remove", "Resume (2026-12-01 09:10)"])
        self.assertEqual(code, 0, err)
        self.assertNotIn("banner colours before", self.text())
        self.assertIn("## Example app\n- Serves: client delivery (project) · shown by the settings page in use\n- Where:",
                      self.text())

    def test_a_heading_is_not_a_line_the_writer_changes(self):
        self.assertEqual(call(["--as", "sanbo", "remove", "## Example garden"])[0], 3)

    def test_a_line_over_the_cap_or_unindented_is_refused(self):
        self.assertEqual(call(["--as", "fukukan", "add", "Example app", "- You: " + "x" * 400])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "add", "Example app", "- Resume (2026-12-08):\n- Next: x"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "add", "Example app", "a stray note"])[0], 3)


class Topics(Scratch):
    def test_adding_a_line_to_a_missing_topic_needs_new_topic(self):
        self.assertEqual(call(["--as", "fukukan", "add", "Example boat", "- Where: ~/boat"])[0], 3)
        code, _, err = call(["--as", "fukukan", "add", "Example boat", "- Where: ~/boat", "--new-topic"])
        self.assertEqual(code, 0, err)
        names = [p["name"] for p in projects.parse(self.text())["topics"]]
        self.assertEqual(names.index("Example boat"), names.index("Example admin") + 1)
        self.assertLess(self.text().index("## Example boat"), self.text().index("# Someday"))

    def test_an_unplaced_task_goes_under_no_topic(self):
        code, _, err = call(["--as", "fukukan", "add", "Example kayak", "- Session: kayak · Record: ~/claude-tasks/kayak",
                             "--new-topic", "--under", "no-topic"])
        self.assertEqual(code, 0, err)
        p = [t for t in projects.parse(self.text())["topics"] if t["name"] == "Example kayak"][0]
        self.assertTrue(p["unplaced"])

    def test_moving_a_topic_is_sanbos(self):
        self.assertEqual(call(["--as", "fukukan", "move-topic", "Example garden", "--to", "someday"])[0], 3)
        code, _, err = call(["--as", "sanbo", "move-topic", "Example garden", "--to", "someday"])
        self.assertEqual(code, 0, err)
        p = [t for t in projects.parse(self.text())["topics"] if t["name"] == "Example garden"][0]
        self.assertTrue(p["aside"])
        self.assertEqual([i["kind"] for i in p["items"]], ["Where", "You"])

    def test_placing_a_task_moves_its_lines_into_a_topic(self):
        code, _, err = call(["--as", "sanbo", "move-topic", "Example photo sort", "--into", "Example garden"])
        self.assertEqual(code, 0, err)
        topics = {t["name"]: t for t in projects.parse(self.text())["topics"]}
        self.assertNotIn("Example photo sort", topics)
        self.assertIn("Session", [i["kind"] for i in topics["Example garden"]["items"]])

    def test_a_topic_with_lines_is_not_removed(self):
        self.assertEqual(call(["--as", "sanbo", "remove-topic", "Example garden"])[0], 3)
        call(["--as", "sanbo", "topic", "Example empty"])
        self.assertEqual(call(["--as", "sanbo", "remove-topic", "Example empty"])[0], 0)
        self.assertNotIn("Example empty", self.text())


class Lists(Scratch):
    def test_a_progress_line_goes_under_its_topic_newest_first(self):
        prog = self.dir / "progress.md"
        prog.write_text("# Progress\n\n## Example paper\n- 2026-12-01 · Example paper · Started: methods\n\n## Other\n- x\n")
        code, _, err = call(["--as", "sanbo", "log", "Example paper", "baseline → 2024 (Ana, 'a')", "--kind", "decided"])
        self.assertEqual(code, 0, err)
        self.assertEqual(prog.read_text().split("\n")[3], "- 2026-12-08 · Example paper · Decided: baseline → 2024 (Ana, 'a')")
        call(["--as", "fukukan", "log", "Example boat", "PR #3", "--kind", "Merged"])
        self.assertTrue(prog.read_text().endswith("- 2026-12-08 · Example boat · Merged: PR #3\n"))

    def test_a_progress_kind_is_owned(self):
        for argv in (["--as", "fukukan", "log", "P", "x", "--kind", "Decided"],
                     ["--as", "sanbo", "log", "P", "x", "--kind", "Merged"],
                     ["--as", "sanbo", "log", "P", "x"],
                     ["--as", "sanbo", "log", "P", "x", "--kind", "Wobbled"]):
            self.assertEqual(call(argv)[0], 3, argv)

    def test_the_parked_list_is_sanbos(self):
        self.assertEqual(call(["--as", "fukukan", "park", "an idea"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "park", "an idea"])[0], 0)
        self.assertEqual(call(["--as", "sanbo", "park", "another idea"])[0], 0)
        self.assertEqual((self.dir / "parked.md").read_text(), "- 2026-12-08 · an idea\n- 2026-12-08 · another idea\n")
        self.assertEqual(call(["--as", "sanbo", "unpark", "idea"])[0], 3)  # in two lines
        self.assertEqual(call(["--as", "fukukan", "unpark", "another"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "unpark", "another"])[0], 0)
        self.assertEqual((self.dir / "parked.md").read_text(), "- 2026-12-08 · an idea\n")

    def test_the_line_above_the_topics_is_set_with_top(self):
        self.assertEqual(call(["--as", "fukukan", "top", "Parked: weekly 2026-12-08 · monthly 2026-12-01"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "top", "- You: x"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "top", "Parked: weekly 2026-12-08 · monthly 2026-12-01"])[0], 0)
        self.assertEqual(call(["--as", "sanbo", "top", "Parked: weekly 2026-12-09 · monthly 2026-12-01"])[0], 0)
        head = self.text().split("## ")[0]
        self.assertIn("Parked: weekly 2026-12-09 · monthly 2026-12-01\n", head)
        self.assertEqual(head.count("Parked"), 1)

    def test_a_touch_line_is_refused(self):
        before = self.text()
        self.assertEqual(call(["--as", "sanbo", "top", "Touch 2026-12-08: Example paper"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "log", "P", "x", "--kind", "Touch"])[0], 3)
        self.assertEqual(self.text(), before)

    def test_sanbo_removes_a_leftover_touch_line(self):
        self.board.write_text(self.text().replace("## ", "Touch 2026-12-07: Example paper\n\n## ", 1))
        before = self.text()
        self.assertEqual(call(["--as", "fukukan", "remove", "Touch 2026-12-07"])[0], 3)
        self.assertEqual(call(["--as", "sanbo", "set", "Touch 2026-12-07", "Touch 2026-12-08: P"])[0], 3)
        self.assertEqual(self.text(), before)
        self.assertEqual(call(["--as", "sanbo", "remove", "Touch 2026-12-07"])[0], 0)
        self.assertNotIn("Touch", self.text())

    def test_the_lists_can_live_elsewhere(self):
        other = self.dir / "elsewhere"
        other.mkdir()
        os.environ["COS_PROGRESS"] = str(other / "history.md")
        try:
            self.assertEqual(call(["--as", "fukukan", "log", "P", "x", "--kind", "Started"])[0], 0)
        finally:
            os.environ.pop("COS_PROGRESS")
        self.assertTrue((other / "history.md").is_file())
        self.assertTrue((self.dir / ".record.lock").is_file())


class OwnerTable(unittest.TestCase):
    def test_board_md_names_one_owner_per_kind_and_the_script_agrees(self):
        rows = re.findall(r"^\| `([^`]+)` \| (board|progress list) \| (\w+) \|", BOARD_MD.read_text(), flags=re.M)
        board = {k: o for k, f, o in rows if f == "board"}
        progress = {k: o for k, f, o in rows if f == "progress list"}
        self.assertEqual(len(rows), len(set((k, f) for k, f, _ in rows)), "a kind listed twice")
        self.assertEqual(board, projects.OWNER)
        self.assertEqual(progress, projects.LOG_OWNER)

    def test_every_kind_the_reader_knows_has_an_owner(self):
        kinds = set(re.search(r"\(\?:\\\*\\\*\)\?\(([^)]+)\)", projects.ITEM.pattern).group(1).split("|"))
        self.assertEqual(kinds | {"Parked"}, set(projects.OWNER))


class Reads(Scratch):
    def brief(self, progress: str = "", at: str = "2026-12-08 10:00") -> str:
        return projects.brief(self.board, self.text(), dt.date(2026, 12, 8), None, progress=progress,
                              at=dt.datetime.fromisoformat(at))

    def test_a_check_is_fresh_then_stale(self):
        call(["--as", "fukukan", "check", "GitHub, sessions"])
        self.assertIn("- fukukan: 2026-12-08 10:00, 2 h ago, fresh (lifetime 6 h) · GitHub, sessions (L6)",
                      self.brief(at="2026-12-08 12:00"))
        late = self.brief(at="2026-12-08 16:30")
        self.assertIn("6 h ago, stale (lifetime 6 h) · GitHub, sessions (L6): ask fukukan for a check", late)
        os.environ["COS_FRESH"] = "fukukan=12"
        self.assertIn("fresh (lifetime 12 h)", self.brief(at="2026-12-08 16:30"))

    def test_owed_to_waits_on_the_user(self):
        call(["--as", "hisho", "add", "Example paper", "- Owed to Dana: a reply about the plot IDs (mail, Dec 7)"])
        self.assertIn("- Example paper · Owed to Dana: a reply about the plot IDs (mail, Dec 7) (L21)", self.brief())

    def test_a_closed_task_waits_for_its_result_then_is_finished(self):
        call(["--as", "fukukan", "set", "Session: example-service--health",
              "- Session (closed 2026-12-08): example-service--health · Record: ~/work/example-service/.claude/worktrees/health"])
        out = self.brief()
        self.assertIn("## Closed tasks waiting on their result", out)
        self.assertIn("- Example service · example-service--health (closed Tue Dec 8) · record: "
                      "~/work/example-service/.claude/worktrees/health (L26)", out)
        out = self.brief("- 2026-12-08 · Example service · Result: example-service--health: the health route is live (PR #12)\n")
        self.assertNotIn("waiting on their result", out)
        self.assertIn("## Closed tasks whose result is recorded", out)
        # a session whose name only contains this one is no match
        out = self.brief("- 2026-12-08 · Example service · Result: example-service--health-2: other\n")
        self.assertIn("waiting on their result", out)
        # only sanbo's Result line counts: not a mention inside another line, nor one older than the close
        for stray in ("- 2026-12-08 · Example service · PR open. Result: example-service--health passes · example-service--health\n",
                      "- 2026-12-08 · Example service · Started: example-service--health (Result: pending)\n",
                      "- 2026-12-01 · Example service · Result: example-service--health: an earlier task of the same name\n"):
            self.assertIn("waiting on their result", self.brief(stray), stray)


if __name__ == "__main__":
    unittest.main()
