# The board

Read this before adding a topic, a deadline, a decision or a Resume note to the board, or changing
its layout. `scripts/projects.py` reads these formats, so keep to them; it lists any line it can't
read.

The board is the session's working state. The user never has to read it, so write it for the
next session: short, current, checked. It holds no history (that goes to the progress list) and
no side thoughts (those go to the parked list).

## Layout

```markdown
# Board

Parked: weekly 2026-11-30 · monthly 2026-11-02
Touch 2026-12-07: Example paper · Example service · Example admin · closed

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
- You: comment on the co-author's results figures (sent by mail Dec 5)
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
  lists each one at every start, with its Due, You, Decide and Run lines, and keeps them off the
  rest of the pass. Once placed, its
  lines move under the topic's section and the empty section goes.
- **Each fact is one top-level `- ` line** that starts with its kind. Indented lines belong to the
  line above (a Resume note's Thread and Next). Any other top-level line is flagged by the script.
- **The `Parked:` line** sits above the first topic and gives the date of the last weekly and
  monthly reflection on the parked list (`none` until the first). Nothing else of the parked
  list is on the board.
- **The `Touch <YYYY-MM-DD>:` line** sits beside it: the day's touch list, the topics offered at
  that day's first start or the list the user said they wrote instead, joined by ` · `, and
  ` · closed` at its end once the user has said what got checked (SKILL.md, The morning opening).
  One line, rewritten at each day's first start; the script reads its date to tell the day's
  first start from a return. What was checked goes to the progress list, not here.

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
  step in `references/sessions.md`). A project inside an area topic names itself:
  `Outcome (<project in a few words>): …`, one line per project. The end is a date only when there
  is a real one (No forced dates, below); otherwise it is the event that ends the project ("ends
  when the client accepts phase 1"), always after ` · ends `; the script lists an Outcome line with
  no end it can read. An Outcome line is not a deadline: a date the user must meet is a `Due` line
  as well. The script lists a project whose dated end has passed, to be asked "closed, or a new
  end?"; a project that ends gets its closing record, and then its Outcome line goes (SKILL.md,
  When a project ends).
- **`(overhead since <YYYY-MM-DD>)`** after a line's kind marks a line that serves no goal but
  still has to be done (SKILL.md, Overhead): `- You (overhead since 2026-12-01): sort the
  downloads folder`, `- Run (overhead): …`. The date is the day it began waiting, left out when
  unknown; the script lists a date it can't read or one in the future. Any kind of line takes the mark; the script counts the `You`, `Decide` and `Run`
  lines that carry it, or sit in a topic that says `Serves: overhead (area)`, and reads the rest of
  the line as it would without it.
- **`State:`** the topic's state file, when the user's CLAUDE.md names one: what is true now and
  the decisions in force. A closed task's result is written there (SKILL.md, When a task closes).
- **`Resume (<YYYY-MM-DD HH:MM>):`** the thread the user left in this topic, with two indented
  lines: `Thread:` (what they were working out, and where the thinking stood: reasoning, not a
  list of tasks) and `Next:` (one action a person could see being done, concrete enough to start
  without thinking). One note per topic, rewritten whenever the thread moves; never a log. A
  `Next` that a return finds untouched gets ` (carried <YYYY-MM-DD>)` at its end; the script
  lists one carried twice (SKILL.md, One thing, then ask).
- **`Where:`** where the work lives: repo, folder, document, thread or channel. Paths and ids are
  fine here; this is what a later session uses to check live state. A repo here (`owner/repo`, or
  a checkout whose `origin` is one) puts its issues under this topic.
- **`Session:`** a session working on it, as its bare name (`example-paper--methods`), then
  ` · Record: <folder>`, the folder that holds its progress record (a path with no spaces, last
  on the line), so a stopped session can be checked and restarted from it; or `none`. One line per session. start-task writes it, or sends
  it to the session that keeps the board.
- **`Due <YYYY-MM-DD>: <what>`**, colon included, one line per deadline, with what is due in a
  few words. The date is ISO so the script can read it; the session says it with its weekday. A
  topic with nothing dated is fine. `[cal]` at the end is used only when the user names a
  deadline calendar (SKILL.md, Deadlines): it means the line's event is on it.
- **`You:`** something waiting on the user that isn't a decision: a review, a merge on their
  word, a reply owed, a call to make. Name the source that would show it done (a PR, a mail
  thread).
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

## Rules

- **Current state only.** When a line changes, rewrite it to what is true now; what happened goes
  to the progress list as `<YYYY-MM-DD> · <topic> · <what happened> (<source>)`.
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
