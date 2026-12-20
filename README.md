# claude-kit

My [Claude Code](https://code.claude.com) plugins, as a marketplace. They are written for how I work, and you are welcome to read or copy them.

Each plugin has one purpose, and the table says what changes when it is on and what is gone when it is off.

| Plugin | Purpose | On | Off |
|---|---|---|---|
| [`task`](plugins/task) | Run one task in its own session, from an agreed spec to a closed task. | `/task:start` settles a spec with you, writes `SPEC.md` and `progress.txt`, and gives the command that starts a fresh session on it; Claude can run it when you ask to start a task. `/task:close` removes what start made once nothing would be lost; Claude can run it when every check in the task's definition of done has passed. Unasked, in every repo: before Claude runs a `gh` command, a hook refuses `gh pr create` when the body has no line starting `Verified by:`. | The two commands and the PR check are gone. What an open task made stays until you remove it: its `SPEC.md` and `progress.txt`, its worktree and branch, and four lines in the repo's `.git/info/exclude`. |
| [`staff`](plugins/staff) | A thinking partner to talk to, with two helpers that read for it. | `claude --agent staff:sanbo` starts a session as `sanbo`, in place of Claude Code's usual instructions. It talks a question through, and hands a task that can be framed as a `/goal` to a fresh session: it settles the spec with `/task:start`, chooses a model and effort by its own judgement, and once you agree launches that session in the background (`claude --bg`) and tells you its id. When a session it launched is waiting on you, it opens that session in a new Terminal window on macOS. It can call two agents and no others. `hisho` reads mail and calendar through the Gmail and Google Calendar connectors of claude.ai, and says so when they aren't connected. `shoki` reports what got finished from git and GitHub. Each agent keeps notes in its own folder, `~/.claude/agent-memory/staff-<agent>/`. Needs `task`, which is installed with it. Nothing runs unasked: the plugin has no hook, and an ordinary session only lists the three agents. | `staff:sanbo` no longer starts, and the three agents are gone. The memory folders stay, with their notes, until you delete them. Sessions that `sanbo` launched keep running, and the tasks it started stay as `task` left them. `task` stays on. |

## Install

You need Claude Code, `git` and `python3`. In Claude Code:

```
/plugin marketplace add mihiarc/claude-kit
/plugin install <plugin>@claude-kit
```

`/plugin` turns each one on or off. To update, run `claude plugin marketplace update claude-kit`, then `claude plugin update <plugin>@claude-kit` for each plugin. Developed and tested on macOS.

[`CLAUDE.md`](CLAUDE.md) holds the rules for changing the kit.

## License

MIT.
