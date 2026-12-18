"""`projects.py gather`: what happened since a time, read-only. The since default comes from the
catch-up note's first line or is 24 hours back, the progress list is cut by date, a task record is
listed only when it changed, the transcripts give the user's own typed words and nothing else, and
nothing is written."""
import contextlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/sanbo/scripts"
# Isolation: a test never reads the user's real board. The shell may export these, so force them.
os.environ["COS_BOARD"] = os.path.join(tempfile.mkdtemp(), "board.md")
for _k in ("COS_PROJECTS", "COS_PROGRESS", "COS_PARKED", "COS_CATCHUP", "COS_TRANSCRIPTS", "COS_MAIL_RULES"):
    os.environ.pop(_k, None)
os.environ["TZ"] = "UTC"
time.tzset()
sys.path.insert(0, str(SCRIPTS))
import projects  # noqa: E402

RISK_TITLES = {k: v.format(windows="; windows: hard 5, firm 3 working days" if k == "urgent_important" else "")
               for k, v in projects.RISK_TITLES.items()}

BOARD = """# Board

## Example paper
- Serves: publish (project)
- Resume 2026-12-07 16:00: methods draft
  - Next: send the figure
- Session: example-paper--methods · Record: {rec}

## Example app
- Serves: open tools (area)
- Resume 2026-12-06 09:00: release notes
- Session: example-app--notes · Record: {rec2}
"""


def line(**kw) -> str:
    e = {"type": "user", "timestamp": "2026-12-08T10:00:00.000Z", "cwd": "/work/demo", "sessionId": "s",
         "message": {"role": "user", "content": "hello"}}
    e.update(kw)
    return json.dumps(e)


