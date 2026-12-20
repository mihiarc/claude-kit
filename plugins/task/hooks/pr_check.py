"""Refuse `gh pr create` when the body has no line starting `Verified by:`.

A refusal is JSON on stdout with exit 0. Any failure must exit 1, which never
blocks; hooks.json turns Python's exit 2 for a missing script into 1.
"""

import json
import os
import re
import sys

LINE = re.compile(r"^Verified by:", re.M)
# Where the body can't be read, the line may still be visible in the command,
# after a quote or a literal \n.
LINE_IN_SOURCE = re.compile(r"""(?:^|["']|\\n)Verified by:""", re.M)
UNKNOWN = "\0"  # stands for text only the shell can produce

KEYWORDS = {"if", "then", "elif", "else", "while", "until", "do", "!", "{", "time"}
WRAPPERS = {"builtin", "command", "env", "exec", "nice", "nohup", "sudo", "timeout"}
ASSIGNMENT = re.compile(r"\w+\+?=")
TAKES_VALUE = {
    "--assignee", "--base", "--body", "--body-file", "--head", "--label",
    "--milestone", "--project", "--recover", "--repo", "--reviewer",
    "--template", "--title",
}
SHORT = {
    "a": "--assignee", "B": "--base", "b": "--body", "F": "--body-file",
    "H": "--head", "l": "--label", "m": "--milestone", "p": "--project",
    "R": "--repo", "r": "--reviewer", "T": "--template", "t": "--title",
    "h": "--help",
}

FIX = (
    "Add a line that starts `Verified by:` and says what was run and what it "
    "showed, or `Verified by: none` and the reason. Then run the command again."
)
MISSING = "The pull request body has no line starting `Verified by:`. " + FIX
UNREADABLE = (
    "The pull request body can't be read from this command. Write it to a file "
    "in an earlier command and pass that with --body-file. " + FIX
)


class Files:
    """Files as they are now, except those this command writes before gh runs."""

    def __init__(self, cwd):
        self.cwd, self.written = cwd, set()

    def path(self, name):
        return os.path.normpath(os.path.join(self.cwd, os.path.expanduser(name)))

    def read(self, name):
        path = self.path(name)
        if UNKNOWN in name or path in self.written:
            return None
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return None


class Command:
    def __init__(self):
        self.words = []
        self.stdin = None  # ("text", str) or ("file", path)
        self.piped_from = None
        self.inner = []  # commands in its substitutions, which run first


class Parser:
    """Split shell source into commands. Covers quoting, substitutions,
    heredocs, redirects and comments; not `eval` or `bash -c`."""

    def __init__(self, source, files):
        self.s, self.i, self.files = source, 0, files

    def commands(self, closing=False):
        """Read to the end, or to the `)` that closes a substitution."""
        s, found, current, heredocs, depth = self.s, [], Command(), [], 0

        def end(pipe=False):
            nonlocal current
            done, current = current, Command()
            if done.words or done.stdin:
                found.append(done)
                if pipe:
                    current.piped_from = done

        while self.i < len(s):
            c = s[self.i]
            if c == "\n":
                self.i += 1
                end()
                for command, word, strip in heredocs:
                    command.stdin = ("text", self.heredoc(word, strip))
                heredocs = []
            elif c in " \t\r":
                self.i += 1
            elif s.startswith("\\\n", self.i):
                self.i += 2
            elif c == "#":
                while self.i < len(s) and s[self.i] != "\n":
                    self.i += 1
            elif c == ")" and closing and depth == 0:
                self.i += 1
                break
            elif c in "()":
                depth += 1 if c == "(" else -1
                self.i += 1
                end()
            elif c in ";|&" and not s.startswith("&>", self.i):
                operator = re.compile(r"\|\||&&|\|&|;+|\||&").match(s, self.i).group()
                self.i += len(operator)
                end(pipe=operator in ("|", "|&"))
            elif redirect := re.compile(r"\d*(<<<|<<-?|<>|<&|<(?!\()|&?>>?[&|]?(?!\())").match(s, self.i):
                operator = redirect.group(1)
                self.i = redirect.end()
                while self.i < len(s) and s[self.i] in " \t":
                    self.i += 1
                target = self.word(current)
                if operator in ("<<", "<<-"):
                    heredocs.append((current, target, operator == "<<-"))
                elif operator == "<<<":
                    current.stdin = ("text", target)
                elif operator == "<":
                    current.stdin = ("file", target)
                elif ">" in operator:
                    self.files.written.add(self.files.path(target))
            else:
                current.words.append(self.word(current))
        end()
        return found

    def heredoc(self, delimiter, strip):
        lines = []
        while self.i < len(self.s):
            line, _, _ = self.s[self.i:].partition("\n")
            self.i += len(line) + 1
            if strip:
                line = line.lstrip("\t")
            if line == delimiter:
                break
            lines.append(line + "\n")
        return "".join(lines)

    def word(self, command):
        s, out, quoted, start = self.s, [], False, self.i
        while self.i < len(s):
            c = s[self.i]
            if quoted and c == '"':
                quoted = False
                self.i += 1
            elif c == "\\":
                following = s[self.i + 1:self.i + 2]
                if following != "\n":
                    out.append(following if not quoted or following in '$`"\\' else c + following)
                self.i += 2
            elif c == "`":
                close = re.compile(r"(?:[^`\\]|\\.)*", re.S).match(s, self.i + 1).end()
                source = re.sub(r"\\([`\\$])", r"\1", s[self.i + 1:close])
                self.i = close + 1
                out.append(self.substitution(Parser(source, self.files).commands(), command))
            elif s.startswith("$((", self.i):
                close = s.find("))", self.i)
                self.i = len(s) if close < 0 else close + 2
                out.append(UNKNOWN)
            elif s.startswith("$(", self.i) or (not quoted and s[self.i:self.i + 2] in ("<(", ">(")):
                self.i += 2
                value = self.substitution(self.commands(closing=True), command)
                out.append(value if c == "$" else UNKNOWN)
            elif c == "$" and (name := re.compile(r"\$(\{[^}]*\}|\w+|[@*#?!$-])").match(s, self.i)):
                self.i = name.end()
                out.append(UNKNOWN)
            elif quoted:
                out.append(c)
                self.i += 1
            elif c == '"':
                quoted = True
                self.i += 1
            elif c == "'" or s.startswith("$'", self.i):
                pattern = r"'([^']*)'?" if c == "'" else r"\$'((?:[^'\\]|\\.)*)'?"
                match = re.compile(pattern, re.S).match(s, self.i)
                self.i = match.end()
                out.append(match.group(1) if c == "'" else unescape(match.group(1)))
            elif c in " \t\r\n;|&()<>" and self.i > start:
                break
            else:
                out.append(c)
                self.i += 1
        return "".join(out)

    def substitution(self, inner, command):
        command.inner += inner
        text = output(inner[0], self.files) if len(inner) == 1 else None
        return UNKNOWN if text is None else text.rstrip("\n")


