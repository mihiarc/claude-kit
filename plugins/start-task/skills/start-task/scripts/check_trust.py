#!/usr/bin/env python3
"""Say whether Claude Code trusts a folder, before a background session starts there.

Usage:
    python3 check_trust.py <folder> [--config <path to .claude.json>]

`claude --bg` checks workspace trust before it starts, and with no one there to answer the
trust prompt it exits with "Workspace not trusted". This reads the trust Claude Code has
stored, and never writes it.

Trust is keyed to the repository root in a git repo (the main checkout's root for a
worktree) and to the folder a session starts in outside one. Outside a repo it also covers
the folders below the trusted one. It is stored as projects["<path>"].hasTrustDialogAccepted
in ~/.claude.json.

Prints one line and exits:
  0  trusted: <the path whose trust covers the folder>
  1  not trusted: <the path to run `claude` in once, interactively, to trust it>
  2  the folder doesn't exist, or the config can't be read, so trust is unknown
"""

import argparse
import json
import os
import subprocess
import sys


def git(folder, *args):
    """Output of a git command run in folder, or None outside a repo."""
    try:
        r = subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def repo_root(folder):
    """The path trust is keyed to when folder is in a git repo: the main checkout's root,
    also for a linked worktree. None outside a repo."""
    if git(folder, "rev-parse", "--is-inside-work-tree") != "true":
        return None
    common = git(folder, "rev-parse", "--git-common-dir")  # relative to folder on older git
    if common:
        common = os.path.normpath(os.path.join(folder, common))
        if os.path.basename(common) == ".git":
            return os.path.dirname(common)
    return git(folder, "rev-parse", "--show-toplevel")


def spellings(path):
    """The path as written and with symlinks resolved, since either may be the stored key."""
    out = [os.path.abspath(path)]
    real = os.path.realpath(path)
    if real not in out:
        out.append(real)
    return out


def trusted(projects, path):
    return any(projects.get(p, {}).get("hasTrustDialogAccepted") is True for p in spellings(path))


def check(folder, projects):
    """(trusted?, path): the path whose trust covers folder, or the one to trust."""
    folder = os.path.abspath(os.path.expanduser(folder))
    root = repo_root(folder)
    if root:
        return trusted(projects, root), root
    # Outside a repo the nearest trusted ancestor counts. An entry stored as false on a
    # subfolder doesn't stop the walk: a session started there was covered by its parent.
    d = folder
    while True:
        if trusted(projects, d):
            return True, d
        parent = os.path.dirname(d)
        if parent == d:
            return False, folder
        d = parent


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--config", default=os.path.expanduser("~/.claude.json"))
    a = ap.parse_args(argv)
    if not os.path.isdir(os.path.expanduser(a.folder)):
        print(f"no such folder: {a.folder}")
        return 2
    try:
        with open(a.config, encoding="utf-8") as f:
            projects = json.load(f).get("projects") or {}
    except (OSError, ValueError) as e:
        print(f"trust unknown: can't read {a.config} ({e.__class__.__name__})")
        return 2
    ok, path = check(a.folder, projects)
    if ok:
        print(f"trusted: {path}")
        return 0
    print(f"not trusted: {path}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
