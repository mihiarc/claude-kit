"""The chief-of-staff questions file: where it is, and how its parts are read.

digest.py and archive.py share these, so they read the file the same way. The formats are in
`references/file-format.md`. Nothing here writes a file.
"""
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path

SOURCE = Path(os.environ.get("COS_QUESTIONS", "~/.claude/chief-of-staff/questions.md")).expanduser()
RECENT_DAYS = 7  # closed records stay in the file this many days, then move to the month's archive

H2 = re.compile(r"^## (.+)")
H3 = re.compile(r"^### (.+)")
FENCE = re.compile(r"^\s*(```|~~~)")


def in_fence(lines: list) -> list:
    """For each line, whether it sits inside a fenced code block (a fence line itself counts as
    inside), so a `## ` or `### ` in quoted code is not taken for a heading."""
    out, fence = [], False
    for line in lines:
        is_fence = bool(FENCE.match(line))
        out.append(fence or is_fence)
        fence = fence != is_fence
    return out


def split_file(text: str) -> list:
    """[(section, lines, first line number)], `_head` first; each section after it starts with its
    `## ` line. Joining every section's lines with newlines gives back the text exactly."""
    lines = text.split("\n")
    out, name, buf, start = [], "_head", [], 1
    for n, (line, code) in enumerate(zip(lines, in_fence(lines)), 1):
        m = None if code else H2.match(line)
        if m:
            out.append((name, buf, start))
            name, buf, start = m.group(1).strip(), [line], n
        else:
            buf.append(line)
    out.append((name, buf, start))
    return out


def iso(text: str) -> str:
    """text if it is a real YYYY-MM-DD date, else "": `2025-13-01` and `2026-1-5` don't count."""
    try:
        return text if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) and dt.date.fromisoformat(text) else ""
    except ValueError:
        return ""


def field(body: str, name: str) -> str:
    """The text after `**<name>:**` in a record, or ""."""
    m = re.search(r"\*\*" + re.escape(name) + r":\*\*\s*(.+)", body)
    return m.group(1).strip() if m else ""


def closed_on(body: str) -> str:
    """The date on an answered record's `**Answered**`, `**Settled**` or `**Dropped**` line, outside
    any code fence (a record may quote another record's line)."""
    lines = body.split("\n")
    body = "\n".join(line for line, code in zip(lines, in_fence(lines)) if not code)
    m = re.search(r"^\*\*(?:Answered|Settled|Dropped)\*\*\s*(\d{4}-\d{2}-\d{2})", body, flags=re.M)
    return iso(m.group(1)) if m else ""


def type_label(head: str) -> str:
    """A By work type subheading is `<Name> (<what it covers>)`, or `<Group>: <Name> (…)` to group
    types. The label is <Name>: `Building: data & science (estimators, …)` -> `Data & science`."""
    label = re.sub(r"\s*\(.*$", "", head).strip()
    label = label.split(":", 1)[1].strip() if ":" in label else label
    return label[:1].upper() + label[1:] if label else "Other"


def project_of(text: str) -> str:
    """The project an item names in its last sentence: `… State. Project.` -> `Project`."""
    m = re.search(r"\.\s+([A-Z][\w &/.()-]{1,40})\.\s*$", text.strip())
    return m.group(1).strip() if m else ""


def split_item(text: str) -> tuple:
    """First sentence as the title, the rest as detail."""
    m = re.match(r"(.+?[.:;])\s+(.+)", text)
    if not m or len(m.group(1)) < 12:
        return text, ""
    return m.group(1).rstrip(".:;"), m.group(2)


def item(line: str) -> "dict | None":
    """One `**Title.** State. Project.` item as {title, project, summary}, or None for a line that
    only points at numbered questions (they are records of their own)."""
    text = line.strip()
    head = re.split(r";\s+(?=\d+\b)", text)[0]
    if head != text:  # "<item>; 26 (Project)." points at questions after the item: keep the item
        text = head.rstrip(" .;") + "."
    if re.match(r"^\d+(\s*(,|to)\s*\d+)*\s*[.:(]", text):
        return None
    project = project_of(text)
    if project and text.rstrip().endswith(project + "."):
        text = text.rstrip()[: -len(project) - 1].rstrip()
    bold = re.match(r"\*\*(.+?)\*\*\s*(.*)$", text)
    title, rest = (bold.group(1).rstrip("."), bold.group(2)) if bold else split_item(text)
    return {"title": title, "project": project, "summary": rest}


def agent_list() -> "list | None":
    """Every session `claude agents --json --all` knows, finished ones included; None if the call
    fails, so a failure never reads as "no sessions"."""
    try:
        raw = subprocess.run(["claude", "agents", "--json", "--all"], capture_output=True, text=True, timeout=20).stdout
        data = json.loads(raw)
        return data if isinstance(data, list) else data["agents"]
    except Exception:
        return None


def live_sessions(data: "list | None" = None) -> list:
    """The sessions that haven't finished or stopped, one per name, from agent_list()."""
    data = (agent_list() if data is None else data) or []
    seen, out = set(), []
    for a in data:
        name = a.get("name") or ""
        status = a.get("status") or a.get("state") or ""
        if status in ("done", "stopped") or not name or name in seen:
            continue
        seen.add(name)
        out.append({"name": name, "status": status, "cwd": (a.get("cwd") or "").replace(str(Path.home()), "~"),
                    "kind": a.get("kind") or "", "id": a.get("id") or "", "sessionId": a.get("sessionId") or ""})
    return sorted(out, key=lambda s: s["name"])
