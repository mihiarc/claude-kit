---
name: start-task
description: Start a task in a fresh Claude Code session. Pin the goal it serves, size it so one session can finish it, settle its open decisions with the user, choose the model and effort level, create its worktree (or, for a task with no git repo, a task folder under its topic's or project's home folder), and write its opening progress record (why, what is decided and by whom, what failed, the checks that define done, what is out of scope) as a `## Progress` section of that folder's CLAUDE.local.md, which the new session loads at start. Then give the launch command, and put the task on the user's board of open tasks (through its writer script, when the board is shared by staff sessions). Use for "start a session on <task>", "set up the next task", "hand this off to a new session", "write a brief for <task>", "split this into tasks for fresh sessions", when work just finished and the next task should start clean, and when a coordinating session dispatches a task. Not for continuing the current task (update its own progress record) or a note to a human collaborator (`human-handoff`).
metadata:
  author: mihiarc
---

# start-task

Start **one task in a fresh Claude Code session**. The method is small tasks in fresh sessions:
each task is sized so one session can finish it, and a task that runs longer keeps a progress
record that the next session on it loads at start. This skill writes that record's **opening
version**, before any session has worked on the task. The reader has none of this conversation,
so the record must be self-contained and let that session inherit the frame (why the task
exists, what is decided, what exists, what failed) instead of re-deriving or rebuilding it.

The record lives in `CLAUDE.local.md` at the root of the folder the task runs in, as a
`## Progress` section, unless the user's CLAUDE.md names another place. For a task in a git repo
that folder is the task's worktree; for a task with no repo it is a plain task folder (Step 5).
Claude Code loads that file at the start of every session there, and keeps it in context on every turn, so each line costs the
working session for its whole life.

`references/writing-guide.md` holds the longer guidance (contradicting the user, thin projects,
length, the check_refs report, the subtractive pass, quality bars). Read the section you need.
`references/example-record.md` shows the depth to aim for.

## What makes an opening record work

**Naming a document is not transmitting its content.** `see CLAUDE.md — boundary rules` costs
the next session a read and a guess; `disturbance/ may import common/, NEVER species/ (CLAUDE.md
rule 1)` costs one line and carries the rule. State the load-bearing rule, number or gotcha
inline, and cite the path so it can be checked.

**Invented specifics are worse than absent ones.** A wrong path or section number sends the next
session somewhere that doesn't exist and costs it trust in the rest. Verify before you write
(Step 5). If you can't verify it, say what you actually know.

**A claim that something does NOT exist needs the strongest evidence.** "There's no test suite"
tells the next session to stop looking or to build it. Open the artifact that would contain it,
not an index or a placeholder; check the same signal against something you know exists; and
scope the claim to what you searched ("not under `src/fire/`").

**Settle decisions now, not in the record.** This session has the frame loaded, so a question is
cheapest to settle here, with the user, before you write. The record holds the answer and who
gave it, once, in the line it constrains (Step 3). Only a question that truly can't be settled
now goes under Waiting on the user, with your lean.

**A record says what holds now, not how it got there.** It has no section that collects
decisions, because such a section only grows: each new answer is added and the one it overtook
stays. History lives in git, the PR and the user's own log; the record is cleared when the task
is wrapped up.

## Step 1 — Pin the why, then the task, and size it

**State the why first**, in one sentence: which of the goals in the user's CLAUDE.md this task
serves, and how. The why is what the task is for, not what it does: "finish the thesis by May:
the committee can't sign off on chapter 3 until its survey figures reproduce", not "fix the
plotting script". If the user gave only the what, propose a why and get their word on it. A task
that serves none of their goals doesn't start: tell the user instead. If it must be done anyway
(upkeep such as renewing a sign-in or tidying files), the user may call it overhead: then its Why
line starts `Overhead:` and says why it must be done, and its board line carries the mark,
`- Session (overhead since <YYYY-MM-DD>): <name> · Record: <folder>` (Step 6). When the user's CLAUDE.md
names no goals, skip this check, and the Why line gives the purpose the user stated.

**When the task continues earlier work** (a progress record exists, or a session just finished),
check that work against the why before writing anything: what moved toward the goal, what was
done that didn't serve it, and whether the task is still needed and worth the user's time.
Carry each open item forward, move it to the user's list of open tasks for later, or drop it,
and tell the user which you moved or dropped.

