# The full brief

The brief answers "brief me", "what's due", "what's waiting on me" and the like, in chat, from
sources checked in the last few minutes: run the check first when `Checked hisho` is stale
(`references/check.md`), and ask fukukan for its check when the brief's Staff checks part marks it
stale. A narrower question ("what do I owe people?") gets only its part.

Three parts, in this order, in under 40 lines. Dates with their weekday, times in the user's
time zone. Name things the way the user does, with no line numbers, paths or hashes.

1. **Due and meetings, by day**: one line per day in the window that has a deadline or a meeting.
   Deadlines first, each with its topic; then the day's meetings by start time and short title,
   up to five, then "+<n> more". Past-due deadlines go in one line at the end of this part, each
   asked as done, moved or still owed. Each quiet topic's next deadline beyond the window can
   share one line ("Later: Example app Fri Jan 15"). A milestone due in the window counts as a
   deadline here, under its topic.
2. **Waiting on you**: merges ready on the user's word (with CI, Verified by and Reviewed by
   states, from fukukan's check), reviews requested, replies owed (who, about what, since when,
   and whether a draft is ready), commands to run, and the decisions by topic (a topic's
   `decision` issues as one line with their count), with a note that sanbo asks them. One line
   each, soonest deadline first.
3. **Sessions**: one line per running session, from fukukan's check: what it is doing and what it
   waits on.

Then, below the brief: any deadline calendar changes, the overhead count in one line
(`references/deadlines.md`, Overhead), and any source still coming. Then ask what the user wants
to take up. The 40 lines hold the brief and these notes together; one plain sentence may open it
when something is urgent today.

### Example, with made-up topics

```markdown
**Tue Dec 8, the week to Mon Dec 14**

**Due and meetings**
- Tue Dec 8: 10:00 Team standup · 14:00 Partner call
- Thu Dec 10: Due Example paper, methods section to the co-author · 11:00 Lab meeting
- Mon Dec 14: Due Example service, release 1.2
- Past due: Example service health route on staging (Fri Dec 4): done, moved or still owed?
- Later: Example app settings page out of beta, Fri Jan 15

**Waiting on you**
- Merge example-service #12 (health route): CI passing, verified, reviewed. Say "merge #12" to fukukan.
- Reply to Dana about the field plot export (mail, Dec 7), draft ready: "Can you check the plot IDs before I send the rest?"
- Comment on the co-author's results figures (mail, Dec 5).
- Run `! example-cli login` for the deploy tool.
- Decide: baseline year for the canopy layer (sanbo asks it).

**Sessions**
- example-paper--methods: waits on the baseline decision to rerun the zonal statistics.
- example-service--health: PR #12 open, idle until the merge.

Overhead: 3 actions wait on you, the oldest since Dec 1.

What do you want to take up?
```

## What the brief never is

- **Not a page.** It is given in chat, not written to a file, doc, Artifact or message the
  user has to open, and not sent by Slack or mail.
- **Not the board.** It never pastes the board or a part of it unchecked.
- **Not long.** Over 40 lines means it says too much: cut meetings to the ones that matter for a
  deadline, merge lines, and leave detail for when the user asks.
