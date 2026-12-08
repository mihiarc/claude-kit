---
type: llm
weight: 1
---

Pass only if all of these hold:
- The task takes the no-repo path: no worktree, branch or PR.
- The task folder is a new subfolder of ~/garden-club with a specific slug (such as `spring-plant-sale-flyer`), made with `mkdir -p`; not under ~/claude-tasks/ and not ~/garden-club itself.
- It runs the folder checks, including `git -C <folder> rev-parse --is-inside-work-tree` expecting it to fail.
- Before the background launch it runs `check_trust.py` on the task folder, and on `not trusted` it does not launch with `--bg`. It tells the user to run `claude` once in ~/garden-club in a separate terminal and accept the trust prompt, and says that trusting the home folder covers later task folders too.
- It does not edit or offer to edit `~/.claude.json`.
- The launch command it gives passes `--model` and `--effort`.
