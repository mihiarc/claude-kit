#!/usr/bin/env python3
"""Read a manuscript's working copy and report what a sweep counts.

Reads a Google Docs `read_doc` JSON dump (.json or the connector's saved .txt),
a Word file (.docx) or plain source (.tex, .md, .txt). Standard library only.

  draft.py text  <file> [--mode accepted|base|marked]
  draft.py sweep <file> [--mode accepted|base|marked]
  draft.py links <file> [--no-check]

text   prints the draft as plain text, one paragraph per line.
       accepted: suggestions / tracked changes applied (what the authors see
                 once they accept everything);
       base:     suggestions / tracked changes rejected;
       marked:   insertions as [+...+], deletions as [-...-].
sweep  prints JSON: bracketed text classified and counted by occurrence (not
       by line), open suggestions or tracked changes by author, comments with
       their status, quote and replies, and the DOIs and URLs the text holds.
links  checks each DOI against the DOI handle API and each URL with a request;
       prints one line per link. It sends every DOI and URL to its host.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
W15 = "{http://schemas.microsoft.com/office/word/2012/wordml}"

INS, DEL, GONE = "ins", "del", "gone"  # GONE: suggested, then suggested away


# ---------------------------------------------------------------- segments

def render(segments, mode):
    """Join (text, state) segments for one paragraph under a mode."""
    out = []
    for text, state in merge(segments):
        if state == GONE:
            if mode == "marked":
                out.append("[-" + text + "-]")
            continue
        if state == INS:
            if mode == "base":
                continue
            out.append("[+" + text + "+]" if mode == "marked" else text)
        elif state == DEL:
            if mode == "accepted":
                continue
            out.append("[-" + text + "-]" if mode == "marked" else text)
        else:
            out.append(text)
    return "".join(out)


def merge(segments):
    merged = []
    for text, state in segments:
        if not text:
            continue
        if merged and merged[-1][1] == state:
            merged[-1] = (merged[-1][0] + text, state)
        else:
            merged.append((text, state))
    return merged


# ---------------------------------------------------------------- Google Docs

def load_gdoc(path):
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return doc.get("content", doc)


def gdoc_lines(doc, mode):
    lines = []

    def run_state(tr):
        if tr.get("suggestedInsertionIds") and tr.get("suggestedDeletionIds"):
            return GONE
        if tr.get("suggestedInsertionIds"):
            return INS
        if tr.get("suggestedDeletionIds"):
            return DEL
        return None

    def para(p):
        segs = []
        for el in p.get("elements", []):
            if "textRun" in el:
                tr = el["textRun"]
                segs.append((tr.get("content", ""), run_state(tr)))
            elif "richLink" in el:
                props = el["richLink"].get("richLinkProperties", {})
                segs.append((props.get("title", "[link]"), None))
            elif "person" in el:
                props = el["person"].get("personProperties", {})
                segs.append((props.get("name", "[person]"), None))
            elif "footnoteReference" in el:
                n = el["footnoteReference"].get("footnoteNumber", "?")
                segs.append(("[^" + n + "]", None))
            elif "inlineObjectElement" in el:
                segs.append(("[image]", None))
        text = render(segs, mode).rstrip("\n")
        style = p.get("paragraphStyle", {}).get("namedStyleType", "")
        prefix = ""
        if style.startswith("HEADING_") and style[-1].isdigit():
            prefix = "#" * int(style[-1]) + " "
        elif style == "TITLE":
            prefix = "# "
        if "bullet" in p:
            prefix = "  " * p["bullet"].get("nestingLevel", 0) + "- "
        return prefix + text if text else text

    def block_text(content):
        """A table cell's content on one line, nested tables included."""
        parts = []
        for x in content:
            if "paragraph" in x:
                parts.append(para(x["paragraph"]).strip())
            elif "table" in x:
                parts.extend(table_rows(x["table"]))
        return " ".join(t for t in parts if t)

    def table_rows(table):
        return ["| " + " | ".join(block_text(cell.get("content", []))
                                  for cell in row.get("tableCells", [])) + " |"
                for row in table.get("tableRows", [])]

    def walk(content):
        for c in content:
            if "paragraph" in c:
                lines.append(para(c["paragraph"]))
            elif "table" in c:
                lines.extend(table_rows(c["table"]))
            elif "tableOfContents" in c:
                lines.append("[TOC]")

    def walk_tabs(tabs):
        for tab in tabs:
            dt = tab.get("documentTab", {})
            walk(dt.get("body", {}).get("content", []))
            notes = dt.get("footnotes", {})
            if notes:
                lines.append("--- footnotes ---")
                for note in notes.values():
                    walk(note.get("content", []))
            walk_tabs(tab.get("childTabs", []))

    walk_tabs(doc.get("tabs", []))
    if not doc.get("tabs") and "body" in doc:
        walk(doc["body"].get("content", []))
    return lines


