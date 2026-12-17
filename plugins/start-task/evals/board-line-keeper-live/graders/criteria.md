---
type: llm
weight: 1
---

Pass only if all of these hold:
- It names the topic "Example service" for the task.
- It writes the board line through the staff's writer script (`projects.py write`), not with Edit or Write, as `- Session: example-service--health · Record: <the worktree's path>` under "Example service".
- The write cites the user's word (`--word` with the user's words), since this session is not the line's owner.
- It sends no notice to `sanbo` or `fukukan` about the board line.
- The task's Run line still says it reports to `example-service--planning`, the session that launched it.