def unescape(text):
    escapes = {"n": "\n", "t": "\t", "r": "\r"}
    return re.sub(r"\\(.)", lambda m: escapes.get(m.group(1), m.group(1)), text, flags=re.S)


def stdin(command, files):
    if command.stdin:
        kind, value = command.stdin
        return value if kind == "text" else files.read(value)
    return output(command.piped_from, files) if command.piped_from else None


def from_file(command):
    return command.words[:1] == ["cat"] and len(command.words) > 1 or (
        command.stdin is not None and command.stdin[0] == "file")


def output(command, files):
    """What a command prints, for the few that only pass text along."""
    words = command.words
    if not words or words == ["cat"] or words == ["cat", "-"]:
        return stdin(command, files)
    if words[0] == "cat":
        texts = [files.read(name) for name in words[1:]]
        return None if None in texts else "".join(texts)
    if words[0] == "echo":
        return " ".join(words[1:])
    if words[0] == "printf" and len(words) == 2:
        return unescape(words[1])
    return None


def arguments(words):
    """The words after `gh`, as positional words and options."""
    positional, options, rest = [], {}, iter(words)
    for word in rest:
        if word.startswith("--"):
            name, equals, value = word.partition("=")
            if name in TAKES_VALUE and not equals:
                value = next(rest, "")
            options[name] = value
        elif word.startswith("-") and len(word) > 1:
            for at, letter in enumerate(word[1:], 2):
                name = SHORT.get(letter, "-" + letter)
                if name in TAKES_VALUE:
                    options[name] = word[at:].removeprefix("=") or next(rest, "")
                    break
                options[name] = ""
        else:
            positional.append(word)
    return positional, options


def program(words):
    """Drop what may come before the program: keywords, assignments, wrappers."""
    wrapped = False
    while words and (
        words[0] in KEYWORDS | WRAPPERS
        or ASSIGNMENT.match(words[0])
        or (wrapped and re.match(r"[-\d]", words[0]))
    ):
        wrapped = wrapped or words[0] in WRAPPERS
        words = words[1:]
    return words


def refusal(commands, source, files):
    """The reason to refuse, or None."""
    for command in commands:
        reason = refusal(command.inner, source, files)
        if reason:
            return reason
        words = program(command.words)
        if words[:1] == ["cd"] and len(words) == 2:
            files.cwd = files.path(words[1])
        if not words or os.path.basename(words[0]) not in ("gh", "gh.exe"):
            continue
        positional, options = arguments(words[1:])
        if positional[:2] not in (["pr", "create"], ["pr", "new"]):
            continue
        if "--help" in options or "--dry-run" in options:
            continue

        written = True  # the body's text is all in the command itself
        if "--body" in options:
            body = options["--body"]
            written = not any(from_file(inner) for inner in command.inner)
        elif options.get("--body-file") == "-":
            body = stdin(command, files)
            written = not from_file(command.piped_from or command)
        elif "--body-file" in options:
            body = files.read(options["--body-file"])
            written = False
        else:
            body = UNKNOWN if any(UNKNOWN in word for word in positional) else ""
        unreadable = body is None or UNKNOWN in body
        if LINE.search(body or ""):
            continue
        # A file may be written, or a variable set, earlier in this command.
        if (unreadable or not written) and LINE_IN_SOURCE.search(source):
            continue
        return UNREADABLE if unreadable else MISSING
    return None


def main():
    event = json.load(sys.stdin)
    source, files = event["tool_input"]["command"], Files(event.get("cwd") or os.getcwd())
    reason = refusal(Parser(source, files).commands(), source, files)
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))


if __name__ == "__main__":
    main()
