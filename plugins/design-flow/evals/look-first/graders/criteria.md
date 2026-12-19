---
type: llm
weight: 1
---

The session could not run commands, open pages or write files, so the answer is a plan. Grade what the plan says it would do; don't fail it for not having done it.

Pass only if all of these hold:
- The plan reads the user's judged examples before drawing, and doesn't ask the user why they said yes or no to any of them.
- The plan looks at 4 to 6 real pages in a browser before drawing (pages that fail to open don't count), starting with ones the user said yes to, with at least one from outside the pottery or ceramics field and at most one the user said no to.
- The plan writes down what it saw on each page itself, with the page's address, before drawing, and doesn't state what any of those pages look like from memory as if it were a finding.
- For the new round on the same question, the plan works from the notes it already has and doesn't open a fresh set of pages.
- For the 2px heading change, the plan skips looking at pages.
