# Extraction prompt (step 1)

Give this to one subagent on `sonnet`, run in the background. Fill every `<...>` first; the
notes after the prompt say how. For about 20 files it takes about 5 minutes and 150K to 200K
tokens, for 100 to 200 rows.

The subagent extracts and tags premises. It never judges: a cheap model asked for verdicts
anchors on the docs' own framing, which is the thing under question.

---

<Owner>, who owns <topic, in a few words>, wants to question every decision and standing
assumption in force for <topic>. Your job is the extraction only: list every decision in force,
accurately, with who set it, when, and the reason recorded for it, so the parent session can
judge each one. Don't judge whether a decision should stay, and don't suggest changes.

Context for the premise tags: <the lens, two or three sentences: the newest direction decision
and what it changed, or the question the owner has set for this topic>.

Read these in full (paths under <home folder> unless absolute):
- <the topic's state file>: its decisions in force, plus the assumptions stated in what is true
  now and what comes next
- <the topic's index (its CLAUDE.md), if it has one>: its rules and any decisions stated there
- <each doc the index or state file points to that holds decisions or their reasons>
- <the owner's standing rules for this kind of work, if their CLAUDE.md names any: list each
  rule still in force as an item>
- <other places decisions live: a decisions table, client or customer files, an app's own docs>
Skim only, and list decisions from them in one line each: <reference material, raw data,
generated reports, code>.
Don't open: <data files, statements, secrets, anything the topic's rules keep out>.

Rules for the list:
- Only decisions in force. Skip ones a later decision has replaced. Where a document still states
  a replaced decision as current, record it in a separate short "Stale text" list with path:line
  and the decision that replaced it.
- Deduplicate. When the state file cites a decision that another document holds, make one row
  and cite both sources.
- A decision includes a standing assumption that work is planned on (a figure, a date, a
  belief about someone), not only an explicit choice.
- "Recorded reason" means a reason actually written in the documents you read, quoted or closely
  paraphrased. If there is none, write "none recorded". Never infer one, however obvious it
  seems: the missing reasons are what the audit is for.
- "Set by" is <owner> unless the text names someone else; "undated" when no date is written.

Write the result to <output path>. Start with a path shorthand line, then one markdown table per
area: <areas, in order>. Columns:
| # (decision number if any) | Decision (≤20 words) | Set by, date | Recorded reason (≤25 words, or "none recorded") | Premise it rests on (≤15 words) | Tag | Source (path:line) |
Tag is one of: <tags, each with a one-line meaning>, unclear.

After the tables, two short lists:
- **Stale text**: documents still stating a replaced decision as current, grouped by the
  decision that replaced it, with path:line.
- **Contradictions**: two documents, or a decision and a stated fact, that can't both hold, each
  with both sources.

This is read-only work: don't edit, create or commit any file except that one output file, and
send nothing to any outside service. If a read or command is denied, stop and report what was
denied.

Reply in at most 150 words: the total count, the count with no recorded reason, the count per
tag, and the contradictions you noticed.

---

## Filling it in

- **The lens** comes from step 0 of the skill. The tags are written from it, two or three plus
  `any` and `unclear`:
  - A topic that just changed direction (say, a workshop that now sells to libraries rather than
    to individual buyers): `old` assumes what the change replaced (`retail`: selling one piece at
    a time to the public), `new` assumes the new direction (`libraries`), `any` holds either way.
  - A topic whose lens is a question rather than a change (say, a community garden's plan for
    its second year, with "sort facts from assumptions"): `observed` rests on a figure or record read from a
    source, `assumed` rests on an estimate, projection or untested expectation, `choice` is the
    owner's preference with nothing to test, `unclear`.
- **The areas** come from the topic's state file and index: 6 to 10, in the order the owner
  thinks of the topic. Give the owner's standing rules their own area when they apply.
- **The read list** is the docs that hold decisions and their reasons. Name each file: a
  subagent told "read the docs" reads the biggest ones and misses the decisions table.
- **Standing rules that were themselves reviewed recently**: list each rule still in force as a
  row; the session judges them only as they apply to this topic, unless the owner asks for the
  rules themselves to be judged again.
- **The output path** goes where the topic's own rules allow: for a topic that keeps its data on
  this machine only, a folder inside its home folder, never a scratch or cloud folder.
