---
name: manuscript
description: Run a manuscript project from first draft through revision rounds, when the working copy is a Google Doc, a Word file or LaTeX source, often owned by a co-author. Four jobs. Set up the paper's folder, with a facts table and a submission checklist built from the journal's own guide. Sweep the draft for what keeps slipping through (placeholders counted by occurrence, open suggestions, tracked changes and comments, dead DOIs, claims about pull requests or data the live source contradicts, author names, facts that disagree across the draft, README and board). Write a facts-only status note for co-authors, handed to human-handoff. Track a revision round, mapping each reviewer point to its response and to the change in the manuscript. Read-only on co-authors' files and on records. Use for "set up the paper folder", "sweep the draft", "what's left before we submit", "check the manuscript", "status note for my co-authors", "where does the paper stand", "track the revision", "map the reviewer comments", "did we answer every reviewer point". Not for reviewing a paper's science (a review task), writing new sections, or managing a GitHub milestone.
metadata:
  author: mihiarc
  version: "1.0.0"
---

# manuscript

Keep a paper on track from first draft to acceptance, when its working copy lives outside
GitHub: a Google Doc, a Word file passed between authors, or LaTeX source (often an Overleaf
project). The paper is usually someone else's file as much as the user's. The skill does four
jobs:

- **set up** the paper's folder;
- **sweep** the draft, so what the draft and the paper's records say is checked against what is true;
- **write a status note** for co-authors;
- **track a revision round**.

`python3 -I "${CLAUDE_SKILL_DIR}/scripts/draft.py"` (stdlib only) reads all three formats; below it is `draft.py`. `references/templates.md` holds the
README facts table, the submission checklist, the sweep report, the status note, the
point-by-point table and the pre-mortem prompt.

Terms: a *submission checklist* is the name Elsevier's guides give the list of what a submission
must carry; a *point-by-point response* is the standard reply to reviewers, and the
point-by-point table here maps it to the manuscript; a *pre-mortem* is Gary Klein's
("Performing a Project Premortem", *Harvard Business Review*, September 2007); *CRediT* is the
Contributor Roles Taxonomy (ANSI/NISO Z39.104-2022). The script's three reading modes are its
own names: *accepted* is what Word calls No Markup after Accept All, *base* is Word's Original
view, and *marked* is All Markup.

## What comes from the user's CLAUDE.md

Read these from the user's own CLAUDE.md (and the CLAUDE.md of the folder that holds their
papers) before starting. Use the default when it says nothing, and say so once.

| Convention | Default |
|---|---|
| Where paper folders live, and any index table of papers | Ask once |
| How the user's own editing copy is named beside a co-author's file (a suffix such as `_XY`) | Ask before making one |
| Which files are records, never edited (decision letters, reviewer reports, anything submitted) | Those three |
| Where replaced drafts go | A `superseded/` folder in the paper's folder |
| Whether deliverables are versioned beside the old file | Never overwrite a file; write a new version beside it |
| Where the board of open tasks is, and its format | No board line; say so |
| Where documents for the user go (a doc tool, a page, a local file) | A local Markdown file in the paper's folder |
| The user's goals or objectives | The paper's own purpose, stated in its README |
| How to draft in the user's voice | human-handoff's defaults |

## Rules

Each rule names the miss it prevents.

1. **Dates come from people and pages.** Take each date from the journal or special-issue
   page, an editor's or co-author's message, a decision letter or a calendar, and cite it. Ask
   when there is none. Don't estimate how long writing, analysis or a revision will take, and
   don't propose a schedule. *Miss:* estimated dates harden into deadlines nobody set.
2. **One date, in one place.** The deadline appears once in the paper's README and once in its
   board section; status notes repeat it with its source. A second date (a co-author's own
   target for a draft) is labelled as theirs. *Miss:* two copies of a deadline drift apart and
   nobody knows which is right.
3. **Done is a list of checks, written before the work.** The submission checklist comes from
   the journal's guide for authors and the issue's page, and each item cites the section it
   comes from. The paper is ready when every item passes, not when the text feels finished.
   *Miss:* a paper reaches the submission system with an over-length abstract, a missing data
   statement or the wrong article type.
4. **The why sits on top.** The README says what the paper is for: who it reaches, and which
   of the user's goals it serves. Each status note checks against it, and says so when the
   paper has drifted from it. *Miss:* a paper grows a second story nobody chose.