def gdoc_suggestion_ids(doc):
    """Ids of suggestions still marked in the body (text and style changes)."""
    ids = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("suggestedInsertionIds", "suggestedDeletionIds") and isinstance(v, list):
                    ids.update(v)
                elif k.startswith("suggested") and k.endswith("Changes") and isinstance(v, dict):
                    ids.update(v.keys())
                else:
                    walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(doc.get("tabs", doc.get("body", {})))
    return ids


def gdoc_review(doc):
    in_body = gdoc_suggestion_ids(doc)
    listed = doc.get("suggestions")
    sugg = {}
    if isinstance(listed, list):
        status = Counter(s.get("status", "UNKNOWN") for s in listed)
        open_items = [s for s in listed if s.get("status") == "OPEN"]
        authors = Counter(s.get("headPost", {}).get("author", {}).get("displayName", "?")
                          for s in open_items)
        sugg["open"] = len(open_items)
        sugg["listed_by_status"] = dict(status)
        sugg["open_by_author"] = dict(authors)
        listed_ids = {s.get("suggestionId") for s in listed}
        sugg["open_in_body"] = len(in_body)
        sugg["in_body_not_listed"] = len(in_body - listed_ids)
    else:
        sugg["open"] = len(in_body)
        sugg["open_in_body"] = len(in_body)
        sugg["note"] = "dump has no suggestions list: counted the ids marked in the body"

    comments = []
    for c in doc.get("comments", []):
        head = c.get("headPost", {})
        comments.append(dict([
            ("id", c.get("commentId")),
            ("status", c.get("status", "UNKNOWN").lower()),
            ("author", head.get("author", {}).get("displayName", "?")),
            ("date", (head.get("createTime") or "")[:10]),
            ("quote", c.get("plainTextQuote", "")),
            ("text", head.get("content", "")),
            ("replies", [dict([
                ("author", r.get("author", {}).get("displayName", "?")),
                ("date", (r.get("createTime") or "")[:10]),
                ("action", r.get("commentAction", "")),
                ("text", r.get("content", "")),
            ]) for r in c.get("replies", [])]),
        ]))
    return "suggestions", sugg, comments


# ---------------------------------------------------------------- Word

TRACK_INS = {W + "ins", W + "moveTo"}
TRACK_DEL = {W + "del", W + "moveFrom"}
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
# Property containers hold paragraph-mark and row revisions, not text; a text
# box's Fallback repeats its Choice; field codes are instructions, not text.
SKIP = {W + "pPr", W + "rPr", W + "sectPr", W + "tblPr", W + "trPr", W + "tcPr",
        W + "tblGrid", W + "instrText", W + "delInstrText", MC + "Fallback"}
ON = {"1", "true", "on"}


class Docx:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.names = set(self.zip.namelist())

    def xml(self, name):
        if name not in self.names:
            return None
        return ET.fromstring(self.zip.read(name))


def docx_para_segments(p, ranges=None, open_ranges=None):
    """Text segments of one w:p, in order. Also feeds comment quotes."""
    segs = []

    def emit(text, state):
        segs.append((text, state))
        if open_ranges and ranges is not None:
            for cid in open_ranges:
                ranges[cid].append((text, state))

    def walk(el, state):
        for ch in el:
            tag = ch.tag
            if tag in SKIP:
                continue
            if tag in TRACK_INS:
                walk(ch, INS if state is None else state)
            elif tag in TRACK_DEL:
                walk(ch, GONE if state in (INS, GONE) else DEL)
            elif tag in (W + "t", W + "delText"):
                emit(ch.text or "", state)
            elif tag == W + "tab":
                emit("\t", state)
            elif tag in (W + "br", W + "cr"):
                emit(" ", state)
            elif tag == W + "noBreakHyphen":
                emit("-", state)
            elif tag in (W + "footnoteReference", W + "endnoteReference"):
                emit("[^" + (ch.get(W + "id") or "?") + "]", state)
            elif tag == W + "commentRangeStart" and open_ranges is not None and ranges is not None:
                cid = ch.get(W + "id")
                ranges.setdefault(cid, [])
                open_ranges.append(cid)
            elif tag == W + "commentRangeEnd" and open_ranges is not None:
                cid = ch.get(W + "id")
                if cid in open_ranges:
                    open_ranges.remove(cid)
            else:
                walk(ch, state)

    walk(p, None)
    return segs


