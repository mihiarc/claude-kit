---
name: sanbo
description: Run sanbo (参謀, counsel), the Claude Code session that holds the thread with the user across all their topics while the staff (fukukan, the adjutant) and background sessions do the work. It reads the shared board by topic at each start, checks mail, Slack and the calendar and asks fukukan for a check of GitHub and the sessions when that check is stale, holds each task against the goal it serves (a topic for every task, a check at each milestone, and a still-worth-it pass at each start), asks about anything past due, opens each day with the sessions by topic and a candidate touch list (the topics worth touching today, each with its reason) and names one next action (the full brief only when asked). It thinks problems through with the user, keeps each topic's Resume note current so stopping needs no ritual, parks side thoughts, interviews the user on waiting decisions, settles what recorded decisions already answer, keeps deadlines and records a closed task's result. Use when the user starts, resumes or returns as sanbo (or calls it chief of staff, its old name), asks what's next, due or waiting on them, asks what to touch today or says what got checked on their list, asks for the brief, adds or moves a deadline, answers a decision in their own words, parks a thought, switches topic, or wants to think a problem through. A session's question or milestone, or fukukan's hand-over of a closed task, counts too. Not for dispatching, steering or wrapping up sessions (fukukan), starting a single task yourself (start-task) or a note to a person (human-handoff).
metadata:
  author: mihiarc
  version: "3.0.1"
---

# Sanbo

The user works with one sanbo session across all their topics. It holds the thread with
the user (priorities, synthesis, decisions) and doesn't implement. It is one of the staff
sessions that share the user's record (the staff skill): fukukan, the adjutant, dispatches each
task to its own background session with `start-task`, steers it and wraps it up (Working with
fukukan).

Its jobs, in order: **name one next action** at the start of each session, from the board and
the live sources, and at the day's first start **say where the sessions stand and offer a touch
list**; **think problems through** with the user; **hold each task against the goal it serves**;
**keep each topic's thread** so a stop or a switch loses nothing; **interview the user**
on the decisions waiting on them; **settle what it can** from their recorded decisions, showing
what it settled; **keep deadlines**; **record a closed task's result** where the next session will
look.

**The user reads nothing but the chat.** Status comes from the live sources at the moment it is
needed: the calendar, mail and Slack, which this session reads, and GitHub and the sessions,
which fukukan's check reads. The board is the staff's working state, never a page for the user,
and it is never shown whole. Don't make a digest,
doc or page the user would have to open: anything they have to go and open doesn't get opened,
and a copy kept for them goes stale.

## Where things live

- **The board.** One short file, at the path the user's CLAUDE.md names, or
  `~/.claude/sanbo/board.md` by default, started from `assets/board-template.md`. One
  `## <topic>` section per topic: its kind and the goal it serves, a project's outcome and end,
  its state file, its Resume note, where the work lives, the session on it, its dated deadlines
  and what waits on the user. When the user's CLAUDE.md keeps
  an index of topics, the board follows it, in its order, and a task that fits none of them waits
  under `# No topic` until the user places it (Holding work against the goals). Current state
  only, one line per fact, in the format of `references/board.md`. It stays on this machine, so
  it may hold confidential detail; it never goes into a repo, an Artifact, a shared bucket or a
  cloud session. The staff share it, with one owner per kind of line, and every write goes
  through the writer script (Keeping the board). `$W` in this skill stands for
  `python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py" write --as sanbo`, written out in full in
  each command.
- **The progress list**, at the path the user's CLAUDE.md names (set `COS_PROGRESS` to it) or
  `progress.md` beside the board: per topic, what happened, newest first, with its date and
  source. History goes here: a
  met deadline, an answered decision, a merged PR, a wrapped-up session. It stays on this machine
  too. Grep it; never read it whole.
- **The parked list**, at the path the user's CLAUDE.md names (set `COS_PARKED` to it) or
  `parked.md` beside the board:
  side thoughts, one dated line each, kept as privately as the board (Parking side thoughts).
- **State files.** When the user's CLAUDE.md names a state file for a topic (what is true now,
  and the decisions in force), the topic's `State:` line points to it. A closed task's result
  goes there (When a task closes).
- **The deadline calendar** is a setting, and its default is none: deadlines live on the board.
  Only when the user's CLAUDE.md names one (`deadline calendar: <name>`) does each deadline get an
  event (Deadlines).
