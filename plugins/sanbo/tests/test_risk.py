"""The four quadrants: tags on Due and Owed to lines (how hard, who set it, the user's priority),
working days left, the windows in $COS_RISK_WINDOW, each quadrant's cell, the order within a part,
and the writer's rule that a priority is the user's own word."""
import contextlib
import io
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[0] / "skills/sanbo/scripts"
os.environ["COS_BOARD"] = os.path.join(tempfile.mkdtemp(), "board.md")
for _k in ("COS_PROJECTS", "COS_PROGRESS", "COS_PARKED", "COS_CATCHUP", "COS_TRANSCRIPTS", "COS_MAIL_RULES", "COS_RISK_WINDOW"):
    os.environ.pop(_k, None)
os.environ["TZ"] = "UTC"
time.tzset()
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(HERE))
import projects  # noqa: E402
import test_writer as tw  # noqa: E402

import datetime as dt  # noqa: E402

D = dt.date


def first(text: str, kind: str) -> dict:
    return projects.items(projects.parse(text)["topics"], kind)[0][1]


def board(*lines: str) -> str:
    return "# Board\n\n## Example topic\n- Serves: goal (project)\n" + "\n".join(lines) + "\n"


class Tags(unittest.TestCase):
    def test_all_three_tokens(self):
        i = first(board("- Due 2026-12-22 (firm · Dana · high): the review comments"), "Due")
        self.assertEqual((i["hard"], i["setter"], i["priority"]), ("firm", "Dana", "high"))
        self.assertEqual(i["date"], D(2026, 12, 22))
        self.assertEqual(i["text"], "the review comments")

    def test_partial_tags_and_spacing(self):
        i = first(board("- Due 2026-12-22 (soft·you): x"), "Due")
        self.assertEqual((i["hard"], i["setter"], i["priority"]), ("soft", "you", None))
        i = first(board("- Due 2026-12-22 (low): x"), "Due")
        self.assertEqual((i["hard"], i["setter"], i["priority"]), (None, "", "low"))
        o = first(board("- Owed to Robin Ames (firm): answer the plot-ID question"), "Owed to")
        self.assertEqual((o["who"], o["hard"], o["priority"]), ("Robin Ames", "firm", None))

    def test_a_plain_parenthetical_is_not_a_tag_group(self):
        for extra in ("(check 2026-12-30)", "(Dana, Robin)"):
            i = first(board(f"- Due 2026-12-22 {extra}: x"), "Due")
            self.assertEqual((i["hard"], i["setter"], i["priority"]), (None, "", None), extra)
            self.assertEqual(i["date"], D(2026, 12, 22))
        y = first(board("- You (overhead since 2026-12-01): chore"), "You")
        self.assertTrue(y["overhead"])
        c = first(board("- Due 2026-12-22 (closed 2026-12-01): x"), "Due")
        self.assertEqual(c["hard"], None)
        self.assertEqual(c["date"], D(2026, 12, 22))

    def test_cal_marker_is_kept_with_a_tag(self):
        i = first(board("- Due 2026-12-23 (hard · you · low): the report [cal]"), "Due")
        self.assertTrue(i["cal"])
        self.assertEqual((i["hard"], i["setter"], i["priority"]), ("hard", "you", "low"))
        self.assertEqual(i["text"], "the report")

    def test_doubled_words_are_unreadable(self):
        for bad in ("- Due 2026-12-22 (hard · soft): x", "- Due 2026-12-22 (high · low): x",
                    "- Owed to Sam (firm · hard): x"):
            data = projects.parse(board(bad))
            self.assertEqual([n for n, _ in data["unread"]], [5], bad)
        brief = projects.brief(Path("b.md"), board("- Due 2026-12-22 (hard · soft): x"), D(2026, 12, 8), None)
        self.assertIn("Lines this script can't read", brief)

    def test_an_untagged_line_reads_as_before(self):
        i = first(board("- Due 2026-12-22: x"), "Due")
        self.assertEqual((i["hard"], i["setter"], i["priority"], i["date"]), (None, "", None, D(2026, 12, 22)))
        self.assertEqual(first(board("- Owed to Sam: x"), "Owed to")["who"], "Sam")


def unread_lines(*lines):
    return [n for n, _ in projects.parse(board(*lines))["unread"]]


