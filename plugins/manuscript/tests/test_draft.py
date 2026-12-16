"""Tests for the manuscript skill's draft reader.

    python3 -m unittest discover plugins/manuscript/tests

Every fixture is made up: a small Google Docs JSON in fixtures/, and a .docx
built in a scratch folder with one comment (and a reply), one tracked
insertion and one tracked deletion. Nothing contacts the network.
"""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "skills/manuscript/scripts/draft.py"
sys.path.insert(0, str(SCRIPT.parent))
import draft  # noqa: E402

GDOC = HERE / "fixtures/sample_gdoc.json"

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
      'xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"')

DOCUMENT = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document {NS}><w:body>
<w:p><w:r><w:t>Owl survey</w:t></w:r></w:p>
<w:p>
  <w:commentRangeStart w:id="0"/>
  <w:r><w:t xml:space="preserve">We counted </w:t></w:r>
  <w:ins w:id="1" w:author="Ada Example" w:date="2026-01-05T10:00:00Z"><w:r><w:t xml:space="preserve">nesting </w:t></w:r></w:ins>
  <w:r><w:t>owls</w:t></w:r>
  <w:commentRangeEnd w:id="0"/><w:r><w:commentReference w:id="0"/></w:r>
  <w:del w:id="2" w:author="Ben Sample" w:date="2026-01-06T10:00:00Z"><w:r><w:delText xml:space="preserve"> at dawn</w:delText></w:r></w:del>
  <w:r><w:t xml:space="preserve"> [12]. [Author list to come]</w:t></w:r>
  <w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> REF _Ref1 [h] </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>
</w:p>
<w:p><w:r><w:t>Data: https://doi.org/10.1234/owl.5678.</w:t></w:r></w:p>
<w:sectPr/>
</w:body></w:document>"""

COMMENTS = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments {NS}>
<w:comment w:id="0" w:author="Ben Sample" w:date="2026-01-06T11:00:00Z"><w:p w14:paraId="0000000A"><w:r><w:t>Which owls?</w:t></w:r></w:p></w:comment>
<w:comment w:id="3" w:author="Ada Example" w:date="2026-01-07T09:00:00Z"><w:p w14:paraId="0000000B"><w:r><w:t>Barred owls; added.</w:t></w:r></w:p></w:comment>
</w:comments>"""

