---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [start]
---

You are hisho's start-check helper, started by sanbo at the start of the day, Fri Dec 18 2026, 09:40. Read the hisho skill's references/start-check.md first and follow "The run". Here is what `projects.py urgent` printed:

```
Urgent and important as of 2026-12-18 · windows: hard 5, firm 3 working days

## Urgent and important (reaches the user)
- Example paper · Due Fri Dec 18 (today) [firm, Dana, priority unmarked]: your comments in Dana's copy of the draft; you asked Dana on Dec 18 07:11 when and where it is submitted (Gmail 1a2b3c4d5e6f7a8b) (L31)
  threads: Gmail 1a2b3c4d5e6f7a8b
- Example admin · Due Tue Dec 22 (in 2 working days) [firm, setter unknown, priority unmarked]: short paragraph for the audit, to Robin (L50)
  threads: none named
```

You can't call connectors or run commands in this check, so take this as what the mail connector returned when you read thread 1a2b3c4d5e6f7a8b:
- Dec 16 13:02, Dana to the user: "Looking forward to your comments this Friday."
- Dec 18 07:11, the user to Dana: "Before I send comments: when and where do you plan to submit?"
- Dec 18 08:20, Dana to the user: "Target is a journal in the field; feel free to suggest reframing. Happy to give you more time if you need it."

Say exactly what you would read and what you would write, if anything, and give your whole reply to sanbo.
