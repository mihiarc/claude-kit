# Sessions: dispatching, steering, wrapping up

Read this before dispatching a task, asking the user for a merge, or wrapping up a session.

## Dispatching a task

1. **Start it with `start-task`.** That skill sizes the task, creates its worktree (or, for a
   task with no repo, its task folder), writes its opening progress record and chooses the model
   and effort. Add to the record's Settled section
   that the session reports to `chief-of-staff` by SendMessage, with what to report and in how
   many words, and that it stops and reports when a command is denied rather than working
   around it.
2. **Launch it as a background session** from its worktree or task folder, with the name,
   model and effort start-task chose (`<repo>--<task>` in a repo, the task's slug without one):
   ```bash
   cd <folder> && claude --bg --name <name> --model <alias> --effort <level> "Start on the task in CLAUDE.local.md's Progress section."
   ```
   The user's CLAUDE.md may require a wrapper or an interactive launch for some kinds of work
   (cloud credentials, say); follow it.
3. **Confirm the name registered** with `claude agents --json --all`.
4. **Point the record it serves at the session**, so the file says who is on it.

## Steering

- **Turn a session's questions into records with a lean**, and relay each answer back to it.
- **A session's long runs don't depend on it.** If a report says it is waiting on a long run,
  that run should be detached with its log and exit marker in the task's progress record, so a
  fresh session can pick it up.
- **Every PR gets an independent review before the user is asked to merge it.** The reviewer
  didn't write it: a fresh subagent given the diff, the repo's CLAUDE.md rules and what to look
  for, told to confirm each finding in the code, and never given the author's conclusions; or
  the `code-review` skill at `high` in a fresh context (`max` and `ultra` only when the user
  asks). When a session reports a PR open without a review, run one and relay the confirmed
  findings. The author session fixes them, lets CI rerun at the new head, and adds a
  `Reviewed by:` line beside `Verified by:`: who reviewed, what they found and what was fixed,
  or `none` and why.
- **Merges, sends, deploys, applies, deletions and spending wait for the user's explicit word
  in this session**, per action. Tidying up after a finished task is the exception: it needs no
  word (Wrapping up a session). Before asking for a merge, check the PR: its CI state at the
  head, a `Verified by:` line in its body (the user's CLAUDE.md "Verification"), and a
  `Reviewed by:` line (above). Show all three in the merge table and say plainly when CI is
  failing or absent or a line is missing or says `none`. With
  the word, run the action at the tested head
  (`gh pr merge <n> --merge --match-head-commit <full sha>`). If the harness denies it, put the
  command under **Commands for you to run** and don't retry. A message to a person goes through
  the `human-handoff` skill as a draft the user reads, and goes out only on their word.

## Wrapping up a session

When a session's task is done (its work merged, handed on, or dropped by the user), or it says it
has updated its progress record and is ready to stop, wrap it up without asking. First tell
which kind of task it is, from its record in the folder the session runs in
(`scripts/digest.py record <folder>` shows its sections): start-task gives a
git task's record a `### Branch` section, and a no-repo task's record none. Then confirm with
`git -C <folder> rev-parse --is-inside-work-tree`: a git task prints `true`, and a no-repo task
fails with `not a git repository`. If the two disagree, git fails any other way (a missing
folder fails with `cannot change to`), or the record can't be found, report what you found and stop or clear
nothing. A task with no repo follows "A task with no repo" below.

1. **Check its worktree.** `git status` shows nothing uncommitted. For merged work, the PR
   merged at the branch's head: `gh pr view <n> --json state,headRefOid` shows `MERGED` and a
   `headRefOid` equal to the worktree's `git rev-parse HEAD`. For other work, `git fetch --prune`,
   then `git rev-list --count origin/<branch>..HEAD` is 0 (compare against `origin/<branch>`,
   since worktree branches often have no upstream; a missing `origin/<branch>` fails the check).
   If any check fails, report what's left instead of stopping the session or deleting anything.
2. **Stop it**: `claude stop <id>`. An interactive session has no id; ask the user to exit it.
3. **Once its work is merged or dropped, tidy up**: delete its worktree (`claude rm <id>` when
   the session created it, otherwise `git worktree remove <path>`), then its local branch if it
   remains (`git branch -D <branch>`, safe once step 1 passed), then its remote branch
   (`gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/<branch>`; skip it when GitHub already
   deleted the branch after the merge). Work that is handed on, or a session that is only
   pausing, keeps its worktree and branches.
4. Say in one line what was stopped and deleted, and add it to **Done**.

### A task with no repo

It has no worktree, branch or PR, so there is nothing of git to check or delete. Its folder holds
the user's own work.

1. **Check it is finished.** It is finished when what its record's Done when names is in place
   (the document, the draft in the user's mail, the filed form), or when the user dropped it. If it is
   only handed on or pausing, stop the session and keep its record.
2. **Stop it**: `claude stop <id>`. An interactive session has no id; ask the user to exit it.
3. **Once its work is done or dropped, clear its record**: remove the `## Progress` section from
   the task folder's `CLAUDE.local.md` and leave the rest of that file as it is (if the file has
   more than one `## Progress` section, report it and clear nothing), so the next
   session started there doesn't resume a finished task. That one section is the only thing
   tidying up removes. Never delete the task folder or any file in it, `CLAUDE.local.md`
   included, even when the cleared file is left empty.
4. Say in one line what was stopped and cleared, and add it to **Done**.
