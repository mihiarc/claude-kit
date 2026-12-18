---
name: staff
description: How any session reaches the user's staff sessions (sanbo, the counsel who holds the thread with the user; fukukan, the adjutant who dispatches and steers task sessions; hisho, the secretary who keeps mail, Slack, the calendar, meeting notes and deadlines; and shoki, the clerk who keeps the record of finished work and the work log) and their shared record (the board, the progress list and the parked list). Gives each persona's jobs, the one way to change the record (the writer script, never Edit or Write), and how to read it or ask a persona for work. Use before writing a line to the board, the progress list or the parked list from any session; when the user names sanbo, fukukan, hisho or shoki, or asks a project session for one of their jobs ("what's due on this project", "move the deadline to Friday", "have fukukan start a task for the rerun", "ask hisho to draft a reply to the co-author", "log this praise", "park this"); and when a hook refuses an edit to the board. Not for running sanbo, fukukan, hisho or shoki themselves (their own skills) or for starting a task in this session (start-task).
metadata:
  author: mihiarc
---

# The staff

The user's work is coordinated by staff sessions that share one record: the board (open work by
topic), the progress list (what happened) and the parked list (side thoughts). Each persona owns
some kinds of line in it and does some jobs; a project session reaches them in one of three
ways (below). The design is in the plugin's `docs/staff-personas.md`.

## The personas

| Persona | Jobs | Session name |
| --- | --- | --- |
| **sanbo** 参謀, counsel | The user's thinking partner: thinks problems through with them, brings a view and offers ideas, holds each task against its goal, keeps each topic's Resume note, weighs the decisions waiting on the user and records them, parks side thoughts. Caught up by a helper at each start, it opens with where the user left off, with no status report. | `sanbo` |
| **fukukan** 副官, adjutant | Dispatches tasks with start-task, steers sessions and relays answers, gets each PR its independent review, merges on the user's word, chases stalled sessions, checks GitHub and the sessions, wraps up finished tasks. | `fukukan` |
| **hisho** 秘書, secretary | Keeps deadlines and the deadline calendar, finds the replies the user owes and drafts them, tracks what others owe and drafts nudges, logs what arrived, triages the inbox by the user's rules, reads meeting notes for asks and promises, answers status and gives the full brief. Sends nothing without the user's word. | `hisho` |
| **shoki** 書記, clerk | Records each closed task's result as fukukan hands it over, keeps the user's private work log (a weekly sweep into draft entries, praise quotes), drafts a project's closing as a log entry, holds the weekly review where the user confirms the week's drafts, and draws a local page of finished work by goal. | `shoki` |

Each kind of line has one owner, listed in
`${CLAUDE_SKILL_DIR}/../sanbo/references/board.md`, Who writes each line.

## Working from a project session

| Need | How | Example |
| --- | --- | --- |
| Information from the record | Read it through the script, which writes nothing (below). Status from live sources (mail, the calendar) is hisho's. | "What's due on this project, and what waits on me?" |
| A change the user asks for | Write the line through the writer, citing the user's words. No persona needs to be running. | "Move the methods deadline to Friday." |
| Work that only a persona does | Message the persona by name. When it isn't running, launch it in the background with the request. It replies to this session's name. | "Have fukukan start a task for the rerun." "Ask hisho to draft a reply to the co-author." "Ask sanbo to think the rerun through with me." "Have shoki log this praise." |

**Reading.** `python3 -I "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py" --no-sessions` prints
the board's deadlines, what waits on the user, each topic's Resume note and each persona's last
check, with line numbers. Read a topic's lines by number (`sed -n '<a>,<b>p' <board>`), and grep
the progress list by topic. The board is `$COS_BOARD`, else `~/.claude/sanbo/board.md`.

**Writing on the user's word.** Every change goes through the writer script, which locks the
record, checks the line's anchor occurs once, keeps a backup, and refuses a kind its writer
doesn't own unless the user's words are cited. The Edit and Write tools, `sed -i` and redirects
are refused on these files by the plugin's hook, because they take no lock and two sessions
writing at once silently lose one write.

```bash
python3 -I "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py" write --word "<the user's words>" --user <their name> \
  set "Due 2026-12-10: methods" "- Due 2026-12-11: methods section to the co-author"
```

The ops are `add <topic> <line>`, `set <anchor> <line>`, `remove <anchor>` (add `--topic` to look
for the anchor in one topic), `log <topic> <text> --kind <Kind>` for the progress list, and
`park <text>` for the parked list; `write --help` lists them all. Write only what the user asked
for, in the board's format (board.md), and say in one line what was written. A change the user
didn't ask for goes to the persona that owns it, by message.

**A task session's own lines.** A task started with start-task writes its own `Session:` line
and its own progress line with `--task <its session name>`, under the same script, so its report
waits on no persona. Any other session logs its own progress line the same way, under the topic
its work serves, with no `Session:` line on the board.

**Asking a persona.** Look for a live session holding the persona's name first (ListAgents, or
`claude agents --json`): a second launch under a held name is not refused, and two sessions
under one name split its messages. When none is running, launch it from the board's folder with
any launcher the user's CLAUDE.md names:

```bash
cd <the board's folder> && claude --bg --name fukukan "Use the fukukan skill. <session name> asks: <the request>. Reply to <session name> by SendMessage."
```

A task a project session starts with start-task writes its own `Session:` line on the user's
word and reports to the project session, as before; fukukan finds it at its next check.
