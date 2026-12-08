"""Tests for start-task's trust check.

    python3 -m unittest discover plugins/start-task/tests

Every test builds its folders and a made-up .claude.json in a scratch directory; nothing
reads or writes the real ~/.claude.json.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/start-task/scripts/check_trust.py"
sys.path.insert(0, str(SCRIPT.parent))
import check_trust  # noqa: E402

GIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


class CheckTrust(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(os.path.realpath(self.tmp.name))
        self.config = self.root / "claude.json"

    def tearDown(self):
        self.tmp.cleanup()

    def mk(self, rel):
        p = self.root / rel
        p.mkdir(parents=True, exist_ok=True)
        return p

    def trust(self, entries):
        """entries: {path: True/False}"""
        self.config.write_text(json.dumps(
            {"projects": {str(p): {"hasTrustDialogAccepted": v} for p, v in entries.items()}}))

    def run_script(self, folder):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(folder), "--config", str(self.config)],
                           capture_output=True, text=True)
        return r.returncode, r.stdout.strip()

    def git(self, cwd, *args):
        subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, env=GIT_ENV)

    def test_task_folder_under_a_trusted_home_folder(self):
        home = self.mk("Topic")
        task = self.mk("Topic/new-task")
        self.trust({home: True})
        self.assertEqual(self.run_script(task), (0, f"trusted: {home}"))

    def test_false_entry_on_the_folder_does_not_hide_a_trusted_parent(self):
        home = self.mk("Topic")
        task = self.mk("Topic/old-task")
        self.trust({home: True, task: False})
        self.assertEqual(self.run_script(task), (0, f"trusted: {home}"))

    def test_nothing_trusted_names_the_folder(self):
        task = self.mk("elsewhere/new-task")
        self.trust({self.mk("Topic"): True})
        self.assertEqual(self.run_script(task), (1, f"not trusted: {task}"))

    def test_repo_subfolder_uses_the_repo_root(self):
        repo = self.mk("Topic/repo")
        self.git(repo, "init", "-q")
        sub = self.mk("Topic/repo/docs")
        self.trust({repo: True})
        self.assertEqual(self.run_script(sub), (0, f"trusted: {repo}"))

    def test_repo_under_a_trusted_folder_is_not_covered(self):
        home = self.mk("Topic")
        repo = self.mk("Topic/repo")
        self.git(repo, "init", "-q")
        self.trust({home: True})
        self.assertEqual(self.run_script(repo), (1, f"not trusted: {repo}"))

    def test_worktree_uses_the_main_checkout_root(self):
        repo = self.mk("repo")
        self.git(repo, "init", "-q")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "first")
        wt = repo / ".claude/worktrees/task"
        self.git(repo, "worktree", "add", "-q", str(wt), "-b", "worktree-task")
        self.trust({repo: True})
        self.assertEqual(self.run_script(wt), (0, f"trusted: {repo}"))
        self.trust({wt: True})
        self.assertEqual(self.run_script(wt), (1, f"not trusted: {repo}"))

    def test_worktree_subfolder_uses_the_main_checkout_root(self):
        repo = self.mk("repo")
        self.git(repo, "init", "-q")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "first")
        wt = repo / ".claude/worktrees/task"
        self.git(repo, "worktree", "add", "-q", str(wt), "-b", "worktree-task")
        sub = wt / "docs"
        sub.mkdir()
        self.trust({repo: True})
        self.assertEqual(self.run_script(sub), (0, f"trusted: {repo}"))

    def test_missing_folder_is_unknown(self):
        self.trust({})
        code, out = self.run_script(self.root / "nope")
        self.assertEqual(code, 2)

    def test_symlinked_spelling_matches(self):
        real = self.mk("real/Topic")
        link = self.root / "link"
        link.symlink_to(self.root / "real")
        self.trust({real: True})
        self.assertEqual(self.run_script(link / "Topic")[0], 0)

    def test_unreadable_config_is_unknown_not_untrusted(self):
        task = self.mk("t")
        self.config.write_text("{not json")
        code, out = self.run_script(task)
        self.assertEqual(code, 2)
        self.assertIn("trust unknown", out)

    def test_never_writes_the_config(self):
        home = self.mk("Topic")
        self.trust({home: False})
        before = self.config.read_bytes()
        self.run_script(self.mk("Topic/t"))
        self.assertEqual(self.config.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
