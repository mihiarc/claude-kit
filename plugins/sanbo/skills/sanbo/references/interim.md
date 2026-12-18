# Jobs sanbo holds until hisho and shoki are built

Sanbo is counsel: the user's thinking partner (SKILL.md). Tracking is the staff's. Until hisho
(the secretary: mail, Slack, the calendar, meeting notes, deadlines, replies owed) and shoki (the
clerk: finished tasks' results and project closings) are built, sanbo still holds these jobs, so
nothing goes unwatched in between. Each runs only when the user asks for it, when a session or
fukukan hands one over, or when the catch-up finds something urgent; none of them is part of the
opening, and none is read out unasked. Each build moves its part out of this file in the same
change: hisho takes Deadlines, Overhead, the `Owed to` and `Waiting on` lines and the live check
(`references/brief.md`); shoki takes When a task closes and When a project ends.

## Deadlines

A deadline is a `Due <YYYY-MM-DD>:` line under its topic, and nothing more. The script lists what
is due in the next 7 days and what is past due. The one exception is a GitHub milestone's due
date: it stays in GitHub, and the live check reads it until hisho is built (`references/brief.md`,
step 2).

- **Past due:** never present it as due. Ask "done, moved or still owed?" and write the answer: a
  met deadline's line goes (history to the progress list), a moved one gets its new date, and one
  still owed stays.
- **A new or moved date** from the user, a session or a source is written in the same turn, with
  how hard it is and who set it as its source shows them (`(firm · Dana)`), and a priority only
  when the user gave one, with `--word`.
- **What is urgent and important** is the one tracking item the opening carries, one line each
  (SKILL.md, Judging what is at risk: the four quadrants). The urgent, low-priority chores are a
  count there, and a list when the user asks.

**Only when the user's CLAUDE.md names a deadline calendar**, each active Due line also has one
all-day event there, titled `Due: <topic> – <what>`, with no guests and no reminders, shown as
free. Add it when the line is written and end the line with `[cal]`; move or retitle it with the
line; when the deadline is met, retitle it `Done: …` and keep it; remove it only when the user
drops the item. When the live check runs, compare `projects.py calendar` with the calendar's `Due:` events
from today on: the user's edits there win, a `[cal]` line whose event is gone is asked about
("drop it?"), never quietly recreated. With no deadline calendar named, add an event only when
the user asks for one, on the calendar they name: by its id, never "primary", listing the
calendars first if unsure which is theirs.

## Overhead

Some work serves none of the goals and still has to be done: housekeeping, a sign-in to renew,
invitations to answer, the merge or send a rule keeps for the user's word. It is overhead, a cost
to reduce, not a goal to advance, so it is marked and counted rather than dropped. Work that
serves no goal and needn't be done is not overhead: propose dropping it (SKILL.md, The pass in the catch-up).

- **Mark it.** A topic that serves no goal says `Serves: overhead (area)`. An overhead line under
  any other topic carries `(overhead since <YYYY-MM-DD>)` after its kind, dated the day it began
  waiting: `- You (overhead since 2026-12-01): sort the downloads folder`
  (`references/board.md`). Mark a line when it goes on the board or when the pass finds it serves
  no goal; give the date when it is known. Each owner marks its own lines: you mark yours
  (`Decide`, `Due`, `Owed to`, `Waiting on`), and a `You`, `Run` or `Session` line is fukukan's
  to mark, so ask it in one message.
- **Count it when the user asks for status.** The script counts the overhead actions waiting on the user (`You`,
  `Decide` and `Run` lines that are marked or sit in an overhead topic) and how long the oldest
  has waited. Other marked lines (an overhead task's `Session:` line, a `Due` or `Waiting on`
  line) stay marked but are not counted, because they don't wait on the user. Give that count in one
  line when the user asks for status or for the overhead. It is a measure to drive down, not a list to go through.
- **Propose automating a recurring kind, one at a time.** When the same kind of overhead action
  comes back (the progress list shows it done before, or it waits under several topics), propose
  one way to take it off the user: a skill, a scheduled task or a script. One proposal per
  session, offered as an idea (SKILL.md, Thinking with the user) and only when nothing is past due. A declined one goes to the
  progress list as a `Decided:` line and is not proposed again unless its facts change. A
  proposal says what the automation would send or change beyond the user's own machine, and it
  never takes over an action this skill keeps for the user's word (merges, sends, deploys,
  applies, deletions, spending). Answering an invitation sends a reply, so it is a send. That
  rule, and any change to it, is the user's own.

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
