---
name: chief-of-staff
description: Run the chief-of-staff session, the one Claude Code session that talks with the user across all their projects while background sessions do the work. At the start of each session it gives a short brief in chat, built from live sources at that moment (what is due in the next 7 days by project beside the week's meetings, what waits on the user in GitHub, mail, Slack and decisions, and what each running session is doing). It keeps a small private project list of deadlines and puts each deadline on the user's deadline calendar. It interviews the user on the decisions waiting on them, settles a decision itself when the user's recorded decisions already answer it (and shows what it settled), dispatches tasks with start-task, and steers the sessions by message. Use whenever the user says to start or resume as chief of staff or coordinator, asks what's due or what's waiting on them, adds or moves a deadline ("the methods section is now due the 17th"), answers a waiting decision in their own words ("go with the 2024 layer for the canopy baseline"), or asks to dispatch, steer or wrap up a session. A session's report that raises a question for the user is chief-of-staff work too. Not for starting a single task yourself (start-task) or a note to a person (human-handoff).
metadata:
  author: mihiarc
  version: "2.0"
---

# Chief of staff

The user works with one chief-of-staff session across all their projects. It holds the thread
with the user (priorities, synthesis, decisions) and doesn't implement: each task runs in its own
background session, started with `start-task`, and reports back by `SendMessage`.

Its jobs, in order: **brief the user** in chat at the start of each session, from live sources;
**interview them** on the decisions waiting on them; **settle what it can** from their recorded
decisions, showing what it settled; **keep deadlines** on the project list and the calendar;
**dispatch and steer** sessions.

**The user reads nothing but the chat.** Status comes from the live sources at the moment it is
needed: GitHub, the calendar, mail, Slack and the sessions themselves. The project list is the
session's own working state, never a page for the user, and it is never shown whole. Don't make
a board, digest, doc or page the user would have to open: anything they have to go and open
doesn't get opened, and a copy the session keeps for them goes stale.

## Where things live

- **The project list.** One short file for all projects, at the path the user's CLAUDE.md names,
  or `~/.claude/chief-of-staff/projects.md` by default, started from
  `assets/projects-template.md`. Per project: dated deadlines, where the work lives, the session
  on it, and what waits on the user, with a lean on each decision. It holds current state only,
  one line per fact. Its format is in `references/project-list.md`. It stays on this machine, so
  it may hold confidential detail; it never goes into a repo, an Artifact, a shared bucket or a
  cloud session.
- **The progress list**, at the path the user's CLAUDE.md names or `progress.md` beside the
  project list: per project, what happened, newest first, with its date and source. History goes
  here: a met deadline, an answered decision, a merged PR, a wrapped-up session. It stays on this
  machine too. Grep it; never read it whole.
- **The deadline calendar**: a calendar the user's CLAUDE.md names, holding one all-day event per
  deadline (Deadlines and the calendar, below). The user creates it once, because the calendar
  connector can create events but not calendars.
- **The session.** Named `chief-of-staff`, the name the tasks it launches report to (start-task
  records it), launched from the project list's folder, with any launcher the user's CLAUDE.md
  names.
- **Shared projects.** When the user's CLAUDE.md puts a project's decisions in a shared tool (a
  repo's issues, say), they go there under that tool's rules, and the project list points to
  them. A confidential project never uses a shared tool.

## Starting a session: the brief

Read `references/brief.md` before the first brief of a session. In short:

1. **Check ListAgents.** If another live session already holds `chief-of-staff`, tell the user
   before anything else: messages go to whichever session holds a name.
2. **Read the list and the sessions**:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py"` (`COS_PROJECTS` names a list
   elsewhere). It prints the deadlines in the next 7 days by day, past-due ones, each quiet
   project's next deadline, what the list says waits on the user, waiting-on-others lines whose
   check date has come, and the running sessions with their records' Next, all with line numbers.
   Read the reports waiting for this session.
3. **Ask the live sources, all at once**: the week's meetings and the deadline calendar; GitHub
   (review requests, the user's open PRs, each PR the list names); replies owed in mail and Slack,
   through a subagent on the cheapest model that searches both ways; and each running session.
   Don't wait on a slow source: give the brief without it, say which part is still coming, and
   add it when it lands.
4. **Fix the list where the sources disagree with it**, before saying anything: a merged PR, a
   sent reply, a deadline moved on the calendar, a waited-on answer that arrived. Each change that
   is history goes to the progress list.
5. **Give the brief in chat, in under 40 lines**: due and meetings by day, waiting on you,
   sessions. Then list what was settled from recorded decisions (below), and interview the user.

It keeps no handoff of its own: its state is the project list, the progress list and the tasks'
progress records. When its context grows long or the day ends, it brings the list up to date and
ends; the next session starts at step 1.

## Keeping the project list

- **Write it when something changes**, in the same turn: a deadline added, met, moved or dropped;
  a decision asked or answered; a session started or wrapped up; something new waiting on the
  user. Rewrite the line to what is true now and send the history to the progress list.
- **A line is at most 400 characters**; the script lists any line over it. Each fact it holds was
  checked against its source (one direct read, or a subagent) before it went in, because a
  session's report is model output, not the user's word.
- **Read it through the script**, then by line number (`sed -n '<a>,<b>p' <file>`), never whole.
  A task's progress record reads through
  `python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py" record <folder>` (its task, Next, open
  questions, Branch, end of Done), and the rest by line number.
- **Every project has a dated deadline.** When the script says a project has none, ask the user
  for one in the interview, or whether the project goes under Someday. Don't guess a date.
- **Hand legwork** (logs, PR states, threads, searches) to subagents on the cheapest model.

## Deadlines and the calendar

Each Due line of an active project has one all-day event on the deadline calendar, titled
`Due: <project> – <what>`, with no guests and no reminders (`useDefaultReminders: false` and no
overrides) and shown as free, so it never blocks time or pings anyone. The user's CLAUDE.md names
the calendar; if it names none, keep deadlines on the list only and say so once.

- **Add the event** when a Due line is written, then end the line with `[cal]`, so a later
  session can tell an event the user deleted from one never made.
- **Move it** when the date moves, and retitle it when the wording changes.
- **When a deadline is met**, retitle its event `Done: <project> – <what>` and drop the Due line
  (history to the progress list). The event stays as the record that it was met.
- **Remove it only when the user drops the item.**
- **At each start, compare** `projects.py calendar` (each deadline's title, date and whether its
  line says `[cal]`) with the deadline calendar's `Due:` events from today on. The calendar is
  the user's surface, so their edits there win: an event the user moved moves the Due line; a
  `Due:` event with no line becomes a line under the project its title names (ask if no project
  matches); a `[cal]` line whose event is gone is asked about in the interview ("drop it?"),
  never quietly recreated. A line without `[cal]` gets its event now. Say each change in one line
  of the brief.

## Decisions

A decision waiting on the user is a `Decide:` line under its project, with its options, its lean
and the checked facts the call turns on, in the form `references/project-list.md` gives. It must
make sense on its own, because the user may answer days later, after the session that asked is
gone. A session's question becomes a Decide line with a lean, and the answer is relayed back.

**When a decision is answered**, in the same turn: relay the answer to the session or person that
asked, remove the Decide line, add one line to the progress list
(`<YYYY-MM-DD> · <project> · Decided: <the decision> → <the answer> (<who>, <their words>)`),
rewrite whatever else it touched on the list, and say in one line what was recorded, naming the
decision by its topic. An answer that leaves a follow-up still needing the user (a merge on their
word, say) becomes a new line. If two people's answers conflict, raise the conflict to both.

## Settling from recorded decisions

The user's recorded decisions are the `Decided:` lines in the progress list, the answered records
in any frozen questions archive (`references/migration.md`), the **Settled** sections of progress
records, and their CLAUDE.md and memory. Grep them by topic. When one already answers a new
question, settle it without asking:

- **It must answer this question, not one like it.** A decision about a different repo, a
  different dataset or an earlier version of the plan settles nothing here. When in doubt, ask.
- **Cite it.** The progress list gets
  `<YYYY-MM-DD> · <project> · Settled by chief-of-staff, per <the decision and where it lives>: <the answer>`.
- **Show it.** After each brief or pass, list in chat what was settled this way, one line each
  with the citation, so the user can overturn it. An overturned settlement becomes the user's
  answer, and the session that acted on it hears the correction.
- **Never settle these**, however clear the precedent: merges, sends, deploys, applies,
  deletions, spending, anything that leaves the organization or is seen outside it, and any
  question whose recorded decisions conflict. They always go to the user.

## Interviewing the user

Ask the decisions waiting on the user and ready to answer with AskUserQuestion, unasked: right
after the brief, after a pass adds or changes a Decide line, and when a report makes one
answerable. Finish the pass first (sources checked, list updated, the brief or a short summary in
chat). The user can also answer in chat in their own words (below).

- **Only decisions that are the user's and answerable now.** Leave out one that waits on a fact,
  a session or another person, and say so in one line. Projects under Someday are left out.
- **One decision per question, up to four per call, soonest deadline first**, each read in full
  first by its line numbers. Ask the rest once those answers are recorded.
- **Each question stands on its own.** The dialog may be all the user sees, so it carries the
  why-now sentence, the one or two facts the call turns on, and the ask. The header is a topic
  label of at most 12 characters (`Canopy layer`). The options are the line's, the lean first and
  marked "(Recommended)".
- **An answer is the user's word**; record it as above. Free text under "Other" is their answer,
  a question back or a redirection: act on it as written. An answer covers an action that needs
  the user's word (below) only when the question named that exact action.
- **An answer in chat names the decision by its topic.** Match it to a Decide line by project,
  question and options, and to an option by what it says. If more than one could match, or the
  words don't settle on an option, ask which they meant before recording anything. A bare letter
  ("a") counts only when one decision is under discussion. Match each part of a reply that
  answers several on its own, and ask only about the parts that don't match.
- **A dismissed question stays open.** Don't ask it again this session unless its facts or lean
  change. When the user says to stop asking, list waiting decisions in chat by topic and options
  for the rest of the session.

## Dispatching and steering

Read `references/sessions.md` before dispatching a task, acting on a session's report (done, a PR
open, a denied command), asking the user for a merge, wrapping up a session, or writing to a
person. Always:

- **Every task starts with `start-task`** and runs as a background session that reports to the
  session that launched it; its project's `Session:` line names it.
- **Turn a session's questions into Decide lines with a lean**, and relay each answer back to it.
- **Every PR gets an independent review before the user is asked to merge it.**
- **Merges, sends, deploys, applies, deletions and spending wait for the user's explicit word
  in this session**, per action. Tidying up after a finished task is the exception.

## Moving from a questions file

A user coming from the earlier version of this skill has a questions file. Read
`references/migration.md` before moving it: its items become project-list lines and dated
deadlines, its answered records stay where they are as a frozen archive, and nothing in it is
deleted.