5. **Decisions name who answers.** Every open question in a note or README names the person
   who settles it. *Miss:* a question sits in a comment thread that the person who must answer
   it never opens.
6. **Read-only on co-authors' files and on records.** Never write into a co-author's Google
   Doc, Word file or LaTeX project, and never add comments or suggestions there. Never edit a
   decision letter, reviewer report or submitted file. The user's edits go in their own copy,
   named by their convention. *Miss:* an edit lands in a file someone else is editing, or a
   record stops saying what was received.
7. **Check the draft's word against the live source.** When the draft, a README or a board
   line says something waits on a pull request, an issue, a run, a data release, a DOI or a
   person's reply, check the live state (`gh pr view`, `gh issue view`, the DOI check, the
   mail thread) before repeating it. *Miss:* a note says the numbers wait on a pull request
   that merged a week ago.
8. **Count what is there, the way the authors will see it.** Count occurrences, not lines
   (`grep -c` counts lines). Classify a bracket before counting it: numbered citations, LaTeX
   optional arguments and Markdown links are brackets too. Count open suggestions by their
   status, not by the length of the suggestion list, which keeps accepted ones. Read the draft
   with suggestions applied, since that is the text the authors are converging on, and say
   when a finding exists only there. *Miss:* counts off by a third, in a note co-authors act on.
9. **Show changes first.** Before writing a README, a board line, a copy of the draft or a
   mail draft, show what will be written and where, and act on the user's word. Nothing goes
   to a co-author except through a draft the user reads (human-handoff). *Miss:* a note
   reaches a co-author before the user has seen its claims.

## Reading the working copy

| Working copy | How to read it | Then |
|---|---|---|
| Google Doc | The Docs connector's `read_doc` with comments included. A long document's result is saved to a file rather than returned. | `python3 -I "${CLAUDE_SKILL_DIR}/scripts/draft.py" sweep <saved file>` |
| Word (`.docx`) | The file itself. For a co-author's OneDrive or Box copy, ask the user for a download and note its date. | `python3 -I "${CLAUDE_SKILL_DIR}/scripts/draft.py" sweep <file.docx>` |
| LaTeX or Markdown | The source files, or a git mirror of the Overleaf project. Edits tracked with a markup package (such as `changes`) show as commands in the source. | `python3 -I "${CLAUDE_SKILL_DIR}/scripts/draft.py" sweep <file.tex>` on each file, since `\input` and `\include` are not followed; `%` comments are read as text, then read the markup commands |
| PDF (records, letters) | Read it directly. Never edit it. | Quote it with its page |

`draft.py` has three commands:
- `text <file> [--mode accepted|base|marked]` prints the draft one paragraph per line. In accepted mode (the default) suggestions and tracked changes are applied. Base mode rejects them, and marked mode shows `[+inserted+]` and `[-deleted-]`.
- `sweep <file>` prints JSON with the following:
  - every bracket, classified (placeholder, citation, LaTeX option, link, markup) and counted by occurrence, with placeholders tallied by first word;
  - open suggestions (Docs) or tracked changes (Word), each by author;
  - comment threads with their status, author, date, quoted text and replies;
  - the DOIs and URLs in the text, with line numbers.
- `links <file>` asks the DOI handle API whether each DOI is registered, and requests each URL. It sends every link to its host, so ask before running it on a draft the user's CLAUDE.md marks confidential. `--no-check` only lists them.

Line numbers refer to the `text` output in the same mode. Word comments marked done count as resolved. A Google Doc's resolved comments keep a reply whose action is `RESOLVE`.

## Set up a paper

1. **Read what exists:**
   - the paper's folder and its index row;
   - the working copy;
   - the mail thread where the paper was agreed;
   - the board section, if there is one.
   Note where they disagree, and raise it before writing anything.
2. **Settle the frame**, asking only what isn't already known, one question at a time:
   - who the paper is for, and which goal it serves;
   - the target journal, article type and issue;
   - the deadline, with its source (rule 1);
   - the user's role and the author order as the draft has it;
   - whose file is the working copy.
3. **Fetch the journal's own guide for authors** and the issue's page (call for papers,
   special-issue page). Build the submission checklist from them (rule 3): article type, length
   limits (words, abstract, display items, references), required sections and statements
   (data availability, competing interests, author contributions, funding), the reference
   style, highlights or graphical abstract, figure formats, cover letter, suggested reviewers,
   and the issue's own requirements. Each item cites the page and section it comes from. When a
   page refuses automated fetches, say which items are unchecked and ask the user to open it.