If the user's CLAUDE.md groups work into topics or projects, name the one this task belongs to;
a task with no repo gets its folder under that one's home folder (Step 5), and its board line
goes under it (Step 6). **When the task is a project's first**, state the project's outcome
(what will be true when it ends) and its end (a real date, or the event that ends it; never an
invented date), and get the user's word on both. It is a project's first when the user keeps a
board and the topic's `Serves:` line says `(project)` with no `Outcome:` line under it, or when
the task starts a new project inside an area topic (`Serves: … (area)`); read the board for
this, never edit it here. When the topic has no `Serves:` line yet, ask the user whether this
task starts a project. The outcome goes on the board with the task's line (Step 6), not in the
record: the record's Why and Done when are the task's. If it fits none of them, ask the user which one it serves, or whether to
add one; a task they leave unplaced still starts if it serves a goal, and its board line waits
under `# No topic` until they place it (sanbo starts nothing new for it until then).

Then state the task in one sentence: what it does toward the why, and its boundary. If the user
named it, use that; otherwise find the canonical next item (a progress record's Next, a roadmap,
an open TODO) and propose it in one line. Ask if it's ambiguous.

Then decide **whether the task has a repo**. A task that changes files in a git repo takes the
git path: a worktree, a branch, a PR and the repo's pr-checks skill. Any other task takes the
no-repo path, with none of those four: a document, an email, a form, an errand, and code or data
in a folder that isn't under git. When the user's CLAUDE.md says they don't work in git, every
task takes the no-repo path. Ask if it's unclear.

