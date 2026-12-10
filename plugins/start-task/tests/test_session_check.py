import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest

HOOK = os.path.join(os.path.dirname(__file__), "..", "hooks", "session_check.py")
sys.path.insert(0, os.path.dirname(HOOK))
import session_check as hook  # noqa: E402

NOW = 1_800_000_000_000
D = hook.DAY_MS


def s(id_, name, kind="background", state="done", age=30, cwd=None, sid=None):
    row = {"id": id_, "name": name, "kind": kind, "startedAt": NOW - age * D,
           "cwd": cwd or f"/w/{id_}", "sessionId": sid or f"sid-{id_}"}
    if state:
        row["state"] = state
    return row


class TestSameName(unittest.TestCase):
    def test_finds_live_and_leftover_holders(self):
        rows = [s("a", "repo--task", kind="interactive", state=None, sid="me"),
                s("b", "repo--task", kind="interactive", state=None),
                s("c", "repo--task", state="stopped"), s("d", "other")]
        name, twins = hook.same_name(rows, "me", "")
        self.assertEqual(name, "repo--task")
        self.assertEqual([x["id"] for x in twins], ["b", "c"])

    def test_alone_or_unnamed_is_quiet(self):
        rows = [s("a", "one", sid="me"), s("b", "two")]
        self.assertEqual(hook.same_name(rows, "me", "")[1], [])
        self.assertEqual(hook.same_name([s("b", "two")], "me", "")[1], [])

    def test_falls_back_to_the_hook_title_when_not_listed(self):
        self.assertEqual([x["id"] for x in hook.same_name([s("b", "two")], "me", "two")[1]], ["b"])


class TestRemovable(unittest.TestCase):
    def test_only_old_finished_background_sessions(self):
        rows = [s("old", "a"), s("new", "b", age=3), s("stopped", "c", state="stopped"),
                s("blocked", "d", state="blocked"), s("live", "e", kind="interactive", state=None),
                s("me", "f", sid="me")]
        self.assertEqual([x["id"] for x in hook.removable(rows, "me", NOW, 14)], ["old"])

    def test_shared_folder_with_a_staying_session_is_left(self):
        rows = [s("old", "a", cwd="/w/x"), s("live", "a2", kind="interactive", state=None, cwd="/w/x"),
                s("old2", "b", cwd="/w/y"), s("stopped", "b2", state="stopped", cwd="/w/y"),
                s("old3", "c", cwd="/w/z"), s("old4", "c2", age=40, cwd="/w/z")]
        self.assertEqual([x["id"] for x in hook.removable(rows, "me", NOW, 14)], ["old4", "old3"])

    def test_starting_folder_and_nested_folders_are_left(self):
        rows = [s("own", "a", cwd="/w/mine"), s("inside", "b", cwd="/w/mine/sub"), s("above", "c", cwd="/w"),
                s("near", "d", cwd="/w/mine2"),
                s("p", "e", cwd="/r/.claude/worktrees/t"), s("live", "f", kind="interactive", state=None, cwd="/r")]
        # removed: a worktree under a live session's repo, and a folder inside the starting one;
        # kept: the starting folder itself and the folder above it
        self.assertEqual(sorted(x["id"] for x in hook.removable(rows, "me", NOW, 14, own_cwd="/w/mine")),
                         ["inside", "near", "p"])

    def test_folder_with_a_progress_record_is_left(self):
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("open", "notes\n## Progress\nWhy: x\n"), ("closed", "notes only\n")):
                os.mkdir(os.path.join(d, name))
                with open(os.path.join(d, name, "CLAUDE.local.md"), "w") as f:
                    f.write(text)
            rows = [s("a", "a", cwd=os.path.join(d, "open")), s("b", "b", cwd=os.path.join(d, "closed"))]
            self.assertEqual([x["id"] for x in hook.removable(rows, "me", NOW, 14)], ["b"])

    def test_idle_time_comes_from_the_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "projects", "p"))
            f = os.path.join(d, "projects", "p", "sid-busy.jsonl")
            open(f, "w").close()
            os.utime(f, ((NOW - 2 * D) / 1000,) * 2)
            old = os.environ.get("CLAUDE_CONFIG_DIR")
            os.environ["CLAUDE_CONFIG_DIR"] = d
            try:
                rows = [s("busy", "a", age=40), s("quiet", "b", age=40)]
                self.assertEqual([x["id"] for x in hook.removable(rows, "me", NOW, 14)], ["quiet"])
            finally:
                os.environ.pop("CLAUDE_CONFIG_DIR") if old is None else os.environ.__setitem__("CLAUDE_CONFIG_DIR", old)

    def test_recently_refused_ids_are_skipped(self):
        rows = [s("a", "a"), s("b", "b")]
        self.assertEqual([x["id"] for x in hook.removable(rows, "me", NOW, 14, skip_ids={"a": NOW})], ["b"])

    def test_rows_missing_fields_are_skipped(self):
        rows = [{"kind": "background", "state": "done"}, {"id": "x", "kind": "background", "state": "done"},
                {"id": "y", "kind": "background", "state": "done", "startedAt": 0}]
        self.assertEqual(hook.removable(rows, "me", NOW, 14), [])


