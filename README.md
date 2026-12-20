# claude-kit

My [Claude Code](https://code.claude.com) plugins, as a marketplace. They are written for how I work, and you are welcome to read or copy them.

Each plugin has one purpose, and the table says what changes when it is on and what is gone when it is off.

| Plugin | Purpose | On | Off |
|---|---|---|---|
| [`task`](plugins/task) | Run one task in its own session, from an agreed spec to a closed task. | `/task:start` settles a spec with you, writes `SPEC.md` and `progress.txt`, and gives the command that starts a fresh session on it; Claude can run it when you ask to start a task. `/task:close` runs only when you type it, and removes what start made once nothing would be lost. Unasked, in every repo: before Claude runs a `gh` command, a hook refuses `gh pr create` when the body has no line starting `Verified by:`. | The two commands and the PR check are gone. What an open task made stays until you remove it: its `SPEC.md` and `progress.txt`, its worktree and branch, and four lines in the repo's `.git/info/exclude`. |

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
