# The check

The check reads hisho's live sources, fixes hisho's own lines that they contradict, and stamps
`Checked hisho`. It runs when the user opens hisho with a stale check, when sanbo or another
session asks for status or a check, and before the full brief. What it gives has to be right,
short and quick, from sources read in the last few minutes.

## 1. Read the board

Run both, in one message: `python3 -I "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py"` prints
what the board says (due by day, past due, waiting, sessions) and each persona's last check;
`… projects.py gather --head` prints the four quadrants, the untagged lines and the tasks waiting
for a topic. Both give line numbers. Treat every line as a claim to check, not as status: it says
what was true when it was written.

## 2. Ask the live sources, all in one message

Start these together, so the slowest sets the time, not the sum. Give each subagent the cheapest
model, the board lines it needs with their numbers, and the shape of its answer.

- **Calendar** (yourself, through the calendar connector): the user's events from today through
  the window's last day, and, only when the user's CLAUDE.md names a deadline calendar, its
  events from today on. Leave out declined events, all-day markers that aren't meetings (working
  location, out of office), and the deadline calendar's own events from the meetings.
- **Mail and Slack** (a subagent, read-only; `references/mail.md` gives the rules it applies):
  replies the user owes, from the last 7 days and from the people and threads the board names;
  for each `Waiting on` line whose check date has come, and each `Owed to` line, whether the thing
  arrived or was sent, with where it saw it. It answers in at most 10 lines, owed replies first:
  who, the quoted ask, where, since when, and a thread or message id.
- **Meeting notes** (a subagent, read-only), only when the user's CLAUDE.md names where they
  are: the meetings modified since the last check, or in the last 7 days with none, read as
  `references/meetings.md` says. It answers per meeting, in at most 10 lines.
- **GitHub milestones** (the only GitHub read hisho makes): in each topic's repos, `gh api
  repos/<repo>/milestones --jq '.[] | select(.due_on) | [.title, .due_on, .open_issues] | @tsv'`,
  leaving out the GitHub owners the user's CLAUDE.md excludes. A milestone whose due date is
  within the 7-day window or past is a deadline; it stays in GitHub, with no board line.

A source that hasn't answered when the rest have doesn't hold up the answer. Go on, say which
part is still coming, and add it as a short follow-up when it lands. A source that fails (a
connector not signed in, `gh` not authenticated) gets one line saying so, never a guess in its
place, and is left out of the stamp.

## 3. Fix the board

Before saying anything, rewrite each of hisho's lines a source contradicts, through the writer,
and send what happened to the progress list:

- **A reply sent**: its `Owed to` line goes (`$W remove …`, then `$W log <topic> "<what was sent,
  to whom> (<thread>)" --kind Sent`).
- **An answer arrived**: the `Waiting on` line becomes what the user now does with it (an `Owed
  to` line when it asks for a reply; a `Due` line when it gives a date; a message to fukukan when
  it is work for a session), and the arrival is logged (`--kind Arrived`).
- **Nothing asked**: an `Owed to` line whose thread asks the user nothing goes. This corrects the
  board; it isn't dropping a task, so it needs no question.
- **Not found**: a line whose thread the check can't find stays, and the answer asks "still owed,
  or drop it?". A reply the subagent calls owed without a quoted ask is unchecked: ask it for the
  quote once, and with none, treat it as not found.
- **An issue closed**, as fukukan's check reports it: a line of hisho's citing it goes, or is
  reworded when it holds more than the issue (a reply owed, say). Hisho reads no issues itself.
- **The deadline calendar moved**: with a deadline calendar named, a deadline the user moved
  there moves its `Due` line (`references/deadlines.md`).
- **A milestone due** in the window or past is asked about like a Due line but stays in GitHub:
  the user closes or re-dates it there, and the question stops once they have.
- **New from the sources**: a reply owed, a date given, a promise made in a meeting go on the
  board under their topic, each checked and cited as `SKILL.md`, Its lines, says. Work no topic
  fits goes under `# No topic` (`$W add --new-topic --under no-topic "<a short name>" "<the line>"`),
  where sanbo's opening asks the user to place it. Its `Due` and `Owed to` lines still count in the
  quadrants, marked `(no topic)`, so a date or a reply owed reaches the user before it is placed.

A line another persona owns that a source contradicts goes to that persona in one message: a
`You:` line whose reply was sent to fukukan, a Resume note a meeting moved to sanbo.

## 4. Stamp the check

`$W check "<the sources read>"`, naming only the sources that answered (`calendar, mail, Slack,
meeting notes, milestones`). Its freshness lifetime is 6 hours unless the user sets another in
`COS_FRESH` (`hisho=12`) in their Claude Code settings' `env`.

## 5. Answer

- **To sanbo or another session**, by `SendMessage`, in at most 10 lines: replies owed first
  (who, the quoted ask, since when), then deadlines due or past due in the window, then what
  arrived that bears on a topic, then what is still coming.
- **To the user**, in chat: the chores (`SKILL.md`, When the user opens hisho) or, when they asked
  for it, the full brief (`references/brief.md`).
