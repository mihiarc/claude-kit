# The project list

Read this before adding a project, a deadline or a decision to the list, or changing its layout.
`scripts/projects.py` reads these formats, so keep to them; it lists any line it can't read.

The list is the session's working state. The user never has to read it, so write it for the next
session: short, current, checked. It holds no history; that goes to the progress list.

## Layout

```markdown
# Projects

## Example paper
- Where: ~/work/example-paper · the shared draft in the team drive
- Session: example-paper--methods
- Due 2026-12-10: methods section to the co-author [cal]
- You: comment on the co-author's results figures (sent by mail Dec 5)
- Decide: which baseline year for the canopy layer? Lean (a), because it covers the new plots. Asked by example-paper--methods, waiting to rerun the zonal statistics.
  - (a) 2024 layer: covers the new plots; the rerun takes a day.
  - (b) 2020 layer: matches the published numbers; misses 40 plots.
  - Facts: the 2024 layer is final as of Dec 1. Refs: example-org/example-paper#14
- Waiting on Dana: the field plot export, check 2026-12-09

# Someday

## Example archive move
- Where: ~/work/archive
```

- **A project is a `## ` heading** under `# Projects`. Projects under a `# Someday` heading (a
  top-level `# `, not `## `) are set aside: they keep their lines but stay off the brief, the
  calendar check and the interview.
- **Each fact is one top-level `- ` line** that starts with its kind. Indented lines belong to the
  line above (a decision's options and facts). Any other top-level line is flagged by the script.

## Kinds of line

- **`Where:`** where the work lives: repo, folder, document, thread or channel. Paths and ids are
  fine here; this is what a later session uses to check live state.
- **`Session:`** the session working on it, as its bare name (`example-paper--methods`), or
  `none`.
- **`Due <YYYY-MM-DD>: <what>`**, colon included, one line per deadline, with what is due in a
  few words (the calendar event's title is built from it). The date is ISO so the script can read it; the brief
  shows it with its weekday. `[cal]` at the end means its event is on the deadline calendar.
- **`You:`** something waiting on the user that isn't a decision: a review, a reply owed, a call
  to make. Name the source that would show it done (a PR, a mail thread).
- **`Decide:`** a decision waiting on the user, as a question, then `Lean (<letter>), because
  <reason>.` and `Asked by <session or person>, waiting to <the exact action on an answer>.`
  Under it, two to four indented options `(a) <option>: <what it does and what it costs>`, the
  lean first, and one indented `Facts:` line with the checked facts the call turns on and its
  Refs. One decision per line; a question with parts gets one Decide line per part.
- **`Run:`** a command only the user can run (their credentials, or one the harness denies), what
  it does and the output to expect. Remove it once its output is in.
- **`Waiting on <person>: <what>, check <YYYY-MM-DD>`** something someone else holds, with the
  day to look for it. On that day the brief checks for the answer both ways before asking anyone.
  A line without a check date is listed at every start until it gets one.

## Rules

- **Current state only.** When a line changes, rewrite it to what is true now; what happened goes
  to the progress list as `<YYYY-MM-DD> · <project> · <what happened> (<source>)`.
- **At most 400 characters a line**, an option or a Facts line included. A decision that needs more
  says less: the checked facts the call turns on, with the rest in Refs.
- **Facts are checked** before they go in: one direct read, or a subagent. A session's report is
  model output, not the user's word.
- **Write in the user's plain voice**; their CLAUDE.md drafting rules apply. A Decide line's
  question and options are what the user will see in the interview.
- **Every active project has a Due line.** Ask the user for a date rather than guess one.
