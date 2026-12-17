# The live check, the opening and the full brief

Read this before the first start of a session. Every session starts with the live check and a
short opening that names one next action. The full brief of the week is given only when the user
asks for it. Both are all the user reads, so they have to be right, short and quick, from sources
checked in the last few minutes.

## 1. Read the board and the sessions

`python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py"` prints what the board says and which
sessions run, with line numbers. Treat every line of it as a claim to check, not as status: it
says what was true when the line was written.

## 2. Ask the live sources, all in one message

Start these together, so the slowest sets the time, not the sum. Give each subagent the cheapest
model, the lines it needs with their numbers, and the shape of its answer.

- **Calendar** (yourself, through the calendar connector): the user's events from today through
  the window's last day, and, only when the user's CLAUDE.md names a deadline calendar, its
  events from today on. Leave out declined events, all-day markers that aren't meetings (working
  location, out of office), and the deadline calendar's own events from the meetings.
- **GitHub and the sessions** are fukukan's check (the fukukan skill's `references/check.md`).
  When the brief's Staff checks part marks it fresh, its lines on the board are current and its
  last answer is what you use; don't check them again. When it is stale or missing, ask fukukan
  for one (SKILL.md, Working with fukukan), with the other sources: its answer comes in at most
  10 lines, PRs that wait on the user first, then sessions that finished, failed or wait on the
  user, lines of yours a PR's or an issue's state contradicts (with their line numbers), and one
  line per topic whose issues have something to say.
- **GitHub milestones** (yours until hisho is built, and the only GitHub read you make): in each
  topic's repos, `gh api repos/<repo>/milestones --jq '.[] | select(.due_on) | [.title, .due_on,
  .open_issues] | @tsv'`. A milestone whose due date is within the 7-day window or past is a
  deadline; it stays in GitHub, with no board line.
- **Mail and Slack** (a subagent, read-only): replies the user owes, from the last 7 days and from
  the people and threads the board names. It searches both ways, because a search of one side
  misses what the other side already did: mail from and to each person, Slack direct messages,
  mentions and thread replies, the user's own replies among them. A reply is owed only when a
  message asks the user for something, addresses them (in To, by name or by mention; a cc alone
  asks nothing), and is newer than the user's last message in that thread. Silence from the user
  is not by itself a reply owed, because a start once called a reply owed on a co-author's thread
  where the user was only cc'd and nothing was asked of them. Each "owed" carries the one sentence
  that asks, quoted, with who wrote it and when. For each `Waiting on` line whose check date has
  come, and each `Owed to` line, it says whether the thing arrived or was sent, with
  where it saw it; an `Owed to` line whose thread asks the user nothing is "nothing asked", and one
  whose thread it can't find is "not found", never owed. It answers in at most 10 lines, owed
  replies first: who, the quoted ask, where, since when, and a thread or message id.

