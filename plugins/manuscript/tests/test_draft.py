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


def docx_from(body, comments=None, ex=None, folder=None):
    path = Path(folder) / "made.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml",
                   f'<?xml version="1.0"?><w:document {NS} xmlns:mc="http://schemas.openxmlformats.org/'
                   f'markup-compatibility/2006"><w:body>{body}</w:body></w:document>')
        if comments is not None:
            z.writestr("word/comments.xml", f'<?xml version="1.0"?><w:comments {NS}>{comments}</w:comments>')
        if ex is not None:
            z.writestr("word/commentsExtended.xml",
                       f'<?xml version="1.0"?><w15:commentsEx {NS}>{ex}</w15:commentsEx>')
    return str(path)


def p(text):
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


class WordEdgeCases(unittest.TestCase):
    """Cases the review of 1.0.0 raised: each once broke a count."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def sweep(self, *args, **kw):
        return json.loads(run("sweep", docx_from(*args, folder=self.tmp.name, **kw)))

    def test_comments_without_para_ids_stay_separate(self):
        comments = "".join(f'<w:comment w:id="{i}" w:author="A"><w:p><w:r><w:t>c{i}</w:t></w:r></w:p></w:comment>'
                           for i in range(3))
        s = self.sweep(p("text"), comments=comments)
        self.assertEqual((s["comments"]["threads"], s["comments"]["replies"]), (3, 0))

    def test_done_true_counts_as_resolved(self):
        s = self.sweep(p("x"), comments='<w:comment w:id="0" w:author="A"><w:p w14:paraId="01"><w:r><w:t>c</w:t></w:r></w:p></w:comment>',
                       ex='<w15:commentEx w15:paraId="01" w15:done="true"/>')
        self.assertEqual(s["comments"]["resolved"], 1)

    def test_range_closed_at_body_level(self):
        body = ('<w:p><w:commentRangeStart w:id="0"/><w:r><w:t>quoted</w:t></w:r></w:p>'
                '<w:commentRangeEnd w:id="0"/>' + p("after"))
        s = self.sweep(body, comments='<w:comment w:id="0" w:author="A"><w:p><w:r><w:t>c</w:t></w:r></w:p></w:comment>')
        self.assertEqual(s["comments"]["items"][0]["quote"], "quoted")

    def test_nested_table_counted_once(self):
        inner = '<w:tbl><w:tr><w:tc>' + p("[TODO b]") + '</w:tc></w:tr></w:tbl>'
        body = '<w:tbl><w:tr><w:tc>' + p("[TODO a]") + inner + '</w:tc></w:tr></w:tbl>'
        s = self.sweep(body)
        self.assertEqual(s["brackets"]["by_keyword"]["todo"], {"occurrences": 2, "lines": 1})

    def test_text_box_fallback_not_read_twice(self):
        box = ('<w:p><w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:t>[TODO box]</w:t></mc:Choice>'
               '<mc:Fallback><w:t>[TODO box]</w:t></mc:Fallback></mc:AlternateContent></w:r></w:p>')
        self.assertEqual(self.sweep(box)["brackets"]["placeholders"], 1)

    def test_paragraph_mark_revisions_not_counted(self):
        body = ('<w:p><w:pPr><w:rPr><w:ins w:id="9" w:author="A"/></w:rPr></w:pPr>'
                '<w:ins w:id="1" w:author="A"><w:r><w:t>new</w:t></w:r></w:ins></w:p>')
        self.assertEqual(self.sweep(body)["tracked_changes"]["open"], 1)

    def test_deleted_insertion_is_gone_in_base(self):
        body = ('<w:p><w:r><w:t xml:space="preserve">keep </w:t></w:r><w:ins w:id="1" w:author="A">'
                '<w:del w:id="2" w:author="B"><w:r><w:delText>never</w:delText></w:r></w:del></w:ins></w:p>')
        path = docx_from(body, folder=self.tmp.name)
        for mode in ("base", "accepted"):
            self.assertNotIn("never", run("text", path, "--mode", mode))
        self.assertIn("[-never-]", run("text", path, "--mode", "marked"))


class GoogleDocEdgeCases(unittest.TestCase):
    def test_child_tabs_and_nested_tables(self):
        def para(t):
            return {"paragraph": {"elements": [{"textRun": {"content": t + "\n"}}]}}
        nested = {"table": {"tableRows": [{"tableCells": [{"content": [para("[rerun inner]")]}]}]}}
        doc = {"tabs": [{"documentTab": {"body": {"content": [para("top")]}},
                         "childTabs": [{"documentTab": {"body": {"content": [
                             {"table": {"tableRows": [{"tableCells": [{"content": [para("[rerun outer]"), nested]}]}]}}
                         ]}}}]}]}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "dump.json"
            path.write_text(json.dumps({"content": doc}))
            text = run("text", str(path))
        self.assertIn("[rerun outer] | [rerun inner] |", text)


class BracketClasses(unittest.TestCase):
    def test_classes(self):
        lines = ["See \\ref{fig} [rerun], [Smith et al., 2020], [Lee and Kim 2019; Ng 2021] and [e.g., 3, 4].",
                 "- [ ] task and [x] not a box; [text][ref] and [Re-run v2] [rerun-v1.4] [rerun_2]."]
        b = draft.bracket_report(lines)
        self.assertEqual(b["by_class"]["citation"], 3)
        self.assertEqual(b["by_class"]["markup"], 1)
        self.assertEqual(b["by_class"]["link"], 2)
        self.assertEqual(b["by_keyword"]["rerun"], {"occurrences": 4, "lines": 2})
        self.assertEqual(b["by_keyword"]["x"], {"occurrences": 1, "lines": 1})


class Links(unittest.TestCase):
    def test_doi_with_parentheses(self):
        dois, _ = draft.extract_links([
            "Ref. https://doi.org/10.1016/S0378-1127(01)00575-8. And (doi:10.1000/abc.1)."])
        self.assertEqual(list(dois), ["10.1016/S0378-1127(01)00575-8", "10.1000/abc.1"])

    def test_bad_url_does_not_stop_the_run(self):
        self.assertTrue(draft.check_url("http://example.invalid:99999999/").startswith(("not checked", "unreachable")))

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
