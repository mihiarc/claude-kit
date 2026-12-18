# Deadlines, the deadline calendar and overhead

## Deadlines

A deadline is a `Due <YYYY-MM-DD>:` line under its topic, and nothing more. The script lists what
is due in the next 7 days and what is past due, and sorts the board's deadlines and replies owed
into the four quadrants (sanbo's SKILL.md, Judging what is at risk: the four quadrants, defines
hard, firm and soft, who set a date, priority and the urgency windows). The one exception is a
GitHub milestone's due date: it stays in GitHub, and the check reads it (`references/check.md`).

- **A new date** from a source (a mail, a meeting, a contract, a session's report) goes on in the
  same turn it is checked, under its topic, citing where it came from: `$W add "<topic>" "- Due
  2026-12-15 (firm · Dana): methods section to the co-author (Gmail <id>)"`. Write how hard it is
  and who set it as the source shows them; leave out what it doesn't show, and the catch-up
  proposes it. A date a session guessed has no setter: write none, and the flag asks "confirm it
  or drop it?".
- **A date from the user** goes on as they gave it, and a priority only when they gave one, with
  `--word` and their words.
- **Past due:** never present it as due. Ask "done, moved or still owed?" and write the answer: a
  met deadline's line goes, with `$W log <topic> "<what was met> (<evidence>)" --kind Met`; a moved
  one gets its new date and a `Moved` line saying from when to when and on whose word; one still
  owed stays, and the answer is written on it ("still owed (<user>, <date>)").
- **What a flag asks** follows who set the date: the user's own, "do it or move it?"; someone
  else's, "do it, or tell <them> by <date>?", early enough that they can adjust; a client's goes
  through whoever the user's CLAUDE.md names.
- **What is urgent and important** reaches the user in sanbo's opening and at the top of hisho's
  chores. The urgent, low-priority ones are chores: a count in sanbo's opening, and listed when the
  user opens hisho.
- **Tags the user confirms** are written on their word, with `--word`: the catch-up proposes how
  hard each untagged line is and who set it, and the user confirms them in a batch, in sanbo or
  here.

## The deadline calendar

**Only when the user's CLAUDE.md names a deadline calendar**, each active Due line also has one
all-day event there, titled `Due: <topic> – <what>`, with no guests and no reminders, shown as
free. Add it when the line is written and end the line with `[cal]`; move or retitle it with the
line; when the deadline is met, retitle it `Done: …` and keep it; remove it only when the user
drops the item. In each check, compare `projects.py calendar` with the calendar's `Due:` events
from today on: the user's edits there win, and a `[cal]` line whose event is gone is asked about
("drop it?"), never quietly recreated.

With no deadline calendar named, add an event only when the user asks for one, on the calendar
they name: by its id, never "primary", listing the calendars first if unsure which is theirs.
Meetings already on the user's own calendar are not deadlines.

## Overhead

Some work serves none of the user's goals and still has to be done: housekeeping, a sign-in to
renew, invitations to answer, the merge or send a rule keeps for the user's word. It is overhead,
a cost to reduce, so it is marked and counted rather than dropped. Work that serves no goal and
needn't be done is not overhead: sanbo proposes dropping it in its pass.

- **Mark it.** A topic that serves no goal says `Serves: overhead (area)` (sanbo writes it). An
  overhead line under any other topic carries `(overhead since <YYYY-MM-DD>)` after its kind,
  dated the day it began waiting: `- Due 2026-12-20 (overhead since 2026-12-01): renew the domain`
  (board.md). Each owner marks its own lines: hisho marks `Due`, `Owed to` and `Waiting on`; a
  `You`, `Run` or `Session` line is fukukan's and a `Decide` line sanbo's, so ask the owner in one
  message.
- **Count it when the user asks for status.** The script counts the overhead actions waiting on
  the user (`You`, `Decide` and `Run` lines that are marked or sit in an overhead topic) and how
  long the oldest has waited. Other marked lines stay marked but are not counted, because they
  don't wait on the user. Give that count in one line in the brief, or when the user asks for the
  overhead. It is a measure to drive down, not a list to go through.
- **Automating a recurring kind** is sanbo's to propose, as an idea. When hisho sees the same kind
  of overhead come back (the progress list shows it done before, or it waits under several
  topics), send sanbo one line saying so.
