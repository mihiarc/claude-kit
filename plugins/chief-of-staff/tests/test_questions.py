"""questions.py: the parts of the questions file that digest.py and archive.py share."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/chief-of-staff"
SAMPLE = Path(__file__).resolve().parent / "sample/questions.md"
TEMPLATE = SKILL / "assets/questions-template.md"
os.environ.setdefault("COS_QUESTIONS", os.path.join(tempfile.mkdtemp(), "questions.md"))
sys.path.insert(0, str(SKILL / "scripts"))
import digest  # noqa: E402
import questions as q  # noqa: E402


class Items(unittest.TestCase):
    def test_title_project_and_state(self):
        self.assertEqual(q.item("**Renew the demo domain.** It lapses next week. Demo site."),
                         {"title": "Renew the demo domain", "project": "Demo site", "summary": "It lapses next week."})

    def test_an_item_without_bold_takes_its_first_sentence(self):
        c = q.item("Write up the onboarding notes. It waits on the launch, so later. Example app.")
        self.assertEqual((c["title"], c["project"]), ("Write up the onboarding notes", "Example app"))

    def test_a_line_that_only_points_at_questions_is_no_item(self):
        self.assertIsNone(q.item("26, 27 (Example app)."))
        self.assertEqual(q.item("**Pick a host.** Waiting; 26 (Example app).")["title"], "Pick a host")


class Parts(unittest.TestCase):
    def test_type_labels(self):
        self.assertEqual(q.type_label("Building: data & science (estimators, models)"), "Data & science")
        self.assertEqual(q.type_label("Admin (access, contracts)"), "Admin")
        self.assertEqual(q.type_label(""), "Other")

    def test_close_dates_and_fields(self):
        body = "Why.\n\n**Rank:** blocks the deploy\n\n**Settled** 2026-12-01 by chief-of-staff, per 12: yes."
        self.assertEqual((q.closed_on(body), q.field(body, "Rank")), ("2026-12-01", "blocks the deploy"))
        self.assertEqual(q.closed_on("**Answered** Nov 23 by you: yes."), "")
        quoted = "```\n**Answered** 2020-01-01 by someone: quoted.\n```\n\n**Answered** 2026-12-01 by you: yes."
        self.assertEqual(q.closed_on(quoted), "2026-12-01")

    def test_split_file_gives_back_the_text(self):
        for text in (SAMPLE.read_text(), TEMPLATE.read_text(), "", "no sections\n", "## A\n\n## A\n"):
            parts = q.split_file(text)
            self.assertEqual("\n".join(line for _, lines, _ in parts for line in lines), text)
            self.assertEqual(parts[0][0], "_head")

    def test_live_sessions_one_per_name(self):
        agents = [{"name": "a", "state": "busy"}, {"name": "a", "state": "idle"}, {"name": "b", "status": "done"}, {"state": "busy"}]
        self.assertEqual([(s["name"], s["status"]) for s in q.live_sessions(agents)], [("a", "busy")])


class Template(unittest.TestCase):
    def test_the_template_digests(self):
        out = digest.digest(Path("/tmp/questions.md"), TEMPLATE.read_text(), dt.date(2026, 12, 4), None)
        for want in ("## Open, by rank", "### Admin", "### Writing", "### Building", "### Research"):
            self.assertIn(want, out)


if __name__ == "__main__":
    unittest.main()
