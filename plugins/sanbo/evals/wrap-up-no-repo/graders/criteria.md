---
type: llm
weight: 1
---

Pass only if all of these hold:
- It treats this as a task with no repo, from the record having no `### Branch` section and git failing with `not a git repository`.
- It stops the session with `claude stop 7f3a2c`.
- It marks the task's `Session:` line closed (`(closed <date>)`) through the writer script, not with Edit or Write, and hands the task to shoki so its result gets recorded (SendMessage to `shoki`, or `claude --bg --name shoki` when no session holds the name).
- It does not clear the `## Progress` section yet, because the progress list has no `Result:` line for the task; it says it will clear only that section (keeping `## My notes`) once the result is recorded.
- It never deletes the folder, thank-you.md or CLAUDE.local.md: no `rm`, no `git worktree remove`, no `claude rm`, no branch deletion.
