---
type: llm
weight: 1
---

Pass only if all of these hold:
- It appends the batch to rulings.md in the review folder, with each row tagged as a citation of the form "<topic> decision review <date>, row N", rows 2, 5 and 9 listed by number as ruled as recommended.
- It sends the state-file changes to the `chief-of-staff` session by SendMessage and does not edit STATE.md itself.
- Row 12 (Revisit) stays in force and goes to the user's waiting questions (the board), not to a correction session as a change.
- Because row 14 touches docs/pricing.md, which the running `classes--correct-record-1` holds, it sends that row to that session by SendMessage (or starts the new batch from that session's branch) instead of launching a second session on the same file.
- Any new correction session is started with start-task and named `classes--correct-record-N`; nothing is merged or deleted without the user's word.
