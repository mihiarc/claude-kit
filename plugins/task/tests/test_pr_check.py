import json
import os
import subprocess
import tempfile
import unittest

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(PLUGIN, "hooks", "hooks.json")) as f:
    HOOK = json.load(f)["hooks"]["PreToolUse"][0]["hooks"][0]

GOOD = "Fix it.\n\nVerified by: ran the tests, 12 passed\n"
BAD = "Fix it.\n\nNot Verified by: anything\n"


class HookTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cwd = folder.name
        os.mkdir(os.path.join(self.cwd, "sub dir"))
        self.write("good.md", GOOD)
        self.write("bad.md", BAD)
        self.write("sub dir/inner.md", GOOD)

    def write(self, name, text):
        with open(os.path.join(self.cwd, name), "w") as f:
            f.write(text)

    def run_hook(self, stdin, plugin=PLUGIN, path=None):
        """Run the command in hooks.json the way Claude Code does."""
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=plugin, PYTHONDONTWRITEBYTECODE="1")
        if path is not None:
            env["PATH"] = path
        return subprocess.run(["/bin/sh", "-c", HOOK["command"]], input=stdin,
                              capture_output=True, text=True, env=env, cwd=self.cwd)

    def reason(self, command):
        event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": self.cwd}
        result = self.run_hook(json.dumps(event))
        self.assertEqual((result.returncode, result.stderr), (0, ""), command)
        if not result.stdout:
            return None
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        return decision["permissionDecisionReason"]

    def allowed(self, *commands):
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.reason(command))

    def refused(self, *commands, why="has no line"):
        for command in commands:
            with self.subTest(command=command):
                self.assertIn(why, self.reason(command) or "allowed")

    def test_refusal_says_how_to_fix_it(self):
        reason = self.reason('gh pr create --body "x"')
        for part in ("starts `Verified by:`", "what was run and what it showed", "`Verified by: none` and the reason"):
            self.assertIn(part, reason)

    def test_body(self):
        for flag in ("--body ", "--body=", "-b ", "-b", "-b=", "-db "):
            self.allowed(f'gh pr create -t T {flag}"{GOOD}"')
            self.refused(f'gh pr create -t T {flag}"{BAD}"')
        self.allowed(
            "gh pr create --body 'Verified by: none, only a comment changed'",
            "gh pr create --body $'Fix it.\\n\\nVerified by: tests'",
            "gh pr create \\\n  --title T \\\n  --body 'Verified by: tests'",
        )
        self.refused(
            'gh pr create --body ""',
            'gh pr create --body "x\\n\\nVerified by: that is not a new line in bash"',
            'gh pr create --body "verified by: wrong case"',
            'gh pr create --title "Verified by: x" --body y',
            "gh pr create --body x # \nVerified by: y",
        )

    def test_body_file(self):
        for flag in ("--body-file ", "--body-file=", "-F ", "-F"):
            self.allowed(f"gh pr create -t T {flag}good.md")
            self.refused(f"gh pr create -t T {flag}bad.md")
        self.allowed(
            f"gh pr create --body-file '{self.cwd}/good.md'",
            "cd 'sub dir' && gh pr create --body-file inner.md",
            "gh pr create --body-file - < good.md",
            "cat good.md | gh pr create --body-file -",
            'gh pr create --body "$(cat good.md)"',
            'gh pr create --body "$(< good.md)"',
        )
        self.refused(
            "gh pr create --body-file - < bad.md",
            "cat bad.md | gh pr create -F -",
            'gh pr create --body "$(cat bad.md)"',
        )

    def test_heredoc(self):
        forms = (
            "gh pr create -t T --body \"$(cat <<'EOF'\n{}EOF\n)\" --base main",
            "gh pr create -t T --body \"$(cat <<EOF\n{}EOF\n)\"",
            "gh pr create -t T --body-file - <<'EOF'\n{}EOF\n",
            "gh pr create -t T -F - <<-EOF && echo done\n{}\tEOF\n",
            "cat <<'EOF' | gh pr create -t T -F -\n{}EOF\n",
        )
        tricky = "It's \"quoted\" (and `ticked`, $(x), 1) it\n"
        for form in forms:
            self.allowed(form.format(GOOD), form.format(tricky + GOOD))
            self.refused(form.format(BAD), form.format(tricky + BAD))

    def test_file_written_in_the_same_command(self):
        for name in ("new.md", "bad.md"):
            self.allowed(
                f"cat > {name} <<'EOF'\n{GOOD}EOF\ngh pr create --body-file {name}",
                f"printf 'Fix it.\\n\\nVerified by: tests\\n' > {name} && gh pr create -F {name}",
                f"cat > {name} <<'EOF'\n{GOOD}EOF\ngh pr create --body \"$(cat {name})\"",
            )
        self.refused(
            f"cat > good.md <<'EOF'\n{BAD}EOF\ngh pr create --body-file good.md",
            "echo x > good.md; gh pr create --body \"$(cat good.md)\"",
            why="can't be read",
        )
        self.allowed("BODY='Verified by: tests'; gh pr create --body \"$BODY\"")

    def test_unreadable_body_is_refused_with_its_own_reason(self):
        self.refused(
            'gh pr create --body "$BODY"',
            'gh pr create --body "$(make-body)"',
            "gh pr create --body-file missing.md",
            "make-body | gh pr create --body-file -",
            'gh pr create "${ARGS[@]}"',
            why="can't be read",
        )

    def test_no_body(self):
        self.refused("gh pr create", "gh pr create --fill", "gh pr create --web", "gh pr new -t T")

    def test_wherever_the_command_stands(self):
        for form in (
            "git push && {}", "git push; {}", "git push\n{}", "({})", "{{ {}; }}", "! {}",
            "GH_TOKEN=x {}", "env GH_TOKEN=x {}", "timeout 60 {}", "/usr/local/bin/{}",
            "if {}; then echo ok; fi", "url=$({})", 'echo "made $({})"', "echo `{}`",
            "{} 2>&1 | tail -1", "{} > out.txt", "git status # it's fine\n{}",
        ):
            self.refused(form.format("gh pr create -b x"))
            self.allowed(form.format("gh pr create -b 'Verified by: tests'"))
        self.refused("gh pr -R o/r create -b x", "gh -R o/r pr create -b x", "gh pr create -R o/r -b x")
        self.refused("gh pr create -b 'Verified by: a' && gh pr create -b x")

    def test_lookalikes_are_left_alone(self):
        self.allowed(
            "echo gh pr create",
            "echo 'run: gh pr create --body x'",
            'git commit -m "explain gh pr create"',
            "grep -rn 'gh pr create' .",
            "# gh pr create --body x",
            "ls # then gh pr create",
            "cat > notes.md <<'EOF'\ngh pr create --body x\nEOF",
            'git commit -m "$(cat <<\'EOF\'\ngh pr create\nEOF\n)"',
            "gh pr create --help",
            "gh pr create --dry-run --body x",
            "gh pr view 1",
            "gh pr list --search create",
            "gh pr comment 1 --body 'gh pr create'",
            "gh issue create --body x",
            "gh repo create x",
            "mygh pr create",
            "ls",
            "",
        )

    def test_odd_shell_does_not_fail(self):
        self.allowed(
            "echo 'unclosed", 'echo "unclosed $(', "cat <<EOF\nno end", "echo `", "echo $((1 << 2))",
            "echo ${X:-y} $", "case x in a) ls ;; esac", "diff <(ls) <(ls -a)", "ls >", "echo \\",
            "ls &> /dev/null & wait", "cat <<A <<B\na\nA\nb\nB\nls",
        )

    def test_a_fault_never_blocks(self):
        # Exit code 2 is the one that blocks, and no JSON means no decision.
        command = json.dumps({"tool_input": {"command": "gh pr create"}})
        with tempfile.TemporaryDirectory() as broken:
            os.mkdir(os.path.join(broken, "hooks"))
            with open(os.path.join(broken, "hooks", "pr_check.py"), "w") as f:
                f.write("raise SystemExit(2)")
            for name, result in {
                "not JSON": self.run_hook("nonsense"),
                "no command": self.run_hook("{}"),
                "script missing": self.run_hook(command, plugin="/nonexistent"),
                "script broken": self.run_hook(command, plugin=broken),
                "no python3": self.run_hook(command, path="/nonexistent"),
            }.items():
                with self.subTest(name):
                    self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertEqual(HOOK["onFailure"], "continue")


if __name__ == "__main__":
    unittest.main()
