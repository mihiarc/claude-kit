# task

Run one task in its own Claude Code session, from an agreed spec to a closed task.

- `/task:start [what the task is]` settles the spec with you, writes `SPEC.md` and `progress.txt` in the folder the task will run in, and gives you the command that starts a fresh session on it. In a git repo the task gets its own worktree under `.claude/worktrees/`, and both files stay out of git. Claude can run it when you ask to start a task.
- `/task:close` closes the task. Claude can run it when every check in the definition of done has passed, and you can type it at any time. It checks that nothing would be lost, says where the result is, then removes both files, and the worktree and branch if the task had its own. Add `dropped` if you are giving the task up.
- A hook refuses `gh pr create` when the body has no line starting `Verified by:`. The line says what was run and what it showed, or `none` and the reason.

The hook needs `python3`. Run its tests with `python3 -m unittest discover tests`.