COMMENTS_EX = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w15:commentsEx {NS}>
<w15:commentEx w15:paraId="0000000A" w15:done="0"/>
<w15:commentEx w15:paraId="0000000B" w15:paraIdParent="0000000A" w15:done="0"/>
</w15:commentsEx>"""


def make_docx(folder, resolved=False):
    path = Path(folder) / "sample.docx"
    ex = COMMENTS_EX.replace('w15:paraId="0000000A" w15:done="0"',
                             'w15:paraId="0000000A" w15:done="1"') if resolved else COMMENTS_EX
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", DOCUMENT)
        z.writestr("word/comments.xml", COMMENTS)
        z.writestr("word/commentsExtended.xml", ex)
    return str(path)


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        draft.main(list(argv))
    return buf.getvalue()


class GoogleDoc(unittest.TestCase):
    def test_modes(self):
        accepted = run("text", str(GDOC))
        self.assertIn("We counted [rerun: n] [Rerun after the survey]", accepted)
        self.assertNotIn("owls at 12 sites", accepted)
        self.assertNotIn("temporary", accepted)
        base = run("text", str(GDOC), "--mode", "base")
        self.assertIn("We counted owls at 12 sites [Rerun after", base)
        self.assertNotIn("[rerun: n]", base)
        self.assertNotIn("temporary", base)
        marked = run("text", str(GDOC), "--mode", "marked")
        self.assertIn("[+[rerun: n] +][-owls at 12 sites -][-temporary -]", marked)

    def test_structure(self):
        text = run("text", str(GDOC))
        self.assertTrue(text.startswith("# Owls of the Example Valley\n# Methods\n"))
        self.assertIn("| Site | [cite data source] |", text)

    def test_sweep_counts(self):
        s = json.loads(run("sweep", str(GDOC)))
        self.assertEqual(s["kind"], "google-doc")
        b = s["brackets"]
        # Two rerun placeholders on one line: occurrences, not lines, and either case.
        self.assertEqual(b["by_keyword"]["rerun"], {"occurrences": 2, "lines": 1})
        self.assertEqual(b["by_keyword"]["cite"], {"occurrences": 1, "lines": 1})
        self.assertEqual(b["by_class"]["citation"], 2)  # [3] and [4–6]
        self.assertEqual(b["placeholders"], 3)
        sg = s["suggestions"]
        self.assertEqual(sg["open"], 2)
        self.assertEqual(sg["listed_by_status"], {"OPEN": 2, "ACCEPTED": 1})
        self.assertEqual(sg["open_in_body"], 2)
        self.assertEqual(sg["open_by_author"], {"Ada Example": 1, "Ben Sample": 1})
        c = s["comments"]
        self.assertEqual((c["threads"], c["open"], c["resolved"], c["replies"]), (2, 1, 1, 1))
        self.assertEqual(c["items"][0]["quote"], "Methods")
        self.assertEqual(s["links"]["dois"], [{"doi": "10.1234/owl.5678", "line": 3}])

    def test_counts_body_ids_without_a_suggestions_list(self):
        doc = json.loads(GDOC.read_text())
        del doc["content"]["suggestions"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "dump.txt"  # the connector saves its dumps as .txt
            p.write_text(json.dumps(doc))
            s = json.loads(run("sweep", str(p)))
        self.assertEqual(s["kind"], "google-doc")
        self.assertEqual(s["suggestions"]["open"], 2)


class WordFile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = make_docx(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_modes(self):
        self.assertIn("We counted nesting owls [12].", run("text", self.path))
        self.assertIn("We counted owls at dawn [12].", run("text", self.path, "--mode", "base"))
        self.assertIn("We counted [+nesting +]owls[- at dawn-] [12].",
                      run("text", self.path, "--mode", "marked"))

    def test_field_codes_are_not_text(self):
        text = run("text", self.path)
        self.assertNotIn("REF _Ref1", text)
        s = json.loads(run("sweep", self.path))
        self.assertNotIn("h", s["brackets"]["by_keyword"])

    def test_sweep_counts(self):
        s = json.loads(run("sweep", self.path))
        self.assertEqual(s["kind"], "word")
        t = s["tracked_changes"]
        self.assertEqual(t["open"], 2)
        self.assertEqual(t["by_kind"], {"insertion": 1, "deletion": 1})
        self.assertEqual(t["by_author"], {"Ada Example": 1, "Ben Sample": 1})
        c = s["comments"]
        self.assertEqual((c["threads"], c["open"], c["resolved"], c["replies"]), (1, 1, 0, 1))
        thread = c["items"][0]
        self.assertEqual(thread["author"], "Ben Sample")
        self.assertEqual(thread["quote"], "We counted nesting owls")
        self.assertEqual(thread["replies"][0]["text"], "Barred owls; added.")
        self.assertEqual(s["brackets"]["by_class"]["citation"], 1)
        self.assertEqual(s["brackets"]["by_keyword"]["author"], {"occurrences": 1, "lines": 1})
        self.assertEqual(s["links"]["dois"], [{"doi": "10.1234/owl.5678", "line": 3}])

    def test_resolved_thread(self):
        with tempfile.TemporaryDirectory() as d:
            s = json.loads(run("sweep", make_docx(d, resolved=True)))
        self.assertEqual((s["comments"]["open"], s["comments"]["resolved"]), (0, 1))


class PlainSource(unittest.TestCase):
    def test_latex_options_and_links_are_not_placeholders(self):
        src = ("\\documentclass[12pt]{article}\n"
               "\\usepackage[utf8]{inputenc}\n"
               "See [the guide](https://example.org/guide) and [TODO: add figure].\n"
               "\\begin{figure}[ht] [rerun] [RERUN later]\n")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "paper.tex"
            p.write_text(src)
            s = json.loads(run("sweep", str(p)))
        b = s["brackets"]
        self.assertEqual(s["kind"], "plain-source")
        self.assertEqual(b["by_class"]["latex-option"], 3)
        self.assertEqual(b["by_class"]["link"], 1)
        self.assertEqual(b["by_keyword"]["rerun"], {"occurrences": 2, "lines": 1})
        self.assertEqual(b["by_keyword"]["todo"], {"occurrences": 1, "lines": 1})
        self.assertEqual(s["links"]["urls"], [{"url": "https://example.org/guide", "line": 3}])

    def test_nested_and_unclosed_brackets_count_each_open(self):
        lines = ["[Rerun [rerun: n] later] and [rerun never closed"]
        b = draft.bracket_report(lines)
        self.assertEqual(b["by_keyword"]["rerun"], {"occurrences": 3, "lines": 1})


class Links(unittest.TestCase):
    def test_no_check_lists_without_contacting_hosts(self):
        out = run("links", str(GDOC), "--no-check")
        self.assertEqual(out.strip(), "L3     doi  10.1234/owl.5678  -")

    def test_doi_in_url_and_bare_doi(self):
        dois, urls = draft.extract_links([
            "a https://doi.org/10.5555/abc.1; b doi:10.5555/xyz-2.",
            "c https://example.org/page)."])
        self.assertEqual(list(dois), ["10.5555/abc.1", "10.5555/xyz-2"])
        self.assertEqual(list(urls), ["https://example.org/page"])


if __name__ == "__main__":
    unittest.main()
