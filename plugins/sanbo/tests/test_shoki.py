"""shoki's parts of the writer: it owns `Result` lines (sanbo and hisho are refused, the user's word
lets anyone), `Closed` is retired for everyone, `unlog` removes a progress line only on the user's
word, and `Checked shoki` is parsed with a freshness lifetime of a week."""
import contextlib
import io
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_writer as tw  # noqa: E402  (sets the isolated COS_* environment first)

projects = tw.projects
call = tw.call


class Owners(tw.Scratch):
    def test_result_is_shoki_s(self):
        self.assertEqual(call(["--as", "shoki", "log", "Example paper", "example-paper--x: done", "--kind", "Result"])[0], 0)
        for who in ("sanbo", "fukukan", "hisho"):
            code, _, err = call(["--as", who, "log", "Example paper", "x", "--kind", "Result"])
            self.assertEqual(code, 3, who)
            self.assertIn("shoki does", err)
        self.assertEqual(call(["--as", "sanbo", "--word", "record it", "log", "Example paper", "x",
                               "--kind", "Result"])[0], 0)

    def test_shoki_owns_only_result(self):
        for kind in ("Decided", "Met", "Started", "Merged", "Wrapped up"):
            self.assertEqual(call(["--as", "shoki", "log", "Example paper", "x", "--kind", kind])[0], 3, kind)

    def test_closed_is_retired_for_everyone(self):
        before = (self.dir / "progress.md").exists()
        for who in ("sanbo", "shoki", "fukukan", "hisho"):
            code, _, err = call(["--as", who, "log", "Example paper", "x", "--kind", "Closed"])
            self.assertEqual(code, 3, who)
            self.assertIn("references/closing.md", err)
        code, _, err = call(["--as", "sanbo", "--word", "w", "log", "Example paper", "x", "--kind", "closed"])
        self.assertEqual(code, 3)
        self.assertEqual((self.dir / "progress.md").exists(), before)

    def test_unlog_needs_the_word_and_one_match(self):
        call(["--as", "shoki", "log", "Example paper", "unique-marker-1", "--kind", "Result"])
        call(["--as", "fukukan", "log", "Example paper", "twin", "--kind", "Done"])
        call(["--as", "fukukan", "log", "Example paper", "twin", "--kind", "Done"])
        prog = self.dir / "progress.md"
        before = prog.read_text()
        for who in ("shoki", "sanbo", "fukukan", "hisho"):
            code, _, err = call(["--as", who, "unlog", "unique-marker-1"])
            self.assertEqual(code, 3, who)
            self.assertIn("needs the user's word", err)
        self.assertEqual(prog.read_text(), before)
        code, _, err = call(["--as", "shoki", "--word", "drop it", "unlog", "twin"])
        self.assertEqual(code, 3)
        self.assertIn("occurs 2 times", err)
        code, out, err = call(["--as", "shoki", "--word", "drop it", "unlog", "unique-marker-1"])
        self.assertEqual(code, 0, err)
        self.assertNotIn("unique-marker-1", prog.read_text())
        self.assertIn("twin", prog.read_text())
        self.assertTrue(list((self.dir / ".record-backups").glob("progress.md.*")))

    def test_unlog_never_matches_a_heading(self):
        call(["--as", "shoki", "log", "Example paper", "heading-text-xyz", "--kind", "Result"])
        prog = self.dir / "progress.md"
        prog.write_text(prog.read_text() + "\n## heading-text-xyz\n")
        code, _, err = call(["--as", "shoki", "--word", "w", "unlog", "## heading-text-xyz"])
        self.assertEqual(code, 3)
        code, _, err = call(["--as", "shoki", "--word", "w", "unlog", "heading-text-xyz"])
        self.assertEqual(code, 0, err)
        self.assertIn("## heading-text-xyz", prog.read_text())
        self.assertNotIn("Result: heading-text-xyz", prog.read_text())

    def test_unlog_is_listed_in_help(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit):
            projects.main(["write", "--help"])
        self.assertIn("unlog", buf.getvalue())


class Checked(tw.Scratch):
    def staff(self):
        return projects.brief(self.board, self.text(), projects.today(), None, at=projects.now())

    def test_checked_shoki_is_shokis_own_and_fresh_for_a_week(self):
        self.assertIn("- shoki: no check yet: stale; ask shoki for one", self.staff())
        code, out, _ = call(["--as", "shoki", "check", "mail, commits"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Checked shoki: 2026-12-08 10:00 · mail, commits")
        self.assertEqual(call(["--as", "hisho", "--word", "w", "set", "Checked shoki", "Checked shoki: x"])[0], 3)
        os.environ["COS_NOW"] = "2026-12-14 10:00"
        self.assertIn("- shoki: 2026-12-08 10:00, 144 h ago, fresh (lifetime 192 h) · mail, commits", self.staff())
        os.environ["COS_NOW"] = "2026-12-17 10:00"
        self.assertIn("216 h ago, stale (lifetime 192 h)", self.staff())
        os.environ["COS_FRESH"] = "shoki=300"
        self.assertIn("216 h ago, fresh (lifetime 300 h)", self.staff())

    def test_the_others_keep_six_hours(self):
        call(["--as", "hisho", "check", "mail"])
        os.environ["COS_NOW"] = "2026-12-08 18:00"
        self.assertIn("8 h ago, stale (lifetime 6 h)", self.staff())

    def test_only_shoki_stamps_its_line(self):
        self.assertEqual(call(["--as", "sanbo", "check", "x"])[0], 3)
        self.assertIn("Checked fukukan:", call(["--as", "fukukan", "check", "x"])[1])


if __name__ == "__main__":
    import unittest
    unittest.main()
