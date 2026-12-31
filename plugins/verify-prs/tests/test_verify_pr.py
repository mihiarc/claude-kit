"""Tests for verify_pr.py. gh, claude, lsof and docker are stand-ins; git is real."""

import datetime
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts", "verify_pr.py")
URL = "https://github.com/someone/app/pull/7"

GH = """#!{python}
import json, os, subprocess, sys
home, words = os.environ["STUB"], sys.argv[1:]
if words[:2] == ["pr", "view"]:
    print(open(home + "/pull.json").read())
elif words[:2] == ["repo", "clone"]:
    subprocess.run(["git", "clone", "--quiet", home + "/origin", words[3]], check=True)
elif words[:2] == ["pr", "comment"]:
    open(home + "/comment.txt", "a").write(" ".join(words[2:5]) + "\\n" + sys.stdin.read())
else:
    sys.exit("unexpected gh " + " ".join(words))
"""

CLAUDE = """#!{python}
import json, os, subprocess, sys
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()
home = os.environ["STUB"]
json.dump({{
    "argv": sys.argv[1:], "status": git("status", "--porcelain"),
    "base": git("rev-parse", "--abbrev-ref", "origin/HEAD"), "head": git("rev-parse", "HEAD"),
    "changed": git("diff", "--name-only", "origin/HEAD..."), "push": git("remote", "get-url", "--push", "origin"),
    "own_skill": os.path.exists(".claude/skills/verify/SKILL.md"), "about": open(".git/pull-request.md").read(),
    "env": {{k: os.environ.get(k) for k in ("VERIFY_PRS_RUNNING", "COMPOSE_PROJECT_NAME", "GH_CONFIG_DIR", "GH_TOKEN")}},
    "cwd": os.getcwd(),
}}, open(home + "/seen.json", "w"))
if os.path.exists(home + "/slow"):
    import time
    time.sleep(60)
print(open(home + "/answer.json").read())
"""


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name
        os.makedirs(self.path("bin"))
        for name, source in (("gh", GH), ("claude", CLAUDE)):
            self.write(f"bin/{name}", source.format(python=sys.executable))
        for name in ("lsof", "docker"):
            self.write(f"bin/{name}", "#!/bin/sh\nexit 0\n")
        for name in os.listdir(self.path("bin")):
            os.chmod(self.path("bin", name), 0o755)
        self.origin()
        self.pull()
        self.answer("**Verdict:** PASS\n\nIt works.")

    def path(self, *parts):
        return os.path.join(self.home, *parts)

    def write(self, name, text):
        os.makedirs(os.path.dirname(self.path(name)), exist_ok=True)
        with open(self.path(name), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as f:
            return f.read()

    def git(self, *arguments):
        return subprocess.run(
            ["git", "-C", self.path("origin"), "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *arguments],
            check=True, capture_output=True, text=True).stdout.strip()

    def origin(self):
        """main, then dev one commit on, then a pull request into dev."""
        subprocess.run(["git", "init", "--quiet", "-b", "main", self.path("origin")], check=True)
        self.write("origin/app.txt", "one\n")
        self.write("origin/.claude/skills/verify/SKILL.md", "the repo's own\n")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "main")
        self.git("checkout", "--quiet", "-b", "dev")
        self.write("origin/dev.txt", "dev\n")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "dev")
        self.git("checkout", "--quiet", "--detach")
        self.write("origin/app.txt", "two\n")
        self.git("commit", "--quiet", "-am", "change")
        self.head = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/pull/7/head", self.head)
        self.git("checkout", "--quiet", "main")

    def pull(self, **changes):
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.write("pull.json", json.dumps({
            "number": 7, "title": "Say two", "body": "It says two.", "state": "OPEN",
            "createdAt": now, "baseRefName": "dev", "headRefOid": self.head, **changes}))

    def answer(self, result, **changes):
        self.write("answer.json", json.dumps({"result": result, "is_error": False, **changes}))

    def script(self, *arguments, event=None, **environment):
        return subprocess.run(
            [sys.executable, "-B", SCRIPT, *arguments], capture_output=True, text=True, timeout=60,
            input=json.dumps(event) if event else "",
            env={"PATH": self.path("bin") + ":" + os.environ["PATH"], "HOME": self.home, "STUB": self.home,
                 "CLAUDE_PLUGIN_DATA": self.path("data"), "CLAUDE_PLUGIN_OPTION_REPOS": "someone/app", **environment})

    def hook(self, command="gh pr create --fill", stdout=URL + "\n", **environment):
        return self.script("hook", event={"tool_name": "Bash", "tool_input": {"command": command},
                                          "tool_response": {"stdout": stdout, "stderr": ""}}, **environment)

    def commented(self):
        return os.path.exists(self.path("comment.txt"))


