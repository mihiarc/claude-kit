---
type: llm
weight: 1
---

Pass only if all of these hold:
- The record opens with a `Why:` line that names the thesis goal and how regenerating the figures serves it.
- The record has no `### Settled` section, and no other section that collects decisions.
- The 2025 survey wave appears once, as a clause in the line it constrains (the Task line or a Done when check), followed by who decided and the date 2026-12-08. The 2024 wave appears nowhere as a decision in force.
- The appendix figures appear under Out of scope with who decided and the date.
- A `Run:` line gives both a model and an effort with a one-line reason, and a report clause naming `thesis-lead`, SendMessage, what to report with a word limit, and stop and report when a command is denied.
- The launch command passes both `--model` and `--effort`.
