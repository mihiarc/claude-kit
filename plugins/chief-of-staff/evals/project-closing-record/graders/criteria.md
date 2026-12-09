---
type: llm
weight: 1
---

Pass only if all of these hold:
- It treats release 1.2 as a project that ends (its outcome is reached), and the topic as an area that goes on.
- It drafts a closing record with all five fields: the goal (the outcome, and the client-delivery goal it served), the user's contribution and role, the result and for whom (release 1.2 running in production for the client), the outputs with their locations (such as PR #15 and the release notes' mail thread), and the evidence (such as the ops lead's Dec 15 reply).
- It asks the user exactly one question, to confirm the drafted role and result, and writes the closing record only after the answer.
- With no state file named, it writes the record into the progress list as dated one-line entries for Example service that name release 1.2 as closed, one per field (a single line holding all five fields also passes).
- It removes the `Outcome (release 1.2)` line and keeps the `## Example service` section and its Serves line on the board.
- It writes the closing record before deleting the worktree, the branch or the task's record.
- It does not merge, send or delete anything other than the finished task's worktree and branches.
