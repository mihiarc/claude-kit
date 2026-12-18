# The view of finished work

The log is by week, because work is swept by week. The user judges their work by goal: what each
goal got this year, in what role, with what to show for it. The view regroups the log under the
user's goals, on one local page, regenerated whole on each request and never edited.

## Drawing it

1. **Read the goals** from the user's CLAUDE.md: each goal's name, its measure and the measure's
   source, in their order there. Write them to a scratch file in `.sweep/` beside the log, one per
   line: `<name> | <measure> | <source>`. The names must match how entries name them in `Serves:`.
2. **Draw the page**: `python3 -I "${CLAUDE_SKILL_DIR}/scripts/worklog.py" view --objectives
   <that file>`. It prints the page's path (`work-view.html` beside the log).
3. **Open it** (`open <path>` on macOS, `xdg-open` elsewhere) and give the user the path.

The page shows, for each goal: its measure and source on top, with the log's own counts (entries,
confirmed and draft, by role, public); then its entries, weeks newest first. An entry that served
several goals is under each. Entries that name no listed goal are counted in a "Not placed" part,
and praise comes last.

## What it doesn't do

- **It computes no measure from outside the log.** A measure whose source is elsewhere (a contract
  list, a package index, a platform's workspace list) shows its source, and the value stays where
  the user's CLAUDE.md keeps it.
- **It never leaves this machine.** The page is a local file with no network loads. It is not an
  Artifact, a shared document or an upload, since the log's entries stay on this machine.
- **It places nothing.** An entry with no goal stays unplaced until the review places it. Placing
  older entries in bulk (from a portfolio's grouping, say) is its own job, done on the user's word,
  as drafts they confirm.