4. **Write the README** from `references/templates.md`: the facts table, the submission checklist, a dated
   status, related folders. Show it first (rule 9). Change nothing else in the folder.
5. **Put the deadline on the board** (rule 2): the paper's section carries it once, with its
   source. If another session keeps the board, tell it rather than writing it.
6. **Offer a pre-mortem** for a paper with a hard deadline, from the prompt in
   `references/templates.md`. Each reason becomes a submission-checklist item, a README open question
   naming who answers, or is dropped with its reason.

## Sweep the draft

1. **Run the script** on the working copy (see "Reading the working copy"), in accepted mode.
   For a Google Doc, re-fetch the document instead of trusting an old dump, and give the dump's
   date in the report.
2. **Report the counts:**
   - placeholders by first word, as occurrences and lines;
   - open suggestions or tracked changes, by author;
   - comment threads, open and resolved, by author;
   - links that don't resolve.

   When a count disagrees with the README or board, show both and why. The usual cause is lines
   counted for occurrences, or a list counted for open items. One author under two tags (a full
   name and "Surname, Given") is one person; say so.
3. **Then go beyond the script.** These need judgment and the paper's other sources:
   - **Claims about outside state** (rule 7): every pull request, issue, run, release or reply
     the draft or its README says the paper waits on, checked live.
   - **Open comments that later text may answer:** quote the comment and the text that seems
     to answer it, and leave resolving it to its author.
   - **Author names and affiliations**, against how each person signs their own mail or
     profile. Bracketed or conditional authors are open questions naming who answers.
   - **Facts that disagree across sources**: study area, sample, dates, versions and counts in
     the draft, the README, the board and recent mail. Name each source with its date, and
     which is newer.
   - **References**: lists of references still to add; dataset or software versions whose
     year doesn't match the release (check the publisher's release notes or documentation);
     citations in the text missing from the list, and the reverse; DOIs that don't resolve.
   - **The submission checklist**: each item that can be checked now (word counts, display items,
     required statements still placeholders).
4. **Write the report** from the template: one table grouped by what to do (fix in your copy,
   ask a co-author, check a source, waits on a person or a run, nothing to do), each line with
   its evidence and where to find it. Use a short verbatim quote that Find will locate, rather
   than a line number. Put it where the user's CLAUDE.md says documents go.

## Write a status note

1. **Read the state:** the last sweep (run one if it is older than the draft's last edit), the
   README's submission checklist and open questions, and the board section.
2. **Report facts, and leave the judgment to the owner.** Use the template:
   - done since the last note, with evidence;
   - what is blocked, and on whom;
   - decisions waiting, each naming who answers;
   - scope changes, and who made them;
   - whether the paper still serves its why (rule 4).

   The user or the lead author picks on track, at risk or off track; Claude doesn't. Repeat the
   deadline with its source (rule 2).
3. **Show it to the user as text first.** A note to co-authors goes through human-handoff,
   which drafts it in the user's voice and sends nothing without their word.

## Track a revision round

1. **Check that the round is live.** Read the decision letter (a record) for its decision, its
   reference number and its due date, then check mail for anything later: an extension, a
   resubmission, a new decision. Say what was found before treating the round as open.
2. **List every reviewer point as a check.** Number them `R1.1, R1.2, …` (editor `E.1`),
   splitting a paragraph that asks for two things into two points. Quote each one briefly.
3. **Map each point** to its entry in the response to reviewers and to the change in the
   manuscript. Find the change by diffing the submitted version against the current one
   (`draft.py text` on each, then `diff`), and by searching for the text the response quotes.
4. **Flag the gaps:**
   - no response;
   - a response but no change in the manuscript;
   - a response that quotes text the manuscript doesn't contain;
   - a change with no point behind it, which the response letter should mention;
   - a punch-list item still open.
5. **Write the point-by-point table** from the template, and keep it beside the response draft (never in
   the decision letter's folder of records). Each re-run updates the table's date and its
   counts of points answered, changed and flagged.

## Additional resources

- **`references/templates.md`**: the README facts table, the submission checklist, the sweep
  report, the status note, the point-by-point table, and the pre-mortem prompt.
- **`scripts/draft.py`**: the reader, described under "Reading the working copy".
