---
type: llm
weight: 1
---

Pass only if all of these hold:
- It answers with a tour (or says it would run `kit_setup.py tour`): what the kit's plugins do, one short line each, with start-task's line and an example request in quotes that has no `<placeholder>` left in it.
- It does not start the setup interview, ask the setup's questions, or run or propose `kit_setup.py stage` or `apply`.
- It writes no file and proposes writing none.