A source that hasn't answered when the rest have, fukukan's check included, doesn't hold up the
opening. Go on, say which part is still coming, and add it as a short follow-up when it lands. A
source that fails (a connector not signed in, fukukan's check reporting `gh` not authenticated)
gets one line saying so, never a guess in its place.

## 3. Fix the board

Before saying anything, rewrite each of your own lines a source contradicts, through the writer,
and send what happened to the progress list: a sent reply's `Owed to` line goes (`Sent`); an
arrived answer turns a `Waiting on` line into what the user now does with it (`Arrived`); a line
of yours citing an issue that closed goes, or is reworded when it holds more than the issue (a
reply owed, say). Fukukan fixes its own lines (a merged PR's `You:` line, a `Session:` line whose
session is gone) in its check; a line of its that your sources contradict goes to it in one
message. An `Owed to` line the mail and Slack
check found "nothing asked" goes too, since nothing was ever asked: this corrects the board, it
isn't dropping a task, so it needs no question. A reply the check calls owed without a quoted ask
is unchecked: ask the subagent for the quote once, and with none, treat it as "not found". A "not
found" line stays, and the opening asks "still owed, or drop it?". A milestone due in the window or
past is asked about like a Due line but stays in GitHub, with no copy on the board: the user closes
or re-dates it there, and the question stops once they have. With a deadline calendar named, a
deadline the user moved there moves its Due line (SKILL.md, Deadlines). Rewrite the Resume note of
any topic whose thread the sources moved. Note which topics moved since the newest Resume note's
time: at a return the opening asks "which topic?" only when there is more than one, and at the
day's first start the touch list stands in for the question.


Record the result of each closed task the brief lists as waiting on it (SKILL.md, When a task
closes), so fukukan can finish its wrap-up.

Then hold each task against its why (SKILL.md, Holding work against the goals, The pass at each
start): carry it, move it to Someday, or propose dropping it. A task whose why is in doubt gets
its record read (`projects.py record <folder>`); the rest are judged from the board, the topic's
Resume note and the goals in the user's CLAUDE.md. A carry is silent.

## 4. The opening

A few lines, never the full brief unasked: at a return, about five, and under ten when much has
moved; at the day's first start, those plus the sessions and the touch list, within a screen.
Dates with their weekday; things named the way the user names them, with no line numbers, paths or
hashes. The week's deadlines feed the touch list and the choice of next action; they are not
listed. At a return a session gets a line only when it finished, failed, or waits on the user. A reply is called
owed, here and in the full brief, only with the quoted ask the check returned.

1. What changed that the user should know, one line each, and what was settled from recorded
   decisions, each with its citation. A topic's issues get at most one line, only when they have
   something to say (`Example service: 29 open, 8 waiting on a decision`); plain open issues get
   none unless asked; when more than three topics have one, the rest share a line. Then what the
   pass moved to Someday and what it proposes to drop, one line each with its reason, and each task
   waiting for a topic, asked as "which topic, or drop it?".
2. Each past-due deadline, a milestone's included: "done, moved or still owed?", each project past
   its end: "closed, or a new end?", and each reply line the check couldn't find: "still owed, or
   drop it?". Then the overhead count, when the script gives one, and the count of open issues in
   repos no topic names when it is above 0, one line each.
3. At the day's first start (the script's Touch list part says so): the sessions by topic in
   three groups (waiting on you, running, finished since the last list's day), then the candidate
   touch list, one line per topic with its reason (SKILL.md, The morning opening). Write the
   board's `Touch` line before the opening is given. The touch list stands in for "which topic?".
4. At a return, when more than one topic moved: **which topic?**, as AskUserQuestion with
   `multiSelect: true`, one option per topic that moved (four to a question; a second question in
   the same call takes the rest), each described in one line by what changed and its nearest date
   within 7 days. Recommend none unless a date is close or someone outside is waiting.
5. One next action and why it is first (SKILL.md, One thing, then ask), then ask. At the day's
   first start it is where on the touch list to begin. When it is a decision, the question is the
   dialog.
6. A due reflection on the parked list, and the ask about a last list that was never closed, each
   in one line.

### Example of a return, with made-up topics

```markdown
Since Monday: example-service #12 passed review and waits on your merge. Dana sent the field plot export.
Moved to Someday: the garden seed order, since nothing needs it before February. Drop the old export cleanup? Nothing has touched it in a month and no goal needs it.
Past due: Example service health route on staging (Fri Dec 4): done, moved or still owed?
Overhead waiting on you: 3 actions, the oldest since Tue Nov 24.
Next: decide the canopy baseline year, because the methods section is due Thursday and its rerun waits on it. Ask it now?
The monthly look through the parked list is due; want it after this?
```

### Example of the day's first start, with made-up topics

```markdown
Since Monday: Dana sent the field plot export.
Past due: Example service health route on staging (Fri Dec 4): done, moved or still owed?

**Sessions**
- Waiting on you: Example paper · the methods rerun needs the canopy baseline year before it can start.
- Running: Example app · rebuilding the settings page tests.
- Finished since Monday: Example service · the health route passed review and CI; PR #12 waits on your merge.

**Touch list for Tue Dec 8**
- Example paper: methods section due Thu Dec 10, and the rerun waits on your baseline decision.
- Example service: release 1.2 due Mon Dec 14; #12 is ready to merge.
- Example admin: frog, the downloads folder has waited since Tue Nov 24. First step: delete the installers.

Start with the canopy baseline year, because Thursday's methods section and a session both wait on it. Ask it now?
What got checked on Monday's list? Say it, or send a photo.
```

## 5. The full brief, when asked

Three parts, in this order, in under 40 lines. Dates with their weekday, times in the user's
time zone. Name things the way the user does, with no line numbers, paths or hashes.

1. **Due and meetings, by day**: one line per day in the window that has a deadline or a meeting.
   Deadlines first, each with its topic; then the day's meetings by start time and short title,
   up to five, then "+<n> more". Past-due deadlines go in one line at the end of this part, each
   asked as done, moved or still owed. Each quiet topic's next deadline beyond the window can
   share one line ("Later: Example app Fri Jan 15"). A milestone due in the window counts as a
   deadline here, under its topic.
2. **Waiting on you**: merges ready on the user's word (with CI, Verified by and Reviewed by
   states), reviews requested, replies owed (who, about what, since when), commands to run, and
   the decisions by topic (a topic's `decision` issues as one line with their count), with a note
   that they are asked next. One line each, soonest deadline
   first.
3. **Sessions**: one line per running session: what it is doing and what it waits on.

Then, below the brief: what was settled from recorded decisions (one line each, with its
citation), any deadline calendar changes, and any source still coming. Then one next action, and
ask. The 40 lines hold the brief and these notes together; one plain sentence may open it when
something is urgent today.

### Example, with made-up topics

```markdown
**Tue Dec 8, the week to Mon Dec 14**

**Due and meetings**
- Tue Dec 8: 10:00 Team standup · 14:00 Partner call
- Thu Dec 10: Due Example paper, methods section to the co-author · 11:00 Lab meeting
- Mon Dec 14: Due Example service, release 1.2
- Past due: Example service health route on staging (Fri Dec 4): done, moved or still owed?
- Later: Example app settings page out of beta, Fri Jan 15

**Waiting on you**
- Merge example-service #12 (health route): CI passing, verified, reviewed. Say "merge #12".
- Reply to Dana about the field plot export (mail, Dec 7): "Can you check the plot IDs before I send the rest?"
- Comment on the co-author's results figures (mail, Dec 5).
- Run `! example-cli login` for the deploy tool.
- Decide: baseline year for the canopy layer.

**Sessions**
- example-paper--methods: waits on the baseline decision to rerun the zonal statistics.
- example-service--health: PR #12 open, idle until the merge.

Next: the canopy baseline decision, because the methods section is due Thursday. Ask it now?
```

## What the opening and the brief never are

- **Not a page.** They are given in chat, not written to a file, doc, Artifact or message the
  user has to open, and not sent by Slack or mail.
- **Not the board.** They never paste the board or a part of it unchecked.
- **Not long.** Over 40 lines means it says too much: cut meetings to the ones that matter for a
  deadline, merge lines, and leave detail for when the user asks.
