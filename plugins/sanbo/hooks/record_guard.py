#!/usr/bin/env python3
"""A PreToolUse hook: refuse Edit, Write, MultiEdit and NotebookEdit on the record the staff share
(the board, the progress list, the parked list and the mail rules file) and on the user's work log, and refuse a Bash
command that names one of those files unless it only reads it or runs the file's writer script.

The writer script (skills/sanbo/scripts/projects.py write) takes the record's lock, and shoki's
(skills/shoki/scripts/worklog.py) takes the work log's; these tools don't, and a read-change-write that two sessions run at once silently loses one of them. Exit 2
blocks the call and shows the reason to Claude. Anything this hook can't read lets the call
through, so a fault here never stops work outside the record.

The Bash check reads the command's words, line by line, following `cd` and looking inside
`bash -c` and wrappers such as `env` or `xargs`. It can't see a path built while the command runs
(a variable set inside the command, a file name piped into `xargs`, a script that writes the file):
those writes are a gap.
"""
import importlib.util
import json
import os
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "sanbo" / "scripts" / "projects.py"
WORKLOG_SCRIPT = ROOT / "skills" / "shoki" / "scripts" / "worklog.py"
FILE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
READS = {"cat", "head", "tail", "grep", "egrep", "fgrep", "rg", "wc", "less", "more", "diff", "cmp",
         "ls", "stat", "file", "test", "[", "md5", "shasum", "sha256sum", "realpath", "nl", "sort", "uniq",
         "cut", "column", "bat", "echo", "printf", "jq", "open", "code", "basename", "dirname", "readlink"}
GIT_READS = {"diff", "log", "show", "status", "blame", "grep", "ls-files"}
SHELLS = {"bash", "sh", "zsh", "dash", "eval"}
WRAPPERS = {"env", "xargs", "nohup", "time", "command", "exec", "nice", "sudo", "builtin"}
SPLIT_CHARS = set("();|&\n")
REDIRECT = re.compile(r"^\d*(>|>>|>\||&>|&>>)$")


