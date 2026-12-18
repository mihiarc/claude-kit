# Jobs sanbo holds until shoki is built

Sanbo is counsel: the user's thinking partner (SKILL.md). Tracking is the staff's: hisho keeps
mail, Slack, the calendar, meeting notes and deadlines (the hisho skill). Until shoki (the clerk:
finished tasks' results and project closings) is built, sanbo still holds its jobs, so nothing
goes unrecorded in between. Each runs when fukukan hands over a closed task or the user asks;
neither is part of the opening, and neither is read out unasked. Shoki's build moves this file's
parts out in the same change.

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