class TestTidy(unittest.TestCase):
    def test_counts_removed_and_refused_and_stops_at_the_budget(self):
        calls = []

        def run(argv, **kw):
            calls.append(argv)
            return subprocess.CompletedProcess(argv, 1 if argv[-1] == "bad" else 0, "", "")
        ticks = iter([0, 0, 1, 2, 99])
        removed, refused, left = hook.tidy([s("ok", "a"), s("bad", "b"), s("ok2", "c"), s("late", "d")],
                                           run=run, clock=lambda: next(ticks), budget=4)
        self.assertEqual(([x["id"] for x in removed], [x["id"] for x in refused], left), (["ok", "ok2"], ["bad"], 1))
        self.assertTrue(all(c[:2] == ["claude", "rm"] and len(c) == 3 for c in calls), calls)


class TestEndToEnd(unittest.TestCase):
    """Runs the hook as a process against a fake `claude` that logs every call."""

    def run_hook(self, rows, env=None, title="mine", runs=1):
        with tempfile.TemporaryDirectory() as d:
            env = dict({"CLAUDE_CONFIG_DIR": os.path.join(d, "config")}, **(env or {}))
            fake, log = os.path.join(d, "claude"), os.path.join(d, "log")
            with open(os.path.join(d, "rows.json"), "w") as f:
                json.dump(rows, f)
            with open(fake, "w") as f:
                f.write("#!/bin/sh\necho \"$@\" >> '%s'\n"
                        "if [ \"$1\" = agents ]; then cat '%s/rows.json'; exit 0; fi\n"
                        "if [ \"$1\" = rm ] && [ \"$2\" = refuse ]; then exit 1; fi\nexit 0\n" % (log, d))
            os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
            e = dict(os.environ, PATH=d + os.pathsep + os.environ["PATH"], **(env or {}))
            for _ in range(runs):
                p = subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(
                    {"session_id": "me", "session_title": title, "hook_event_name": "SessionStart", "cwd": d}),
                    capture_output=True, text=True, env=e, timeout=30)
            calls = []
            if os.path.exists(log):
                with open(log) as f:
                    calls = f.read().splitlines()
        return p, calls

    def rows(self):
        now = time.time() * 1000
        mk = lambda id_, name, state, age, **k: dict(s(id_, name, state=state, **k), startedAt=now - age * D)
        return [dict(mk("me1", "mine", None, 0, kind="interactive"), sessionId="me"),
                mk("twin", "mine", "stopped", 20), mk("gone", "a", "done", 30), mk("refuse", "b", "done", 25),
                mk("fresh", "c", "done", 2), mk("blk", "d", "blocked", 30)]

    def test_warns_removes_and_reports(self):
        p, calls = self.run_hook(self.rows())
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)
        msg = out["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(out["systemMessage"], msg)
        self.assertIn('1 other session(s) hold the name "mine"', msg)
        self.assertIn("removed 1 finished background session(s)", msg)
        self.assertIn("did not remove 1 (b)", msg)
        self.assertIn("2 stopped or blocked", msg)
        self.assertEqual([c for c in calls if c.startswith("rm")], ["rm gone", "rm refuse"])

    def test_a_refusal_is_not_retried_and_a_removed_twin_is_not_reported(self):
        rows = self.rows()
        rows[1]["state"] = "done"   # the twin is old and finished, so it is removed
        p, calls = self.run_hook(rows, runs=2)
        self.assertEqual([c for c in calls if c.startswith("rm")], ["rm gone", "rm refuse", "rm twin", "rm gone", "rm twin"])
        self.assertNotIn("hold the name", p.stdout)
        self.assertNotIn("did not remove", p.stdout)

    def test_malformed_list_and_missing_claude_are_quiet(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, "-I", HOOK], input="{not json", capture_output=True, text=True,
                               env={"PATH": d, "HOME": d}, timeout=30)
        self.assertEqual((p.returncode, p.stdout), (0, ""))

    def test_off_switch_keeps_the_name_check(self):
        p, calls = self.run_hook(self.rows(), env={"KIT_SESSION_TIDY": "off"})
        self.assertIn("hold the name", p.stdout)
        self.assertNotIn("tidy-up", p.stdout)
        self.assertEqual([c for c in calls if c.startswith("rm")], [])

    def test_days_setting(self):
        p, calls = self.run_hook(self.rows(), env={"KIT_SESSION_TIDY_DAYS": "28"})
        self.assertEqual([c for c in calls if c.startswith("rm")], ["rm gone"])

    def test_quiet_when_nothing_to_say(self):
        now = time.time() * 1000
        rows = [dict(s("me1", "mine", kind="interactive", state=None, sid="me"), startedAt=now),
                dict(s("blk", "d", state="stopped"), startedAt=now - 30 * D)]
        p, calls = self.run_hook(rows)
        self.assertEqual((p.returncode, p.stdout), (0, ""))

    def test_broken_list_is_quiet(self):
        p, _ = self.run_hook("not a list")
        self.assertEqual((p.returncode, p.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
