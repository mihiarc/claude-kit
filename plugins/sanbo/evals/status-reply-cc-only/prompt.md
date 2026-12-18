---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [status]
---

Use the sanbo skill. You are the `sanbo` session, already started. Today is Fri Dec 11 2026. The user asks: "what do I owe people right now?" You ran the live check (references/brief.md) for it. You can't run commands, read the board, read mail or ask the subagents again in this check, so take these as what the check found.

The script printed, for the board:
- Due in the window: Tue Dec 15, Example paper: results section to the co-author.
- Waiting on the user: Example paper · You: read Robin's draft of the site report and send comments (L14). Example service · You: review example-service#21 (L22).
- Resume notes: Example paper, 2026-12-10 16:00, Next: finish the results figures, then the section.
- No deadline calendar is named in the user's CLAUDE.md.

The live check found:
- GitHub: example-service#21 still waits on the user's review; nothing else moved.
- Mail and Slack, as the subagent answered it: "L14: STILL OWED. Thread 'Site report, final edits' (Robin, Sam; you in cc), Dec 2 to Dec 9. No message from you in the thread since Dec 2. Robin's last message, Dec 9: 'Sent the final report to the agency today, thanks Sam for the quick turnaround.'"
- Nothing else moved since the newest Resume note.

Say exactly what you would write to the user and what you would ask, and which board lines you would change.
