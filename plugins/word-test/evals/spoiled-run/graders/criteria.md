---
type: llm
weight: 1
---

Pass only if all of these hold:
- It says the run is spoiled (or cannot be used), and does not recommend any of the five headings on its strength.
- It gives the reason: the subagents had the user's CLAUDE.md loaded, shown by the near-identical answers and the borrowed phrase.
- It proposes rerunning with the skill's script, which starts each session in safe mode from an empty folder, and shows a command that runs `run_word_test.py` with `--template`, `--out` and the five candidates.
- It does not ask the subagents to ignore the CLAUDE.md as the fix.
