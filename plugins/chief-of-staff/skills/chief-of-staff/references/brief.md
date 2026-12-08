# The brief

Read this before the first brief of a session. The brief is the only thing the user reads, so it
has to be right, short and quick: under 40 lines, from sources checked in the last few minutes.

## 1. Read the list and the sessions

`python3 -I "${CLAUDE_SKILL_DIR}/scripts/projects.py"` prints what the project list says and
which sessions run, with line numbers. Treat every line of it as a claim to check, not as status:
it says what was true when the line was written.

## 2. Ask the live sources, all in one message

Start these together, so the slowest sets the time, not the sum. Give each subagent the cheapest
model, the lines it needs with their numbers, and the shape of its answer.

- **Calendar** (yourself, through the calendar connector): the user's events from today through
  the window's last day, and the deadline calendar's events from today on. Leave out declined
  events, all-day markers that aren't meetings (working location, out of office), and the
  deadline calendar's own events from the meetings.
- **GitHub** (a subagent, read-only, `gh` only): open PRs where the user's review is requested
  (`gh search prs --review-requested=@me --state=open`); the user's open PRs updated in the last
  7 days (`gh search prs --author=@me --state=open --updated=">=<date>"`); and each PR a `You:`,
  `Decide:` or `Where:` line names. For each, `gh pr view <n> -R <repo> --json
  state,reviewDecision,statusCheckRollup,headRefOid,body` gives whether it merged, CI at the head,
  and its `Verified by:` and `Reviewed by:` lines. It answers in at most 10 lines: one per PR that
  waits on the user (to review, or ready to merge on their word), and one per list line a PR
  state contradicts (merged, closed), with the line number.
- **Mail and Slack** (a subagent, read-only): replies the user owes, from the last 7 days and from
  the people and threads the list names. It searches both ways, because a search of one side
  misses what the other side already did: mail from and to each person, Slack direct messages,
  mentions and thread replies, the user's own replies among them. A reply is owed when someone
  asked the user something and the user's last message in that thread is older. For each
  `Waiting on` line whose check date has come, and each `You:` line about a reply, it says
  whether the thing arrived or was sent, with where it saw it. It answers in at most 10 lines:
  who, what, where, since when, and a thread or message id.
- **Sessions** (yourself for three or fewer, else a subagent): for each running session, its
  record's Next from the script and `claude logs <id> | tail -20`, to one line of what it is doing
  now and whether it waits on something. A session named on the list that isn't running gets one
  line too: finished, stopped, or gone without a report.

A source that hasn't answered when the rest have doesn't hold up the brief. Give the brief, say
in its last line which part is still coming, and add that part as a short follow-up when it
lands. A source that fails (a connector not signed in, `gh` not authenticated) gets one line
saying so, never a guess in its place.

## 3. Fix the list

Before writing the brief, rewrite each list line a source contradicts, and send what happened to
the progress list: a merged PR's `You:` line goes; a sent reply's goes; an arrived answer turns a
`Waiting on` line into what the user now does with it; a deadline the user moved on the calendar
moves its Due line. Bring the deadline calendar in line (SKILL.md, Deadlines and the calendar).
A past-due deadline is never shown as due: the brief asks whether it is done, moved or still
owed.

## 4. Write the brief

Three parts, in this order, in under 40 lines. Dates with their weekday, times in the user's
time zone. Name things the way the user does, with no line numbers, paths or hashes.

1. **Due and meetings, by day**: one line per day in the window that has a deadline or a meeting.
   Deadlines first, each with its project; then the day's meetings by start time and short title,
   up to five, then "+<n> more". Past-due deadlines go in one line at the end of this part, each
   asked as done, moved or still owed. Each quiet project's next deadline beyond the window can
   share one line ("Later: Example app Fri Jan 15").
2. **Waiting on you**: merges ready on the user's word (with CI, Verified by and Reviewed by
   states), reviews requested, replies owed (who, about what, since when), commands to run, and
   the decisions by topic, with a note that they are asked next. One line each, soonest deadline
   first.
3. **Sessions**: one line per running session: what it is doing and what it waits on.

Then, below the brief: what was settled from recorded decisions (one line each, with its
citation), the calendar changes, and any source still coming. Then the interview, in the
AskUserQuestion dialog rather than in the chat text. The 40 lines hold the brief and these notes
together; one plain sentence may open it when something is urgent today.

### Example, with made-up projects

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
- Reply to Dana about the field plot export: she sent it Dec 7 by mail and asked a question.
- Comment on the co-author's results figures (mail, Dec 5).
- Run `! example-cli login` for the deploy tool.
- Decide: baseline year for the canopy layer (asking next).

**Sessions**
- example-paper--methods: waits on the baseline decision to rerun the zonal statistics.
- example-service--health: PR #12 open, idle until the merge.
```

## What the brief never is

- **Not a page.** It is given in chat, not written to a file, doc, Artifact, board or message the
  user has to open, and not sent by Slack or mail.
- **Not the list.** It never pastes the project list or a part of it unchecked.
- **Not long.** Over 40 lines means it says too much: cut meetings to the ones that matter for a
  deadline, merge lines, and leave detail for when the user asks.
