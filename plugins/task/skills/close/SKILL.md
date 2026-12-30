---
name: close
description: Close a finished or dropped task. Checks that nothing would be lost, says where the result is, then removes SPEC.md, progress.txt, the task's own worktree and branch, and its link in the folder of active tasks. Use when every check in the task's definition of done has passed, or when the person asks to close or drop a task
argument-hint: "[folder, if not this one] [dropped]"
---

Close the task in this folder, unless another is named here: $ARGUMENTS

Run this without being asked only when every check in the definition of done has passed. A task is dropped only on the person's word. Either way, remove what step 3 names only if step 1 finds nothing that would be lost.

## 1. Check that nothing would be lost

Read `SPEC.md` and `progress.txt`. If they aren't here, look in the other worktrees and ask which task is meant. The task has its own worktree and branch only if `progress.txt` says they were made for it.

Remove nothing, say what you found and ask, if any of these is true:

- A part of the definition of done doesn't hold when you run its check, and the person hasn't said the task is dropped.
- The task's own worktree has work that is nowhere else in `git status --porcelain --ignored`. Ignored files count unless they can be regenerated: git deletes them with the worktree and doesn't warn.
- The branch, or the worktree's `HEAD` if that differs, has commits that are nowhere else. After `git fetch`, `git branch -a --contains <commit>` must list another branch, local or remote, or `gh pr view` must show that commit merged. A remote branch counts only if `git ls-remote --heads <remote> <branch>` still lists it, because a fetch keeps the name of a branch that was deleted on the remote. This holds for a dropped task too.

If the person's CLAUDE.md names a folder of links to active tasks, find this task's link now, because it can't be matched once the folder is gone. Write both paths out in full, because a `~` inside quotes doesn't expand, and keep the slash after the links folder:

```bash
find '<links folder>/' -maxdepth 1 -type l -exec test {} -ef '<task folder>' \; -print
```

## 2. Say where the result is

Before the first command that removes anything, write to the person: the path, branch, commit or pull request, and whatever in `progress.txt` still matters and is written nowhere else, such as an open question.

## 3. Remove

**The task's own worktree and branch**: in one command from the main checkout, because this session's folder goes too. Both files go with the worktree.

```bash
cd '<main checkout>' && git worktree remove '<worktree>' && git branch -d <branch>
```

If `-d` refuses a branch whose commits step 1 found elsewhere, use `-D`. If git won't remove the worktree only because of `SPEC.md` and `progress.txt`, delete those two and run it again. Never use `--force`: for any other refusal, say why and ask.

**No worktree of its own**: remove `SPEC.md` and `progress.txt`, and nothing else in the folder.

**The task's link**, if step 1 found one, once the files are gone: `rm '<link>'`, with no slash after it and never `-r`.

**In a git repo, last**, if no other worktree in `git worktree list` has these files, take out the four lines start added:

```bash
cd '<main checkout>'
exclude=$(git rev-parse --git-path info/exclude)
awk '/^# task plugin$/{n=4} n>0{n--; next} 1' "$exclude" > "$exclude.new" && mv "$exclude.new" "$exclude"
```

Leave remote branches and sessions alone.

End with one message that says what was removed and repeats step 2 in full. The person may not see what you write between commands, so never point back to it.
