import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(__file__), "..", "hooks", "pr_verified_by.py")
sys.path.insert(0, os.path.dirname(HOOK))
import pr_verified_by as hook  # noqa: E402

GOOD = "Adds a thing.\n\nVerified by: unit tests, 12 passed"


class TestCheck(unittest.TestCase):
    def test_other_commands_pass(self):
        for c in ("ls", "gh pr view 3", "gh issue create --title x --body y", "gh pr list",
                  "echo gh pr create", "git commit -m 'gh pr create later'"):
            self.assertIsNone(hook.check(c, "/tmp"), c)

    def test_body_with_line_passes(self):
        for c in (f"gh pr create --title t --body {shlex.quote(GOOD)}",
                  f"gh pr create -t t -b {shlex.quote(GOOD)}",
                  f"cd repo && gh pr create --title t --body={shlex.quote(GOOD)} | tail -1",
                  f"gh -R o/r pr create --title t --body {shlex.quote(GOOD)}",
                  "gh pr create --title t --body 'x\n\nVerified by: none, docs only'"):
            self.assertIsNone(hook.check(c, "/tmp"), c)

    def test_heredoc_body_passes(self):
        c = "gh pr create --title t --body \"$(cat <<'EOF'\nText; more && text | here.\n\nVerified by: ran it\nEOF\n)\""
        self.assertIsNone(hook.check(c, "/tmp"))

    def test_body_without_line_refused(self):
        for c in ("gh pr create --title t --body 'no line here'",
                  "git push && gh pr create -t t -b 'Verified by is mentioned mid-sentence'",
                  "gh pr create --title t --body 'Verified by:'",
                  "FOO=1 gh pr create --title 'Verified by: x' --body 'nothing'"):
            self.assertIn("no `Verified by:` line", hook.check(c, "/tmp") or "", c)

    def test_unreadable_body_refused(self):
        for c in ("gh pr create --fill", "gh pr create --web", "gh pr create --title t",
                  "gh pr create --title t --body-file -",
                  "gh pr create --title t --body-file /nonexistent/body.md"):
            self.assertIn("refused because", hook.check(c, "/tmp") or "", c)

    def test_body_file(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "good.md"), "w") as f:
                f.write(GOOD)
            with open(os.path.join(d, "bad.md"), "w") as f:
                f.write("no line")
            self.assertIsNone(hook.check("gh pr create -t t --body-file good.md", d))
            self.assertIsNone(hook.check(f"gh pr create -t t -F {d}/good.md", "/tmp"))
            self.assertIn("no `Verified by:`", hook.check("gh pr create -t t -F bad.md", d))

    def test_runtime_body_passes(self):
        for c in ('gh pr create --title t --body "$(cat body.md)"', 'gh pr create -t t -b "$BODY"',
                  'gh pr create -t t --body "`cat b.md`"'):
            self.assertIsNone(hook.check(c, "/tmp"), c)

    def test_bold_or_bulleted_line_passes(self):
        for body in ("x\n\n**Verified by:** tests", "x\n- Verified by: tests", "x\n* **Verified by**: no"):
            r = hook.check(f"gh pr create -t t --body {shlex.quote(body)}", "/tmp")
            (self.assertIsNotNone if body.endswith(": no") else self.assertIsNone)(r, body)

    def test_newline_and_wrappers_are_seen(self):
        for c in ("git push\ngh pr create --title t --body x", "(gh pr create --title t --body x)",
                  "if true; then gh pr create -t t -b x; fi", "time gh pr create -t t -b x",
                  "git push &&\n  gh pr create -t t -b x"):
            self.assertIsNotNone(hook.check(c, "/tmp"), c)

    def test_body_file_after_cd(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "good.md"), "w") as f:
                f.write(GOOD)
            self.assertIsNone(hook.check(f"cd {d} && gh pr create -t t --body-file good.md", "/tmp"))

    def test_unparsable_command_passes(self):
        self.assertIsNone(hook.check("gh pr create --body 'unclosed", "/tmp"))


class TestHook(unittest.TestCase):
    def run_hook(self, event):
        return subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(event),
                              capture_output=True, text=True, timeout=10)

    def test_deny_output(self):
        r = self.run_hook({"tool_name": "Bash", "cwd": "/tmp",
                           "tool_input": {"command": "gh pr create --title t --body x"}})
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertEqual(out["hookEventName"], "PreToolUse")

    def test_silent_when_passing(self):
        for event in ({"tool_name": "Bash", "tool_input": {"command": "ls"}},
                      {"tool_name": "Read", "tool_input": {"file_path": "x"}}, {}):
            r = self.run_hook(event)
            self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_bad_input(self):
        for raw in ("not json", "null", "[]", '"s"', '{"tool_name":"Bash","tool_input":"x"}',
                    '{"tool_name":"Bash","tool_input":{"command":5}}',
                    '{"tool_name":"Bash","tool_input":{"command":["gh","pr","create"]}}',
                    '{"tool_name":"Bash","cwd":5,"tool_input":{"command":"gh pr create -F b.md"}}'):
            r = subprocess.run([sys.executable, "-I", HOOK], input=raw,
                               capture_output=True, text=True, timeout=10)
            self.assertEqual((r.returncode, r.stderr), (0, ""), raw)


if __name__ == "__main__":
    unittest.main()
