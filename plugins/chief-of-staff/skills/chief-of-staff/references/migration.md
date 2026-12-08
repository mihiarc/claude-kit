# Moving from a questions file

Read this before moving a user's questions file (the earlier version of this skill) to the project
list. The chief-of-staff session does it on this machine, because the file may hold confidential
detail: never in a repo, a cloud session or a shared tool. Nothing in the old file is deleted.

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
   | Where things stand, per project | a `## <Project>`, with `Where:` and `Session:` from its reference bullets, and a `Due` line from its Next date |
   | By work type items | `You:` lines under the project each item names |
   | Open, by rank | `Decide:` lines with options, lean and facts, cut to the cap |
   | Waiting on others | `Waiting on <person>:` lines, with the check date the item gives |
   | Someday | projects under `# Someday` |
   | PRs ready to merge | `You:` lines to merge, each checked live in the first brief |
   | Commands for you to run | `Run:` lines |
   | Done, Answered | nothing: they stay in the frozen copy as history |

3. **Keep only current state.** A line's history (what was tried, who said what) stays in the
   frozen copy. If the user keeps a progress list, recent history may go there too, one line each.
4. **Dates become deadlines.** Each date an item or a Next line says something is due becomes a
   `Due` line, in ISO form, without `[cal]`, so the first brief puts it on the deadline calendar.
   A project with no date gets none: ask the user for one in the interview, a few at a time,
   rather than guess.
5. **Check that nothing was lost.** Count the open records, the items and the waiting-on lines in
   the old file, and the lines they became. Every one is on the list, or the user has dropped it
   by name. Tell the user the counts in two lines in chat, with any items left for them to place.
6. **Point the setup at the list.** Draft the change to the user's CLAUDE.md (the project list's
   path, the deadline calendar's name, no questions file) and apply it on their word: that file is
   theirs. Then run the first brief.
