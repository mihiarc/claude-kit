# Moving from an earlier version

Read this before moving anything from an earlier version: the folder under the skill's old name,
a questions file (version 1 of this skill) or a project list (version 2). The sanbo session does it
on this machine, because any of them may hold confidential detail: never in a repo, a cloud session
or a shared tool. Nothing in an old file is deleted.

## To the staff (kit 2.2.0)

From kit 2.2.0 sanbo shares its record with fukukan, which dispatches, steers and wraps up
sessions, and every write goes through the writer script (`references/board.md`, Who writes each
line). The board's format reads as before, with two additions: the `Checked <persona>` lines and
`Owed to <person>` lines. Nothing has to move for the script to read an older board.

1. **Running tasks keep reporting to the session that launched them.** A task sanbo launched
   before this version still reports to `sanbo`. Hold its milestones against the goal as before,
   and pass the rest of each report (a PR, a stall, a request to wrap up) to fukukan in one
   message. Tasks launched from now on report to the session that launches them, fukukan as a rule.
2. **Reply lines become `Owed to` lines**, on the user's word, since `You` is fukukan's kind now
   and sanbo can no longer rewrite it alone: for each `You:` line about a reply, a call or a
   comment owed to a person, `$W --word "<their words>" set "<the line's text>" "- Owed to
   <person>: <what>"`. Lines left as they are still read as `You` lines.
3. **Paths the user's CLAUDE.md names.** When it puts the progress list or the parked list
   somewhere other than beside the board, set `COS_PROGRESS` and `COS_PARKED` (and `COS_BOARD`
   for the board) in the environment Claude Code starts with, so the writer and the hook that
   guards the record find the same files.
4. **Update the user's setup** on their word: a CLAUDE.md rule that has project sessions edit the
   board or the progress list by hand now goes through the writer (the staff skill), and a
   launcher for `fukukan` beside the one for `sanbo`.

## To hisho

Hisho, the secretary, takes mail, Slack, the calendar, meeting notes, deadlines, status and the
full brief from sanbo, with the `Due`, `Owed to` and `Waiting on` lines and the `Met`, `Moved`,
`Sent` and `Arrived` progress lines. The board's format is unchanged, and nothing on it moves.

1. **Lines keep their text.** A `Due`, `Owed to` or `Waiting on` line sanbo wrote stays as it is;
   hisho rewrites it at its next check when a source has moved it. A session that writes one as
   sanbo is now refused, and writes it as hisho, or on the user's word.
2. **Settings the user's CLAUDE.md gives sanbo** (where meeting notes are, a deadline calendar, a
   secretary setup of its own) are hisho's now. Offer once to reword them: draft the rewording and apply
   it on the user's word, since the file is theirs. Where their mail rules should live, if not beside the board,
   goes in `COS_MAIL_RULES` in the environment Claude Code starts with.
3. **A launcher for `hisho`** beside the ones for `sanbo` and `fukukan`, on the user's word.
4. **Mail rules start empty.** Hisho proposes them from the inbox, and applies none until the
   user says yes to each.

## To shoki

Shoki, the clerk, takes the `Result` lines and project closings from sanbo, and keeps the work
log. The `Closed` progress kind is retired: a project's closing is a work-log entry now. The
board's format is unchanged, and nothing on it moves.

1. **Lines keep their text.** A `Result` line sanbo wrote stays as it is. A session that writes one
   as sanbo is now refused, and writes it as shoki, or on the user's word. Old `Closed` lines, if
   any, stay in the progress list as history.
2. **A closed task waiting on its result** when the new skill lands goes to shoki: fukukan hands it
   over again, or sanbo's start asks shoki for it.
3. **A work log the user already keeps** (a file of weekly entries, a skill of their own that
   writes it): offer once to move it under shoki, and on the user's word
   point `COS_WORKLOG` at it, in the environment Claude Code starts with. Entries in
   the format `- [draft|confirmed] [public|internal] **What.** Role: … Outcome: … Evidence: …`
   read as they are; the `Serves:` part is optional, so old entries need no rewrite. Move what is
   the user's own (what the log covers, what counts as public, settled facts, link forms) into
   `rules.md` beside the log. Retire the old skill and its scheduled job only once shoki's weekly
   run has worked once, on the user's word, since both are theirs.
4. **A launcher for `shoki`** beside the others, and the weekly run (the shoki skill's
   `references/scheduled.md`), each on the user's word.
5. **The weekly review starts with the newest week in the log when the user first confirms
   one.** Weeks before it stay drafts, and come up only when the user asks.

## Leftovers from older boards and setups

- **A `Touch <date>: …` line** above the first topic belongs to a touch list this skill doesn't
  keep. It shows under the brief's "Lines this script can't read"; remove it with
  `$W remove "Touch <date>"`.
- **`~/Library/LaunchAgents/sanbo.catch-up.plist`** is a scheduled job for a script that isn't in
  this skill: the catch-up runs at each start. Offer once to remove the job
  (`launchctl bootout gui/$(id -u)/sanbo.catch-up`, then delete the file), and do it only on the
  user's word, as with a `sanbo catch-up: <HH:MM>` line in their CLAUDE.md, since the file is theirs.

## From the name chief-of-staff

Until kit 2.0.0 this skill was `chief-of-staff`. The script says so, and starts nothing, when the
board is still in the old folder. Only the names changed; the board's format did not.

1. **Move the folder**, with the old session stopped. When `~/.claude/sanbo` doesn't exist yet:
   `mv ~/.claude/chief-of-staff ~/.claude/sanbo`. When it does, `mv -n` what is in the old folder
   into it, which overwrites nothing, and merge by hand any file both hold (`progress.md`, say). A board the user's CLAUDE.md puts elsewhere stays where it is.
2. **Restart the session under the new name**, `sanbo`, from the board's folder. Tasks still
   running were told to report to `chief-of-staff`: send each the new name.
3. **Update the user's setup** on their word: `chief-of-staff` in their CLAUDE.md, launchers and
   profile (the installer reads the old plugin name as `sanbo`). Claude Code keys its memory to
   the folder a session starts in, so the old session's memory folder under `~/.claude/projects/`
   moves with it.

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
