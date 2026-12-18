# The board

Read this before writing any line to the board, the progress list or the parked list, or changing
the board's layout. `scripts/projects.py` reads these formats, so keep to them; it lists any line
it can't read. Every write goes through its `write` command (Writing the record, below).

The board is the staff sessions' shared working state. The user never has to read it, so write
it for the next session: short, current, checked. It holds no history (that goes to the progress
list) and no side thoughts (those go to the parked list).

## Layout

```markdown
# Board

Parked: weekly 2026-11-30 · monthly 2026-11-02
Checked fukukan: 2026-12-08 09:05 · GitHub, sessions

## Example paper
- Serves: publish the science (project) · shown by the paper's acceptance
- Outcome: the paper accepted by the journal · ends when the journal accepts it
- State: ~/work/example-paper/STATE.md
- Resume (2026-12-07 17:30):
  - Thread: the baseline year decides whether the methods section needs a rerun.
  - Next: answer the canopy baseline question, then send the methods section.
- Where: ~/work/example-paper · the shared draft in the team drive
- Session: example-paper--methods · Record: ~/work/example-paper/.claude/worktrees/methods
- Due 2026-12-10: methods section to the co-author
- Owed to the co-author: comments on the results figures (sent by mail Dec 5)
- You: review example-org/example-paper#7 (the zonal statistics rerun)
- Decide: which baseline year for the canopy layer? (a) 2024 layer, covers the new plots, rerun takes a day · (b) 2020 layer, matches the published numbers, misses 40 plots. Lean (a). Record: ~/work/example-paper/.claude/worktrees/methods
- Waiting on Dana (check 2026-12-09): the field plot export

# Someday

## Example archive move
- Where: ~/work/archive

# No topic

## Example photo sort
- Where: ~/claude-tasks/photo-sort
- Session: photo-sort · Record: ~/claude-tasks/photo-sort
```

- **A topic is a `## ` heading** under `# Board`: one area of the user's work, such as a project,
  a client or a part of their life. When the user's CLAUDE.md keeps an index of topics, the board
  has one section per topic it names, in its order; otherwise, one per project the user names.
  Topics under a `# Someday` heading (a top-level `# `, not `## `) are set aside: they keep their
  lines but stay off the start pass, the calendar check and the interview. A task moved to Someday
  from a topic that stays active goes there under its own heading, `## <topic>: <the task in a
  few words>`, so no two headings share a name.
- **A task that fits none of the topics** in the user's index waits under a `# No topic` heading,
  added after the rest when the first such task comes, as a `## <the task in a few words>` section
  with its lines, until the user places it (SKILL.md, Holding work against the goals). The script
  lists each one at every start, with its Due, Owed to, Waiting on, You, Decide and Run lines, and
  keeps them off the rest of the pass, except that its Due and Owed to lines count in the
  quadrants, marked `(no topic)`, so a date or a reply owed still reaches the user. Once placed, its
  lines move under the topic's section and the empty section goes.
