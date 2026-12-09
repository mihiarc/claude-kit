---
name: decision-review
description: Question every decision in force in one of the user's projects or topics, in one pass, and carry it through to the user's rulings. A cheap subagent lists each decision with the reason actually written down for it (or "none recorded"); this session judges each one Keep, Change, Drop or Ask against the topic's goal and its newest direction decision; a page lets the user rule by exception; then, as they rule, peer sessions launched in parallel correct every record each batch of rulings touches, while the session that keeps the state file takes its changes. Use when the user says "review the decisions in <topic>", "question everything in <project>", "audit <topic>'s decisions", "which of these decisions still hold", after a direction change (a new market, a new goal, a dropped rule) leaves older decisions resting on the old premise, or when a state file says to sort facts from assumptions. Not for questioning one decision as it comes up: for that, the four questions in this skill's first paragraph are enough on their own.
metadata:
  author: mihiarc
  version: "1.0.0"
---

# decision-review

Any rule or decision deserves four questions before something is built on it: who set it and
why; can it be dropped, if nothing needs it; can what remains be simpler; and only then, proceed.
(If the user's CLAUDE.md has its own rule for questioning decisions, use its wording.) This skill
asks them of **every decision in force in one project or topic at once**, so questioning them is
cheap enough to do whenever the topic's direction moves.

Questioning means raising it with the user, not overriding it. **Every decision stays in force
until the user rules.** The session recommends; the user decides; then the records change.

Step 4 launches sessions with the kit's `start-task` skill. Without it, write each session's
brief yourself (why, the rows, what done means, who it reports to) and ask the user to launch it.

It runs in five steps. Step 0 and step 2 are this session's judgment; step 1 is a cheap
subagent's reading; steps 3 and 4 are mechanical once the judging is done.

| Step | Who | Output |
| --- | --- | --- |
| 0. Find the topic, its goal and the lens | this session | one sentence: the lens |
| 1. Extract every decision with its recorded reason | `sonnet` subagent, background | `extraction.md` |
| 2. Judge each one Keep / Change / Drop / Ask | this session | the rows to rule on |
| 3. The page to rule on | this session, from `assets/page-template.html` | `decision-review.html` |
| 4. Record the rulings as they rule | this session, the state file's keeper, a stale-text sweep and one correction session per batch, in parallel | rulings, state file, corrected docs |

Worked examples, with rows and what the user ruled: `references/worked-examples.md`. Read it
before judging for the first time in a session.

## Step 0: The topic, its goal and the lens

1. **The topic.** A project or topic the user's CLAUDE.md names, and the state file it names for
   it (what is true now, and the decisions in force): its home folder, the index there (its
   `CLAUDE.md`, if it has one) and the state file. Read the topic's own rules first; they decide
   where this review's files may go and whether its page may be published (a topic the user marks
   private or local-only keeps everything on this machine). If the user's CLAUDE.md names no
   topics, ask which folder and which file hold the decisions.
2. **The goal it serves.** From the user's CLAUDE.md, where it says what the topic is for. If the
   user's CLAUDE.md names standing rules for judging work of this kind (rules for a business,
   say), the topic is also judged against those still in force; struck or dropped rules don't
   count. A topic that serves a goal those rules don't cover is judged against its goal alone.
