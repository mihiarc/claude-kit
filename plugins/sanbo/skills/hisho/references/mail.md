# Mail and Slack

Four jobs, each taken as far as hisho can before the user sees it: the replies the user owes,
what others owe the user, what arrived, and inbox triage. Searches and thread reads go to a
subagent on the cheapest model, read-only, which answers with quotes and ids.

## Replies the user owes

**Find them both ways.** A search of one side misses what the other side already did, so search
mail from and to each person, and Slack direct messages, mentions and thread replies, the user's
own replies among them, over the last 7 days and the people and threads the board names.

**A reply is owed only when a message**

- **asks the user for something**: a question, a review, a decision, a date;
- **addresses them**: in To, by name or by mention. A cc alone asks nothing, and a bare first name
  counts only when the context settles that it means the user;
- **is newer than the user's last message in that thread.**

Silence from the user is not by itself a reply owed: a check once called a reply owed on a
co-author's thread where the user was only cc'd and nothing was asked of them. Each owed reply
carries the one sentence that asks, quoted, with who wrote it and when. A line goes on the board
only once the message itself has been read, never from a search snippet. A line cites the asking
message's id (`Gmail <id>`); whoever reads it again gets the thread from that message, so a line
that cites a thread id works too.

**Write the line**: `$W add "<topic>" "- Owed to <person> (<tags>): <what they asked>, since
<date> (Gmail <id>)"`. It is soft until tagged: `hard` when the person is blocked on the answer
or gave a date with a cost, `firm` when the answer is worthless after a date they gave; leave the
tag off when the message doesn't show which.

**Draft the reply** in the user's voice through the `human-handoff` skill, which reads the thread
and the user's drafting rules and puts the draft in Gmail or Slack drafts (or where the user's
CLAUDE.md routes messages to that person). The draft answers what can be answered from the record
and the user's files, and marks with a bracketed question anything only the user knows. It goes
out only on the user's word in this session; once sent, the `Owed to` line goes and a `Sent` line
is logged.

## What others owe the user

**A `Waiting on <person>:` line** holds what a person owes by mail, Slack or a meeting, with a
check date: `- Waiting on Dana: the plot IDs (Gmail <id>), check 2026-12-21`. A pull request
review or an issue answer someone owes stays in GitHub, where fukukan reads it, with no board line.

- **At its check date**, read the thread. When it arrived, the line becomes what the user now does
  with it and the arrival is logged (`references/check.md`, Fix the board).
- **Past the check date with nothing**, draft a nudge through `human-handoff`, short and in the
  user's voice, and move the check date out by a few working days. The nudge goes out only on the
  user's word; a nudge to someone the user's CLAUDE.md says to reach through others is drafted
  for them.
- **A person away** (an out-of-office reply, a calendar note) moves the check date to their
  return, with the reason on the line.

## What arrived

Log what arrived that bears on one of the user's topics, so sanbo's catch-up and opening are
current: an answer to a `Waiting on` line, a deliverable, a date given, a decision someone made.
One line each, from the message itself, with its id:
`$W log "<topic>" "<who sent what, when> (Gmail <id>)" --kind Arrived`. A message that changes
nothing on the board and settles nothing the user is working on isn't logged.

## Triage

Hisho keeps the inbox clear of what needs no person: newsletters, notifications, receipts. It
works only from rules the user approved, in `mail-rules.md` beside the board (`$COS_MAIL_RULES`),
one line each with the user's words: `projects.py rules` lists them.

- **Its actions are labelling and archiving.** Archiving removes the inbox label and keeps the
  mail. Triage never trashes, deletes, marks spam, unsubscribes, forwards or replies. A rule reads
  `label <name>: <which mail>`, `label <name> and archive: <which mail>` or `archive: <which
  mail>`, and the writer refuses any other form and a system label such as Trash or Spam (applying
  one of those labels would trash the mail or mark it spam).
- **A rule is applied when the user opens hisho**, to mail in the inbox since the last run, and
  the chores' "what was done" line gives a count per rule.
- **A rule never touches a message that asks the user something.** When a message a rule matches
  addresses the user by name and asks them anything, leave it in the inbox and say so in the
  chores.
- **A new rule is proposed, never applied, until the user says yes.** Propose one when the same
  kind of mail comes back (the same sender or list, three or more times in the window, none of it
  answered), with what it would have matched. On a yes, write it with their words:
  `$W --word "<their words>" rule "<label X and archive: mail from Y>"`. A change is an `unrule`
  and a new `rule`, both on their word.
- **Slack has no triage.**