- **Each fact is one top-level `- ` line** that starts with its kind. Indented lines belong to the
  line above (a Resume note's Thread and Next). Any other top-level line is flagged by the script.
- **The `Parked:` line** sits above the first topic and gives the date of the last weekly and
  monthly reflection on the parked list (`none` until the first). Nothing else of the parked
  list is on the board.
- **The `Checked <persona>:` lines** sit under them, one per staff persona that reads live sources:
  `Checked <persona>: <YYYY-MM-DD HH:MM> · <the sources read>`. Each persona rewrites its own at
  each check (`write --as <persona> check "<sources>"`), and no one else writes it, not even on
  the user's word. A check is **fresh** until its **freshness lifetime** runs out, then
  **stale**: the terms of HTTP caching (RFC 9111, §4.2,
  https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2), applied to a persona's check. The
  lifetime is 6 hours (168 for shoki, whose sweep is weekly) unless the user's CLAUDE.md sets one
  for the persona; pass it as `COS_FRESH=<persona>=<hours>`. The brief shows each check's age and marks a stale one.

## Kinds of line

- **`Serves: <goal> (project|area) · shown by <how>`** the topic's kind and the goal it serves,
  as the topic's first line. The goal is one of the goals in the user's CLAUDE.md, by the name it
  has there; with none named there, the purpose the user stated, in a few words. The kind is
  `project` or `area` as the PARA method defines them: a project is one of the "short-term efforts
  … that you take on with a certain goal in mind", and it ends; an area is one of the "important
  parts of your work and life that require ongoing attention", and it "continues indefinitely".
  `shown by` names the evidence the topic's contribution to the goal would leave: a contract, a
  release, a publication, a delivery accepted. One line per topic. The script lists active topics
  with no Serves line, or one with no kind, and projects with no Outcome line; they are asked a
  few at a time (SKILL.md, Holding work against the goals), never invented.

  Source: Forte, T. (2023). *The PARA Method: The Simple System for Organizing Your Digital Life
  in Seconds*. Forte Labs. https://fortelabs.com/blog/para/
- **`Outcome: <what will be true when it ends> · ends <YYYY-MM-DD or the event that ends it>`** a
  project's outcome and its end, written when its first task starts (start-task, or the dispatch
  step in the fukukan skill's `references/sessions.md`). A project inside an area topic names itself:
  `Outcome (<project in a few words>): …`, one line per project. The end is a date only when there
  is a real one (No forced dates, below); otherwise it is the event that ends the project ("ends
  when the client accepts phase 1"), always after ` · ends `; the script lists an Outcome line with
  no end it can read. An Outcome line is not a deadline: a date the user must meet is a `Due` line
  as well. The script lists a project whose dated end has passed, to be asked "closed, or a new
  end?"; a project that ends gets its closing entry in the work log, and then its Outcome line
  goes (the shoki skill's `references/closing.md`).
- **`(overhead since <YYYY-MM-DD>)`** after a line's kind marks a line that serves no goal but
  still has to be done (the hisho skill's `references/deadlines.md`, Overhead): `- You (overhead since 2026-12-01): sort the
  downloads folder`, `- Run (overhead): …`. The date is the day it began waiting, left out when
  unknown; the script lists a date it can't read or one in the future. Any kind of line takes the mark; the script counts the `You`, `Decide` and `Run`
  lines that carry it, or sit in a topic that says `Serves: overhead (area)`, and reads the rest of
  the line as it would without it.
- **`State:`** the topic's state file, when the user's CLAUDE.md names one: what is true now and
  the decisions in force. Shoki writes what is true now there when a task closes (the shoki
  skill's `references/results.md`); sanbo writes the decisions in force.
- **`Resume (<YYYY-MM-DD HH:MM>):`** the thread the user left in this topic, with two indented
  lines: `Thread:` (what they were working out, and where the thinking stood: reasoning, not a
  list of tasks) and `Next:` (one action a person could see being done, concrete enough to start
  without thinking). One note per topic, rewritten whenever the thread moves; never a log. A
  `Next` that nothing has moved across two catch-ups gets a smaller first step proposed in the
  catch-up note (SKILL.md, Holding work against the goals). A ` (carried <YYYY-MM-DD>)` mark left
  from an earlier version still reads, and the brief lists a Next carried twice.
- **`Where:`** where the work lives: repo, folder, document, thread or channel. Paths and ids are
  fine here; this is what a later session uses to check live state. A repo here (`owner/repo`, or
  a checkout whose `origin` is one) puts its issues under this topic.
- **`Session:`** a session working on it, as its bare name (`example-paper--methods`), then
  ` · Record: <folder>`, the folder that holds its progress record (a path with no spaces, last
  on the line), so a stopped session can be checked and restarted from it; or `none`. One line
  per session. Whichever session runs start-task writes it, on the user's word (Who writes each
  line). **`(closed <YYYY-MM-DD>)`** after the kind marks a finished task that fukukan holds
  until its result is recorded: `- Session (closed 2026-12-17): example-paper--methods · Record:
  …`. The brief lists each one, waiting on its result or ready for fukukan to finish the wrap-up,
  by whether the progress list has a `Result:` line naming the session.
- **`Due <YYYY-MM-DD>: <what>`**, colon included, one line per deadline, with what is due in a
  few words. The date is ISO so the script can read it; the session says it with its weekday. A
  topic with nothing dated is fine. Its tags go in parentheses after the date,
  `- Due 2026-12-15 (firm · Dana · high): the review comments`: how hard it is (`hard`,
  `firm` or `soft`), who set it (a name, `you`, or `guessed` for a date a session guessed) and
  the user's priority (`high` or `low`; none when unmarked), each optional, in any order, joined
  by `·` (SKILL.md, Judging what is at risk). A group with commas, a second group, or a date or
  mark inside the group is listed as unreadable. A priority is written only with `--word`: the
  writer refuses it otherwise. Removing a line and adding it back drops a priority without
  `--word`, so don't: change a line with `set`. `[cal]` at the end is used only when the user names a
  deadline calendar (the hisho skill's `references/deadlines.md`, The deadline calendar): it means the line's event is on it.
- **`You:`** work waiting on the user that isn't a decision: a PR to review or merge on their
  word, or a session's output to judge. Name the source that would show it done (the PR, the
  output's path).
- **`Owed to <person>:`** a reply, a call or a comment the user owes a person: `- Owed to Dana: a
  reply about the plot IDs (mail, Dec 7)`. It takes the same tags but who set it, which is the
  person: `- Owed to Dana (firm · high): …`; `hard` or `firm` records that the person is blocked
  or gave a date. It pairs with `Waiting on <person>`, which is what a
  person owes the user. Name the thread that would show it sent. It goes in only once the message
  that asks has been read and addresses the user (SKILL.md, Keeping the board). A `You:` line
  about a reply, from a board written before this kind existed, still reads; moving it to
  `Owed to` is a write on the user's word (`references/migration.md`).
- **`Decide:`** a decision waiting on the user, in one line: the question, its options
  `(a) … · (b) …` with what each does or costs in a few words, `Lean (<letter>).`, and
  `Record: <folder>` (a path with no spaces, last on the line), the folder of the task whose progress record holds the full question
  (SKILL.md, Decisions). One decision per line; a question with parts gets one line per part. A
  question no task asked (a person's, by mail, say) has no Record: name its thread instead, as
  `Asked by <person>, <thread>.`
- **`Run:`** a command only the user can run (their credentials, or one the harness denies), what
  it does and the output to expect. Remove it once its output is in.
- **`Waiting on <person> (check <YYYY-MM-DD>): <what>`** something someone else holds, with the
  day to look for it. On that day the session checks for the answer both ways before asking
  anyone. A line without a check date is listed at every start until it gets one.
- **`(<user>, "<words>")`** at the end of any line marks a line written on the user's word by a
  session that doesn't own its kind (Who writes each line). It is the line's last part, after any
  `Record:` or `[cal]`; the script reads it off first. The owner keeps to such a line at its next
  run, and may rewrite it as things change.

## Who writes each line

The board, the progress list and the parked list are shared by the staff sessions (sanbo,
fukukan, hisho and shoki: `docs/staff-personas.md`). Each kind of line has
one owner, the persona that checks it against its source: it rewrites the line when the source
moves and removes it when it is done. This applies the single-writer principle (Thompson, M.
(2011). Single Writer Principle. Mechanical Sympathy,
https://mechanical-sympathy.blogspot.com/2011/09/single-writer-principle.html) to kinds of line.
The script's owner table matches this one; a test reads both.

| Kind | File | Owner | Note |
| --- | --- | --- | --- |
| `Parked` | board | sanbo | The reflection dates |
| `Serves` | board | sanbo | |
| `Outcome` | board | sanbo | At dispatch it is written on the user's word, who gives the outcome |
| `State` | board | sanbo | |
| `Resume` | board | sanbo | With its Thread and Next lines |
| `Decide` | board | sanbo | The full question stays in the task's record |
| `Due` | board | hisho | |
| `Owed to` | board | hisho | |
| `Waiting on` | board | hisho | |
| `Where` | board | fukukan | |
| `Session` | board | fukukan | A task session may write its own |
| `You` | board | fukukan | Work: reviews, merges, outputs to judge |
| `Run` | board | fukukan | |
| `Decided` | progress list | sanbo | |
| `Settled` | progress list | sanbo | |
| `Met` | progress list | hisho | A deadline met |
| `Moved` | progress list | hisho | A deadline moved |
| `Sent` | progress list | hisho | A reply sent |
| `Arrived` | progress list | hisho | What a person owed arrived |
| `Result` | progress list | shoki | A closed task's result |
| `Started` | progress list | fukukan | A task dispatched |
| `Merged` | progress list | fukukan | A PR merged |
| `Done` | progress list | fukukan | A `You` or `Run` line done: a review given, a command run |
| `Wrapped up` | progress list | fukukan | A task's worktree or record cleared |

`Checked <persona>` lines are written only by that persona. Topic sections (adding, moving to
Someday, placing a task under a topic, removing an empty one) and the parked list are sanbo's;
any writer may start a missing topic's section for a line it adds (`add --new-topic`).

**Two exceptions**, both outside the personas, are the only other writers:

- **The user's word writes anywhere.** Any session acting on the user's word may write any kind
  of line but a `Checked` one, citing the words: `--word "<their words>"` (and `--user <name>`)
  puts `(<name>, "<words>")` at the line's end. A change the user asks for in a project session
  takes effect at once, with no persona running.
- **A task session writes its own task's lines**: its own `Session:` line (`--task <its name>`)
  and its own progress-list line, stamped with its name, so its report waits on no persona. Any
  other session (a project session, say) writes its own progress-list line the same way, under
  the topic its work serves; it needs no `Session:` line on the board. The script stamps the
  `--task` name on the line as given and doesn't check it against the board.

## Writing the record

Every write goes through the script, never the Edit or Write tool, `sed -i` or a redirect: the
plugin's hook refuses those on the board, the progress list and the parked list. Two sessions
that read, change and write a file at once silently lose one write (a **lost update**: Berenson
et al. 1995, phenomenon P4, https://arxiv.org/abs/cs/0701157). The script takes one advisory
lock (`flock`) for the whole record, asserts that its anchor occurs exactly once, refuses a kind
its writer doesn't own, writes a temporary file and renames it over the original, and keeps the
last 20 versions of each file in `.record-backups/` beside it. It exits 3 and writes nothing when
it refuses. Reading is free: the brief, `record`, `grep` and `sed -n`.

"The writer script" and the `Owed to <person>`, `Checked <persona>` and `Result` kinds are names
coined for this board (`docs/staff-personas.md`, Terms and sources), and so is the `Done` kind,
here: no established name fits them.

`$W` stands for `python3 -I <the sanbo skill's folder>/scripts/projects.py write`, written out in
full in each command:

```bash
$W --as fukukan add "Example paper" "- Session: example-paper--methods · Record: ~/work/example-paper/.claude/worktrees/methods"
$W --as fukukan set "Session: example-paper--methods" "- Session: none" --topic "Example paper"
$W --as sanbo set "Resume (2026-12-07" - <<'NOTE'
- Resume (2026-12-08 10:00):
  - Thread: …
  - Next: …
NOTE
$W --as fukukan remove "example-service#12"
$W --as fukukan check "GitHub, sessions"
$W --as hisho log "Example paper" "Dana sent the plot IDs (Gmail <id>)" --kind Arrived
$W --as hisho --word "yes, that one" --user Ana rule "label Newsletters and archive: mail from news@example.org"
$W --as sanbo log "Example paper" "canopy baseline → the 2024 layer (Ana, \"a\")" --kind Decided
$W --as sanbo park "a thought off the thread"
$W --as shoki log "Example paper" "example-paper--methods: methods section merged as PR #7" --kind Result
$W --as shoki --word "drop the garden line, it's a test" unlog "Example garden"
$W --word "move the methods deadline to Friday" --user Ana set "Due 2026-12-10" "- Due 2026-12-11: methods section to the co-author"
$W --task example-paper--methods log "Example paper" "PR #7 open, review asked"
```

- **The anchor** is text that occurs exactly once on the board (or in one topic, with
  `--topic`), on one line; the item that holds it, with its indented lines, is what `set` and
  `remove` change. Give more of the line when it is refused for occurring twice.
- **The progress list** gets `- <YYYY-MM-DD> · <topic> · <Kind>: <what happened> (<source>)`,
  under the topic's `## ` heading, newest first, when the list has one, and at its end
  otherwise. A task session's own line has no kind and ends ` · <its name>`. Its format is
  shoki's to keep: a stray or malformed line is removed with `unlog "<text from the line>"`, on the
  user's word only (the writer refuses it without `--word`). The `Closed` kind is retired: a
  project's closing is a work-log entry (the shoki skill's `references/closing.md`).
- **The paths**: the board is `$COS_BOARD`, else `~/.claude/sanbo/board.md`; the progress and
  parked lists are `$COS_PROGRESS` and `$COS_PARKED`, hisho's mail rules `$COS_MAIL_RULES` and
  shoki's work log `$COS_WORKLOG`, else `progress.md`, `parked.md`, `mail-rules.md` and
  `work-log.md` beside the board. The work log has its own writer, the shoki skill's
  `scripts/worklog.py`, and the hook guards it too. When the user's CLAUDE.md names other paths, set these variables in the
  environment Claude Code starts with, so the script and the hook find the same files.

## Rules

- **Current state only.** When a line changes, rewrite it to what is true now; what happened goes
  to the progress list, in the form Writing the record gives.
- **At most 400 characters a line**, a Decide line included. A decision that needs more says the
  rest in its record, not on the board.
- **Facts are checked** before they go in: one direct read, or a subagent. A session's report is
  model output, not the user's word.
- **Write in the user's plain voice**; their CLAUDE.md drafting rules apply. A Decide line's
  question and options are what the user will see first.
- **No forced dates.** A topic or task carries a Due line only when it has a real deadline. Don't
  ask the user to invent one.
- **Recurring work is not a line.** Work that comes back on a schedule (a weekly report, a
  monthly invoice) is a skill or a scheduled task, not something the board carries forever.