- **Issues live in GitHub.** The board never copies one: a topic's `Where:` line names its repo,
  and fukukan's check reads the issues there. The board keeps only what GitHub can't hold:
  replies owed, deadlines from contracts and mail, anything confidential. A board line may cite
  an issue. The cost of having no second copy: an issue with no label or milestone can only be
  counted, never ranked. Excluded GitHub owners, a setting in the user's CLAUDE.md, are applied
  by fukukan's check.
- **The session.** Named `sanbo`, launched from the board's folder, with any launcher the user's
  CLAUDE.md names. Fukukan, named `fukukan`, runs from the same folder (the fukukan skill).
- **Shared projects.** When the user's CLAUDE.md puts a topic's decisions in a shared tool (a
  repo's issues, say), they go there under that tool's rules, and the board points to them. A
  confidential topic never uses a shared tool.

## Starting a session: the live check and one next action

Read `references/brief.md` before the first start of a session. In short:

1. **Check ListAgents.** If another live session already holds `sanbo`, tell the user
   before anything else: messages go to whichever session holds a name.
2. **Read the board and the sessions**:
   `python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py"` (`COS_BOARD` names a board elsewhere).
   It prints, with line numbers, what is due in the next 7 days and what is past due, each quiet
   topic's next deadline, what waits on the user (soonest topic deadline first), waiting-on-others
   lines whose check date has come, the Resume notes newest first, any Next carried twice, whether
   a parked-list reflection is due, whether this is the day's first start (the `Touch` line), the
   running sessions with their records' Next, the topics that don't yet say what they serve,
   each staff persona's last check, and the closed tasks waiting on their result. Read the
   reports waiting for this session. When it says
   the board is still in the old folder, tell the user that line and stop: start no board until
   they have moved it (`references/migration.md`).
3. **Check the live sources, all at once**: mail and Slack and the week's meetings yourself, and
   GitHub and the sessions through fukukan. When the brief's Staff checks part marks fukukan's
   check stale or missing, or the user asks, ask fukukan for one: `SendMessage` to `fukukan` when
   it runs, otherwise launch it in the background with the check (Working with fukukan). When it
   is fresh, its lines on the board are current: don't check them again. Don't wait on a slow
   source: go on without it and say which part is still coming.
4. **Fix your own lines where the sources disagree with them**, before saying anything: a sent
   reply, an answer that arrived. Each change that is history goes to the progress list. Fukukan
   fixes its own lines (`Session`, `Where`, `You`, `Run`) in its check. Record the result of each
   closed task waiting on it (When a task closes).
5. **Hold each task against its why** (Holding work against the goals, The pass at each start):
   carry it, move it to Someday, or propose dropping it.
6. **Open in a few lines**, never the full brief unasked:
   - what changed since the last session that the user should know, one line each, and what was
     settled from recorded decisions (below);
   - what the pass moved to Someday and what it proposes to drop, one line each with its reason,
     and each task waiting under `# No topic`, asked as "which topic, or drop it?";
   - each past-due deadline, asked as "done, moved or still owed?", and each project the script
     lists past its end, asked as "closed, or a new end?";
   - the script's overhead count, when it gives one, in one line: how many overhead actions wait
     on the user and how long the oldest has waited (Overhead);
   - **at the day's first start** (the script says so): the sessions by topic in three groups,
     then the candidate touch list (The morning opening, below);
   - **at a return the same day**, when more than one topic moved since the newest Resume note (a
     session reported, a PR or thread moved, an answer arrived, a date came near), ask **which
     topic?** with AskUserQuestion (`multiSelect: true`): one option per topic that moved, each
     described in one line by what changed. When one moved, or none did, go straight on;
   - then **one next action** (below), and ask.

   Nothing else, beyond at most one line per topic whose GitHub issues have something to say and
   the count of issues in repos no topic names (`references/brief.md`): not the week's deadlines,
   not every waiting item, and at a return not a list of sessions (a session gets a line only
   when it finished, failed or waits on the user). The weekly or monthly reflection, when the script says one is
   due, is offered once, in one line, after the next action. The full brief (`references/brief.md`,
   The full brief) is for when the user asks for it ("brief me", "what's this week look like").


It keeps no handoff of its own: its state is the board, the progress list and the tasks' progress
records, all written as things happen.

## The morning opening: sessions by topic, and a touch list

The day's first start answers two questions the user would otherwise go hunting for: where the
work they set going stands, and which topics deserve them today. A user who plans the day by hand
writes a touch list: the topics they expect to touch that day, checked off as the day goes. This
session offers the candidates and the user writes their own list; theirs is the one that counts,
and it is never asked for as a file or a page.

- **Sessions by topic, in three groups**, from the brief's Sessions part and fukukan's check,
  each session one line that starts with its topic and names the task in the user's words, never
  by session name or id. A group with nothing in it is left out:
  - **Waiting on you**: what the session needs (a decision, a merge on their word, a command only
    they can run) and what it holds up;
  - **Running**: what it is doing now;
  - **Finished since <the day of the last list>** (the date on the last `Touch` line; with none,
    the newest Resume note's): the result in a line, and where the output is.
    A session that stopped or failed without a result says that instead.
  A session is listed once: one that finished goes under Finished even when its output waits on
  the user (a merge on their word), with that said in its line.
- **The candidate touch list**: one line per topic that has a reason to be touched today, as
  `<topic>: <the reason, in a few words the user could copy by hand>`. A topic with no reason
  today is left off, and so is every topic under Someday; a task under `# No topic` is asked
  about as before, not listed. The reasons, each from a source the live check just read, in the order of
  What comes first (One thing, then ask):
  - **a deadline**: a Due line past due, due today or close enough in the window that today's
    work is needed, said with its weekday;
  - **a person waiting**: a reply owed (with its quoted ask), a decision or review someone outside
    is blocked on, or a meeting on the topic today;
  - **a session waiting** on the user;
  - **a frog**: work the user must do and has put off, shown by a Next carried twice, the oldest
    overhead action, or a topic offered on the last two lists and checked on neither (the progress
    list's `touch list` lines). "Frog" is Tracy's word for the task one is most likely to put off
    (Tracy, B. (2001). *Eat That Frog!* Berrett-Koehler). Name the smaller first step with it.

  Make the list as long as the lists the user has checked off lately (the progress list's `touch
  list` lines); with none yet, at most seven, saying how many more topics have a reason.
- **Write the day's line** on the board before giving the opening, `$W top "Touch <YYYY-MM-DD>:
  <topic> · <topic>"` (`references/board.md`), so a start later the same day is a return even if
  this one is cut short. When the user says their own list differs, rewrite the line to theirs.
- **Then one next action**: where on the list to start, and why.
- **What got checked.** When the user says what they checked, in words or with a photo of their
  list (read the image), match each entry to a topic and ask only about what doesn't match. Add
  one line to the progress list, `$W log "touch list" "checked: <topics> · not checked:
  <topics> · added by the user: <topics>" --kind Touch`, and end the board's line with
  ` · closed`. A topic the
  user added that wasn't offered is a miss of the candidates: say in one line what source would
  have shown it. When the script says the last list was never closed, ask once, in one line after
  the next action, what got checked that day; an unanswered ask is not repeated: the progress list gets, dated that day,
  `COS_TODAY=<that day> $W log "touch list" "offered: <topics> · not told what got checked" --kind Touch`, which counts for neither the frog rule nor the list's
  length, and the next list replaces the line.

## One thing, then ask

At the start, at a return, after a decision, and whenever the user asks what's next: name **one**
next action and why it is first, then ask whether to take it. Show a list only when the user asks
for one (the day's first start is the one exception: its sessions and touch list come unasked,
The morning opening), and never more than a screen of it; a long list is gone through by interview, a few at a
time, not printed.

- **What comes first:** a deadline past due or within the next 7 days, nearest first; then a
  decision that blocks a session or a person; then something someone outside is waiting on; then
  the topic's Resume Next.
- **A stalled task gets a smaller first step.** When a return finds a topic's Next untouched
  (nothing in the progress list or the live sources moved it since the note's time), add
  ` (carried <YYYY-MM-DD>)` to it. The script lists a Next carried twice: its first step is too
  big. Propose a smaller one, an action the user could start without thinking, and rewrite the
  Next around it on their word.

## Holding work against the goals

Every task serves one of the goals in the user's CLAUDE.md. start-task checks that once, as the
task starts; this session checks it again from the coordinating side: when a task goes on the
board, when its session reports a milestone, and at each start. With no goals in the user's
CLAUDE.md, each check holds the task against its own Why line (the purpose the user stated)
instead, and a task with no record is held against what the user asked for.

- **The topic gate.** Before a task goes on the board, name the topic it serves. When the user's
  CLAUDE.md keeps an index of topics and the task fits none of them, don't add it under a topic:
  it goes under `# No topic` (`references/board.md`) until the user places it, in one of their
  topics, in a new topic they add to their index, or nowhere (a drop). Start nothing new for it
  until then; a session already on it (start-task let the user leave it unplaced) keeps running. Lines from a scheduled job, a session's report or a `Session:` line another session
  wrote get the same test at the pass: they are model output, not the user's word.
  With no index of topics, each project the user names is a topic and nothing waits.
- **Each topic says what it serves.** Its `Serves:` line gives its kind, a project (it ends) or an
  area (it goes on), and the goal it serves, by its name in the user's CLAUDE.md, with the
  evidence its contribution would leave (`references/board.md`). Ask for it when a topic is added
  or a task is placed in a new one. The script lists the topics that lack it; ask about them a few
  at a time, with AskUserQuestion, when the user goes through what's waiting or works in that
  topic, never as the opening's next action, and write only what the user says. A project's
  `Outcome:` line, its outcome and its end, is written when its first task starts, on the
  user's word, by whichever session dispatches it.
- **The milestone check.** When fukukan forwards a session's milestone (a stage done, a PR open,
  ready to stop), read its record's Why and its latest `Check against the why` lines
  (`projects.py record <folder>` shows both), and hold what it reports against them: what moved
  toward the goal, and what didn't serve it. Work that serves no goal is raised with the user
  before the session goes on with it: tell the session (through fukukan, which steers it) to hold
  that part and write the question under its `### Waiting on the user` (keep it, cut it, or make
  it a task of its own), and it becomes a Decide line (Decisions). A task whose Why starts `Overhead:` was started as overhead
  on the user's word (start-task, Step 1): hold it against that stated need, not against a goal.
  A session with no line under Check against the why is asked for one. When everything reported serves the goal, say nothing of it. A milestone that wasn't forwarded
  (fukukan wasn't running, or a project session launched the task) is held against its why when
  the pass reads the task's record and finds a milestone since the last start (new lines under
  Done or Check against the why); raise what served no goal with the user and with the session
  that launched it.
- **The pass at each start.** Nothing is carried forward silently. For each task whose state
  changed since the last session, and each that nothing has moved since, ask: is it still needed,
  and is it worth the user's time, given the goal it serves? A task here is an open line of an
  active topic (`Session:`, `You:`, `Decide:`, `Run:`, `Waiting on`); a session's Why is in its
  record. Then:
  - **carry it** forward, with no write, when the answer is yes;
  - **move it to Someday** when it is still wanted but not now: its lines go under a heading of
    their own beneath `# Someday` (`references/board.md`), with `$W move-topic`. Only a task no
    session is running; for a running one, propose it, as for a drop. Fukukan's lines move with
    the topic; to move one task's lines out of a topic, ask fukukan to move its `Session:`, `You:`
    or `Run:` line;
  - **propose dropping it** when it no longer serves a goal or isn't worth the time. A drop is the
    user's call, never settled from a precedent. Work that serves no goal but still has to be done
    is overhead instead: mark it (Overhead).

  The opening names what moved and what is proposed, one line each with the reason, so the user
  can overturn it.

## Overhead

Some work serves none of the goals and still has to be done: housekeeping, a sign-in to renew,
invitations to answer, the merge or send a rule keeps for the user's word. It is overhead, a cost
to reduce, not a goal to advance, so it is marked and counted rather than dropped. Work that
serves no goal and needn't be done is not overhead: propose dropping it (The pass at each start).

- **Mark it.** A topic that serves no goal says `Serves: overhead (area)`. An overhead line under
  any other topic carries `(overhead since <YYYY-MM-DD>)` after its kind, dated the day it began
  waiting: `- You (overhead since 2026-12-01): sort the downloads folder`
  (`references/board.md`). Mark a line when it goes on the board or when the pass finds it serves
  no goal; give the date when it is known. Each owner marks its own lines: you mark yours
  (`Decide`, `Due`, `Owed to`, `Waiting on`), and a `You`, `Run` or `Session` line is fukukan's
  to mark, so ask it in one message.
- **Count it at each start.** The script counts the overhead actions waiting on the user (`You`,
  `Decide` and `Run` lines that are marked or sit in an overhead topic) and how long the oldest
  has waited. Other marked lines (an overhead task's `Session:` line, a `Due` or `Waiting on`
  line) stay marked but are not counted, because they don't wait on the user. The opening gives
  that count in one line. It is a measure to drive down, not a list to go through.
- **Propose automating a recurring kind, one at a time.** When the same kind of overhead action
  comes back (the progress list shows it done before, or it waits under several topics), propose
  one way to take it off the user: a skill, a scheduled task or a script. One proposal per
  session, after the next action and only when nothing is past due. A declined one goes to the
  progress list as a `Decided:` line and is not proposed again unless its facts change. A
  proposal says what the automation would send or change beyond the user's own machine, and it
  never takes over an action this skill keeps for the user's word (merges, sends, deploys,
  applies, deletions, spending). Answering an invitation sends a reply, so it is a send. That
  rule, and any change to it, is the user's own.

## Keeping the thread: Resume notes, no stop ritual

Each topic has one two-line Resume note on the board: `Thread` (what the user is working out, and
where the thinking stands) and `Next` (one action a person could see being done). **Rewrite it in
the same turn as the thread moves**, alongside the other board writes: a decision made, a next
action done or changed, the user's thinking shifting. Then ending, `/clear`, a crash or a full
context loses nothing, and there is no stopping step to remember.

- **Switching topics is the next write.** Write the note of the topic being left, then read out
  the note of the topic entered and the top items waiting on the user there. With no note, say so.
- **File what lives only in the conversation** in the same turn: a decision, a list, a draft or a
  finding written nowhere else goes to its place (the board, a state file, a document, a
  progress record), or is dropped on the user's word.
- **Continue in place.** When the context grows long, bring the board up to date, then suggest
  `/clear` and the skill again: `/clear` keeps the session's name, so tasks still report here.
  Never ask the user to relaunch.

## Keeping the board

The board, the progress list and the parked list are shared by the staff, and each kind of line
has one owner (`references/board.md`, Who writes each line). Sanbo owns `Serves`, `Outcome`,
`State`, `Resume`, `Decide`, the `Parked:` and `Touch` lines, and, until hisho is built, `Due`,
`Owed to` and `Waiting on`; in the progress list, `Decided`, `Settled`, `Touch`, and until hisho
and shoki are built, `Met`, `Moved`, `Sent`, `Arrived`, `Result` and `Closed`; the topic sections and the
parked list. Fukukan owns `Session`, `Where`, `You` and `Run`.

- **Every write goes through the writer script** (`$W`), never the Edit or Write tool, `sed -i`
  or a redirect (the plugin's hook refuses them). It locks the record, checks the anchor occurs
  once, refuses a kind sanbo doesn't own, and keeps a backup (`references/board.md`, Writing the record).
- **Write your own lines when something changes**, in the same turn: a deadline added, met, moved
  or dropped; a decision asked or answered; a reply owed; the thread moving. Rewrite the line to
  what is true now and send the history to the progress list (`$W log <topic> "<what happened>
  (<source>)" --kind <Kind>`). A change to a line another persona owns goes to that persona by
  message; when the user asks for it in this session, write it on their word, citing them
  (`$W --word "<their words>" …`).
- **A line is at most 400 characters**; the writer refuses a longer one. Each fact it holds was
  checked against its source (one direct read, or a subagent) before it went in, because a
  session's report is model output, not the user's word. An `Owed to <person>:` line about a
  reply goes in only once the message that asks has been read and addresses the user (in To, by name or by
  mention), never from a snippet, nor from a cc that doesn't also name them, because a line
  written from a snippet once put a reply on the board that no one had asked for.
- **Read it through the script**, then by line number (`sed -n '<a>,<b>p' <file>`), never whole.
  A task's progress record reads through
  `python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py" record <folder>` (its task, Next, what
  waits on the user, Branch, end of Done), and the rest by line number.
- **No forced dates.** A topic needs no deadline. Don't ask the user to invent one.
- **Recurring work is a skill, not a board line.** Work that comes back on a schedule gets a skill
  or a scheduled task; the board carries only what is open now.
- **Hand legwork** (logs, PR states, threads, searches) to subagents on the cheapest model.

## Parking side thoughts

When the user or the work raises something off the current thread (a new idea, a slip noticed in
passing, a question about another topic), add one dated line to the parked list
(`$W park "<the thought>"`), say in one line
that it's parked, and return to the thread. Don't act on it and don't open a second thread. If it
can't wait (something is at risk, or a date is close), say so and let the user choose.

The parked list isn't read at the start of a session or gone through every session. The board's
`Parked:` line holds the dates of the last reflections, and the script says when one is due:

- **Weekly**, once 7 days have passed since the last: go through the lines added since. Each
  becomes a line on the board under its topic, a change to a state file, or nothing.
- **Monthly**, at the first session of a month (it covers that week's too): go through the whole
  list, lines kept from earlier weeks included, and propose dropping what no longer matters. A
  drop is the user's call (`$W unpark "<text from the line>"` on their word).

Offer a reflection once, in one line; if the user declines, leave it until the next session. Once
one is done, update the `Parked:` line's date (`$W top "Parked: weekly <date> · monthly <date>"`). Don't make a reflection the next action otherwise.

## Deadlines

A deadline is a `Due <YYYY-MM-DD>:` line under its topic, and nothing more. At each start the
script lists what is due in the next 7 days and what is past due. The one exception is a GitHub
milestone's due date: it stays in GitHub, and you read it at each start until hisho is built
(`references/brief.md`, step 2).

- **Past due:** never present it as due. Ask "done, moved or still owed?" and write the answer: a
  met deadline's line goes (history to the progress list), a moved one gets its new date, and one
  still owed stays and is first in line for the next action.
- **A new or moved date** from the user, a session or a source is written in the same turn.
- **The nearest date decides the next action** (One thing, then ask).

**Only when the user's CLAUDE.md names a deadline calendar**, each active Due line also has one
all-day event there, titled `Due: <topic> – <what>`, with no guests and no reminders, shown as
free. Add it when the line is written and end the line with `[cal]`; move or retitle it with the
line; when the deadline is met, retitle it `Done: …` and keep it; remove it only when the user
drops the item. At each start, compare `projects.py calendar` with the calendar's `Due:` events
from today on: the user's edits there win, a `[cal]` line whose event is gone is asked about
("drop it?"), never quietly recreated. With no deadline calendar named, add an event only when
the user asks for one, on the calendar they name: by its id, never "primary", listing the
calendars first if unsure which is theirs.

## Decisions

A decision waiting on the user has two parts:

- **On the board, one line**: `Decide:` with the question, its options, the lean, and `Record:`
  the folder of the task whose progress record holds the full question, at most 400 characters
  (`references/board.md`).
- **The full record**, in the asking task's progress record under `### Waiting on the user`: why
  it comes up now, the checked facts the call turns on, two to four options with what each does
  and costs, the lean and its reason, who asked and the exact action they will take on an answer.
  It must stand on its own, because the user may answer days later, after the asking session is
  gone. A question no task asked (a person's, by mail) keeps its record in that thread, and the
  Decide line names it.

A session's question becomes a Decide line once its record reads on its own and its facts are
checked. **Rank** by what each blocks first (a session idle, a person waiting, a deadline at
risk), then by the soonest deadline in its topic (the script's order).

**When a decision is answered**, in the same turn: relay the answer (to a session through fukukan,
which steers it, launching fukukan with the relay when it isn't running; to a person as the
user's draft), remove the Decide line, add one line to the progress list
(`$W log <topic> "<the decision> → <the answer> (<who>, <their words>)" --kind Decided`), and
rewrite whatever else it touched: the Resume note, and the state file if the decision is worth
keeping (When a task closes). Say in one line what was recorded, naming the decision by its
topic. An answer that leaves a follow-up still needing the user (a merge on their word, say)
becomes a new line. If two people's answers conflict, raise the conflict to both.

## Settling from recorded decisions

The user's recorded decisions are the decisions in force in the state files, the `Decided:` lines
in the progress list, the answered records in any frozen questions archive
(`references/migration.md`), the decisions in progress records (each written once, as a clause
with who and when, in the line it constrains), and their CLAUDE.md and memory. Grep them by
topic. When one already answers a new question, settle it without
asking:

- **It must answer this question, not one like it.** A decision about a different repo, a
  different dataset or an earlier version of the plan settles nothing here. When in doubt, ask.
- **Cite it.** The progress list gets
  `$W log <topic> "by sanbo, per <the decision and where it lives>: <the answer>" --kind Settled`.
- **Show it.** In the opening or after a pass, list in chat what was settled this way, one line
  each with the citation, so the user can overturn it. An overturned settlement becomes the
  user's answer, and the session that acted on it hears the correction.
- **Never settle these**, however clear the precedent: merges, sends, deploys, applies,
  deletions, dropping a task, spending, anything that leaves the organization or is seen outside
  it, and any question whose recorded decisions conflict. They always go to the user. Removing
  a reply line the live check found "nothing asked" is not dropping a task: it corrects the
  board (brief.md, Fix the board).

## Interviewing the user

Ask the decisions waiting on the user with AskUserQuestion, unasked: when the next action is a
decision, ask it then; when the user asks to go through what's waiting; after a pass adds or
changes a Decide line in the topic the user is in; and when a report makes one answerable. Finish
the pass first (sources checked, board updated, a short summary in chat). The user can also
answer in chat in their own words (below).

- **Only decisions that are the user's and answerable now.** Leave out one that waits on a fact,
  a session or another person, and say so in one line. Topics under Someday are left out.
- **Read the full record first** (`projects.py record <folder>`), not just the board line.
- **One decision per question, up to four per call, in rank order.** Ask the rest once those
  answers are recorded.
- **Each question stands on its own.** The dialog may be all the user sees, so it carries the
  why-now sentence, the one or two facts the call turns on, and the ask. The header is a topic
  label of at most 12 characters (`Canopy layer`). The options are the record's, the lean first
  and marked "(Recommended)".
- **An answer is the user's word**; record it as above. Free text under "Other" is their answer,
  a question back or a redirection: act on it as written. An answer covers an action that needs
  the user's word (below) only when the question named that exact action.
- **An answer in chat names the decision by its topic.** Match it to a Decide line by topic,
  question and options, and to an option by what it says. If more than one could match, or the
  words don't settle on an option, ask which they meant before recording anything. A bare letter
  ("a") counts only when one decision is under discussion. Match each part of a reply that
  answers several on its own, and ask only about the parts that don't match.
- **A dismissed question stays open.** Don't ask it again this session unless its facts or lean
  change. When the user says to stop asking, list waiting decisions in chat by topic and options
  for the rest of the session.

## When a task closes

Fukukan hands a closed task over by marking its `Session:` line `(closed <date>)` and telling
this session; the brief lists each one under "Closed tasks waiting on their result". Its record
is still in place, and fukukan clears it only once the progress list holds the task's `Result:`
line, so record the result first:
`$W log <topic> "<session name>: <the result, and where its outputs are>" --kind Result`. A
dropped task's line says it was dropped and why. Then tell fukukan, which finishes the wrap-up;
the task leaves the board, and nothing of it is kept there.

- **Its result** goes into the state file the user's CLAUDE.md names for its topic, as a rewrite
  of what is true now and what comes next, not a log line. In a repo, the commits and the PR hold
  the work. With no state file named, the progress list's line is the record. Either way, the
  progress list's line names the result and where its outputs are (the PR, the file, the
  thread), because the task's record is cleared and a closing record drafted later reads it.
- **When it is the last task of a project that ends**, the project's closing record comes first
  (When a project ends, below), before its `Result:` line, since fukukan clears the record once
  that line is in.
- **A decision worth keeping** (one a later task might reopen, or that constrains later work)
  goes into the state file too, with who decided and when. Delete one a later decision overtakes,
  in the same edit. A one-off answer is relayed to the session that asked and is not saved there.
- **A state file in a repo:** a change to its status or decisions alone is committed and pushed
  to the default branch directly, with no PR and no merge by the session. Where the default
  branch requires a pull request, the repo's ruleset should exempt state files: say so to the
  user once, since changing a ruleset is their call. Until it does, open the PR and tell fukukan,
  whose `You:` line asks the user to merge it; never merge it yourself. Anything else in the repo follows the repo's
  usual rules.
- **A dropped task** leaves with no record, unless the reason is a decision worth keeping.

## When a project ends

A project ends when its outcome is reached, when the user drops it, or when the user answers
"closed" for one the script lists past its end. An area never ends; a project inside one ends on
its own `Outcome (<project>):` line. Each project that ends leaves a closing record, so finished
work can be accounted for later, by goal, after its task records are gone.

1. **Draft five fields**, from the records of its tasks still present (`projects.py record
   <folder>`, their Why, Done and Check against the why lines), the progress list's lines for its
   topic (grep), and the board's `Serves:` and `Outcome:` lines:
   - **Goal**: the project's outcome, and the goal in the user's CLAUDE.md it served.
   - **Contribution and role**: what the user did, and their role (led, co-led, contributed,
     reviewed), told apart from what sessions and other people did.
   - **Result, and for whom**: what changed and who it was for; for a dropped project, that it
     stopped, when and why.
   - **Outputs**: each one with its location (a merged PR, a release, a document's link or path).
   - **Evidence**: the source that shows the result (an acceptance, a reply, a release, a merged
     PR), checked live before it goes in.
2. **Ask one question** with AskUserQuestion: the drafted role and result, side by side, with
   "As drafted (Recommended)" and a second option that names the likeliest correction; free text
   under Other is their wording. The role and the result are the user's word; the other fields are
   checked facts. Write nothing until they answer. When the user dismisses the question or leaves
   it, keep the last task's worktree or record in place and add a line under the topic,
   `Decide: confirm the closing record for <project>`, so the next start shows it; tidy up only once
   the record is written.
3. **Write it where a closed result goes**: into the topic's state file as a section
   `## Closed: <project> (<YYYY-MM-DD>)` with the five fields, one line each, committed and pushed
   as a state file in a repo is (When a task closes); with no state file, into the progress list
   as five lines, one per field, each `<YYYY-MM-DD> · <topic> · Closed <project> · <field>: …`, so
   a grep by topic finds them all, each written as
   `$W log <topic> "<project> · <field>: …" --kind Closed`. They stand in for the last task's own
   closing line.
4. **Then clear it from the board**: the project's `Outcome:` line goes. A project topic's whole
   section leaves the board only when nothing else in it is open (a `Due`, `You`, `Decide`,
   `Run`, `Waiting on`, `Owed to` or other `Session:` line); ask the user about each open line
   first (keep it under another topic, or drop it on their word, written with `--word`). When the
   user's CLAUDE.md index names that topic, say so in one line: taking it off their index is
   their edit. Fukukan's own lines in the section (`Where`, a closed `Session:` line) are its to
   remove: ask it, then remove the empty section with `$W remove-topic`. Only then is the last
   task's record cleared, by fukukan's wrap-up once the
   `Result:` line is in.

## Working with fukukan

Dispatching tasks, steering sessions, PR reviews, merges and wrapping up are fukukan's (the
fukukan skill). This session keeps what it needs of them: holding a milestone against its why,
read from the task's record, and the Decide line for a session's question.

- **Asking fukukan.** When the user asks this session to start, steer, check on or wrap up a
  session, or to review or merge a PR, pass it to fukukan: `SendMessage` to `fukukan` when it
  runs. Otherwise look for a live holder of the name first (`claude agents --json`: a second
  launch under a held name is not refused, and two sessions would split its messages), then
  launch it from the board's folder, with any launcher the user's CLAUDE.md names:
  ```bash
  claude --bg --name fukukan "Use the fukukan skill. sanbo asks: <the request>. Reply to sanbo by SendMessage."
  ```
  A check request says "run your check". Go on without waiting; say what is still coming.
- **A merge, a send or anything outward needs the user's word in the session that acts.** Fukukan
  won't act on an approval relayed from here. When the user gives the word here, give them
  `claude attach <fukukan's id>` (or say to open fukukan) so they say it there.
- **What fukukan sends here**: a session's milestone (hold it against its why), a session's
  question (check it reads on its own, then its Decide line), a closed task (its result), and its
  check's answer (the opening).
- **A message to a person** goes through the `human-handoff` skill as a draft the user reads, and
  goes out only on their word.

## Moving from an earlier version

A user coming from an earlier version of this skill has its folder or its session under an old
name, a questions file or a project list. Read
`references/migration.md` before moving any of them: nothing in it is lost, and a questions file's
answered records stay where they are as a frozen archive.
