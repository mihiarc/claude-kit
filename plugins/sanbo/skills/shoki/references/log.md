# The work log

One private Markdown file holds the user's finished work, by week: what each piece of work was,
their role in it, the goals it served, what it produced and for whom, and the evidence. A review,
a portfolio, a talk or a measure of a goal reads it later, so each entry is written to be judged
by someone who wasn't there. It stays on this machine. `scripts/worklog.py` is its only writer.

## The entry

```
## Week of 2026-11-30

- [draft] [internal] **What the work was, in a few words.** Role: led. Serves: Client delivery; Platform. Outcome: what it produced, shipped or changed, and for whom. Evidence: <link>
```

- **One entry per piece of work per week**, not per commit or per task: "the methods chapter
  sent to the co-authors", not each of its edits. A week usually holds 3 to 12.
- **Role** is one of `led` (the user owned it or did nearly all of it), `co-led` (shared
  ownership), `contributed` (a real part under someone else's lead) or `supported` (review,
  logistics, attendance). Judge it from who authored, who organized, who sent it and who is named
  lead; when unsure, take the lower role and say "role unclear" in the outcome. Work a session did
  on the user's word is the user's work, with the role they had in directing it.
- **Serves** names the goals in the user's CLAUDE.md the work served, by their names there,
  separated by `; `. Work often serves more than one: name each, and never force one. Leave it off
  when the goals don't settle it; the review places it.
- **Outcome**: what exists now that didn't, who received it, any reaction. Facts only, no praise
  of the work.
- **Evidence**: the most specific link: a release or tag, a PR, a commit, a chat permalink, a
  calendar event, a document, a mail thread, or a transcript or record path for work that left no
  other trace. A second link may follow after `; `. The first link identifies the entry, so a
  re-run over the same week adds nothing twice.
- **public or internal**: `internal` when it names a client, a contract term, a sum of money, a
  proposal, a colleague's private remark or anything else confidential, and whenever unsure.
  `public` only for what is already public: open-source releases, public repositories and sites,
  talks, published papers, public events. The user's rules file may say more.
- **draft or confirmed**: the sweep writes drafts only. An entry is confirmed only on the user's
  word, in the review (`review.md`).
- **Leave out** routine meetings and one-to-ones, others' work the user only appears on an
  invitation for, and whatever the user's rules file leaves out. An invitation shows an event was
  scheduled, not attended: log it only with other evidence (slides, notes, a follow-up), or say
  "scheduled; attendance not confirmed".

## The user's rules file

`rules.md` beside the log holds what is the user's own: which work the log covers (one
employer's, say, and not their side projects), what more counts as confidential, the link forms
their sources need (a chat workspace's permalink form, say), which sources to sweep, and facts
settled in earlier reviews that a sweep must not reintroduce ("the user did not attend X"). Read it
before every sweep and every review. A correction the user makes in a review that a later sweep
could get wrong again is added there, in their words, with the date.

## The sweep

Run each source below for each Monday-to-Sunday week in the range, skipping only the ones the
rules file leaves out. Query every other one, unattended runs included: a source left unqueried is
a gap in the user's record, and "not queried" is no reason in a not-swept line, only a failure is. Hand a long range (a backfill) to subagents, one per month, each returning
entries in the format; then merge.

1. **Finished tasks**: `python3 -I "${CLAUDE_SKILL_DIR}/scripts/worklog.py" results FROM TO`,
   the progress list's `Result` lines. Each names a task's result and where its outputs are; the
   entry covers the piece of work, which may span several tasks.
2. **Code**: `worklog.py commits FROM TO` (local clones under `$COS_REPO_ROOTS`, the user's own
   commits and tags), then the code host for what isn't cloned:
   `gh search prs --author=@me --created=FROM..TO --limit 100 --json repository,title,url,state,createdAt`,
   `gh search prs --author=@me --merged-at=FROM..TO --limit 100 --json repository,title,url`, and
   `gh release list -R <owner/repo>` for repositories with tags in range. Search limits its rate
   quickly: run each search once for the whole range, and if it is limited, rely on the commits
   and say so.
3. **Calendar**: talks, trainings the user led, meetings with outside organizations, travel. Use
   the event's link.
4. **Chat**: the user's own messages, which show deliveries, announcements and hand-offs; and
   mentions of them, for praise. Use permalinks.
5. **Sent mail**: deliverables sent outside, proposals, talk logistics.
6. **Notes and wiki pages** they wrote or led (plans, specs, memos), and **documents and decks**
   they own that changed in range.
7. **Session transcripts**: `worklog.py sessions FROM TO`, for work that never reached a
   repository. Transcripts are kept for a few weeks only, so older weeks have none.

Write the week's entries to a scratch file in `.sweep/` beside the log, and merge:
`worklog.py merge <file>`. It prints what it added, skipped and rejected; fix the rejected lines
and merge again. A source that could not be reached gets one comment line under that week's
heading in the scratch file, `<!-- not swept: <sources> (<why>) -->`, so the gap shows. Then stamp
`$W check "<the sources read>"`.

**Praise.** A colleague's or a client's words about the user's work, found during the sweep, go to
`worklog.py praise "<who>" "<quote>" "<link>" --date <date>`, not into an entry. The user may also
give one directly ("log this praise"): record it in the same step, and nothing else.

## Checks

- `worklog.py check --from FROM --to TO`: every Monday in range has a heading, and no entry lacks
  a link.
- `worklog.py public`: the public entries, for a profile the user is writing.