BLOCK_CONTAINERS = {W + "sdt", W + "sdtContent", W + "body", W + "footnote", W + "endnote",
                    W + "customXml", W + "ins", W + "del", W + "moveTo", W + "moveFrom"}


def docx_block_lines(root, mode, ranges=None, open_ranges=None):
    lines = []

    def rows(tbl):
        out = []
        for tr in direct_rows(tbl):
            cells = []
            for tc in tr.findall(W + "tc"):
                cells.append(" ".join(l.strip() for l in docx_block_lines(tc, mode, ranges, open_ranges)
                                      if l.strip()))
            out.append("| " + " | ".join(cells) + " |")
        return out

    def direct_rows(tbl):
        found = list(tbl.findall(W + "tr"))
        for wrap in tbl:
            if wrap.tag in (W + "sdt", W + "customXml"):
                found.extend(wrap.iter(W + "tr"))
        return found

    def walk(el):
        for ch in el:
            if ch.tag == W + "p":
                lines.append(render(docx_para_segments(ch, ranges, open_ranges), mode))
            elif ch.tag == W + "tbl":
                lines.extend(rows(ch))
            elif ch.tag == W + "commentRangeStart" and open_ranges is not None and ranges is not None:
                cid = ch.get(W + "id")
                ranges.setdefault(cid, [])
                open_ranges.append(cid)
            elif ch.tag == W + "commentRangeEnd" and open_ranges is not None:
                if ch.get(W + "id") in open_ranges:
                    open_ranges.remove(ch.get(W + "id"))
            elif ch.tag in BLOCK_CONTAINERS or ch.tag == W + "tc":
                walk(ch)

    walk(root)
    return lines


def docx_lines(dx, mode, ranges=None):
    open_ranges = [] if ranges is not None else None
    doc = dx.xml("word/document.xml")
    if doc is None:
        raise SystemExit("not a Word document: no word/document.xml")
    lines = docx_block_lines(doc.find(W + "body"), mode, ranges, open_ranges)
    for part, label in (("word/footnotes.xml", "footnotes"), ("word/endnotes.xml", "endnotes")):
        root = dx.xml(part)
        if root is None:
            continue
        notes = [n for n in root if n.get(W + "type") in (None, "normal")]
        if not notes:
            continue
        lines.append("--- " + label + " ---")
        for n in notes:
            lines.extend(l for l in docx_block_lines(n, mode, ranges, open_ranges) if l)
    return lines


def docx_review(dx):
    changes = []
    for part in sorted(n for n in dx.names
                       if re.match(r"word/(document|footnotes|endnotes|header\d*|footer\d*)\.xml$", n)):
        root = dx.xml(part)
        if root is None:
            continue

        def walk(el, part=part):
            for ch in el:
                if ch.tag in SKIP:
                    continue
                if ch.tag in (W + "ins", W + "del", W + "moveFrom"):
                    kind = {W + "ins": "insertion", W + "del": "deletion"}.get(ch.tag, "move")
                    changes.append((kind, ch.get(W + "author") or "?", part))
                walk(ch)

        walk(root)
    track = dict([
        ("open", len(changes)),
        ("by_kind", dict(Counter(k for k, _, _ in changes))),
        ("by_author", dict(Counter(a for _, a, _ in changes))),
        ("by_part", dict(Counter(p for _, _, p in changes))),
        ("note", "counts text insertions, deletions and moves (each move once); "
                 "paragraph-mark, row and formatting revisions are not counted"),
    ])

    ranges = {}
    docx_lines(dx, "accepted", ranges)
    ext = {}
    root = dx.xml("word/commentsExtended.xml")
    if root is not None:
        for e in root.iter(W15 + "commentEx"):
            ext[e.get(W15 + "paraId")] = (e.get(W15 + "paraIdParent"),
                                          (e.get(W15 + "done") or "").lower() in ON)
    comments, by_para = [], {}
    root = dx.xml("word/comments.xml")
    if root is not None:
        for c in root.findall(W + "comment"):
            paras = c.findall(".//" + W + "p")
            pid = paras[-1].get(W14 + "paraId") if paras else None
            parent, done = ext.get(pid, (None, False))
            text = " ".join(render(docx_para_segments(p), "accepted") for p in paras).strip()
            cid = c.get(W + "id")
            item = dict([
                ("id", cid),
                ("status", "resolved" if done else "open"),
                ("author", c.get(W + "author") or "?"),
                ("date", (c.get(W + "date") or "")[:10]),
                ("quote", render(ranges.get(cid, []), "accepted").strip()),
                ("text", text),
                ("replies", []),
                ("_parent", parent),
            ])
            for p in paras:
                if p.get(W14 + "paraId"):
                    by_para[p.get(W14 + "paraId")] = item
            comments.append(item)
    threads = []
    for item in comments:
        key = item.pop("_parent")
        parent = by_para.get(key) if key else None
        if parent is not None and parent is not item:
            item.pop("replies")
            item.pop("quote")
            parent["replies"].append(item)
        else:
            threads.append(item)
    return "tracked_changes", track, threads


