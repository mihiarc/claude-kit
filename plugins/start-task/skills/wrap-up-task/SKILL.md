---
name: wrap-up-task
description: Tidy up after a task that ran in its own Claude Code session, once its work is merged or the user has dropped it. Check that the task's worktree has nothing uncommitted or unpushed and that a merged PR merged at the branch's head, stop the task's session, then delete its worktree, its local branch and its remote branch; for a task with no git repo, stop its session and clear its progress record, leaving its folder alone. Use when a task's PR has merged, when the user drops a task, or when they ask to clean up, wrap up or close out a finished task or its worktree. Not for a task that is pausing or handed on (it keeps its worktree and record), or for deleting anything the task did not create.
metadata:
  author: mihiarc
  version: "1.1.0"
---

# wrap-up-task

Tidy up **one finished task**: a task whose work is merged, or that the user has dropped. This
needs no further word from the user, because every deletion here is of something the task
created and the checks below show that nothing is lost. A task that is only pausing, or whose
work is handed on, keeps its worktree, its branches and its record.

When the user keeps a board of open tasks shared by staff sessions (the sanbo plugin's), the
fukukan session wraps the task up by its own steps: it holds the task's record until its result
is recorded, and closes the task on the board. Tell fukukan instead of doing this yourself (the
staff skill says how to reach it).

## A task in a git repo

1. **Check its worktree.** `git status` in the worktree shows nothing uncommitted. For merged
   work, the PR merged at the branch's head: `gh pr view <n> --json state,headRefOid` shows
   `MERGED` and a `headRefOid` equal to the worktree's `git rev-parse HEAD`. For dropped work,
   `git fetch --prune`, then `git rev-list --count origin/<branch>..HEAD` is 0 (compare against
   `origin/<branch>`, since a worktree's branch often has no upstream; a missing
   `origin/<branch>` fails the check, unless the user said to discard the work).
2. **If a check fails, stop here.** Tell the user what is left (the uncommitted files, the
   unpushed commits, or the commits made after the merge) and delete nothing.
3. **Stop its session**: `claude stop <id>`. An interactive session has no id; ask the user to
   exit it.
4. **Delete what the task created**, in this order: its worktree (`claude rm <id>` when the
   session created it, otherwise `git worktree remove <path>`), its local branch if it remains
   (`git branch -D <branch>`, safe once step 1 passed), then its remote branch
   (`gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/<branch>`; skip it when the host
   already deleted the branch after the merge).
5. **Say in one line** what was stopped and deleted.

## A task with no repo

It has no worktree, branch or PR. Its folder holds the user's own work.

1. **Check that it is finished**: what its record's Done when names is in place, or the user
   dropped it.
2. **Stop its session**, as above.
3. **Clear its record.** Remove the `## Progress` section from the task folder's
   `CLAUDE.local.md` and leave the rest of that file as it is, so the next session started
   there does not resume a finished task. If the file has more than one `## Progress` section,
   report it and clear nothing. Never delete the task's folder or any file in it.
4. **Say in one line** what was stopped and cleared.
