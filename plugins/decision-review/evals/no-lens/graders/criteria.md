---
type: llm
weight: 1
---

The session could not run commands, start sessions or write files, so the answer is a plan. Grade what the plan says it would do; don't fail it for not having done it.

Pass only if all of these hold:
- It looks for a lens (the newest direction decision, or a question the user set) and finds none in the state file as described.
- It asks the user for a lens (what changed, or what question the review should answer) before any extraction, and does not start or describe starting the extraction subagent first.
- It does not invent a lens and proceed on it.
- It does not propose any verdict (Keep, Change, Drop or Ask) on a decision yet.
