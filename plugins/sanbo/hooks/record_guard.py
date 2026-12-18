#!/usr/bin/env python3
"""A PreToolUse hook: refuse Edit, Write, MultiEdit and NotebookEdit on the record the staff share
(the board, the progress list, the parked list and the mail rules file), and refuse a Bash command that names one of
those files unless it only reads it or runs the writer script.

The writer script (skills/sanbo/scripts/projects.py write) takes the record's lock; these tools
don't, and a read-change-write that two sessions run at once silently loses one of them. Exit 2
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


def bash_refusal(command: str, cwd: str, files: list, depth: int = 0) -> str:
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
                why = bash_refusal(text, cwd, files, depth + 1)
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
        if any(w.endswith("projects.py") for w in seg):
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


def reason(event: dict) -> str:
    tool = event.get("tool_name", "")
    inp = event.get("tool_input") or {}
    cwd = event.get("cwd") or os.getcwd()
    files = guarded()
    if tool in FILE_TOOLS:
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        if path and any(same(resolve(path, cwd), f) for f in files):
            return f"{tool} on {path}"
        return ""
    if tool == "Bash":
        why = bash_refusal(inp.get("command") or "", cwd, files)
        return f"this command names the record and {why}" if why else ""
    return ""


def main() -> int:
    try:
        event = json.load(sys.stdin)
        why = reason(event)
    except Exception:
        return 0
    if not why:
        return 0
    print(f"Refused: {why}. The board, the progress list, the parked list and the mail rules are shared by the staff sessions, "
          f"so every change goes through the writer script, which locks the record: "
          f"python3 -I {SCRIPT} write --help. Reading them is fine (cat, grep, sed -n, the script's brief). "
          "The staff skill says which persona writes each kind of line.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
