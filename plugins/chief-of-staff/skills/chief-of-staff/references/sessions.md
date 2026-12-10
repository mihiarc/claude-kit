# Sessions: dispatching, steering, wrapping up

Read this before dispatching a task, asking the user for a merge, or wrapping up a session.

## Dispatching a task

1. **Start it with `start-task`.** That skill sizes the task, creates its worktree (or, for a
   task with no repo, its task folder), writes its opening progress record, chooses the model and
   effort, and records that the session reports to the session that launched it (this one).
2. **Launch it as a background session** from its worktree or task folder, with the name,
   model and effort start-task chose (`<repo>--<task>` in a repo, the task's slug without one):
   ```bash
   cd <folder> && claude --bg --name <name> --model <alias> --effort <level> "Start on the task in CLAUDE.local.md's Progress section."
   ```
   The user's CLAUDE.md may require a wrapper or an interactive launch for some kinds of work
   (cloud credentials, say); follow it.
3. **Confirm the name registered** with `claude agents --json --all`.
4. **Name the session on its topic's `Session:` line**, ending ` · Record: <folder>`, under the
   topic the gate gives it (SKILL.md, Holding work against the goals). When the task is a
   project's first (start-task, Step 1), add the project's `Outcome:` line beside it, with the
   outcome and end the user gave (`references/board.md`). Add a `Due` line for
   the task if the user gave a date (with its event only when the user names a deadline
   calendar: SKILL.md, Deadlines). Work that recurs on a schedule is not dispatched as a task:
   it becomes a skill or a scheduled task.

## Steering

- **A task another session started** arrives as start-task's notice: its topic, the session's
  name, its Why, its record's folder and, for a project's first task, the project's outcome and
  end. Apply the topic gate, check the folder holds the record (`projects.py record <folder>`),
  and add its `Session:` line and any `Outcome:` line. It still reports to the session
  that launched it, not to this one.
- **A milestone** (a stage done, a PR open, ready to stop) is held against the task's why before
  anything else in the report is acted on (SKILL.md, Holding work against the goals). Work that
  served no goal is raised with the user before the session goes on with it.
- **A session's question** is written in full in its own progress record under
  `### Waiting on the user` (start-task's records have that section). Check that it reads on its
  own and that its facts hold, then put a one-line `Decide:` with its lean and `Record:` on the
  board (SKILL.md, Decisions). Relay each answer back to the session, which clears the question
  from its record.
- **A session's long runs don't depend on it.** If a report says it is waiting on a long run,
  that run should be detached with its log and exit marker in the task's progress record, so a
  fresh session can pick it up.
- **Every PR gets an independent review before the user is asked to merge it.** The reviewer
  didn't write it: a fresh subagent given the diff, the repo's CLAUDE.md rules and what to look
  for (with the three questions the task record's review line asks), told to confirm each finding in the code, and never given the author's conclusions; or
  the `code-review` skill at `high` in a fresh context (`max` and `ultra` only when the user
  asks). When a session reports a PR open without a review, run one and relay the confirmed
  findings. The author session fixes them, lets CI rerun at the new head, and adds a
  `Reviewed by:` line beside `Verified by:`: who reviewed, what they found and what was fixed,
  or `none` and why.
- **Merges, sends, deploys, applies, deletions and spending wait for the user's explicit word
  in this session**, per action. Tidying up after a finished task is the exception: it needs no
  word (Wrapping up a session). Before asking for a merge, check the PR live: its CI state at the
  head, a `Verified by:` line in its body (the user's CLAUDE.md "Verification"), and a
  `Reviewed by:` line (above). Show all three when asking, one line per PR, and say plainly when
  CI is failing or absent or a line is missing or says `none`. A message to a person goes through
  the `human-handoff` skill as a draft the user reads, and goes out only on their word.
- **An outward action happens where the user gave the word.** A task session won't act on an
  approval relayed from another session for a merge, an upload or a send, and it is right not to.
  So:
  - **A merge** this session runs itself, on the user's word given in this chat: check the PR's
    base is `main` (or the base the user named) and its head is still the approved one, then
    `gh pr merge <n> --merge --match-head-commit <approved full sha>`. Tell the task session it
    merged, and wrap it up (below). If the harness denies the merge, give the user the command as
    a `Run:` line and don't retry.
  - **An upload, a send or anything else the task session must do itself**: give the user
    `claude attach <id>` so they say the word in that session, and say what it will do.

## Wrapping up a session

When a session's task is done (its work merged, handed on, or dropped by the user), or it says it
has updated its progress record and is ready to stop, wrap it up without asking. First tell
which kind of task it is, from its record in the folder the session runs in
(`scripts/projects.py record <folder>` shows its sections): start-task gives a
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
3. **Once its work is merged or dropped, tidy up.** When the task is the last of a project that
   ends, write the project's closing record first (SKILL.md, When a project ends), because its
   record goes with the worktree. Then delete its worktree (`claude rm <id>` when
   the session created it, otherwise `git worktree remove <path>`), then its local branch if it
   remains (`git branch -D <branch>`, safe once step 1 passed), then its remote branch
   (`gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/<branch>`; skip it when GitHub already
   deleted the branch after the merge). Work that is handed on, or a session that is only
   pausing, keeps its worktree and branches.
4. Say in one line what was stopped and deleted, add it to the progress list, set the topic's
   `Session:` line to `none` (unless the topic left the board with its project), and close the task (SKILL.md, When a task closes): its result to
   the topic's state file, its lines off the board.

### A task with no repo

It has no worktree, branch or PR, so there is nothing of git to check or delete. Its folder holds
the user's own work.

1. **Check it is finished.** It is finished when what its record's Done when names is in place
   (the document, the draft in the user's mail, the filed form), or when the user dropped it. If it is
   only handed on or pausing, stop the session and keep its record.
2. **Stop it**: `claude stop <id>`. An interactive session has no id; ask the user to exit it.
3. **Once its work is done or dropped, clear its record.** When the task is the last of a project
   that ends, write the project's closing record first (SKILL.md, When a project ends). Then
   remove the `## Progress` section from the task folder's `CLAUDE.local.md` and leave the rest of that file as it is (if the file has
   more than one `## Progress` section, report it and clear nothing), so the next
   session started there doesn't resume a finished task. That one section is the only thing
   tidying up removes. Never delete the task folder or any file in it, `CLAUDE.local.md`
   included, even when the cleared file is left empty.
4. Say in one line what was stopped and cleared, add it to the progress list, set the topic's
   `Session:` line to `none` (unless the topic left the board with its project), and close the task (SKILL.md, When a task closes).
