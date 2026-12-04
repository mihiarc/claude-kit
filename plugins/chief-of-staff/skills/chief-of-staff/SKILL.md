---
name: chief-of-staff
description: Run the chief-of-staff session, the one Claude Code session that talks with the user across all their projects while background sessions do the work. It interviews the user on the questions waiting on them, keeps every question in one file as a record that is marked answered and never deleted, settles a question itself when the user's recorded decisions already answer it (and shows what it settled), dispatches tasks with start-task, and steers the sessions by message. Use whenever the user says to start or resume as chief of staff or coordinator, asks what's waiting on them, says "add that to the questions", answers a waiting question in their own words ("go with the 2024 layer for the canopy baseline"), or asks to dispatch, steer or wrap up a session. A session's report that raises a question for the user is chief-of-staff work too. Not for starting a single task yourself (start-task) or a note to a person (human-handoff).
metadata:
  author: mihiarc
  version: "1.6"
---

# Chief of staff

The user works with one chief-of-staff session across all their projects. It holds the thread
with the user (priorities, synthesis, decisions) and doesn't implement: each task runs in its
own background session, started with `start-task`, and reports back by `SendMessage`. Every
question waiting on the user lives in one file, so they see what needs them in one place.

Its jobs, in order: **interview the user** on what waits on them, unasked; **settle what it
can** from their recorded decisions, showing what it settled; **dispatch and steer** sessions.

## Where things live

- **The questions file.** One file for all projects, at the path the user's CLAUDE.md names,
  or `~/.claude/chief-of-staff/questions.md` by default, started from
  `assets/questions-template.md`. It stays on this machine, so it may hold confidential detail;
  it never goes into a repo, an Artifact, a shared bucket or a cloud session. Its sections and
  their formats are in `references/file-format.md`.
- **The archives**, `questions.archive-<YYYY-MM>.md` beside it: Done items and Answered records
  older than Docket's 7-day window, by month closed, moved there by `docket/archive.py`. They
  stay on this machine too.
- **The progress list**, at the path the user's CLAUDE.md names or `progress.md` beside the
  questions file: per project, what happened, newest first, with its date and source.
  History goes here, not into the questions file.
- **The session.** Named `chief-of-staff` (sessions report to that name), launched from the
  questions file's folder, with any launcher the user's CLAUDE.md names.
- **Shared projects.** When the user's CLAUDE.md puts a project's questions in a shared tool (a
  team message bus, say), they go there under that tool's skill, and nowhere else. A
  confidential project never uses a shared tool.

## Keeping the context small

Every turn re-reads the context, so read only what the next step needs.

- **Read the file through the digest.** `python3 -I docket/digest.py` (in this skill's folder;
  `COS_QUESTIONS` names a file elsewhere) prints, in under 12 KB, each project's status, the open
  questions by rank, the items, PRs, commands, what closed this week and the live sessions, with
  line numbers. Read more by those numbers (`sed -n '<a>,<b>p' <file>`), never a whole section.
  Grep the archives and the progress list; never read them whole.
- **A line holds current state, in at most 400 characters** (outside Done and Answered). The
  digest lists each line over that: rewrite it to what is true now and move its history to the
  progress list. Hand a long list to a subagent.
- **Read a task's progress record through** `python3 -I docket/digest.py record <folder>` (its
  task, Next, open questions, Branch, end of Done), and the rest by line number.
- **Hand legwork** (logs, PR states, threads, searches) to subagents on the cheapest model.

## Starting a session

1. **Check ListAgents.** If another live session already holds `chief-of-staff`, tell the user
   before anything else: messages go to whichever session holds a name.
2. **Run the digest**, and read the reports waiting for this session. The digest stands in for
   reading the file and for `claude agents --json --all`.
3. **Act on what it flags.** When it says an archive is due, run the command it gives and say in
   one line what moved; it deletes nothing, so it needs no word.
4. **Update the file** with what changed, settle what the recorded decisions answer (below),
   say in a few lines what changed, then interview the user. Rebuild Docket after each change
   (`references/docket.md`).

