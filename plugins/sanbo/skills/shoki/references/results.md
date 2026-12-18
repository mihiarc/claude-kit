# A closed task's result

A task's progress record holds what it found and made, and fukukan clears that record when it
wraps the task up. So before the record goes, the result is written where it outlives the
session: one `Result` line in the progress list, and, when the user's CLAUDE.md names a state
file for the topic, a rewrite of what is true now in that file. The weekly sweep later reads the
`Result` lines as one of its sources (`log.md`), so the user's work log gains the task's work
without a second account of it.

## The hand-over

Fukukan marks the task's `Session:` line `(closed <date>)` and tells shoki: the topic, the
session's name, its record's folder, and merged or dropped (and why). It launches shoki with the
hand-over when no session holds the name. The brief and `gather` list such a task under "Closed
tasks waiting on their result" until the progress list holds a `Result:` line naming the session,
dated on or after the close.

## Writing the result

1. **Read the record** while it is still there: `python3 -I
   "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py" record <folder>` (its Why, Next, Done and
   Check against the why), and further by line number when needed.
2. **Check what it claims**, once each: a PR merged (`gh pr view <n> --json state,mergeCommit`),
   a document at its link, a file at its path. A claim that doesn't hold is left out and named to
   fukukan.
3. **Write the line**, unless the progress list already holds a `Result:` line for this session
   (`grep -F "<session name>: " "<progress list>"`, read under its topic): a task handed over twice
   (by fukukan and by a migration step, say) gets one line, and fukukan hears that it is in.
   `$W log "<topic>" "<session name>: <the result, and where its outputs are>" --kind Result`
   (`$W` as SKILL.md gives it). Name each output by where it lives (the PR, the release, the
   document's link, the file's path), because the record is about to be cleared and the sweep,
   a review or a closing later reads only this line. A dropped task's line says it was dropped,
   when and why, and what it left. At most 400 characters; the writer refuses more.
4. **Tell fukukan** in one message that the line is in, so it finishes the wrap-up.

## The state file

When the user's CLAUDE.md names a state file for the topic (the board's `State:` line points to
it), the result also goes there, as a rewrite of what is true now and what comes next, not a log
line. The decisions in force in that file are sanbo's: when the record holds a decision worth
keeping (one a later task might reopen, or that constrains later work), send it to sanbo with who
decided and when, and sanbo writes it. A one-off answer is not kept.

A state file in a repo: a change to what is true now is committed and pushed to the default
branch directly, with no PR. Where the default branch requires a pull request, say once to the
user that the repo's ruleset could exempt state files (changing a ruleset is their call), open the
PR, and tell fukukan, whose `You:` line asks the user to merge it; never merge it yourself.

## The last task of a project

When the handed-over task is the last open session of a project (a topic's `Outcome:` line, or
an `Outcome (<project>):` line in an area), write its `Result` line first, so fukukan isn't held,
then look at the outcome:

- **Met, and the evidence shows it** (an acceptance, a reply, a release): the project has ended.
  Draft its closing entry now (`closing.md`); it is a draft, so the user confirms or corrects it in
  the weekly review.
- **Not clearly met, or dropped:** tell sanbo in one line, which asks the user "closed, or a new
  end?" when they are next in that topic. On "closed", sanbo asks for the closing entry.
