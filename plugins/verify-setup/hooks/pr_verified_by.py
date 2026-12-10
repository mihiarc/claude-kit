#!/usr/bin/env python3
"""PreToolUse hook for Bash: refuse `gh pr create` when the PR body has no `Verified by:` line.

The rule it enforces: every PR body ends with a `Verified by:` line naming what ran and what it
showed, or `none` with the reason. The hook reads the body from `--body`/`-b` or from
`--body-file`/`-F`. A body it cannot read (`--fill`, `--web`, the editor, a file on stdin or a
file that is missing) is refused too, with the form to use. Any other command passes untouched,
and a command the hook cannot parse passes, since the hook is a check and not a sandbox.
"""
import json
import os
import re
import shlex
import sys

LINE = re.compile(r"^\s*Verified by:\s*\S", re.MULTILINE)
SEPARATORS = {";", "&&", "||", "|", "&"}


def segments(command):
    """The command's simple commands, as token lists. shlex keeps a quoted or heredoc-built
    body as one token, so the text of a body is never split on the separators inside it."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    current, out = [], []
    for token in lexer:
        if token in SEPARATORS:
            out.append(current)
            current = []
        else:
            current.append(token)
    out.append(current)
    return [s for s in out if s]


def pr_create_args(tokens):
    """The arguments after `gh pr create`, or None when the tokens are another command."""
    i = 0
    while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
        i += 1
    if i >= len(tokens) or os.path.basename(tokens[i]) != "gh":
        return None
    rest, words = tokens[i + 1:], []
    j = 0
    while j < len(rest) and len(words) < 2:
        if rest[j] in ("-R", "--repo"):
            j += 2
            continue
        if rest[j].startswith("-"):
            j += 1
            continue
        words.append(rest[j])
        j += 1
    return rest if words == ["pr", "create"] else None


def body_of(args, cwd):
    """(body text, None) or (None, why it cannot be read)."""
    body = path = None
    i = 0
    while i < len(args):
        a = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None
        if a in ("--body", "-b") and nxt is not None:
            body, i = nxt, i + 1
        elif a.startswith("--body="):
            body = a.split("=", 1)[1]
        elif a in ("--body-file", "-F") and nxt is not None:
            path, i = nxt, i + 1
        elif a.startswith("--body-file="):
            path = a.split("=", 1)[1]
        i += 1
    if body is not None:
        return body, None
    if path is None:
        return None, "it gives no --body or --body-file, so the body cannot be checked"
    if path == "-":
        return None, "it reads the body from stdin, which cannot be checked"
    full = os.path.expanduser(path)
    if not os.path.isabs(full):
        full = os.path.join(cwd or os.getcwd(), full)
    try:
        with open(full, encoding="utf-8", errors="replace") as f:
            return f.read(), None
    except OSError:
        return None, f"its body file {path} cannot be read yet"


def check(command, cwd):
    """A reason to refuse the command, or None to let it pass."""
    if "gh" not in command or "create" not in command:
        return None
    try:
        parts = segments(command)
    except ValueError:
        return None
    for tokens in parts:
        args = pr_create_args(tokens)
        if args is None:
            continue
        body, why = body_of(args, cwd)
        if why:
            return (f"This `gh pr create` was refused because {why}. Write the body to a file "
                    "and pass it with --body-file (or pass --body), ending with a "
                    "`Verified by:` line.")
        if not LINE.search(body):
            return ("This `gh pr create` was refused because the PR body has no `Verified by:` "
                    "line. End the body with `Verified by:` and what ran and what it showed, "
                    "or `Verified by: none` and the reason.")
    return None


def main():
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    if event.get("tool_name") != "Bash":
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    reason = check(command, event.get("cwd"))
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