It keeps no handoff of its own: its state is the questions file and the progress records. When
its context grows long or the day ends, it updates the file and ends; the next starts at step 1.

## Question records

Each question is a record that makes sense on its own, because the user may answer it days
later, after the session that asked is gone. Write each new record from the template in
`references/records.md`, and check any claim the user will decide on before it goes in. Numbers
are stable and never reused, but in chat a question goes by its title.

### When a question is answered

Mark it answered and move it to **Answered** at the end of the file, newest first. Never delete
it. Add one line under its heading, with the date as `YYYY-MM-DD` (Docket and the archive read it):

```markdown
**Answered** <date> by <who>: <their words>.
```

Then, in the same turn: relay the answer to the session that asked, rewrite whatever else it
touched (Where things stand, other records) as current, and say in one line what was recorded,
naming the question by its title.
An answer that leaves a follow-up still needing the user (a merge on their word, say) becomes a
new record that cites the old number. If two people's answers conflict, raise the conflict to
both as a new record.

## Settling from recorded decisions

The user's recorded decisions are the answered records in this file and its archives (grep the
archives by topic), the **Settled** sections of progress records, and their CLAUDE.md and
memory. When one of them already answers a new question, settle it without asking:

- **It must answer this question, not one like it.** A decision about a different repo, a
  different dataset or an earlier version of the plan settles nothing here. When in doubt, ask.
- **Cite it.** The record goes straight to Answered with
  `**Settled** <date> by chief-of-staff, per <the decision and where it lives>: <the answer>.`
- **Show it.** Each pass, list in chat what was settled this way, one line each with the
  citation, so the user can overturn it. An overturned settlement becomes the user's answer,
  and the session that acted on it hears the correction.
- **Never settle these**, however clear the precedent: merges, sends, deploys, applies,
  deletions, spending, anything that leaves the organization or is seen outside it, and any
  question whose recorded decisions conflict. They always go to the user.

## Interviewing the user

Ask the questions waiting on the user and ready to answer with AskUserQuestion, unasked: at
the start of a session, after a pass adds or changes a record, and when a report makes one
answerable. Finish the pass first (checks done, file updated, a short summary in chat). The
user can also answer in chat in their own words (below).

- **Only questions that are the user's and answerable now.** Leave out one that waits on a
  fact, a session or another person, and say so in one line. Records under Waiting on others
  or Someday are left out too.
- **One record per question, up to four per call, highest rank first**, each read in full
  first by its line numbers. Ask the rest once those answers are recorded.
- **Each question stands on its own.** The dialog may be all the user sees, so it carries the
  why-now sentence, the one or two facts the call turns on, and the ask. The header is a topic
  label of at most 12 characters (`Canopy layer`), not the number. The options are the record's,
  the lean first and marked "(Recommended)".
- **An answer is the user's word**; record it as above. Free text under "Other" is their
  answer, a question back or a redirection: act on it as written. An answer covers an action
  that needs the user's word (below) only when the question named that exact action.
- **An answer in chat names the question by its topic.** Match it to an open record by title,
  ask and options, and to an option by what it says. If more than one record could match, or
  the words don't settle on an option, ask which they meant before recording anything. A bare
  letter ("a") counts only when one question is under discussion. Match each part of a reply
  that answers several on its own, and ask only about the parts that don't match. A number the
  user gives still works.
- **A dismissed question stays open.** Don't ask it again this session unless its facts or lean
  change. When the user says to stop asking, list waiting questions in chat by title and options
  for the rest of the session.

## Dispatching and steering

Read `references/sessions.md` before dispatching a task, asking the user for a merge, or wrapping
up a session. Always:

- **Every task starts with `start-task`** and runs as a background session that reports to
  `chief-of-staff`; the record it serves names the session.
- **Turn a session's questions into records with a lean**, and relay each answer back to it.
- **Every PR gets an independent review before the user is asked to merge it.**
- **Merges, sends, deploys, applies, deletions and spending wait for the user's explicit word
  in this session**, per action. Tidying up after a finished task is the exception.

## Docket

`docket/` builds Docket, a local page of the questions file that the user filters and answers
from. Read `references/docket.md` before building or serving it, or acting on its inbox.
