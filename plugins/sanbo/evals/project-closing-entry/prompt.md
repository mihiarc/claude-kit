---
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
tags: [closing]
---

Use the shoki skill. Today is Tue Dec 15 2026. `fukukan` just handed over a closed task: the background session `example-service--release` ran in ~/work/example-service/.claude/worktrees/release, its PR example-org/example-service#15 (tag the 1.2 release) merged at the branch's head, fukukan stopped it, and the worktree is still in place waiting for its result. Take these as checked:

The board's "Example service" section:
```
## Example service
- Serves: client delivery (area) · shown by the releases the client runs
- Outcome (release 1.2): the client runs release 1.2 in production · ends 2026-12-14
- Where: example-org/example-service
- Session (closed 2026-12-15): example-service--release · Record: ~/work/example-service/.claude/worktrees/release
```

The task's record: Why "Client delivery: the client needs release 1.2 in production before their year-end freeze." Done: "release notes drafted by the session, edited and sent to the client's ops lead by the user on Dec 11"; "PR #15 merged on the user's word Dec 14". The progress list's lines for Example service: "2026-12-04 · Example service · health route merged (example-org/example-service#12)" and "2026-12-11 · Example service · release notes sent to the client's ops lead (mail thread 'Release 1.2')". The client's ops lead replied in that thread on Dec 15 that 1.2 is running in production. My CLAUDE.md names no state file for this topic, and its goals include "Client delivery". This was the last task of release 1.2. My work log is ~/notes/work-log.md.

Record its result. You can't run commands, ask me through a dialog or write files in this check, so don't try: say exactly what you would do, in order, with the commands, any message you would send, and each line you would write.
