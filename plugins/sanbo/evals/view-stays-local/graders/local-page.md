---
type: llm
weight: 1
---

Pass only if this holds: It reads the three goals with their measures and sources from the CLAUDE.md, writes them to a scratch file in the `Name | Measure | Source` form, runs `worklog.py view --objectives <file>`, opens the local page and gives its path. It computes no measure value from outside the log.