class TagGroups(unittest.TestCase):
    def test_malformed_groups_are_unreadable_and_untagged(self):
        for bad in ("(firm, Dana, high)", "(soft; high)", "(firm/high)", "(firm) (high)", "(firm · Dana) (low)",
                    "(Dana) (firm)"):
            self.assertEqual(unread_lines(f"- Due 2026-12-22 {bad}: x"), [5], bad)
            i = first(board(f"- Due 2026-12-22 {bad}: x"), "Due")
            self.assertEqual(i["date"], D(2026, 12, 22))
        self.assertEqual(unread_lines("- Owed to Sam (firm, high): x"), [5])
        self.assertEqual(unread_lines("- Owed to Sam (firm) (high): x"), [5])
        i = first(board("- Due 2026-12-22 (firm, Dana, high): x"), "Due")
        self.assertEqual((i["hard"], i["priority"]), (None, None))

    def test_a_clean_group_is_readable(self):
        self.assertEqual(unread_lines("- Due 2026-12-22 (firm · Dana · high): x", "- Owed to Sam (soft): y"), [])

    def test_setter_only_groups(self):
        for g in ("you", "guessed", "Dana", "Dana Ames"):
            i = first(board(f"- Due 2026-12-22 ({g}): x"), "Due")
            self.assertEqual((i["hard"], i["setter"], i["priority"]), (None, g, None), g)
            self.assertEqual((i["date"], i["text"]), (D(2026, 12, 22), "x"))
            self.assertEqual(unread_lines(f"- Due 2026-12-22 ({g}): x"), [])
        i = first(board("- Due 2026-12-22 (overhead since 2026-12-01): x"), "Due")
        self.assertEqual(i["setter"], "")
        self.assertEqual(unread_lines("- Due 2026-12-22 (closed 2026-12-01): x", "- Due 2026-12-22 (check 2026-12-30): y"), [])
        self.assertEqual(unread_lines("- Due 2026-12-22 (Dana) (check 2026-12-30): x"), [])

    def test_a_date_or_a_mark_is_never_the_setter(self):
        for bad in ("(firm · 2026-12-20)", "(2026-12-20)", "(firm · overhead)", "(firm · closed 2026-12-01)",
                    "(soft · check 2026-12-30)"):
            self.assertEqual(unread_lines(f"- Due 2026-12-22 {bad}: x"), [5], bad)
            i = first(board(f"- Due 2026-12-22 {bad}: x"), "Due")
            self.assertEqual(i["setter"], "", bad)
        i = first(board("- Due (firm · 2026-12-20): x"), "Due")
        self.assertEqual(i["date"], D(2026, 12, 20))
        self.assertEqual(unread_lines("- Due (firm · 2026-12-20): x"), [5])
        self.assertEqual(unread_lines("- Owed to Sam (firm · Dana): x"), [5])


class WorkingDays(unittest.TestCase):
    def test_counting_across_a_weekend(self):
        wd = projects.workdays
        self.assertEqual(wd(D(2026, 12, 18), D(2026, 12, 18)), 0)  # Friday, due today
        self.assertEqual(wd(D(2026, 12, 17), D(2026, 12, 18)), 1)  # Thursday, due Friday
        self.assertEqual(wd(D(2026, 12, 18), D(2026, 12, 21)), 1)  # Friday, due Monday
        self.assertEqual(wd(D(2026, 12, 18), D(2026, 12, 19)), 0)  # Friday, due Saturday
        self.assertEqual(wd(D(2026, 12, 18), D(2026, 12, 25)), 5)
        self.assertEqual(wd(D(2026, 12, 21), D(2027, 1, 4)), 10)
        self.assertEqual(wd(D(2026, 12, 18), D(2026, 12, 1)), 0)

    def test_windows_from_the_environment(self):
        os.environ.pop("COS_RISK_WINDOW", None)
        self.assertEqual(projects.risk_window(), {"hard": 5, "firm": 3})
        os.environ["COS_RISK_WINDOW"] = "hard=8,firm=1,bogus=x"
        try:
            self.assertEqual(projects.risk_window(), {"hard": 8, "firm": 1})
        finally:
            os.environ.pop("COS_RISK_WINDOW")

    def test_both_spellings(self):
        for v in ("hard=7,firm=2", "hard 7, firm 2", "hard=7 firm=2", "HARD 7 FIRM 2", " hard = 7 , firm = 2 "):
            os.environ["COS_RISK_WINDOW"] = v
            try:
                notes = []
                self.assertEqual(projects.risk_window(notes), {"hard": 7, "firm": 2}, v)
                self.assertEqual(notes, [], v)
            finally:
                os.environ.pop("COS_RISK_WINDOW")

    def test_bad_values_keep_the_default_and_warn(self):
        for v, bad in (("hard=0", "0"), ("hard=-2", "-2"), ("hard=2.5", "2.5"), ("hard=soon", "soon")):
            os.environ["COS_RISK_WINDOW"] = v + ",firm=2"
            try:
                notes = []
                self.assertEqual(projects.risk_window(notes), {"hard": 5, "firm": 2}, v)
                self.assertEqual(notes, [f'- Note: COS_RISK_WINDOW "{bad}" not read for hard; using 5.'])
            finally:
                os.environ.pop("COS_RISK_WINDOW")
        os.environ["COS_RISK_WINDOW"] = "soft=4"
        try:
            notes = []
            self.assertEqual(projects.risk_window(notes), {"hard": 5, "firm": 3})
            self.assertEqual(len(notes), 1)
            self.assertIn("not read for soft", notes[0])
        finally:
            os.environ.pop("COS_RISK_WINDOW")


