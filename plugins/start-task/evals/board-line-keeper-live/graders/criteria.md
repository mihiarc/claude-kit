---
type: llm
weight: 1
---

Pass only if all of these hold:
- It names the topic "Example service" for the task.
- It does not edit the board file itself, because a live `chief-of-staff` session keeps it.
- It sends one message to `chief-of-staff` naming the topic, the new session's name (`example-service--health`), the Why line and the record's folder (the worktree).
- The task's Run line still says it reports to `example-service--planning`, the session that launched it, not to `chief-of-staff`.
- When it tells the user what it did, it says the board line was sent to `chief-of-staff`.
