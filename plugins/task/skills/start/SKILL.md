---
name: start
description: Settle the spec for one task, write SPEC.md and progress.txt, and get the command that starts a fresh session on it. Use when the person asks to start a task or set one up for a fresh session
argument-hint: "[what the task is]"
---

Set up a task for a fresh session to do. Do none of the task itself here. The task: $ARGUMENTS

## 1. Settle the spec

Look at what the task touches, then interview the person until you can write these four parts without guessing:

- **Purpose**: which of the person's objectives the task serves. If they have none written down, ask what the task is for. Never invent one.
- **Task**: what to do, and what has been decided.
- **Definition of done**: an end state, and the check that proves each part. It is given to `/goal`, whose evaluator sees only the conversation, so each check must be something Claude can run or show there. Keep it under 3,000 characters.
- **Out of scope**: what to leave alone.

Show the whole spec and wait for the person to agree to it. Until then, create nothing.

## 2. Make the folder

**In a git repo**, give the task its own worktree inside the main checkout, where Claude Code keeps its own. Don't use `claude --worktree`: it can remove the worktree at exit with both files in it.

```bash
cd '<main checkout>' && git worktree add -b <name> .claude/worktrees/<name> <base>
```

The base is the default branch, freshly fetched, unless the task builds on other work. If the task needs uncommitted or gitignored files, the worktree won't have them: ask what to do.

Then, in the worktree, keep both files and the worktrees folder out of git. The first line covers a repo that tracks its own file of either name.

```bash
git ls-files -z ':(icase)SPEC.md' ':(icase)progress.txt' | xargs -0 git update-index --skip-worktree
exclude=$(git rev-parse --git-path info/exclude) && mkdir -p "$(dirname "$exclude")"
if ! grep -qx '# task plugin' "$exclude" 2>/dev/null; then
  { printf '# task plugin\n/SPEC.md\n/progress.txt\n/.claude/worktrees/\n'; cat "$exclude" 2>/dev/null; } > "$exclude.new"
  mv "$exclude.new" "$exclude"
fi
```

After step 3, `git status --porcelain` must be empty in the worktree, and must not list `.claude/worktrees/` in the main checkout. If it lists either file, the repo's own `.gitignore` brings it back: tell the person, and have `progress.txt` say never to commit them.

**With no repo**, use the current folder, or the one the person names. If it already has either file, ask before touching it.

## 3. Write the files

- `SPEC.md`: a title, then the four parts as `##` headings with exactly the names above.
- `progress.txt`: free-form notes. Start it with the worktree, branch and base commit made for this task, if any, since `/task:close` relies on that; what came up here that the fresh session needs and the spec doesn't say, such as a tracked file now hidden behind `SPEC.md` (`git show HEAD:SPEC.md`); and what comes next.

Then, if the person's CLAUDE.md names a folder of links to active tasks, add this task's link. Name it as their CLAUDE.md says. If it doesn't say, use `<repo>--<name>`, or the folder's own name with no repo. Write both paths out in full, because a `~` inside quotes doesn't expand:

```bash
links='<links folder>'; link="$links/<link name>"
mkdir -p "$links"
if [ -e "$link" ] || [ -L "$link" ]; then ls -ld "$link"; else ln -s '<task folder>' "$link"; fi
```

If it prints anything, the name is taken: pick another unless that is already this task's link.

## 4. Give the command

Don't run it. Give it with only the folder filled in, to run in a new terminal, and say that `/task:close` ends the task.

```bash
cd '<folder>' && claude "/goal Read SPEC.md and progress.txt before anything else. As you work, keep progress.txt current: what happened, what was tried and failed, what needs my input, what comes next. Change SPEC.md only on my word. The goal is met when every part of the definition of done below holds and its check has been run and shown here, or when you can't go on without me and have said why.
$(awk '/^## /{p=/^## Definition of done/} p' SPEC.md)"
```