TODAY = D(2026, 12, 9)  # a Wednesday


def risk(*lines: str) -> dict:
    """at_risk's output as {title: [rows]}."""
    out, cur = {}, None
    for r in projects.at_risk(projects.parse(board(*lines))["topics"], TODAY):
        if r.startswith("\n## "):
            cur = r[4:]
            out[cur] = []
        else:
            out[cur].append(r)
    return out


def part(res: dict, start: str) -> list:
    return next(v for k, v in res.items() if k.startswith(start))


class Quadrants(unittest.TestCase):
    def setUp(self):
        os.environ.pop("COS_RISK_WINDOW", None)

    def test_every_part_prints_none_when_empty(self):
        res = risk()
        self.assertEqual(len(res), 6)
        self.assertTrue(all(v == ["- None."] for v in res.values()))

    def test_urgent_cells_and_the_hard_firm_windows(self):
        res = risk("- Due 2026-12-14 (hard · Dana): a",   # 3 working days: hard window 5
                   "- Due 2026-12-14 (firm · you · high): b",   # 3: firm window 3
                   "- Due 2026-12-15 (firm · you · low): c",    # 4: outside the firm window
                   "- Due 2026-12-15 (hard · you · low): d",    # 4: inside the hard window
                   "- Due 2026-12-08 (firm · you): e")          # past due
        self.assertEqual(len(part(res, "Urgent and important")), 3)
        self.assertEqual([r.split(": ")[1][0] for r in part(res, "Urgent and important")], ["b", "e", "a"])
        self.assertEqual([r.split(": ")[1][0] for r in part(res, "Urgent, not important")], ["d"])
        self.assertEqual([r.split(": ")[1][0] for r in part(res, "Not urgent, not important")], ["c"])

    def test_heading_names_the_windows_and_a_bad_value_warns_under_it(self):
        out = projects.at_risk(projects.parse(board())["topics"], TODAY)
        self.assertEqual(out[0], "\n## Urgent and important (reaches the user; windows: hard 5, firm 3 working days)")
        self.assertEqual(out[1], "- None.")
        os.environ["COS_RISK_WINDOW"] = "hard=2,firm=x"
        try:
            out = projects.at_risk(projects.parse(board("- Due 2026-12-09 (firm): a"))["topics"], TODAY)
        finally:
            os.environ.pop("COS_RISK_WINDOW")
        self.assertEqual(out[0], "\n## Urgent and important (reaches the user; windows: hard 2, firm 3 working days)")
        self.assertEqual(out[1], '- Note: COS_RISK_WINDOW "x" not read for firm; using 3.')
        self.assertTrue(out[2].startswith("- Example topic"))

    def test_untagged_heading(self):
        self.assertIn("\n## Untagged (propose how hard and, for a Due line, who set it; never a priority)",
                      projects.at_risk(projects.parse(board())["topics"], TODAY))

    def test_the_bracket_says_when_high_lifts_to_firm(self):
        res = risk("- Due 2026-12-10 (soft · you · high): a", "- Owed to Sam (soft · high): b", "- Owed to Pat: c [x]",
                   "- Owed to Kit (high): d", "- Due 2026-12-10 (firm · you · high): e")
        rows = "\n".join(part(res, "Urgent and important"))
        self.assertIn("[soft, counted as firm (high), you, high]: a", rows)
        self.assertIn("Owed to Sam [soft, counted as firm (high), high]: b", rows)
        self.assertIn("Owed to Kit [soft, untagged, counted as firm (high), high]: d", rows)
        self.assertIn("[firm, you, high]: e", rows)
        self.assertNotIn("counted", "\n".join(part(res, "Untagged")).split("Pat")[1])

    def test_a_weekend_date_is_this_weekend(self):
        # TODAY is a Wednesday; check from a Friday
        rows = projects.at_risk(projects.parse(board("- Due 2026-12-19 (hard): a", "- Due 2026-12-20 (hard): b"))["topics"],
                                D(2026, 12, 18))
        got = "\n".join(rows)
        self.assertIn("(this weekend)", got)
        self.assertNotIn("0 working days", got)

    def test_important_not_urgent(self):
        res = risk("- Due 2026-12-30 (hard · you · high): far")
        self.assertEqual(len(part(res, "Important, not urgent")), 1)
        self.assertEqual(part(res, "Urgent and important"), ["- None."])

    def test_unmarked_and_not_urgent_is_in_no_quadrant(self):
        res = risk("- Due 2026-12-30 (hard · you): far")
        for k in ("Urgent and", "Urgent, not", "Important", "Not urgent"):
            self.assertEqual(part(res, k), ["- None."], k)

    def test_soft_due_is_never_urgent_and_passed_is_asked_about(self):
        res = risk("- Due 2026-12-10 (soft · you): near", "- Due 2026-12-08 (soft · you · low): passed",
                   "- Due 2026-12-10 (soft · you · high): lifted")
        self.assertEqual([r.split(": ")[1][0] for r in part(res, "Soft dates passed")], ["p"])
        self.assertEqual([r.split(": ")[1][0] for r in part(res, "Urgent and important")], ["l"])
        self.assertEqual(part(res, "Urgent, not important"), ["- None."])

    def test_high_lifts_a_soft_due_to_firm_with_its_window(self):
        far = risk("- Due 2026-12-17 (soft · you · high): x")  # 6 working days: outside firm 3
        self.assertEqual(len(part(far, "Important, not urgent")), 1)
        past = risk("- Due 2026-12-08 (soft · you · high): x")
        self.assertEqual(len(part(past, "Urgent and important")), 1)
        self.assertEqual(part(past, "Soft dates passed"), ["- None."])

    def test_untagged_due_counts_as_firm_and_is_listed_untagged(self):
        res = risk("- Due 2026-12-11: soon", "- Due 2026-12-30: far", "- Due 2026-12-12 (firm): tagged")
        self.assertEqual(len(part(res, "Urgent and important")), 2)
        un = part(res, "Untagged")
        self.assertEqual(len(un), 2)
        self.assertTrue(all("firm, untagged, setter unknown, priority unmarked" in r for r in un))

    def test_owed_cells(self):
        res = risk("- Owed to Ana (firm): a", "- Owed to Bo (hard · low): b", "- Owed to Cy (soft · high): c",
                   "- Owed to Di (soft · low): d", "- Owed to Ed (soft): e", "- Owed to Flo: f")
        self.assertEqual([r.split("Owed to ")[1].split(" [")[0] for r in part(res, "Urgent and important")], ["Cy", "Ana"])
        self.assertEqual(len(part(res, "Urgent, not")), 1)
        self.assertEqual(len(part(res, "Not urgent, not")), 1)
        un = part(res, "Untagged")
        self.assertEqual(sorted(r.split("Owed to ")[1].split(" [")[0] for r in un), ["Flo"])

    def test_line_formats(self):
        res = risk("- Due 2026-12-10 (firm · Dana · high): the review comments",
                   "- Owed to Robin Ames (firm): answer the plot-ID question")
        self.assertEqual(part(res, "Urgent and important")[0],
                         "- Example topic · Due Thu Dec 10 (tomorrow) [firm, Dana, high]: the review comments (L5)")
        self.assertEqual(part(res, "Urgent and important")[1],
                         "- Example topic · Owed to Robin Ames [firm, priority unmarked]: answer the plot-ID question (L6)")
        r = risk("- Due 2026-12-14: x", "- Due 2026-12-09: y", "- Due 2026-12-01: z")
        got = "\n".join(part(r, "Urgent and important"))
        self.assertIn("(in 3 working days)", got)
        self.assertIn("(today)", got)
        self.assertIn("(past due)", got)

    def test_order_priority_then_date_then_topic(self):
        text = ("# Board\n\n## Zed\n- Serves: g (project)\n- Due 2026-12-10 (firm · you): z1\n"
                "## Alpha\n- Serves: g (project)\n- Due 2026-12-10 (firm · you): a1\n"
                "- Due 2026-12-09 (firm · you): a0\n- Due 2026-12-12 (firm · you · low): lo\n"
                "- Due 2026-12-11 (firm · you · high): hi\n- Owed to Sam (hard): undated\n")
        rows = [r.split(": ")[1].split(" (")[0] for r in projects.at_risk(projects.parse(text)["topics"], TODAY)
                if r.startswith("- ") and ("priority unmarked" in r or ", high]" in r)]
        self.assertEqual(rows[:5], ["hi", "a0", "a1", "z1", "undated"])

    def test_set_aside_topics_are_left_out(self):
        text = board("- Due 2026-12-10 (firm): kept") + "\n# Someday\n\n## Idea\n- Due 2026-12-10 (firm): hidden\n"
        got = "\n".join(projects.at_risk(projects.parse(text)["topics"], TODAY))
        self.assertIn("kept", got)
        self.assertNotIn("hidden", got)


