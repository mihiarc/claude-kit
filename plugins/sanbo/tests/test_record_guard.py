"""record_guard.py, the PreToolUse hook: Edit, Write, MultiEdit and NotebookEdit on the board, the
progress list, the parked list or the mail rules file are refused (exit 2, with the writer's command in the reason),
a Bash command that names one of them is refused unless it only reads it or runs the writer, and
everything else passes, including a malformed event."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GUARD = Path(__file__).resolve().parents[1] / "hooks/record_guard.py"


class Guard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp())
        (cls.dir / "board.md").write_text("# Board\n")
        (cls.dir / "elsewhere").mkdir()
        cls.env = {**os.environ, "COS_BOARD": str(cls.dir / "board.md"),
                   "COS_PARKED": str(cls.dir / "elsewhere" / "ideas.md")}
        for k in ("COS_PROJECTS", "COS_PROGRESS", "COS_CATCHUP", "COS_TRANSCRIPTS", "COS_MAIL_RULES", "COS_WORKLOG"):
            cls.env.pop(k, None)

    def run_guard(self, event, raw: str = "") -> "tuple[int, str]":
        p = subprocess.run([sys.executable, "-I", str(GUARD)], input=raw or json.dumps(event),
                           capture_output=True, text=True, env=self.env, timeout=20)
        return p.returncode, p.stderr

    def tool(self, name: str, path: str, cwd: str = "/") -> int:
        key = "notebook_path" if name == "NotebookEdit" else "file_path"
        return self.run_guard({"tool_name": name, "tool_input": {key: path}, "cwd": cwd})[0]

    def bash(self, command: str, cwd: str = "") -> int:
        return self.run_guard({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd or str(self.dir)})[0]

    def test_file_tools_on_the_record_are_refused(self):
        for name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            self.assertEqual(self.tool(name, str(self.dir / "board.md")), 2, name)
        self.assertEqual(self.tool("Write", str(self.dir / "progress.md")), 2)  # beside the board, not yet made
        self.assertEqual(self.tool("Edit", str(self.dir / "elsewhere" / "ideas.md")), 2)  # $COS_PARKED
        self.assertEqual(self.tool("Edit", "board.md", cwd=str(self.dir)), 2)  # a relative path
        self.assertEqual(self.tool("Edit", str(self.dir / "elsewhere" / ".." / "board.md")), 2)

    def test_the_reason_names_the_writer(self):
        code, err = self.run_guard({"tool_name": "Edit", "tool_input": {"file_path": str(self.dir / "board.md")}})
        self.assertEqual(code, 2)
        self.assertIn("projects.py write --help", err)

    def test_other_files_pass(self):
        for path in (self.dir / "notes.md", self.dir / "parked.md", self.dir / "elsewhere" / "board.md"):
            self.assertEqual(self.tool("Edit", str(path)), 0, path)

    def test_bash_that_writes_the_record_is_refused(self):
        for cmd in ("sed -i '' 's/a/b/' board.md", "sed -i.bak -e s/a/b/ board.md", "echo x >> board.md",
                    f"printf x > {self.dir}/board.md", "cp /tmp/x board.md", "mv board.md old.md",
                    "rm board.md", "tee -a progress.md < x", "python3 -c 'open(\"board.md\",\"w\")' board.md",
                    "cat x > $COS_BOARD", "awk '{print}' board.md > board.md", "cd /tmp && perl -pi -e s/a/b/ "
                    f"{self.dir}/board.md", "echo x 1>>board.md", "echo x >board.md"):
            self.assertEqual(self.bash(cmd), 2, cmd)

    def test_bash_that_hides_a_write_is_refused(self):
        """A second line, a `cd` first, a shell's -c string, a wrapper, a capitalised name, awk in place."""
        for cmd in (f"cat {self.dir}/board.md\nsed -i '' s/a/b/ {self.dir}/board.md",
                    "cat board.md \\\n  && sed -i '' s/a/b/ board.md",
                    f"cd {self.dir} && sed -i '' s/a/b/ board.md", f"cd /tmp; cd {self.dir}; rm board.md",
                    "bash -c \"sed -i '' s/a/b/ board.md\"", "sh -lc 'echo x >> board.md'", "eval rm board.md",
                    "env FOO=1 sed -i '' s/a/b/ board.md", "xargs -0 rm board.md", "rm BOARD.md",
                    "awk -i inplace '{print}' board.md"):
            self.assertEqual(self.bash(cmd), 2, cmd)

    def test_bash_that_reads_the_record_or_runs_the_writer_passes(self):
        for cmd in ("sed -n '3,9p' board.md", "grep -n '^- Session' board.md progress.md", "cat board.md | head",
                    "wc -l board.md", "cp board.md /tmp/copy.md", "diff board.md /tmp/copy.md",
                    "python3 -I /x/skills/sanbo/scripts/projects.py write --as sanbo park idea",
                    "COS_BOARD=board.md python3 -I /x/projects.py brief", "ls -la", "echo board.md",
                    "git status", "sed -i '' s/a/b/ notes.md", "awk '/x/' board.md", "open board.md",
                    "git diff --no-index /tmp/copy.md board.md", "jq . x.json board.md",
                    "cat \\\n  board.md", "cd /tmp && rm board.md", "bash -c 'cat board.md'",
                    "cat board.md\necho done"):
            self.assertEqual(self.bash(cmd), 0, cmd)

    def test_the_mail_rules_file_is_guarded_and_the_writer_passes(self):
        rules = str(self.dir / "mail-rules.md")
        for name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            self.assertEqual(self.tool(name, rules), 2, name)
        self.assertEqual(self.bash("sed -i '' s/a/b/ mail-rules.md"), 2)
        self.assertEqual(self.bash("echo x >> mail-rules.md"), 2)
        self.assertEqual(self.bash("cat mail-rules.md"), 0)
        self.assertEqual(self.bash("python3 -I /x/skills/sanbo/scripts/projects.py write --as hisho --word y "
                                   "rule 'label A' > mail-rules.md"), 2)
        self.assertEqual(self.bash("python3 -I /x/skills/sanbo/scripts/projects.py write --as hisho --word y "
                                   "rule 'label A' # mail-rules.md"), 0)

    def test_the_work_log_is_guarded_and_its_script_passes(self):
        log = str(self.dir / "work-log.md")
        for name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            self.assertEqual(self.tool(name, log), 2, name)
        self.assertEqual(self.tool("Edit", log + ".lock"), 2)
        code, err = self.run_guard({"tool_name": "Edit", "tool_input": {"file_path": log}})
        self.assertIn("worklog.py", err)
        self.assertIn(".work-log-backups", err)
        self.assertNotIn("projects.py", err)
        for cmd in ("sed -i '' s/a/b/ work-log.md", "echo x >> work-log.md", "rm work-log.md",
                    "cd /tmp && sed -i '' s/a/b/ " + log, "bash -c \"echo x > work-log.md\"",
                    "python3 -I /x/skills/shoki/scripts/worklog.py merge x > work-log.md"):
            self.assertEqual(self.bash(cmd), 2, cmd)
        for cmd in ("cat work-log.md", "grep -n 'Week of' work-log.md", "sed -n '1,9p' work-log.md",
                    "python3 -I /x/skills/shoki/scripts/worklog.py confirm --week 2026-12-14 --word ok",
                    "cp work-log.md /tmp/copy.md"):
            self.assertEqual(self.bash(cmd), 0, cmd)
        # a command that runs worklog.py and also names the log passes only as reading or as the script's own arguments
        self.assertEqual(self.bash("python3 -I /x/skills/shoki/scripts/worklog.py view --out work-log.md"), 0)
        self.assertEqual(self.bash("python3 -I /x/skills/shoki/scripts/worklog.py merge sweep.md; rm work-log.md"), 2)
        # projects.py is not the work log's writer
        self.assertEqual(self.bash("python3 -I /x/skills/sanbo/scripts/projects.py brief work-log.md"), 2)
        # each file is guarded by its own writer's name
        self.assertEqual(self.bash("python3 -I /x/skills/shoki/scripts/worklog.py praise a b c > board.md"), 2)

    def test_the_work_log_follows_cos_worklog(self):
        env = self.env
        try:
            type(self).env = {**env, "COS_WORKLOG": str(self.dir / "elsewhere" / "log.md")}
            self.assertEqual(self.tool("Edit", str(self.dir / "elsewhere" / "log.md")), 2)
            self.assertEqual(self.tool("Edit", str(self.dir / "work-log.md")), 0)
        finally:
            type(self).env = env

    def test_other_tools_and_bad_events_pass(self):
        self.assertEqual(self.run_guard({"tool_name": "Read", "tool_input": {"file_path": str(self.dir / "board.md")}})[0], 0)
        self.assertEqual(self.run_guard(None, raw="not json")[0], 0)
        self.assertEqual(self.run_guard({"tool_name": "Bash", "tool_input": {"command": "echo 'unclosed"}})[0], 0)


if __name__ == "__main__":
    unittest.main()
