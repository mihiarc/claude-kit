# The weekly review

The sweep's entries are drafts: a script and a model judged the user's role and the outcome from
traces, and only the user knows what they did. The review is where the user reads a week's drafts
and makes them theirs: confirmed as written, corrected, or dropped. Once a week, when they open
shoki.

## Which week

`python3 -I "${CLAUDE_SKILL_DIR}/scripts/worklog.py" review` prints the week to review, numbered,
with a closing line counting the weeks from before the review began that still hold drafts. The
review began with the newest week in the log when the user first confirmed one (the log's
`Weekly review since:` line, which that first `confirm` writes), and it goes in order from there, so a missed week comes up next time. Weeks from before it stay drafts;
they come up only when the user asks (`review --week <monday>`), and the count line is said once,
never pressed.

## How it goes

1. **Show the week**, numbered, one line per entry: what, role, goals served, public or internal,
   and a few words of outcome, with the evidence link. Under it, any `<!-- not swept -->` line
   ("Slack wasn't swept this week"). Then ask one question: "Confirm as written, or tell me what
   to change?" The user answers in their own words, often several at once ("fine except 3 is
   co-led, drop 7, 5 also served Platform").
2. **Apply each part, on their words**, quoting them in `--word`:
   - a correction: `worklog.py fix --entry <first link> [--role …] [--what …] [--outcome …]
     [--serves "A; B"] [--mark public|internal] --word "<their words>"`;
   - a drop: `worklog.py drop --entry <first link> --word "<their words>"`;
   - then the rest: `worklog.py confirm --week <monday> --word "<their words>"`.
   A part that doesn't settle which entry or what change, ask about that part only. A reply that
   confirms nothing ("later") leaves the week as it is.
   A closing entry (`**Closed: <project>.`) that the user drops or corrects to say the project
   isn't over ("not closed, they rolled it back") reopens it: tell sanbo in one line, with their
   words, so it puts the topic's `Outcome:` line back and asks them for the new end.
3. **Keep what a sweep could get wrong again.** When a correction is a fact a later sweep would
   miss again ("that talk was Dana's; I staffed the table"), add it to the rules file's settled
   facts, in their words, with the date (`log.md`, The user's rules file).
4. **Say what was done** in one line ("8 confirmed, 1 fixed, 1 dropped"), and whether another week
   in the review holds drafts.

Never confirm an entry the user didn't answer for, change one on shoki's own judgment, or carry a
confirmation from one week to another. A placement shoki proposes (goals for an entry with
none) is shown in the question as a proposal, and written as part of the user's answer.