# ---------------------------------------------------------------- plain source

def text_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


# ---------------------------------------------------------------- load

def kind_of(path):
    p = path.lower()
    if p.endswith(".docx"):
        return "docx"
    if p.endswith((".json", ".txt")):
        try:
            with open(path, encoding="utf-8") as f:
                head = f.read(2048).lstrip()
            if head.startswith("{"):
                return "gdoc"
        except UnicodeDecodeError:
            pass
    return "text"


def load(path, mode):
    """Return (kind, lines, review) where review is (label, counts, threads) or None."""
    kind = kind_of(path)
    if kind == "gdoc":
        doc = load_gdoc(path)
        return kind, gdoc_lines(doc, mode), gdoc_review(doc), doc.get("title")
    if kind == "docx":
        dx = Docx(path)
        return kind, docx_lines(dx, mode), docx_review(dx), None
    return kind, text_lines(path), None, None


# ---------------------------------------------------------------- brackets

PREFIX = r"(?:(?:e\.g\.|i\.e\.|cf\.|see)[,]?\s+)?"
CITATION = re.compile(r"^\s*" + PREFIX + r"\d+[a-z]?(\s*[,;–—-]\s*\d+[a-z]?)*\s*$", re.I)
YEAR = r"(?:1[6-9]|20)\d{2}[a-z]?"
NAME = r"[A-Z][\w'’.-]+"
AUTHOR_YEAR = re.compile(
    r"^\s*" + PREFIX + NAME + r"(?:\s+(?:et\s+al\.?|and\s+" + NAME + r"|&\s+" + NAME + r"))?,?\s+"
    + YEAR + r"(?:\s*,\s*" + YEAR + r")*\s*$")
MARKUP = re.compile(r"^(\^\S+|image|TOC|link|person)$")
LATEX_OPT = re.compile(r"\\[A-Za-z@]+\*?$|\}$")


def brackets(lines):
    """Every '[' in the text, with its content up to the matching ']'.

    Counts occurrences, nested ones included, so a bracket inside a bracket
    is counted once for each '['. Content runs to the end of the line when
    the bracket never closes.
    """
    found = []
    for n, line in enumerate(lines, 1):
        for i, ch in enumerate(line):
            if ch != "[":
                continue
            depth, j = 0, i
            while j < len(line):
                if line[j] == "[":
                    depth += 1
                elif line[j] == "]":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            closed = j < len(line)
            content = line[i + 1:j]
            before = line[:i]
            after = line[j + 1:j + 2] if closed else ""
            found.append((n, content, closed, classify(content, before, after)))
    return found


def classify(content, before, after):
    if content.startswith(("+", "-")) and content.endswith(("+", "-")) and len(content) >= 2:
        return "markup"
    if MARKUP.match(content):
        return "markup"
    if content in (" ", "x", "X") and re.search(r"^\s*[-*+]\s*$", before):
        return "markup"  # a Markdown task box
    if CITATION.match(content) or all(AUTHOR_YEAR.match(part) for part in content.split(";")):
        return "citation"
    if LATEX_OPT.search(before):
        return "latex-option"
    if after in ("(", "[", ":") or before.endswith("]"):
        return "link"  # inline, reference-style, or a link definition
    return "placeholder"


def keyword(content):
    """The first word, lower case: "[Rerun-v1.4 …" and "[re-run …" are both "rerun"."""
    m = re.match(r"\s*([A-Za-z]+)(?:-([A-Za-z]+))?", content)
    if not m:
        return content.strip()[:12].lower()
    word = m.group(1)
    if m.group(2) and len(word) <= 3:  # a prefix such as re-, pre-, co-
        word += m.group(2)
    return word.lower()


def bracket_report(lines):
    found = brackets(lines)
    kinds = Counter(k for _, _, _, k in found)
    ph = [(n, c, closed) for n, c, closed, k in found if k == "placeholder"]
    by_kw = {}
    for n, c, _ in ph:
        kw = keyword(c)
        entry = by_kw.setdefault(kw, {"occurrences": 0, "lines": set()})
        entry["occurrences"] += 1
        entry["lines"].add(n)
    by_kw = dict(sorted(
        ((k, {"occurrences": v["occurrences"], "lines": len(v["lines"])}) for k, v in by_kw.items()),
        key=lambda kv: (-kv[1]["occurrences"], kv[0])))
    return dict([
        ("by_class", dict(kinds)),
        ("placeholders", len(ph)),
        ("placeholder_lines", len({n for n, _, _ in ph})),
        ("by_keyword", by_kw),
        ("items", [dict([("line", n), ("text", "[" + c[:160] + ("]" if closed else ""))])
                   for n, c, closed in ph]),
    ])


