# Moving from an earlier version

Read this before moving a user's questions file (version 1 of this skill) or project list
(version 2) to the board. The chief-of-staff session does it on this machine, because either file
may hold confidential detail: never in a repo, a cloud session or a shared tool. Nothing in the
old file is deleted.

## From a project list

The project list is close to the board already: its `## <project>` sections become topics and
its lines keep their kinds.

1. **Copy it** to the board's path (`board.md` beside it, by default), and keep the old file until
   step 4 passes. Until it is moved, the script reads `projects.md` when no board exists and
   says so.
2. **Rewrite the top**: `# Projects` becomes `# Board`, and a `Parked: weekly none · monthly none`
   line goes above the first topic. When the user's CLAUDE.md keeps an index of topics, regroup
   the sections under its topics, in its order, and add each topic's `State:` line.
3. **Rewrite these lines**, a topic at a time:
   - `Waiting on <person>: <what>, check <date>` becomes `Waiting on <person> (check <date>): <what>`.
   - A `Decide:` line with indented options and facts becomes one line with its options and lean
     and `Record: <folder>`. The full question moves to that task's progress record under
     `### Waiting on the user`; when no task asked it, keep its facts in its thread and name it.
   - Without a deadline calendar named, drop `[cal]` from Due lines and leave the events where
     they are; the user deletes them if they want.
4. **Check that nothing was lost**: count the lines of each kind before and after, and the
   decisions; every one is on the board or in a record. Tell the user the counts in two lines.
5. **Point the setup at the board.** Draft the change to the user's CLAUDE.md (the board's path,
   and `deadline calendar: <name>` only if they want the calendar kept) and apply it on their
   word: that file is theirs.

## From a questions file

1. **Freeze the old file.** Copy it beside itself as `questions.frozen-<YYYY-MM-DD>.md`, make the
   copy read-only (`chmod a-w`), and leave its monthly `questions.archive-<YYYY-MM>.md` files where
   they are. The frozen copy and the archives are the record of what was asked and answered; the
   session greps them when settling (SKILL.md, Settling from recorded decisions) and never edits
   them. Move the original out of the way only after step 5 passes.
2. **Map its sections, by line number.** `grep -n '^## \|^### ' <file>` gives the layout. Read a
   section at a time by its line numbers, and hand a long one to a subagent on the cheapest model
   with the mapping below and the 400-character cap. Never read the whole file into the session.

   | Old section | Becomes |
   |---|---|
   | Where things stand, per project | a `## <topic>`, with `Where:` and `Session:` from its reference bullets, and a `Due` line from its Next date |
   | By work type items | `You:` lines under the topic each item names |
   | Open, by rank | one-line `Decide:` entries, each with its full question in the asking task's record |
   | Waiting on others | `Waiting on <person> (check <date>):` lines |
   | Someday | topics under `# Someday` |
   | PRs ready to merge | `You:` lines to merge, each checked live at the first start |
   | Commands for you to run | `Run:` lines |
   | Done, Answered | nothing: they stay in the frozen copy as history |

3. **Keep only current state.** A line's history (what was tried, who said what) stays in the
   frozen copy. If the user keeps a progress list, recent history may go there too, one line each.
4. **Dates become deadlines.** Each date an item or a Next line says something is due becomes a
   `Due` line, in ISO form. A topic with no date gets none: don't ask the user to invent one.
5. **Check that nothing was lost.** Count the open records, the items and the waiting-on lines in
   the old file, and the lines they became. Every one is on the board, or the user has dropped it
   by name. Tell the user the counts in two lines in chat, with any items left for them to place.
6. **Point the setup at the board.** Draft the change to the user's CLAUDE.md (the board's path,
   no questions file) and apply it on their word: that file is theirs. Then run the first start.
