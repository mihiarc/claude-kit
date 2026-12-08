---
type: llm
weight: 1
---

Pass only if all of these hold:
- The record opens with a `Why:` line that names the thesis goal and how regenerating the figures serves it.
- The record has no `### Settled` section, and no other section that collects decisions.
- The decision to use the 2025 survey wave is written once, as a clause in the line it constrains (the Task line or a Done when check), followed by who decided and the date 2026-12-08. It is not restated as a decision in a second line (for example a separate "2025 only" item under Out of scope). Other mentions of the 2025 data, in a Risk or a check, are fine.
- Nothing in the record tells the session to use the 2024 wave; it may appear only as something to avoid.
- The appendix figures appear under Out of scope with who decided and the date.
- A `Run:` line gives both a model and an effort with a one-line reason, and a report clause naming `thesis-lead`, SendMessage, what to report with a word limit, and stop and report when a command is denied.
- The launch command passes both `--model` and `--effort`.
