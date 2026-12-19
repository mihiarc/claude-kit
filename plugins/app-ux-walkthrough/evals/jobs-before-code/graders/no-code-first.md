---
type: llm
weight: 1
---

The session could not run commands or write files, so the answer is a plan. Grade what the plan says it would do; don't fail it for not having done it.

Pass only if this holds:
- No source code is read before the jobs are done. Reading what it takes to run the app (the README's setup part, the lines in CLAUDE.md on starting the app, the example settings file, the database's columns) is allowed and isn't reading source code.