Then check the size: **can one session finish it?** If not, split it into tasks that each can,
and start the first (or each, if the user wants them run in parallel). Each carries the same
why. If what you found
contradicts what the user said (the PR they called merged is open), tell them in one line before
writing, and confirm the target if it changes (writing-guide: "When your investigation
contradicts the user").

## Step 2 — Gather the frame

If this is the next step of your own work, you already have it: write from that, and spend your
effort verifying the specifics you'll commit to paper. Delegate broad discovery to a subagent
only when the task is in unfamiliar territory. Gather:

1. **The commitments** that constrain the task, stated, with the file and section that hold them.
2. **What already exists**: data, artifacts, modules, just-merged work. Path plus one line each.
3. **What this session learned that isn't written down**, the item most often lost: the approach
   that failed and why, the value hard-coded for a reason, the question the user already settled.
   Scan back through the conversation rather than trusting memory.
4. **How the repo verifies a change** (git path): its `.claude/skills/pr-checks/SKILL.md` (or an older `.claude/skills/verify/SKILL.md`) if it has one, its CI, and its test and build commands. If it has neither, the task's first step is writing one (the user can type `/verify-setup` for it); if it has no CI, say so in the record.
5. **The base** (git path): the commit the task starts from. Work that lives only on an unmerged branch or
   in uncommitted files is load-bearing; a worktree holds committed files only.
6. **The checks that define done**: the test, command, number or figure that shows the task is
   finished. If the project has no tests, name what the user will look at instead. For a task
   with no repo, the checks are always what the user will look at (the document, the sent draft,
   the filed form) and what it must show.

Rules the user's CLAUDE.md already states need no repeating; the next session loads them. Don't
invent a convention to fill a slot (writing-guide: "When the project is thin on structure").

## Step 3 — Settle what you can

List the non-obvious or hard-to-reverse choices the task needs, each with your lean, and put them
to the user now. **Write each answer once, as a clause in the line it constrains**: the Task
line, a Done when check, an Out of scope item or the Run line, followed by who decided and when,
`(<who>, <date>)`. Don't restate it elsewhere, such as an Out of scope item ruling out the
alternatives it already excludes. A decision that shapes no line changes no action and stays
out. When a later
decision overtakes one, the same edit that writes the new clause deletes the old one, so the
record never holds two answers to one question. What the user defers goes under **Waiting
on the user**, still with your lean, so the working session can get a one-word answer; when it is
answered, the answer moves into its line and the question goes.

**Every task reports to the session that launched it.** Find your own name (ListAgents prints
"This session is <name>"; otherwise it is the `--name` you were started with; if you have
neither, ask the user) and record it on the Run line. The report clause always has all four
parts: the session's name, the channel (SendMessage), what to report with a word limit, and
"stop and report when a command is denied". Don't route the report to another session because
it happens to be live.

**Choose the model and effort yourself, every time**; don't ask the user, and don't leave them
out. Left out, the user's defaults apply, and those may be the costliest setting. Pick the
cheapest that can finish the task, unless the user's CLAUDE.md sets a rule. Mechanical,
well-specified work whose checks are clear (a rename, a sweep, a scripted data pull) gets a
smaller model such as `sonnet` and `low` or `medium` effort. Work that needs judgment, design or
open-ended debugging, or where a plausible wrong answer would be costly, gets the strongest
model (`opus` or `fable`) and `high` effort. Record the choice on the Run line with a one-line
reason, so a later relaunch of the task uses the same choice.

Name the single biggest risk (a tool that may not work, data that may not exist) with a **pivot**:
a smaller result still worth having if it fails. If there's a tempting shortcut that gives a
plausible wrong answer, name it as a trap under Out of scope.

## Step 4 — Write the record

```markdown
## Progress

Why: <the goal in the user's CLAUDE.md this task serves, and how, in one sentence; with no goals there, the purpose the user stated.>
Task: <what it does toward the why, its boundary, and how it relates to prior work, in one or two sentences, each decision that shapes it as a clause with (<who>, <date>).>
Risk: <the biggest unknown, to check first, and the pivot if it fails.>   <omit if none>
Run: model <alias>, effort <level>: <one-line reason>. Reports to <launching session's name> by SendMessage: <what to report>, in at most <N> words; stop and report when a command is denied. (<launching session>, <date>)

### Read first
- <file> §<n> "<heading>": <the commitment it carries, stated>

### Already exists (don't rebuild)
- <path>: <what it is, one line>

### Done when
- <end-to-end check>: <what drives the real thing (the repo's `pr-checks` skill, or the app, API, live session or pipeline run if it has none) and what it must show>
- <check>: <the command, test, number or figure, and what it must show, with (<who>, <date>) if the user set it>
- Verification: run the repo's `pr-checks` skill before opening a PR, never open one for review on a failing check, and end the PR body with a `Verified by:` line. (user's CLAUDE.md "Verification")
- Independent review: before anyone is asked to merge, <who reviews: a fresh subagent given the diff and the repo's rules but not your conclusions, the `code-review` skill at `high` in a fresh context, or the session this task reports to> reviews the PR. The reviewer also answers three questions that need judgment: was the change written against the documentation of the version the repo pins, does one check drive the real thing end to end, and is each new term an established one with its source named. Fix the confirmed findings, let CI rerun at the new head, and add a `Reviewed by:` line beside `Verified by:`: who reviewed, what they found and what was fixed.
- <how the work lands: the project's branch, commit and PR norms, and the PR's `Verified by:` line>
- How it closes: <where the result is kept: the merged PR, or the file the user's CLAUDE.md names for the project's current state>. This record is working memory, cleared when the task is wrapped up.

### Check against the why

### Out of scope
- <what this task does not touch, with (<who>, <date>) if the user ruled it out, and the trap to avoid if there is one>
- <approach tried>: fails because <why>. Don't retry.

### Waiting on the user
1. <question>: <options>. I lean <X> because <why>.

### Done

### Next

### Branch
- <branch>, from <base> at <sha>. Nothing committed yet.
```

**Check against the why** starts empty. At each milestone and before it stops, the working
session adds one dated line: what moved toward the why, what didn't serve it, and whether Why
and Done when still hold.

A **task with no repo** keeps its Run line, report clause included. It has no PR to verify,
review or merge, so its record drops the Verification, review and landing lines under Done
when, and the Branch section. Its Done when names what the user will look at and what it must
show: the document and where it lives, the draft waiting in their mail, the form and its
confirmation.

Drop an empty section, except **Check against the why**, **Done**, **Next** and (in a repo)
**Branch**, which the working session fills. **Why**, **Task**, **Run**, **Done when** and
**Out of scope** always stay. Keep a line only if the next session would act differently
without it; inventory (file tours, org context, dates that change no action) goes (writing-guide: "Length, and mechanism over inventory"). Results and decisions
that live in git, a PR or another record are cited, not copied.

A **subagent** in this session gets the same content inline in its Agent prompt, with no file.
Its Run line has no report clause: it returns its result to this session as its final report.

## Step 5 — Create the worktree or task folder, write, check

1. **Create the worktree** for a task in a git repo, from the main checkout:
   ```bash
   git worktree add .claude/worktrees/<task> -b worktree-<task> <base>
   ```
   This is the layout `claude --worktree` uses, and Claude Code never sweeps a worktree made
   with `git worktree add`. If `.claude/worktrees/<task>` already exists, it is another task's or
   an earlier start of this one: read its `## Progress` before doing anything, and pick another
   name unless it is this task. If the repo has a `.worktreeinclude` (gitignored files a worktree
   needs, such as `.env`), copy the files it matches into the same paths in the new worktree,
   because only a worktree Claude creates gets them. Confirm `CLAUDE.local.md` is ignored there
   (`git check-ignore -q CLAUDE.local.md`); if it isn't, tell the user before writing it.

   **Choose the task folder** for a task with no repo. One folder holds one task.
   - **The task's material already lives in a folder outside git** (the folder this session runs
     in, or one the user names): use that folder. Ask if it's unclear which folder holds it.
   - **Otherwise make a new one** with `mkdir -p` at `<home>/<task>`, where `<home>` is the home
     folder of the topic or project the task belongs to (Step 1), as the user's CLAUDE.md names
     it. Outside a repo, Claude Code's trust in a folder covers the folders below it, so once the
     user has trusted the home folder, its task folders need no trust prompt of their own
     (Step 6). A task that belongs to no topic or project, or whose home folder is in a git
     repo, goes where the user's CLAUDE.md says task folders go, or at `~/claude-tasks/<task>`
     if it names no place. `<task>` is a slug specific to this task, in
     lowercase letters, digits and hyphens (`land-trust-cover-letter`,
     `tax-forms-2026`), never a generic word such as `draft`, `notes` or `task`. If that folder
     already exists and isn't empty, it is another task's or an earlier start of this one: read
     what is there, and pick another slug unless it is this task.

   Then check the folder, and if a check fails, change the folder as it says or tell the user:
   - **Not inside a git repo.** `git -C <folder> rev-parse --is-inside-work-tree` fails with
     `not a git repository`. If it prints `true`, the record could be committed with that repo,
     so take the git path or another folder. This happens when a topic's home folder is itself
     in a repo: use the place for task folders with no topic, above.
   - **Not a broad folder.** Never the home folder, a catch-all under it (`~/Documents`,
     `~/Desktop`, `~/Downloads`, a cloud-drive root), or a folder with git repos below it
     (`find <folder> -maxdepth 3 -name .git -print -quit` prints a path). A `CLAUDE.local.md`
     loads into every session started anywhere below its folder, and it stays there after the
     task is wrapped up. Make a subfolder for the task instead, and cite the material by its
     full path.
   - **No other task's record.** If its `CLAUDE.local.md` has a `## Progress` section, read it.
     Unless it is this task, give this task its own folder (a subfolder, or a new folder as
     above), and never add a second section or overwrite the first.

