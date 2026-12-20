# staff

A thinking partner to talk to, with two helpers that read for it.

```
claude --agent staff:sanbo
```

- `sanbo` is the session you talk to. It runs in place of Claude Code's usual instructions. It talks a question through with you, and hands a task that can be framed as a `/goal` to a fresh session. It settles the spec with `/task:start`, tells you the model and effort it chose by its own judgement, and once you agree it launches the session in the background with `claude --bg` and tells you the id. `claude attach <id>` opens that session and `claude stop <id>` stops it. When a session it launched is waiting on you, it says so and, on macOS, opens that session in a new Terminal window. Its instructions don't stop it making a change itself; your permission settings do.
- `hisho` reads mail and calendar for `sanbo`. Its tool list names the reading tools of the Gmail and Google Calendar connectors of claude.ai and nothing that sends, drafts or changes. With no connector in the session it says so and reports nothing.
- `shoki` tells `sanbo` what got finished, from git and GitHub only: commits, merged pull requests and closed issues. It needs the shell for `git` and `gh`, so its tool list can't stop a command that writes. Its instructions do, and so do your permission settings.

`sanbo` can call `hisho` and `shoki` and no other agent. The two helpers are written to be called by `sanbo`, not opened as sessions.

## Notes

Each agent keeps notes with Claude Code's agent memory, in its own folder: `~/.claude/agent-memory/staff-sanbo/`, `staff-hisho/` and `staff-shoki/`. The start of each `MEMORY.md` is loaded when that agent starts. `sanbo` saves what you decided and why, and side thoughts you want kept. Nothing is shared between the three, and nothing leaves the machine. Turning the plugin off leaves the folders in place.

## Needs

- The `task` plugin, listed under `dependencies`, so it is installed with this one.
- A repo you have opened in Claude Code before, for the background launch. In one you haven't, the launch stops at "Workspace not trusted" and `sanbo` gives you the command.
- For `hisho`: the Gmail and Google Calendar connectors of claude.ai. For `shoki`: `git`, and `gh` signed in for pull requests and issues.

## Set when you start it

An agent file can't set the effort of a session started with `--agent`, so pass it yourself when you want one: `claude --agent staff:sanbo --effort high`. The model is the session's own unless you pass `--model`.