class Gather(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.tr = self.dir / "transcripts"
        self.tr.mkdir()
        self.rec, self.rec2 = self.dir / "rec1", self.dir / "rec2"
        for r in (self.rec, self.rec2):
            r.mkdir()
            (r / "CLAUDE.local.md").write_text("# T\n\n## Progress\nWhy it exists.\n\n### Next\n- the next step\n")
        self.board = self.dir / "board.md"
        self.board.write_text(BOARD.format(rec=self.rec, rec2=self.rec2))
        self.progress = self.dir / "progress.md"
        self.progress.write_text("- 2026-12-09 · Example paper · Met: newest\n- 2026-12-07 · Example paper · Met: on the day\n"
                                 "- 2026-12-06 · Example app · Met: too old\n")
        self.catchup = self.dir / "catch-up.md"
        os.environ.update(COS_BOARD=str(self.board), COS_PROGRESS=str(self.progress),
                          COS_CATCHUP=str(self.catchup), COS_TRANSCRIPTS=str(self.tr),
                          COS_NOW="2026-12-09 07:00")
        self.old = projects.SOURCE
        projects.SOURCE = self.board

    def tearDown(self):
        projects.SOURCE = self.old
        for k in ("COS_PROGRESS", "COS_CATCHUP", "COS_TRANSCRIPTS", "COS_MAIL_RULES", "COS_NOW"):
            os.environ.pop(k, None)

    def gather(self, *args) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(projects.main(["gather", *args]), 0)
        return out.getvalue()

    def transcript(self, name: str, *entries, mtime: str = "2026-12-09 06:00") -> Path:
        f = self.tr / f"{name}.jsonl"
        f.write_text("\n".join(entries) + "\n")
        t = time.mktime(time.strptime(mtime, "%Y-%m-%d %H:%M"))
        os.utime(f, (t, t))
        return f

    def test_since_comes_from_the_catch_up_note(self):
        self.catchup.write_text("Caught up: 2026-12-08 18:30\n\nnote\n")
        self.assertEqual(self.gather().split("\n")[0], "Gathered: 2026-12-09 07:00 · since 2026-12-08 18:30")

    def test_since_falls_back_to_24_hours(self):
        self.assertEqual(self.gather().split("\n")[0], "Gathered: 2026-12-09 07:00 · since 2026-12-08 07:00")
        self.catchup.write_text("no stamp here\n")
        self.assertIn("since 2026-12-08 07:00", self.gather())

    def test_an_explicit_since_wins(self):
        self.catchup.write_text("Caught up: 2026-12-08 18:30\n")
        self.assertIn("since 2026-12-01 08:15", self.gather("--since", "2026-12-01 08:15"))

    def test_resume_notes_come_with_line_numbers(self):
        out = self.gather()
        self.assertIn("## Resume notes, newest first\n- Example paper, 2026-12-07 16:00 (L5-6)\n  - Next: send the figure", out)

    def test_progress_lines_are_cut_by_date(self):
        out = self.gather("--since", "2026-12-07 12:00")
        self.assertIn("## Progress list since 2026-12-07\n- 2026-12-09 · Example paper · Met: newest\n"
                      "- 2026-12-07 · Example paper · Met: on the day\n", out)
        self.assertNotIn("too old", out)
        self.assertIn("## Progress list since 2026-12-10\n- None.", self.gather("--since", "2026-12-10 00:00"))
        self.progress.unlink()
        self.assertIn("The progress list is missing", self.gather())

    def test_a_changed_task_record_is_listed_and_an_unchanged_one_is_not(self):
        t = time.mktime(time.strptime("2026-12-08 20:00", "%Y-%m-%d %H:%M"))
        old = time.mktime(time.strptime("2026-12-01 20:00", "%Y-%m-%d %H:%M"))
        os.utime(self.rec / "CLAUDE.local.md", (t, t))
        os.utime(self.rec2 / "CLAUDE.local.md", (old, old))
        out = self.gather("--since", "2026-12-08 07:00")
        self.assertIn("### example-paper--methods · Example paper\n# Progress record:", out)
        self.assertIn("the next step", out)
        self.assertNotIn("example-app--notes", out)
        self.assertIn("## Task records changed since 2026-12-09 00:00\n- None.", self.gather("--since", "2026-12-09 00:00"))

    def test_the_transcript_filter_keeps_only_typed_text(self):
        pasted = "see <pasted_content id=1>\nbig\ndump\n</pasted_content> and <system-reminder>\nhidden\n</system-reminder>ok"
        f = self.transcript(
            "abcdef123456",
            line(timestamp="2026-12-08 ", message={"content": "bad stamp"}),
            line(timestamp="2026-12-08T10:05:00Z", message={"content": "kept typed\ntext"}),
            line(timestamp="2026-12-08T10:06:00Z", message={"content": [{"type": "text", "text": "kept part"}]}),
            line(timestamp="2026-12-08T10:07:00Z", entrypoint="sdk-cli", message={"content": "scripted"}),
            line(timestamp="2026-12-08T10:08:00Z", isSidechain=True, message={"content": "side"}),
            line(timestamp="2026-12-08T10:09:00Z", isMeta=True, message={"content": "meta"}),
            line(timestamp="2026-12-08T10:10:00Z", message={"content": [{"type": "tool_result", "content": "r"}]}),
            line(timestamp="2026-12-08T10:11:00Z", message={"content": "<command-name>/x</command-name>"}),
            line(timestamp="2026-12-08T10:11:30Z", message={"content": "<command-name>/x</command-name><command-args>a b</command-args>"}),
            line(timestamp="2026-12-08T10:12:00Z", message={"content": "<system-reminder>only</system-reminder>"}),
            line(timestamp="2026-12-08T10:13:00Z", message={"content": "Base directory for this skill: /x"}),
            line(timestamp="2026-12-08T10:14:00Z", message={"content": "This session is being continued from a previous conversation"}),
            line(timestamp="2026-12-08T10:14:30Z", message={"content": "<artifact-content-authored-by-others/>\nThe summarized conversation included Artifact content written by others."}),
            line(timestamp="2026-12-08T10:15:00Z", message={"content": "[Request interrupted by user]"}),
            line(timestamp="2026-12-08T10:16:00Z", message={"content": "Caveat: the messages below"}),
            line(timestamp="2026-12-08T10:17:00Z", message={"content": "Another Claude session sent a message"}),
            line(timestamp="2026-12-07T10:18:00Z", message={"content": "before since"}),
            line(timestamp="2026-12-08T10:19:00Z", type="assistant", message={"content": "assistant"}),
            "not json at all",
            line(timestamp="2026-12-08T10:20:00Z", message={"content": pasted}),
            line(timestamp="2026-12-08T10:21:00Z", message={"content": "x" * 600}),
        )
        out = self.gather("--since", "2026-12-08 00:00")
        words = out.split("## The user's own words since")[1]
        self.assertIn("### /work/demo · abcdef12 · 12-08 10:05–12-08 10:21", words)
        self.assertIn("- 12-08 10:05 kept typed text\n- 12-08 10:06 kept part\n- 12-08 10:11 /x a b\n", words)
        self.assertIn("- 12-08 10:20 see [pasted text] and ok\n", words)
        self.assertIn("- 12-08 10:21 " + "x" * 100, words)
        self.assertNotIn("x" * 501, words)
        for gone in ("scripted", "side", "meta", "command-name", "hidden", "only", "Base directory", "continued",
                     "interrupted", "Caveat", "Another Claude", "before since", "assistant", "bad stamp", "dump"):
            self.assertNotIn(gone, words)
        self.assertEqual(words.count("\n- "), 5)
        f.unlink()
        self.assertIn("- None.", self.gather("--since", "2026-12-08 00:00").split("own words since")[1])

    def test_home_is_shown_as_a_tilde_and_a_file_not_changed_since_is_skipped(self):
        self.transcript("homehome1", line(cwd=str(Path.home() / "demo")))
        self.transcript("stalestal", line(message={"content": "stale file"}), mtime="2026-12-01 00:00")
        words = self.gather("--since", "2026-12-08 00:00").split("own words since")[1]
        self.assertIn("### ~/demo · homehome", words)
        self.assertNotIn("stale file", words)

    def test_the_budget_keeps_the_newest_messages_and_drops_the_oldest(self):
        # one long session: the oldest messages go, the newest stay
        self.transcript("longlong1", *[line(timestamp=f"2026-12-08T{h:02d}:{m:02d}:00Z", message={"content": f"m{h:02d}{m:02d} " + "w " * 240})
                                      for h in range(10, 14) for m in range(30)])
        words = self.gather("--since", "2026-12-08 00:00").split("own words since")[1]
        self.assertLessEqual(len(words), 30_500)
        self.assertIn("m1329 ", words)
        self.assertNotIn("m1000 ", words)
        self.assertRegex(words, r"- \((\d+) older messages left out: over the 30,000-character budget\)")
        kept = words.count("\n- 12-08")
        left = int(__import__("re").search(r"\((\d+) older messages", words).group(1))
        self.assertEqual(kept + left, 120)
        self.assertEqual(words.count("### "), 1)

    def test_the_budget_charges_each_header_its_actual_length(self):
        for n in range(150):
            self.transcript(f"sess{n:04d}", line(cwd="/work/" + "d" * 400 + f"{n:03d}", timestamp="2026-12-08T10:00:00Z",
                                                 message={"content": "m" * 20}))
        words = self.gather("--since", "2026-12-08 00:00").split("## The user's own words since")[1]
        part = words.split("\n", 1)[1]
        self.assertLessEqual(len(part), 30_000 + 200)  # plus the one "left out" line
        self.assertLessEqual(len(part.split("- (")[0]), 30_000)
        self.assertIn("older messages left out", part)

    def test_kept_messages_are_grouped_by_session_in_time_order(self):
        self.transcript("sessAAAA1", line(timestamp="2026-12-08T09:00:00Z", message={"content": "a first"}),
                        line(timestamp="2026-12-08T11:00:00Z", message={"content": "a later"}))
        self.transcript("sessBBBB1", line(timestamp="2026-12-08T10:00:00Z", message={"content": "b only"}))
        words = self.gather("--since", "2026-12-08 00:00").split("own words since")[1]
        self.assertLess(words.index("sessAAAA"), words.index("sessBBBB"))
        self.assertLess(words.index("a first"), words.index("a later"))
        self.assertNotIn("older messages left out", words)

    def test_times_carry_the_date_only_when_the_window_spans_days(self):
        self.transcript("dayday111", line(timestamp="2026-12-09T05:30:00Z", message={"content": "same day"}))
        words = self.gather("--since", "2026-12-09 00:00").split("own words since")[1]
        self.assertIn("· dayday11 · 05:30–05:30", words)
        self.assertIn("- 05:30 same day", words)
        words = self.gather("--since", "2026-12-08 00:00").split("own words since")[1]
        self.assertIn("· dayday11 · 12-09 05:30–12-09 05:30", words)
        self.assertIn("- 12-09 05:30 same day", words)

    def test_typed_text_after_an_ide_block_or_a_slash_command_is_kept(self):
        def kept(content):
            return projects.typed({"type": "user", "message": {"content": content}})
        self.assertEqual(kept("<ide_opened_file>The user opened a.py</ide_opened_file>\nfix the title"), "fix the title")
        self.assertEqual(kept("<ide_selection>x\ny</ide_selection> now <ide_state/>do it"), "now do it")
        self.assertEqual(kept("<command-message>x is running</command-message>\n<command-name>/x</command-name>\n"
                              "<command-args>a b</command-args>"), "/x a b")
        # a slash command with no arguments is not the user's words
        for bare in ("<command-name>/x</command-name>", "<command-name>/clear</command-name>", "/model", "/exit"):
            self.assertIsNone(kept(bare))
        self.assertEqual(kept("<command-name>/x</command-name><command-args>a b</command-args>"), "/x a b")
        for tag in ("<local-command-stdout>ok</local-command-stdout>", "<task-notification>x</task-notification>",
                    "<cross-session-message>x</cross-session-message>", "<agent-message>x</agent-message>",
                    "<bash-input>ls</bash-input>", "<ide_opened_file>only</ide_opened_file>", "<bash-stdout>x</bash-stdout>"):
            self.assertIsNone(kept(tag))

    def test_launcher_prompts(self):
        def kept(content):
            return projects.typed({"type": "user", "message": {"content": content}})
        # a session wrote these: dropped whole
        self.assertIsNone(kept("Start on the task in CLAUDE.local.md and go"))
        self.assertIsNone(kept("Use the fukukan skill. sanbo asks: start the demo task"))
        # the opening sentence is stripped and the user's words kept
        self.assertEqual(kept("Use the sanbo skill. Then let's weigh the two baselines."), "Then let's weigh the two baselines.")
        self.assertEqual(kept("Use the fukukan skill.\nCheck the demo PR"), "Check the demo PR")
        # nothing left: dropped
        self.assertIsNone(kept("Use the sanbo skill."))
        self.assertIsNone(kept("Use the fukukan skill.  "))

    def test_board_parts_print_none_when_empty(self):
        out = self.gather()
        for title in ("## Waiting for a topic", "## Closed tasks waiting on their result",
                      *(t.strip() for t in RISK_TITLES.values())):
            part = out[out.index(title):].split("\n## ")[0]
            self.assertTrue(part.rstrip().endswith("\n- None."), part)

    def test_head_stops_before_the_progress_list(self):
        self.transcript("headhead1", line(message={"content": "some words"}))
        out = self.gather("--since", "2026-12-08 00:00", "--head")
        for title in ("Gathered:", "## Resume notes", "## Urgent and important", "## Untagged", "## Waiting for a topic", "## Closed tasks waiting on their result"):
            self.assertIn(title, out)
        for title in ("Progress list", "Task records", "own words", "some words"):
            self.assertNotIn(title, out)
        self.assertIn("Gathered:", self.gather("--head", "--since", "2026-12-08 00:00"))

    def _unread(self, patch_unmoved, board_exists):
        if not board_exists:
            projects.SOURCE = self.dir / "gone" / "board.md"
        old = projects.unmoved
        projects.unmoved = patch_unmoved
        self.transcript("nobrdnbrd", line(message={"content": "words still print"}))
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                rc = projects.main(["gather", "--since", "2026-12-08 00:00"])
        finally:
            projects.unmoved = old
        return rc, out.getvalue()

    def test_a_missing_board_is_said_not_read(self):
        rc, out = self._unread(lambda s: None, False)
        self.assertEqual(rc, 1)
        self.assertIn(f"No board was read at {projects.home(self.dir / 'gone' / 'board.md')}.", out)
        self.assertEqual(out.count("- Not read: no board."), 9)
        self.assertNotIn("- None.\n\n## Waiting", out)
        self.assertIn("## Progress list since", out)
        self.assertIn("Met: newest", out)
        self.assertIn("words still print", out)
        # --head still says it, and stops
        self.assertNotIn("Progress list", self.gather_rc1("--head"))

    def gather_rc1(self, *args):
        projects.SOURCE = self.dir / "gone" / "board.md"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(projects.main(["gather", *args]), 1)
        return out.getvalue()

    def test_a_board_in_the_old_folder_says_so_and_is_not_read(self):
        msg = "The board is still in ~/.claude/old, this skill's old folder. Move it."
        rc, out = self._unread(lambda s: msg, True)
        self.assertEqual(rc, 1)
        self.assertIn(msg, out)
        self.assertNotIn("methods draft", out)
        self.assertNotIn("Resume 2026", out)
        self.assertEqual(out.count("- Not read: no board."), 9)
        self.assertIn("words still print", out)
        self.assertIn("Met: newest", out)

    def test_the_brief_parts_follow_the_resume_notes(self):
        self.board.write_text(BOARD.format(rec=self.rec, rec2=self.rec2) + """
## Example grant
- Serves: client work (project)
- Due 2026-12-08: past report
- Due 2026-12-09: today report
- Due 2026-12-10: tomorrow report
- Due 2026-12-18: later report
- Owed to Sam: the draft figures
- Session (closed 2026-12-05): grant--run · Record: {rec}

# Someday

## Example idea
- Serves: publish (area)
- Due 2026-12-08: hidden past due
- Owed to Kim: hidden owed

# No topic

## Loose task
- Session: loose--task
- Due 2026-12-12: place it
""".format(rec=self.rec))
        os.environ["COS_TODAY"] = "2026-12-09"
        try:
            out = self.gather()
        finally:
            os.environ.pop("COS_TODAY")
        a = out.index("## Urgent and important")
        self.assertLess(out.index("## Resume notes"), a)
        full = out[a:out.index("## Waiting for a topic")]
        risk = full[:full.index("## Urgent, not important")]
        self.assertIn("Example grant", risk)
        self.assertIn("(past due)", risk)
        self.assertIn("today report", risk)
        self.assertIn("tomorrow report", risk)
        self.assertNotIn("later report", risk)
        self.assertNotIn("Owed to Sam", risk)  # untagged Owed reads as soft: not urgent
        self.assertRegex(full, r"Owed to Sam \[soft, untagged, priority unmarked\]: the draft figures \(L\d+\)")
        self.assertNotIn("hidden", full)
        self.assertNotIn("Kim", full)
        self.assertRegex(risk, r"today report \(L\d+\)")
        self.assertIn("## Waiting for a topic", out)
        self.assertIn("- Loose task (L", out)
        self.assertIn("## Closed tasks waiting on their result", out)
        self.assertIn("grant--run", out[out.index("## Closed tasks waiting"):])
        self.assertLess(out.index("## Closed tasks waiting"), out.index("## Progress list since"))

    def test_at_risk_says_none_when_nothing_is(self):
        out = self.gather()
        for title in RISK_TITLES.values():
            self.assertIn(title.strip() + "\n- None.", out)

    def test_gather_writes_nothing(self):
        self.catchup.write_text("Caught up: 2026-12-08 18:30\nnote\n")
        self.transcript("zzzzzzzz1", line())
        files = [self.board, self.progress, self.catchup]
        before = [f.read_bytes() for f in files]
        listing = sorted(p.name for p in self.dir.rglob("*"))
        self.gather()
        self.assertEqual(before, [f.read_bytes() for f in files])
        self.assertEqual(listing, sorted(p.name for p in self.dir.rglob("*")))

    def test_a_bad_since_is_a_usage_error(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(projects.main(["gather", "--since", "yesterday"]), 2)
        self.assertIn("usage", err.getvalue())


if __name__ == "__main__":
    unittest.main()