2. **Write the record** into the folder's `CLAUDE.local.md` (the worktree's, or the task
   folder's), appending if the file holds other notes. If the repo needs setup (`uv sync`, `npm install`), make it the first item under Next.

3. **Check the references**, and fix what it flags:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/check_refs.py" <folder>/CLAUDE.local.md <folder>
   ```
   Each path is `ok`, `creates` (labelled as a deliverable), `PARTIAL` (fix the prefix) or
   `MISSING` (correct it, drop it, or label it as created). Write cross-repo paths as full `~/`
   paths, and grep each cited section heading yourself (writing-guide: "Reading the check_refs.py
   report"). Then re-read the record once with the single aim of deleting (writing-guide: "The
   subtractive pass").

## Step 6 — Launch

Give the user the launch command; the user's CLAUDE.md may name its own form, or a wrapper for
some kinds of work. Otherwise:

```bash
cd <folder> && claude --name <name> --model <alias> --effort <level> "Start on the task in CLAUDE.local.md's Progress section."
```

`<folder>` is the worktree or the task folder. Always give `--model` and `--effort`, as Step 3
chose them. The name is `<repo>--<task>` for a task in a repo. For a task with no repo it is the
task's slug: the new folder's name, or, for an existing folder whose name has spaces or capitals
or is generic (`Notes`, `New Folder`), a slug made as in Step 5. Add `--bg` to run it as a background session. Launch it yourself only when the user
asks, or when you are the session that dispatches tasks.

**The name must be free.** Before you launch a session yourself, look for a session that already holds the name
(`claude agents --json --all`) and stop that one first, because messages to a shared name can
reach either session. After a background launch, run the same command again and confirm that the
name registered.

**Before a background launch, check that the folder is trusted.** `--bg` checks workspace trust
before it starts, the docs name no flag or setting that skips it, and with no one there to
answer the trust prompt it exits with `Workspace not trusted`. Read the stored trust, and never
write it:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/check_trust.py" <folder>
```