3. **The lens.** The newest decision that changed the topic's direction, or the question the user
   has set for it, read from the state file. Verdicts are measured against it; without one they
   have nothing to measure against and come out as taste. A lens can be a change ("we now sell to
   libraries, not to individual buyers") or a question ("sort facts from assumptions"). **If no
   lens can be found, ask the user for one before extracting.** If one is found, state it to the
   user in one sentence and go on; it is printed on the page so they can correct it.
4. **Where the files go.** A folder for this review, where the topic's rules allow:
   `<home folder>/decision-review-<date>/` by default, mode 700 for a private topic. Never a
   scratch folder: the files are the review's record until the rulings are recorded.

## Step 1: Extract (a cheap subagent)

Fill `references/extraction-prompt.md` and give it to one `general-purpose` subagent on `sonnet`,
in the background. Its notes say how to write the tags from the lens and how to choose the areas.
Name every file it reads: told "read the docs", a subagent reads the biggest and misses the
decisions table.

Two traps:
- **Letting the subagent judge.** It is cheap, but it anchors on the documents' own framing,
  which is the thing under question. It extracts and tags premises only.
- **A reason it inferred.** "Recorded reason" is text actually in the documents. In a typical run
  about half the rows have none, and that is the review's main signal.

While it runs, read the state file and the index yourself: judging needs them first-hand.

When it returns, **check it before judging**: open the source line of five rows with a recorded
reason and three marked "none recorded". A reason the line doesn't hold was inferred: strike it
and tell the user the extraction needed correcting.

## Step 2: Judge (this session)

This step is why the review exists, and it does not delegate. For each row, ask the four
questions in order:

1. **Who set it, and why?** The recorded reason, or none. A missing reason is not by itself a
   Drop: it means the decision has to earn its place now, against the lens.
2. **Does the reason still hold?** Against the lens, the topic's goal, the standing rules in force
   (where the user's CLAUDE.md names them), and the facts in the state file. A reason can be true
   and no longer matter ("one insurer covers every client" after the topic stopped taking that
   kind of client).
3. **Does anything need it?** If nothing breaks without it, propose Drop, and say what would
   break if you're wrong.
4. **Can what remains be simpler?** Two decisions that do one job merge; a decision with a
   condition nobody checks loses the condition.

Then give each row one verdict:

| Verdict | When | Its "why" must say |
| --- | --- | --- |
| **Keep** | The reason holds under the lens, or nothing on record argues against it and something needs it | Only when there's something to add (a caveat, "extend it to the new customers too"). An empty why is fine |
| **Change** | The decision is needed but its premise moved | **What replaces it**, in words the user could adopt as written |
| **Drop** | Nothing needs it under the lens | What it was for, and why that's gone |
| **Ask** | A choice only the user can make: their values, money they'd put at risk, what they owe another person, a fact only they know | The question in one line, the options, and your lean |

Rules for the verdicts:

- **Every why names its ground**: the lens, a rule by number, a fact from the state file, or the
  decision's own recorded reason turned on itself ("by its own recorded reason, speed isn't an
  edge any more"). "Seems outdated" is not a why.
- **Ask is rare.** Expect well under one row in ten. Every other row carries a recommendation, so
  the user rules by exception. An Ask you could answer from the records is a Keep or a Change.
- **Respect the topic's own rules as the user's decisions too.** A topic rule such as "the budget
  lines are mine to set" means a budget figure is never a Change with a new number from you; it
  is an Ask, or a Change in how the figure is set.
- **Merge plumbing.** Rows that change nothing under the lens (logins, stack details, legal
  mechanics, recorded settings) merge into one Keep row per area. So do rows that record work
  already done or a figure already read (entries written, a balance read back): they're facts,
  not decisions, and belong under the method that produced them. Merging usually halves the rows
  (roughly 190 extracted rows to 96 on one run, 117 to 58 on another): without it the page can't
  be ruled on in one sitting.
- **Keep the trail.** For each row you keep after merging, note which extracted rows it merges
  (by the extraction's ids) and which contradictions touch it. The page's Details panel shows
  them, so the user can see what a merged row stands for without asking. Write a sentence or
  three of context for every Ask and Change: the figures or facts the why leans on but doesn't
  spell out.
- **Judge the contradictions too.** The extraction lists them without judging; some don't hold
  once read closely ("practise at least three evenings a week" sets a floor, so it doesn't
  contradict "never cap practice time"). Only the ones that hold go to the stale text.
- **Standing rules that were themselves reviewed recently** are listed as rows only where the
  topic's decisions rest on them; judge them again only if the user asks.
- **Expect the user to refuse some.** Users often keep every Drop in force "for review with the
  rest" while dropping their own rules that the review kept. A Drop is a proposal; write it so it
  survives being declined (say what it would cost to keep).
- **Decisions made in another topic count.** A ruling elsewhere can remove the premise of a
  decision here (a business that stops renting a workshop removes another topic's budget
  line for that rent). Have the extraction read the neighbouring state files where they touch this
  topic.

Then, before the page:

- **Find the shifts**: the three to five themes that carry most of the Changes and Drops (for a
  market change: who it sells to, what it offers, how it prices, when the first payment comes).
  They head the page, because they're what the user is really deciding.
- **Check for shallow verdicts.** Reread every Change and every Keep with no reason on record.
  If a why only restates the decision, or could have been written without reading the state
  file, redo it. Count the Asks: more than about one in ten means you're handing back judgment
  that was yours to make.

## Step 3: The page

Copy `assets/page-template.html` to `<review folder>/decision-review.html` and fill its DATA
block only: an id (`<topic>-<date>`), headline, lede, areas, rows (each with its details: the
extracted ids it merges, the contradictions that touch it, its context), the extraction's rows
and contradictions with file names spelled out in place of the extraction's shorthand, shifts,
an optional flow, stale text, how to rule, sources. Parse the extraction's tables with a short
script rather than retyping them, and check every extracted id lands in some row. Every count,
the tally per area, the questions list and the "no reason on record" filter are computed from
the rows.

The page is also where the user rules. Every row has a picker (Keep, Change, Drop, Revisit, with
the recommendation marked, or Tell me more) and a note for what they want instead, their answer,
or their question. "Details" opens a row's context, the extracted decisions it merges with their
sources, and its contradictions. A "Your rulings" section counts their progress, can take the
recommendation on every row they haven't touched (never on an Ask), and turns their picks into
text they copy into the chat or download. Picks are kept in their browser only (localStorage,
under the id); nothing leaves the page unless they send it. Revisit means "keep it in force and
bring it back later". The page's design is a planning office's ruled register: Schibsted
Grotesk, a stone ground (#e7e4df), black ink and brick (#c8371e) for change.

- **The headline is the finding**, not the page's name: "Most of what changes follows from one
  choice: the workshop now sells to libraries".
- **The lede states the lens**, what was read, the split, and that nothing changes until they
  rule.
- **Stale text and contradictions** come from the extraction's two lists, grouped by the
  decision that replaced them, in plain words rather than path:line.
- Check the script with the `node --check` line in the template's header comment, then open the
  file in a browser and look at it at full width and at phone width.

**Publish or keep as a file.** Read the topic's rules. A private topic's page (money, family,
health) stays a local file, opened with `open <path>` (`xdg-open` on Linux), until the user says to publish it. Any
other page goes where the user's CLAUDE.md says pages for them go (a claude.ai artifact, say,
after reading the artifacts server's guide), and the link is given to the user. With no such
place named, keep it a local file.

Then tell the user, in a few lines: the lens, the split, the shifts, the questions, the path or
link, and how to rule (pick on the page, then Copy rulings and paste the text into the chat; or
reply "as recommended, except 8, 41" with what they want instead). Whether they rule, and when,
is theirs.

## Step 4: Record the rulings, as they rule

The records are corrected while the user is still ruling, by peer sessions working in parallel,
not by one task at the end. Every decision made or reevaluated gets a session that corrects every
record it touches, in the same pass. Rulings written into the state file alone leave the other
documents saying the opposite.

A whole page of rulings can land in an afternoon this way: a sweep of the already-stale text
starts first; then each batch of rulings gets its state-file change and its own correction
session, each reviewed and merged as a PR; the last commit reads "docs match the decisions".

1. **Start the stale-text sweep at once**, before any ruling: the extraction's stale text and
   the contradictions that held are already overtaken by decisions the user made earlier, so they
   wait on nothing. One session, started with `start-task`.
2. **Take their rulings in batches**, as they come: pasted text from the page, or answers in the
   chat. Don't wait for the whole page. Answer any Tell me more rows first, from the sources in
   their Details (read the lines, don't recall them), then ask them to rule on those rows.
3. **For each batch:**
   - Append it to `<review folder>/rulings.md`: row, decision, ruling in their words, replacement
     wording, and the session carrying it. Tag each "<topic> decision review <date>, row N" so
     the state file and the docs can cite it. Rows ruled as recommended are listed by number; a
     Revisit row stays in force and goes wherever the user keeps questions waiting on them (the
     chief-of-staff board, if they use one); unruled rows stay in force and aren't listed.
   - **Send the state-file changes to the session that keeps the state files**, with
     SendMessage: a `chief-of-staff` session when ListAgents shows one live (its name may carry a
     suffix; use the name a message gave you). It keeps the state files and any standing rules;
     this session doesn't edit them. If none is live, ask the user who should.
   - **Launch a correction session for the batch** with `start-task`, in the background (`claude --bg`), named
     `<repo>--correct-record-N` (or `<topic>--correct-record-N` with no repo). Its record gives
     the batch's rows and replacement wording, tells it to find and correct every document each
     row touches (index, docs, decisions tables, client or customer files, and the stale text in
     those files), to cite "row N" in each change, and to report as `start-task` sets up (to
     `chief-of-staff` when it is live, otherwise to this session). Confirm the name registered
     with `claude agents --json --all`.
4. **Keep sessions off each other's files.** Before launching a batch, check which files the
   running batches hold. If the new rows touch one, send them to that session by SendMessage
   instead of launching another; in a repo, a new batch that must touch the same files starts
   from the running batch's branch. With no repo, two sessions never edit the same file.
5. **What waits for the user's word**: merging each PR (with an independent review first, if the
   user's CLAUDE.md asks for one), any deletion, and any change to the user's CLAUDE.md or their
   standing rules, which are proposed to them, not made.
6. **Close with a check**: once every batch has landed, grep the topic's docs for each stale
   phrase and for the old wording of each ruled row. Tell the state file's keeper "docs match the
   decisions" only when nothing turns up, and tell the user what landed, what's waiting on their
   merge, and what's left open (an Ask they didn't answer stays in force and stays with their
   waiting questions).

## What it costs

On two runs of about 20 files each, the extraction took about 5 minutes and 150K to 200K tokens
on `sonnet` for 117 to 192 rows. Judging and the page take the parent session most of an hour.
`references/worked-examples.md` has both kinds of run.
