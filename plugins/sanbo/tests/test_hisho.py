"""hisho's parts of the writer and the readers: the lines it owns, its `Checked` stamp and its place in the
brief's Staff checks, the `urgent` read (the input to its start check), and the mail rules the user approves."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/sanbo/scripts"
os.environ["COS_BOARD"] = os.path.join(tempfile.mkdtemp(), "board.md")
for _k in ("COS_PROJECTS", "COS_PROGRESS", "COS_PARKED", "COS_CATCHUP", "COS_TRANSCRIPTS", "COS_MAIL_RULES"):
    os.environ.pop(_k, None)
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import projects  # noqa: E402
import test_writer as tw  # noqa: E402

BOARD = """# Board

## Example paper
- Serves: a paper (project)
- Due 2026-12-09 (hard · Dana): the review comments, see Gmail 0123456789abcdef and #paper-team
  - also https://example.slack.com/archives/C01ABCDE234/p1
- Due 2026-12-10 (firm · Dana · high): the methods section
- Due 2026-12-30 (firm · Dana · high): the poster
- Owed to Robin Ames (hard · high): the plot export, thread C01ABCDE234
- Owed to Sam (soft): a photo
"""


def main(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = projects.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Owners(tw.Scratch):
    def test_due_is_hishos_and_sanbo_needs_the_word(self):
        before = self.text()
        code, _, err = tw.call(["--as", "sanbo", "add", "Example paper", "- Due 2026-12-30: the poster"])
        self.assertEqual(code, 3)
        self.assertIn("sanbo doesn't own `Due` lines; hisho does", err)
        self.assertEqual(self.text(), before)
        self.assertEqual(tw.call(["--as", "hisho", "add", "Example paper", "- Due 2026-12-30: the poster"])[0], 0)
        self.assertEqual(tw.call(["--as", "sanbo", "--word", "add it", "add", "Example paper",
                                  "- Due 2026-12-31: the slides"])[0], 0)

    def test_hisho_may_not_change_a_priority_without_the_word(self):
        code, _, err = tw.call(["--as", "hisho", "add", "Example paper", "- Due 2026-12-30 (firm · Dana · high): x"])
        self.assertEqual(code, 3)
        self.assertIn("a priority is the user's own word", err)

    def test_hisho_owns_its_progress_kinds_and_sanbo_keeps_result_and_closed(self):
        for kind in ("Met", "Moved", "Sent", "Arrived"):
            self.assertEqual(tw.call(["--as", "hisho", "log", "Example paper", "x", "--kind", kind])[0], 0, kind)
            self.assertEqual(tw.call(["--as", "sanbo", "log", "Example paper", "x", "--kind", kind])[0], 3, kind)
        for kind in ("Result", "Closed"):
            self.assertEqual(tw.call(["--as", "sanbo", "log", "Example paper", "x", "--kind", kind])[0], 0, kind)
            self.assertEqual(tw.call(["--as", "hisho", "log", "Example paper", "x", "--kind", kind])[0], 3, kind)

    def test_checked_hisho_is_written_by_hisho_only(self):
        code, out, _ = tw.call(["--as", "hisho", "check", "mail, Slack, calendar"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Checked hisho: 2026-12-08 10:00 · mail, Slack, calendar")
        self.assertEqual(tw.call(["--as", "sanbo", "check", "x"])[0], 3)
        self.assertIn("Checked fukukan:", tw.call(["--as", "fukukan", "check", "x"])[1])  # its own, not hisho's
        self.assertIn("Checked hisho: 2026-12-08 10:00", self.text())
        for who in ("sanbo", "fukukan"):
            self.assertEqual(tw.call(["--as", who, "--word", "w", "set", "Checked hisho",
                                      "Checked hisho: 2026-12-08 09:00 · x"])[0], 3, who)

    def test_staff_checks_show_hisho(self):
        def staff():
            return projects.brief(self.board, self.text(), projects.today(), None, at=projects.now())
        self.assertIn("- hisho: no check yet: stale; ask hisho for one", staff())
        tw.call(["--as", "hisho", "check", "mail"])
        os.environ["COS_NOW"] = "2026-12-08 12:00"
        self.assertIn("- hisho: 2026-12-08 10:00, 2 h ago, fresh (lifetime 6 h) · mail", staff())
        os.environ["COS_NOW"] = "2026-12-08 18:00"
        self.assertIn("8 h ago, stale (lifetime 6 h) · mail", staff())
        os.environ["COS_FRESH"] = "fukukan=3,hisho=12"
        self.assertIn("8 h ago, fresh (lifetime 12 h) · mail", staff())


class Urgent(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "board.md").write_text(BOARD)
        self.old = projects.SOURCE
        projects.SOURCE = self.dir / "board.md"
        os.environ["COS_TODAY"] = "2026-12-08"

    def tearDown(self):
        projects.SOURCE = self.old
        os.environ.pop("COS_TODAY", None)

    def test_whole_lines_with_their_threads(self):
        code, out, _ = main("urgent")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("Urgent and important as of 2026-12-08 · windows: hard 5, firm 3 working days"))
        self.assertIn("Example paper · Due Wed Dec 9 (tomorrow) [hard, Dana, priority unmarked]: the review comments, "
                      "see Gmail 0123456789abcdef and #paper-team (L5-6)", out)
        self.assertIn("  threads: Gmail 0123456789abcdef; #paper-team; https://example.slack.com/archives/C01ABCDE234/p1; "
                      "C01ABCDE234", out)
        self.assertIn("Owed to Robin Ames [hard, high]: the plot export, thread C01ABCDE234 (L9)", out)
        self.assertNotIn("the poster", out)  # not urgent yet
        self.assertNotIn("a photo", out)

    def test_a_long_line_is_not_clipped_and_one_without_threads_says_so(self):
        long = "x" * 60 + " " + "y" * 60 + " " + "z" * 60
        (self.dir / "board.md").write_text(BOARD.replace("the methods section", long))
        out = main("urgent")[1]
        self.assertIn(long, out)
        row = out.split("\n").index([l for l in out.split("\n") if long in l][0])
        self.assertEqual(out.split("\n")[row + 1], "  threads: none named")

    def test_reads_only(self):
        before = (self.dir / "board.md").read_text()
        main("urgent")
        self.assertEqual((self.dir / "board.md").read_text(), before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["board.md"])

    def test_a_line_waiting_for_a_topic_still_counts(self):
        # hisho puts a reply or a date no topic fits under `# No topic`; it must still reach the opening
        (self.dir / "board.md").write_text(BOARD + "\n# No topic\n\n## Example survey\n"
                                           "- Owed to Dana (firm): the survey dates (Gmail 0123456789abcdef)\n"
                                           "- Due 2026-12-09: the survey draft\n"
                                           "- Waiting on Robin Ames: the site list, check 2026-12-10\n")
        out = main("urgent")[1]
        self.assertIn("Example survey (no topic) · Owed to Dana [firm, priority unmarked]: the survey dates", out)
        self.assertIn("Example survey (no topic) · Due Wed Dec 9 (tomorrow)", out)
        g = io.StringIO()
        with contextlib.redirect_stdout(g):
            projects.main(["gather", "--head"])
        waiting = g.getvalue().split("## Waiting for a topic")[1]
        for what in ("Owed to Dana: the survey dates", "Due 2026-12-09", "Waiting on Robin Ames: the site list"):
            self.assertIn(what, waiting, what)

    def test_threads_named_reads_every_id_and_no_pr_numbers(self):
        a, b, c = "0123456789abcdef", "fedcba9876543210", "00112233aabbccdd"
        self.assertEqual(projects.threads_named(f"Gmail {a}, {b} and {c} · review PR #13, issue #381"),
                         [f"Gmail {a}", f"Gmail {b}", f"Gmail {c}"])
        self.assertEqual(projects.threads_named(f"Gmail: {a}; Gmail thread {b}; #paper-team #2026-plan"),
                         [f"Gmail {a}", f"Gmail {b}", "#paper-team", "#2026-plan"])
        self.assertEqual(projects.threads_named(f"Gmail {a}, reply-all"), [f"Gmail {a}"])

    def test_no_board_behaves_as_gather_does(self):
        projects.SOURCE = self.dir / "gone" / "board.md"
        code, out, _ = main("urgent")
        self.assertEqual(code, 1)
        self.assertIn("No board was read at", out)
        self.assertIn(projects.NOT_READ, out)


class MailRules(tw.Scratch):
    def setUp(self):
        super().setUp()
        self.rules = self.dir / "mail-rules.md"
        os.environ["COS_MAIL_RULES"] = str(self.rules)

    def tearDown(self):
        os.environ.pop("COS_MAIL_RULES", None)
        super().tearDown()

    def rule(self, text, *, word="yes", who="hisho", op="rule"):
        argv = ["--as", who] + (["--word", word, "--user", "Dana"] if word else []) + [op, text]
        return tw.call(argv)

    def test_a_rule_needs_the_users_word_whoever_writes_it(self):
        for argv in (["--as", "hisho", "rule", "label A"], ["--as", "sanbo", "rule", "label A"],
                     ["--task", "some-task", "rule", "label A"]):
            code, _, err = tw.call(argv)
            self.assertEqual(code, 3, argv)
            self.assertIn("the user's own word", err)
        self.assertFalse(self.rules.exists())

    def test_a_rule_naming_another_action_is_refused(self):
        for text in ("trash mail from a@example.org", "Delete newsletters", "mark as spam", "unsubscribe from lists",
                     "forward bills to Sam", "reply to invites", "send a receipt", "block a@example.org",
                     "filter-to-trash promos", "move mail from promo@example.org to Bin",
                     "mark mail from a@example.org as junk and remove it permanently",
                     "archive and delete: mail from a@example.org", "label Trash: mail from a@example.org",
                     "label spam and archive: mail from a@example.org", "archive Receipts: mail from b@example.org"):
            code, _, err = self.rule(text)
            self.assertEqual(code, 3, text)
            self.assertIn("a mail rule only labels or archives, and reads `label <name>: <which mail>`", err)
        self.assertFalse(self.rules.exists())

    def test_what_follows_the_colon_may_name_anything(self):
        for text in ("archive: mail from no-reply@example.org", "label Notices and archive: mail from do-not-reply@example.org",
                     "label Sender-List: mail from the resend@example.org list", "label Forwards/Old: replies to the list"):
            self.assertEqual(self.rule(text)[0], 0, text)

    def test_a_rule_is_written_with_its_citation_and_a_backup(self):
        code, out, err = self.rule("label Newsletters: mail from news@example.org")
        self.assertEqual(code, 0, err)
        text = self.rules.read_text()
        self.assertTrue(text.startswith("# Mail rules\n"))
        self.assertIn("each was set on the user's word", text)
        self.assertIn('- 2026-12-08 · label Newsletters: mail from news@example.org (Dana, "yes")\n', text)
        self.assertEqual(self.rule("archive: mail from billing@example.org")[0], 0)
        self.assertEqual(len(list((self.dir / ".record-backups").glob("mail-rules.md.*"))), 1)
        self.assertEqual(self.rule("x" * 400)[0], 3)

    def test_unrule_removes_exactly_one(self):
        self.rule("label Newsletters: mail from news@example.org")
        self.rule("label Newsletters: mail from news@example.net")
        self.assertEqual(self.rule("news@example", op="unrule")[0], 3)  # two lines
        self.assertEqual(self.rule("nothing like this", op="unrule")[0], 3)
        self.assertEqual(self.rule("news@example.net", op="unrule", word="")[0], 3)  # no word
        self.assertEqual(self.rule("news@example.net", op="unrule")[0], 0)
        text = self.rules.read_text()
        self.assertIn("news@example.org", text)
        self.assertNotIn("news@example.net", text)

    def test_rules_reads_them_with_line_numbers(self):
        self.assertEqual(main("rules")[1].split("\n")[1], "- None.")
        self.rule("label Newsletters: mail from news@example.org")
        out = main("rules")[1]
        self.assertIn('L5: 2026-12-08 · label Newsletters: mail from news@example.org (Dana, "yes")', out)
        self.rules.write_text("# Mail rules\n")
        self.assertEqual(main("rules")[1].split("\n")[1], "- None.")

    def test_the_rules_file_sits_beside_the_board_by_default(self):
        os.environ.pop("COS_MAIL_RULES")
        self.assertEqual(projects.record_paths(self.board)["rules"], self.dir / "mail-rules.md")


if __name__ == "__main__":
    unittest.main()