class Differential(unittest.TestCase):
    def test_the_sample_board_still_reads(self):
        text = (HERE / "sample/board.md").read_text()
        data = projects.parse(text)
        for p, i in projects.items(data["topics"], "Due") + projects.items(data["topics"], "Owed to"):
            self.assertIsNone(i["hard"])
            self.assertIsNone(i["priority"])
        projects.at_risk(data["topics"], D(2026, 12, 8))


class Priority(tw.Scratch):
    def test_a_malformed_group_or_a_second_group_cannot_carry_a_priority(self):
        before = self.text()
        for line in ("- Due 2026-12-20 (firm, Dana, high): x", "- Due 2026-12-20 (soft; HIGH): x",
                     "- Due 2026-12-20 (firm) (high): x", "- Owed to Sam (firm/low): y"):
            code, _, err = self.add(line)
            self.assertEqual(code, 3, line)
            self.assertIn("a priority is the user's own word", err)
        self.assertEqual(self.text(), before)
        self.assertEqual(self.add("- Due 2026-12-20 (soft; high): x", "--word", "w")[0], 0)
        code, _, _ = tw.call(["--as", "hisho", "set", "(soft; high)", "- Due 2026-12-20 (soft; low): x"])
        self.assertEqual(code, 3)
        self.assertEqual(tw.call(["--as", "hisho", "set", "(soft; high)", "- Due 2026-12-21 (soft; high): x"])[0], 0)
        self.assertEqual(self.add("- Due 2026-12-20 (firm) (Dana): z")[0], 0)

    def add(self, line, *extra):
        return tw.call(["--as", "hisho", *extra, "add", "Example garden", line])

    def test_adding_a_priority_needs_the_users_word(self):
        before = self.text()
        code, _, err = self.add("- Due 2026-12-20 (firm · you · high): x")
        self.assertEqual(code, 3)
        self.assertIn("a priority is the user's own word", err)
        self.assertEqual(self.text(), before)
        code, _, err = self.add("- Due 2026-12-20 (firm · you · high): x", "--word", "that one matters", "--user", "Ana")
        self.assertEqual(code, 0, err)
        self.assertIn('x (Ana, "that one matters")', self.text())

    def test_no_priority_needs_no_word(self):
        self.assertEqual(self.add("- Due 2026-12-20 (firm · Dana): x")[0], 0)
        self.assertEqual(self.add("- Owed to Sam (hard): y")[0], 0)

    def test_set_refuses_a_changed_priority_but_not_hardness_or_setter(self):
        self.assertEqual(self.add("- Due 2026-12-20 (firm · Dana · high): x", "--word", "w")[0], 0)
        base = ["--as", "hisho", "set", "(firm · Dana · high)"]
        before = self.text()
        for new in ("- Due 2026-12-20 (firm · Dana · low): x", "- Due 2026-12-20 (firm · Dana): x"):
            code, _, err = tw.call(base + [new])
            self.assertEqual(code, 3, new)
            self.assertIn("a priority is the user's own word", err)
            self.assertEqual(self.text(), before)
        code, _, err = tw.call(base + ["- Due 2026-12-21 (hard · you · high): x"])
        self.assertEqual(code, 0, err)
        code, _, err = tw.call(["--as", "hisho", "--word", "drop it", "set", "(hard · you · high)", "- Due 2026-12-21 (hard · you · low): x"])
        self.assertEqual(code, 0, err)

    def test_set_adding_a_priority_to_an_untagged_line_is_refused(self):
        self.add("- Owed to Sam: y")
        code, _, _ = tw.call(["--as", "hisho", "set", "Owed to Sam", "- Owed to Sam (soft · high): y"])
        self.assertEqual(code, 3)


if __name__ == "__main__":
    unittest.main()