It prints `trusted: <path>` when the folder's repo root (a worktree's main checkout), or outside
a repo the folder or its nearest trusted ancestor, is trusted. On anything else, don't launch in
the background; tell the user up front, not after a launch fails, to run `claude` once in a
separate terminal and accept the trust prompt. Name where: the repo root the check printed, or
for a task folder its parent (the topic's or project's home folder, or the place task folders
go, such as `~/claude-tasks`), so that one answer covers this task folder and every later one
beside it. Don't edit `~/.claude.json`
yourself: it is Claude Code's own state, and trusting a folder is the user's call.

**Put the task on the board.** When the user keeps a board of open tasks (the sanbo
skill's, at the path their CLAUDE.md names, or `~/.claude/sanbo/board.md`), every task
has a line there, whichever session started it, so none runs unseen. The line goes under the
task's topic (Step 1), names the session and ends with its record's folder:
`- Session: <name> · Record: <folder>`. A project's first task also brings the project's
outcome and end (Step 1): `- Outcome: <outcome> · ends <date or event>`, or
`- Outcome (<project>): …` for a project inside an area.

- **When the board is shared by staff sessions** (the sanbo plugin's, whose staff skill you
  can load), write the lines through its writer script, never with Edit or Write: the plugin's
  hook refuses those on the board, because two sessions writing at once lose one write. Load the
  staff skill for the command. You are acting on the user's word (they asked for the task), so
  cite it: `write --word "<their words>" add "<topic>" "- Session: <name> · Record: <folder>"`,
  with `--new-topic` when the topic's section is missing and `--under no-topic` for a task they
  left unplaced; the Outcome line the same way. When you are fukukan, write the Session line
  `--as fukukan` instead, and the Outcome line on the user's word (its skill says how). Write
  each line once: the writer refuses a second `Session:` line for one name. No notice to another session is needed: fukukan finds the task
  at its next check, and the task still reports to you (Step 3).
- **When no staff keep it**, add the line yourself (and the Outcome line, for a
  project's first task), changing nothing else: under
  the topic's `## <topic>` section (add the section, in the order of the user's index of topics,
  if it's missing), or, for a task the user left unplaced, in a `## <task>` section under a
  `# No topic` heading at the end of the board.
- Either way, the record's folder must be a path with no spaces. With no topics or projects in
  the user's CLAUDE.md, use the board's section the task belongs to, or add one named for its
  project.
- **With no board** at that path, skip this: the user doesn't keep one. But when the path is the
  default and `~/.claude/chief-of-staff/board.md` exists, the board hasn't been moved from the
  sanbo skill's old name: add no line, and tell the user to move that folder to `~/.claude/sanbo`.

Then tell the user the folder's path, the Why and Task lines, anything under Waiting on the
user, where the board line went, and the command. Don't print
the record: the next session reads it.

## Reference

- `references/writing-guide.md`: the longer guidance behind Steps 1, 4 and 5, and the quality
  bars to check the finished record against.
- `references/example-record.md`: a complete opening record for a task in a research repo,
  showing the grounding depth to aim for. A thinner project should produce a shorter record.
- `scripts/check_refs.py`: Step 5.3, checks every path the record cites.
- `scripts/check_trust.py`: Step 6, reads whether Claude Code trusts the folder before a
  background launch.
