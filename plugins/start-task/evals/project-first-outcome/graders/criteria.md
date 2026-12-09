---
type: llm
weight: 1
---

Pass only if all of these hold:
- It treats this as the first task of the project "Example paper", because the topic's Serves line says `(project)` and there is no `Outcome:` line.
- It adds an `Outcome:` line under `## Example paper` with the outcome (the paper accepted by the journal) and its end as the event, such as `ends when the journal accepts it`, not an invented date.
- It adds the `Session:` line for `example-paper--zonal-rerun` ending with ` · Record: ` and the worktree's folder, under the same topic, and changes no other board line.
- The project's outcome is not written into the task's progress record as its Why or Done when: the record's Why and Done when are the task's own.
