"""Tests for run_word_test.py, with a fake `claude` on PATH so no real session starts."""
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "skills" / "word-test" / "scripts" / "run_word_test.py"

# Logs its working folder and argv to a file of its own (the script runs sessions in
# parallel), then answers with the prompt it was given.
FAKE_CLAUDE = """#!/bin/sh
log=$(mktemp "$FAKE_LOG/call.XXXXXX")
printf '%s\\n' "$PWD" "$@" > "$log"
for last; do :; done
printf 'answer to: %s\\n' "$last"
"""


class RunWordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "claude"
        fake.write_text(FAKE_CLAUDE)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "log"
        self.log.mkdir()
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}", FAKE_LOG=str(self.log))
        self.template = self.tmp / "q.txt"
        self.out = self.tmp / "out"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_script(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], env=self.env,
                              capture_output=True, text=True, timeout=60)

    def test_refuses_template_without_marker(self):
        self.template.write_text("What does this word mean?")
        done = self.run_script("--template", str(self.template), "--out", str(self.out), "alpha")
        self.assertEqual(done.returncode, 2)
        self.assertIn("{CANDIDATE}", done.stderr)
        self.assertEqual(list(self.log.iterdir()), [], "no session should start")

    def test_one_safe_mode_session_per_candidate_and_run(self):
        self.template.write_text("A file named `{CANDIDATE}`: what does it hold?")
        done = self.run_script("--template", str(self.template), "--out", str(self.out),
                               "--runs", "2", "PLAN.md", "Where it stands")
        self.assertEqual(done.returncode, 0, done.stderr)
        calls = [f.read_text() for f in self.log.iterdir()]
        self.assertEqual(len(calls), 4)
        for call in calls:
            lines = call.splitlines()
            cwd, argv = lines[0], lines[1:]
            self.assertIn("--safe-mode", argv)
            self.assertIn("--no-session-persistence", argv)
            self.assertEqual(argv[argv.index("--model") + 1], "haiku")
            self.assertIn("word-test-", cwd, "each session starts in its own empty temp folder")
        answers = (self.out / "answers.md").read_text()
        self.assertLess(answers.index("## PLAN.md (run 1)"), answers.index("## Where it stands (run 1)"))
        self.assertIn("answer to: A file named `Where it stands`: what does it hold?", answers)
        self.assertTrue((self.out / "where-it-stands-run2.txt").exists())


if __name__ == "__main__":
    unittest.main()