def projects():
    spec = importlib.util.spec_from_file_location("sanbo_projects", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def guarded() -> list:
    paths = projects().record_paths()
    return [paths["board"], paths["progress"], paths["parked"], paths["rules"]]


def guarded_log() -> list:
    """The work log and its lock file."""
    log = projects().record_paths()["worklog"]
    return [log, log.parent / (log.name + ".lock")]


def same(a: Path, b: Path) -> bool:
    try:
        if a.exists() and b.exists():
            return os.path.samefile(a, b)
    except OSError:
        pass
    ra, rb = os.path.realpath(a), os.path.realpath(b)
    return ra == rb or (sys.platform == "darwin" and ra.casefold() == rb.casefold())


def resolve(word: str, cwd: str) -> Path:
    word = os.path.expandvars(os.path.expanduser(word))
    p = Path(word)
    return p if p.is_absolute() else Path(cwd or ".") / p


def hits(word: str, cwd: str, files: list) -> bool:
    if not word or word.startswith("-") and "=" not in word:
        return False
    word = word.split("=", 1)[1] if word.startswith("-") else word
    word = os.path.expandvars(os.path.expanduser(word))
    names = {f.name.casefold() for f in files}
    if not any(n in word.casefold() for n in names):
        return False
    target = resolve(word, cwd)
    return any(same(target, f) for f in files)


def words(command: str) -> list:
    """The command's words, with a newline outside quotes kept as a separator like `;`."""
    lex = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    lex.commenters = ""
    return list(lex)


def segments(command: str) -> list:
    try:
        toks = words(command)
    except ValueError:
        toks = command.replace("\n", " ; ").split()
    segs, cur = [], []
    for t in toks:
        if t and set(t) <= SPLIT_CHARS:
            segs.append(cur)
            cur = []
        else:
            cur.append(t)
    segs.append(cur)
    return [s for s in segs if s]


def bash_refusal(command: str, cwd: str, files: list, depth: int = 0, writer: str = "projects.py") -> str:
    """Why the command may not run, or "" when it only reads the record or names it not at all."""
    for seg in segments(command):
        while seg and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", seg[0]) or os.path.basename(seg[0]) in WRAPPERS):
            seg = seg[1:]
            while seg and seg[0].startswith("-"):
                seg = seg[1:]  # a wrapper's own options
        if not seg:
            continue
        prog = os.path.basename(seg[0])
        if prog in ("cd", "pushd") and len(seg) > 1:
            cwd = str(resolve(seg[1], cwd))
            continue
        if prog in SHELLS and depth < 3:
            inner = seg[1:] if prog == "eval" else [w for k, w in enumerate(seg) if k and seg[k - 1].startswith("-") and "c" in seg[k - 1]]
            for text in inner:
                why = bash_refusal(text, cwd, files, depth + 1, writer)
                if why:
                    return why
        named = [k for k, w in enumerate(seg) if hits(w, cwd, files)]
        if not named:
            continue
        for k in named:
            if k > 0 and REDIRECT.match(seg[k - 1]):
                return "it redirects output into the record"
        for k, w in enumerate(seg):
            if (w.startswith(">") or re.match(r"^\d>", w)) and hits(w.lstrip("0123456789&>|"), cwd, files):
                return "it redirects output into the record"
        if any(w.endswith(writer) for w in seg):
            continue  # the writer script, which takes the lock
        if prog in ("awk", "gawk") and any(w == "inplace" or w.endswith("inplace") for w in seg[1:]):
            return "awk -i inplace edits the file in place"
        if prog in ("awk", "gawk") or prog == "git" and len(seg) > 1 and seg[1] in GIT_READS:
            continue
        if prog in ("sed", "gsed") and any(w == "-i" or w.startswith("-i") or w.startswith("--in-place")
                                           or (w.startswith("-") and not w.startswith("--") and "i" in w[1:])
                                           for w in seg[1:]):
            return "sed -i edits the file in place"
        if prog in ("sed", "gsed"):
            continue
        if prog == "cp" and not hits(seg[-1], cwd, files):
            continue  # copying the record somewhere else reads it
        if prog in READS:
            continue
        return f"`{prog}` may change it"
    return ""


def reason(event: dict) -> tuple:
    """(why, which): why the call may not run, and `record` or `worklog` for the file it touches; ("", "") when it may."""
    tool = event.get("tool_name", "")
    inp = event.get("tool_input") or {}
    cwd = event.get("cwd") or os.getcwd()
    sets = (("record", guarded(), "projects.py"), ("worklog", guarded_log(), "worklog.py"))
    if tool in FILE_TOOLS:
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        for which, files, _ in sets:
            if path and any(same(resolve(path, cwd), f) for f in files):
                return f"{tool} on {path}", which
        return "", ""
    if tool == "Bash":
        for which, files, writer in sets:
            why = bash_refusal(inp.get("command") or "", cwd, files, writer=writer)
            if why:
                return f"this command names the {'record' if which == 'record' else 'work log'} and {why}", which
    return "", ""


def main() -> int:
    try:
        event = json.load(sys.stdin)
        why, which = reason(event)
    except Exception:
        return 0
    if not why:
        return 0
    if which == "worklog":
        print(f"Refused: {why}. The work log is the user's private record of finished work, kept by shoki, so every "
              f"change goes through its script, which locks the log and keeps backups (.work-log-backups/): "
              f"python3 -I {WORKLOG_SCRIPT} --help. Never edit the log or its .lock file by hand. Reading it is fine "
              "(cat, grep, sed -n).", file=sys.stderr)
        return 2
    print(f"Refused: {why}. The board, the progress list, the parked list and the mail rules are shared by the staff sessions, "
          f"so every change goes through the writer script, which locks the record: "
          f"python3 -I {SCRIPT} write --help. Reading them is fine (cat, grep, sed -n, the script's brief). "
          "The staff skill says which persona writes each kind of line.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
