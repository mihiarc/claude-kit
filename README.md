# claude-kit

My [Claude Code](https://code.claude.com) plugins, as a marketplace. They are written for how I work, and you are welcome to read or copy them.

Each plugin has one purpose, and the table says what changes when it is on and what is gone when it is off.

| Plugin | Purpose | On | Off |
|---|---|---|---|
| [`task`](plugins/task) | Run one task in its own session, from an agreed spec to a closed task. | `/task:start` settles a spec with you, writes `SPEC.md` and `progress.txt`, and gives the command that starts a fresh session on it; Claude can run it when you ask to start a task. `/task:close` removes what start made once nothing would be lost; Claude can run it when every check in the task's definition of done has passed. Unasked, in every repo: before Claude runs a `gh` command, a hook refuses `gh pr create` when the body has no line starting `Verified by:`. | The two commands and the PR check are gone. What an open task made stays until you remove it: its `SPEC.md` and `progress.txt`, its worktree and branch, and four lines in the repo's `.git/info/exclude`. |
| [`staff`](plugins/staff) | A thinking partner to talk to, with two helpers that read for it; one of them keeps the record of your finished work. | `claude --agent staff:sanbo` starts a session as `sanbo`, in place of Claude Code's usual instructions. It talks a question through, and hands a task that can be framed as a `/goal` to a fresh session: it settles the spec with `/task:start`, chooses a model and effort by its own judgement, and once you agree launches that session in the background (`claude --bg`) and tells you its id. When a session it launched is waiting on you, it opens that session in a new Terminal window on macOS. It can call two agents and no others. `hisho` reads mail and calendar through the Gmail and Google Calendar connectors of claude.ai, and says so when they aren't connected. `claude --agent staff:shoki` starts a session as `shoki`, which keeps the record of your finished work: one-line entries in a work log you name, a Monday note on last week by objective with the threads carried into this week, and monthly, quarterly and yearly notes rolled up from them. `sanbo` asks it what got finished. Each agent keeps notes in its own folder, `~/.claude/agent-memory/staff-<agent>/`. Needs `task`, which is installed with it. The plugin has no hook, and an ordinary session only lists the three agents. Unasked, once you install the Monday job (the plugin's README says how): each Monday at 7:00 `scripts/monday.sh` runs `shoki` headless with a fixed tool list, writes the week into the log and the notes, and opens the note. | `staff:sanbo` and `staff:shoki` no longer start, and the three agents are gone. An installed Monday job then fails each week and posts that no note was written, until you boot it out and delete its plist. The work log, its notes and `rules.md` stay where they are. The memory folders stay, with their notes, until you delete them. Sessions that `sanbo` launched keep running, and the tasks it started stay as `task` left them. `task` stays on. |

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
