# Sessions: dispatching, steering, wrapping up

Read this before dispatching a task, asking the user for a merge, or wrapping up a session. `$W`
is the writer, `python3 -I "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py" write --as fukukan`
(SKILL.md, Its lines).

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
4. **Check its board lines.** start-task wrote the topic's `Session: <name> · Record: <folder>`
   line through the writer as fukukan (and, for a project's first task, the project's `Outcome:`
   line on the user's word), so read the board and confirm the one line names it; the writer
   refuses a second `Session:` line for one name. Then log the start:
   `$W log "<topic>" "<name>: <the task in a few words>" --kind Started`. A `Due`
   line for the task, when the user gave a date, is hisho's kind, written on their word:
   `$W --word "<their words>" add "<topic>" "- Due <YYYY-MM-DD>: <what>"`. Work that recurs on a
   schedule is not dispatched as a task: it becomes a skill or a scheduled task.

## Steering

- **A task another session started** already has its `Session:` line: start-task writes it
  wherever it runs. At each check, compare the board's `Session:` lines with the running
  sessions (the brief's Sessions part): a running session no line names gets one, under the topic
  its record's Why names, and a line whose session is gone is reported in the check's answer.
  Such a task still reports to the session that launched it, not to this one.
- **A milestone** (a stage done, a PR open, ready to stop) is held against the task's why by
  sanbo (sanbo's SKILL.md, Holding work against the goals). Send sanbo one line when it is
  running: the topic, the session's name, the milestone and the record's folder. When it isn't,
  sanbo's catch-up finds the milestone in the record (gather lists the records changed since). Go on with the rest of the report.
- **A session's question** is written in full in its own progress record under
  `### Waiting on the user` (start-task's records have that section). Check that it reads on its
  own and that its facts hold, then send sanbo the question's one line, its lean and its record's
  folder: the `Decide:` line and the interview are sanbo's. When sanbo sends back the answer,
  relay it to the session, which clears the question from its record.
- **A session's long runs don't depend on it.** If a report says it is waiting on a long run,
  that run should be detached with its log and exit marker in the task's progress record, so a
  fresh session can pick it up.
- **A stalled session** (its log quiet, its record's Next unchanged since the last check, or a
  `Session:` line whose session is gone) is asked where it stands by `SendMessage`; one that
  doesn't answer is reported in the check's answer with its record's folder, so it can be
  restarted from the record.
- **Every PR gets an independent review before the user is asked to merge it.** The reviewer
  didn't write it: a fresh subagent given the diff, the repo's CLAUDE.md rules and what to look
  for (with the three questions the task record's review line asks), told to confirm each finding in the code, and never given the author's conclusions; or
  the `code-review` skill at `high` in a fresh context (`max` and `ultra` only when the user
  asks). When a session reports a PR open without a review, run one and relay the confirmed
  findings. The author session fixes them, lets CI rerun at the new head, and adds a
  `Reviewed by:` line beside `Verified by:`: who reviewed, what they found and what was fixed,
  or `none` and why. Once it is reviewed, put the merge on the board for the user:
  `$W add "<topic>" "- You: merge <owner/repo>#<n> (<what it does>) on your word"`.
- **Merges, sends, deploys, applies, deletions and spending wait for the user's explicit word
  in this session**, per action. Tidying up after a finished task is the exception: it needs no
  word (Wrapping up a session). Before asking for a merge, check the PR live: its CI state at the
  head, a `Verified by:` line in its body (the user's CLAUDE.md "Verification"), and a
  `Reviewed by:` line (above). Show all three when asking, one line per PR, and say plainly when
  CI is failing or absent or a line is missing or says `none`. A message to a person goes through
  the `human-handoff` skill as a draft the user reads, and goes out only on their word.
- **An outward action happens where the user gave the word.** A task session won't act on an
  approval relayed from another session for a merge, an upload or a send, and it is right not to;
  nor does this session act on an approval sanbo relays. So:
  - **A merge** this session runs itself, on the user's word given in this chat: check the PR's
    base is `main` (or the base the user named) and its head is still the approved one, then
    `gh pr merge <n> --merge --match-head-commit <approved full sha>`. Remove its `You:` line,
    `$W log "<topic>" "<owner/repo>#<n>, <what it does>" --kind Merged`, tell the task session it
    merged, and wrap it up (below). If the harness denies the merge, give the user the command as
    a `Run:` line and don't retry. When the user gives the word to sanbo instead, sanbo points
    them here (`claude attach <id>`, or opening this session), since the word has to be said in
    the session that acts.
  - **An upload, a send or anything else the task session must do itself**: give the user
    `claude attach <id>` so they say the word in that session, and say what it will do.

## Wrapping up a session

When a session's task is done (its work merged, handed on, or dropped by the user), or it says it
has updated its progress record and is ready to stop, wrap it up without asking. First tell
which kind of task it is, from its record in the folder the session runs in
(`projects.py record <folder>` shows its sections): start-task gives a
git task's record a `### Branch` section, and a no-repo task's record none. Then confirm with
`git -C <folder> rev-parse --is-inside-work-tree`: a git task prints `true`, and a no-repo task
fails with `not a git repository`. If the two disagree, git fails any other way (a missing
folder fails with `cannot change to`), or the record can't be found, report what you found and stop or clear
nothing. A task with no repo follows "A task with no repo" below.

A task's record goes with its worktree, and its result has to be written before that: shoki
records a closed task's result (the shoki skill's `references/results.md`), and this session
clears the record only once the progress list holds the task's `Result:` line. The
`(closed <YYYY-MM-DD>)` mark on its `Session:` line holds it until then, and the brief lists it
under "Closed tasks waiting on their result" or "Closed tasks whose result is recorded".

1. **Check its worktree.** `git status` shows nothing uncommitted. For merged work, the PR
   merged at the branch's head: `gh pr view <n> --json state,headRefOid` shows `MERGED` and a
   `headRefOid` equal to the worktree's `git rev-parse HEAD`. For other work, `git fetch --prune`,
   then `git rev-list --count origin/<branch>..HEAD` is 0 (compare against `origin/<branch>`,
   since worktree branches often have no upstream; a missing `origin/<branch>` or unpushed commits
   fail the check, unless the user said to discard that task's work).
   If any check fails, report what's left instead of stopping the session or deleting anything.
2. **Stop it**: `claude stop <id>`. An interactive session has no id; ask the user to exit it.
3. **Hand it to shoki for its result.** Mark its line closed, keeping any mark it already has:
   `$W set "<name> · Record" "- Session (closed <today>): <name> · Record: <folder>"`, or
   `- Session (overhead since <date>) (closed <today>): …` for an overhead task. Then send shoki
   one message: the topic, the session's name, merged or dropped (and why), the PR or outputs,
   and the record's folder. `SendMessage` to `shoki` when a session holds the name; otherwise,
   with no live holder (`claude agents --json`), launch it from the board's folder:
   `claude --bg --name shoki "Use the shoki skill. fukukan hands over: <the same>. Reply to
   fukukan by SendMessage."`. Shoki replies once the `Result:` line is in. Work that is handed on, or a session that is only pausing, keeps its
   worktree and branches and is not marked closed.
4. **Once the brief lists it under "Closed tasks whose result is recorded"**, tidy up: delete its
   worktree (`claude rm <id>` when the session created it, otherwise `git worktree remove
   <path>`), then its local branch if it remains (`git branch -D <branch>`, safe once step 1
   passed), then its remote branch (`gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/<branch>`;
   skip it when GitHub already deleted the branch after the merge). A project's closing doesn't
   hold the wrap-up: shoki drafts it later from the `Result:` lines, as a work-log entry.
5. Say in one line what was stopped and deleted, `$W log "<topic>" "<name>" --kind "Wrapped up"`,
   and set its line to `none` (`$W set "<name> · Record" "- Session: none" --topic "<topic>"`) or
   remove it when the topic has another `Session:` line.

### A task with no repo

It has no worktree, branch or PR, so there is nothing of git to check or delete. Its folder holds
the user's own work.

1. **Check it is finished.** It is finished when what its record's Done when names is in place
   (the document, the draft in the user's mail, the filed form), or when the user dropped it. If it is
   only handed on or pausing, stop the session and keep its record.
2. **Stop it**: `claude stop <id>`. An interactive session has no id; ask the user to exit it.
3. **Hand it to shoki for its result**, as step 3 above.
4. **Once its result is recorded, clear its record.** Remove the `## Progress` section from the
   task folder's `CLAUDE.local.md` and leave the rest of that file as it is (if the file has
   more than one `## Progress` section, report it and clear nothing), so the next
   session started there doesn't resume a finished task. That one section is the only thing
   tidying up removes. Never delete the task folder or any file in it, `CLAUDE.local.md`
   included, even when the cleared file is left empty.
5. Say in one line what was stopped and cleared, log it as `Wrapped up`, and set its `Session:`
   line to `none` or remove it, as step 5 above.