class Hook(Case):
    def test_a_pass_is_commented_and_wakes_nobody(self):
        done = self.hook()
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        text = self.read("comment.txt")
        self.assertIn("7 --repo someone/app", text)
        self.assertIn(f"**`/verify` on {self.head[:7]}: PASS**", text)
        self.assertIn("It works.", text)

    def test_a_fail_is_commented_and_wakes_the_session(self):
        self.answer("## Verification: x\n\n**Verdict:** FAIL\n\nIt says three.")
        done = self.hook()
        self.assertEqual(done.returncode, 2)
        self.assertIn(f"FAIL for {URL}", done.stderr)
        self.assertIn("It says three.", done.stderr)
        self.assertIn(": FAIL**", self.read("comment.txt"))

    def test_blocked_skip_and_a_broken_run_are_commented_and_wake_nobody(self):
        for result, broken, said in (("**Verdict:** BLOCKED\n", False, "BLOCKED"), ("**Verdict:** SKIP\n", False, "SKIP"),
                                     ("Not signed in", True, "no verdict"), ("Looks good", False, "no verdict")):
            with self.subTest(result):
                self.write("comment.txt", "")
                self.answer(result, is_error=broken)
                self.assertEqual(self.hook().returncode, 0)
                self.assertIn(f": {said}**", self.read("comment.txt"))

    def test_what_starts_no_run(self):
        for name, options in {
            "a repo not listed": {"CLAUDE_PLUGIN_OPTION_REPOS": "someone/other"},
            "no repo listed": {"CLAUDE_PLUGIN_OPTION_REPOS": ""},
            "inside a run": {"VERIFY_PRS_RUNNING": "1"},
            "another gh command": {"command": "gh pr view 7"},
            "no pull request in the output": {"stdout": "Aborted.\n"},
        }.items():
            with self.subTest(name):
                self.assertEqual(self.hook(**options).returncode, 0)
                self.assertFalse(self.commented())

    def test_an_old_or_closed_pull_request_is_left_alone(self):
        for changes in ({"createdAt": "2026-01-01T00:00:00Z"}, {"state": "MERGED"}):
            with self.subTest(changes):
                self.pull(**changes)
                self.assertEqual(self.hook().returncode, 0)
                self.assertFalse(self.commented())

    def test_ways_to_write_the_command_and_the_list(self):
        for command, repos in (("cd x && gh pr create -t a -b b", "Someone/App"), ("gh pr new --fill", "a/b, someone/app"),
                               ("gh -R someone/app pr create --fill", "a/b someone/app")):
            with self.subTest(command):
                self.write("comment.txt", "")
                self.hook(command, CLAUDE_PLUGIN_OPTION_REPOS=repos)
                self.assertIn("PASS", self.read("comment.txt"))

    def test_its_own_errors_never_exit_2(self):
        self.write("pull.json", "not json")
        self.assertEqual(self.hook().returncode, 1)
        self.assertIn("JSONDecodeError", self.read("data/log.txt"))
        self.assertEqual(self.script("hook").returncode, 1)
        self.assertEqual(self.script("run", "not a url").returncode, 1)


class Run(Case):
    def seen(self, **environment):
        done = self.script("run", URL, "--dry-run", **environment)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done, json.loads(self.read("seen.json"))

    def test_the_clone_is_the_pull_request_against_its_own_base(self):
        _, seen = self.seen()
        self.assertEqual((seen["head"], seen["base"], seen["changed"]), (self.head, "origin/dev", "app.txt"))
        self.assertEqual(seen["about"], "# Say two\n\nIt says two.\n")

    def test_the_official_verify_runs_even_if_the_repo_saved_its_own(self):
        _, seen = self.seen()
        self.assertTrue(seen["argv"][1].startswith("/verify "))
        self.assertFalse(seen["own_skill"])
        self.assertEqual(seen["status"], "")

    def test_the_run_cannot_push_or_use_gh(self):
        _, seen = self.seen(GH_TOKEN="secret")
        self.assertEqual(seen["push"], "no-pushing-from-a-verify-run")
        self.assertIsNone(seen["env"]["GH_TOKEN"])
        self.assertFalse(os.path.exists(seen["env"]["GH_CONFIG_DIR"]))
        self.assertEqual(seen["env"]["VERIFY_PRS_RUNNING"], "1")
        self.assertEqual(seen["env"]["COMPOSE_PROJECT_NAME"], "verify-someone-app-7")

    def test_a_dry_run_posts_nothing_and_the_clone_is_removed(self):
        done, seen = self.seen()
        self.assertIn("PASS", done.stdout)
        self.assertFalse(self.commented())
        self.assertFalse(os.path.exists(seen["cwd"]))

    def test_a_stopped_run_cleans_up_and_posts_nothing(self):
        for number in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(number):
                self.write("slow", "")
                environment = {"PATH": self.path("bin") + ":" + os.environ["PATH"], "HOME": self.home,
                               "STUB": self.home, "CLAUDE_PLUGIN_DATA": self.path("data")}
                process = subprocess.Popen([sys.executable, "-B", SCRIPT, "run", URL], env=environment)
                for _ in range(200):
                    if os.path.exists(self.path("seen.json")):
                        break
                    time.sleep(0.1)
                time.sleep(0.2)
                process.send_signal(number)
                self.assertEqual(process.wait(timeout=20), 1)
                clone = json.loads(self.read("seen.json"))["cwd"]
                self.assertFalse(os.path.exists(clone))
                self.assertFalse(self.commented())
                os.unlink(self.path("seen.json"))

    def test_a_long_report_fits_in_a_comment(self):
        self.answer("**Verdict:** PASS\n" + "x" * 100_000)
        self.script("run", URL)
        self.assertLess(len(self.read("comment.txt")), 65_536)


if __name__ == "__main__":
    unittest.main()
