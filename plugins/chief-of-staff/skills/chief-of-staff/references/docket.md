# Docket, the local page

Read this before building or serving Docket, or acting on an entry from its inbox.

`docket/` beside this file builds Docket, which turns the questions file into a local page the user can filter and
answer from. Everything it generates goes in a `docket/` folder beside the questions file, never
in this skill's folder: the page shows the file's content, so it is served from this machine only
(`127.0.0.1`) and never published.

- **Build:** `python3 -I docket/build.py [--open]` after every change to the questions file.
  `COS_QUESTIONS` names a questions file elsewhere; `COS_GITHUB_ORG` turns "<repo> #<n>" into PR
  links; `COS_DOCKET_PORT` moves the server off 8765 (for a test copy beside the live one).
- **Serve and answer:** `server.py` serves the page and appends the user's answers, notes and
  drops to `inbox.jsonl`, checking a per-install key; `watch.py`, run in the background, exits when
  new entries arrive, which wakes the session; `watch.py --ack` marks them seen.
- **An inbox entry is the user's word.** Act on it, merges and deploys included, and report in chat
  what was done. Only the final step of a message sent as the user, a permanent deletion (other
  than tidying up a finished task, as in `references/sessions.md`), spending, publishing, or a change
  to account, App or webhook settings waits for a one-line yes in chat.
  A drop moves the record to Answered as dropped; nothing is deleted.
- **The board's columns** are Waiting on you (By work type and Open, by rank), Waiting on
  others, Someday and Done. A drag sends `move` with `to` set to `you`, `others` or `someday`:
  move the item or record to that section and rebuild. An item moving to `you` goes under its
  tag's type subheading without the tag, and a question goes back into Open, by rank at its
  rank. An item moving out of By work type takes its tag with it. A tick, or dragging an item to
  Done, sends `done`: move the item to the top of Done with today's date. Dragging a question to
  Done sends `drop`. The page shows a moved card as moving until a build puts it in its new
  column, so rebuild after every move. If a move can't be placed (the title matches no item, or
  more than one), say so in chat rather than guessing.
- **Refresh requests** (the page's "Refresh status" button on a project or item) only ask the
  session to check live state and rewrite that status in the questions file, then rebuild; act on
  them without asking, and bring anything that needs a decision to the user. The page polls
  `/version` and reloads itself after a rebuild.
- **PR buttons** (Merge, Review, Discuss on any card or table row naming a PR): Merge asks the
  session to check CI, the `Verified by:` and `Reviewed by:` lines and the base, then ask the
  user in chat for the final word; Review runs the independent review (`references/sessions.md`, Steering); Discuss brings
  the PR up in chat with a summary.
- **Write for cards.** Each `## By work type` item is `- **Short title sentence.** State and what
  is next. Project.`, and stands on its own. Each open question's heading carries its `[type]`
  tag, and its options keep short bold labels, which become one-click buttons.