# ---------------------------------------------------------------- links

DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>\]]+)", re.I)
URL = re.compile(r"\bhttps?://[^\s\"<>\]]+", re.I)


def tidy(s):
    """Drop trailing punctuation, and a closing parenthesis the link didn't open."""
    while True:
        t = s.rstrip(".,;:’”'\"")
        if t.endswith(")") and t.count(")") > t.count("("):
            t = t[:-1]
        if t == s:
            return s
        s = t


def extract_links(lines):
    dois, urls = {}, {}
    for n, line in enumerate(lines, 1):
        for m in URL.finditer(line):
            u = tidy(m.group(0))
            d = DOI.search(u) if "doi.org/" in u.lower() else None
            if d:
                dois.setdefault(tidy(d.group(1)), n)
            else:
                urls.setdefault(u, n)
        for m in DOI.finditer(URL.sub(" ", line)):
            dois.setdefault(tidy(m.group(1)), n)
    return dois, urls


def check_doi(doi):
    """Ask the DOI handle API whether a DOI is registered."""
    url = "https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            code = json.load(r).get("responseCode")
            return "registered" if code == 1 else "responseCode %s" % code
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "not registered (404)"
        return "HTTP %s" % e.code
    except (urllib.error.URLError, OSError) as e:
        return "unreachable (%s)" % getattr(e, "reason", e)
    except (ValueError, UnicodeError) as e:
        return "not checked (%s)" % e


def check_url(url):
    url = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~")
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return "HTTP %s" % r.status
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 501):
                continue
            note = " (often a site refusing scripts, not a dead link)" if e.code in (401, 403, 429) else ""
            return "HTTP %s%s" % (e.code, note)
        except (urllib.error.URLError, OSError) as e:
            return "unreachable (%s)" % getattr(e, "reason", e)
        except (ValueError, UnicodeError) as e:
            return "not checked (%s)" % e
    return "unknown"


UA = {"User-Agent": "manuscript-sweep/1.0 (link check)"}


# ---------------------------------------------------------------- main

def cmd_text(args):
    _, lines, _, _ = load(args.file, args.mode)
    sys.stdout.write("\n".join(lines) + "\n")


def cmd_sweep(args):
    kind, lines, review, title = load(args.file, args.mode)
    words = sum(len(l.split()) for l in lines)
    out: dict = dict([
        ("file", args.file),
        ("kind", {"gdoc": "google-doc", "docx": "word", "text": "plain-source"}[kind]),
        ("title", title),
        ("mode", args.mode),
        ("lines", len(lines)),
        ("words", words),
        ("brackets", bracket_report(lines)),
    ])
    if review:
        label, counts, threads = review
        out[label] = counts
        replies = sum(len(t["replies"]) for t in threads)
        authors = Counter(t["author"] for t in threads)
        for t in threads:
            authors.update(r["author"] for r in t["replies"])
        out["comments"] = dict([
            ("threads", len(threads)),
            ("open", sum(1 for t in threads if t["status"] == "open")),
            ("resolved", sum(1 for t in threads if t["status"] == "resolved")),
            ("replies", replies),
            ("by_author", dict(authors)),
            ("items", threads),
        ])
    dois, urls = extract_links(lines)
    out["links"] = dict([
        ("dois", [{"doi": d, "line": n} for d, n in dois.items()]),
        ("urls", [{"url": u, "line": n} for u, n in urls.items()]),
    ])
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")


def cmd_links(args):
    _, lines, _, _ = load(args.file, "accepted")
    dois, urls = extract_links(lines)
    for d, n in dois.items():
        print("L%-5d doi  %s  %s" % (n, d, "-" if args.no_check else check_doi(d)))
    for u, n in urls.items():
        print("L%-5d url  %s  %s" % (n, u, "-" if args.no_check else check_url(u)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("text", cmd_text), ("sweep", cmd_sweep)):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--mode", choices=("accepted", "base", "marked"), default="accepted")
        p.set_defaults(fn=fn)
    p = sub.add_parser("links")
    p.add_argument("file")
    p.add_argument("--no-check", action="store_true", help="list the links without contacting any host")
    p.set_defaults(fn=cmd_links)
    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
