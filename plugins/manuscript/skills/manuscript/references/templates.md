# Templates

Fill each one from sources, and cite the source beside each fact. Leave out a row that has
nothing to say. Never put an estimate where a date belongs.

## README

```markdown
# <short name> ("<the authors' own nickname, if any>")

<One or two sentences: what the paper shows, for whom, and the user's role.> Serves <goal>.

| | |
|---|---|
| **Working title** | "<title>" |
| **Authors (draft)** | <as the draft has them; bracketed or conditional authors marked> |
| **User's role** | <from the draft's contributions statement, or the lead's message> |
| **Target** | *<journal>*, <article type>, <issue> (<issue page URL>) |
| **Deadline** | <YYYY-MM-DD> (<source>) |
| **Working copy** | <owner>'s <Google Doc / Word file / Overleaf project>: <link or path> |
| **Code and data** | <repo, branch, dataset> |
| **Thread** | <mail thread id or link, with its date> |

## Submission checklist

Built <YYYY-MM-DD> from <guide for authors URL> and <issue page URL>.

- [ ] **Article type:** <type as the submission system names it> (<source §>)
- [ ] **Length:** <limit> (<source §>); now <count> (<date counted>)
- [ ] **Abstract:** <limit> (<source §>)
- [ ] **Highlights / graphical abstract:** <rule> (<source §>)
- [ ] **Display items:** <limit> (<source §>)
- [ ] **References:** <style, limit> (<source §>)
- [ ] **Required statements:** <data availability, competing interests, CRediT, funding> (<source §>)
- [ ] **Figures:** <formats, resolution> (<source §>)
- [ ] **Cover letter, suggested reviewers:** <rule> (<source §>)
- [ ] **Issue requirements:** <anything the issue page adds> (<source>)

## Status (<YYYY-MM-DD>)

- **<Lead-in>.** <fact, with its source>

## Open questions

- <question> — answers: <person>

## Related folders

- `<path>`: <what it holds>
```

## Sweep report

```markdown
# Sweep of <paper>, <YYYY-MM-DD>

Read: <working copy and its date or revision>, accepted mode. Script: draft.py sweep.

| Counted | Now | README / board says | Note |
|---|---|---|---|
| Placeholders `[<word>` | <n> on <m> lines | | |
| Open suggestions / tracked changes | <n> (<by author>) | | |
| Comment threads | <open> open, <resolved> resolved | | |
| Links not resolving | <n> | | |

| Do | Finding | Evidence | Find it by |
|---|---|---|---|
| Fix in your copy | | | "<short quote>" |
| Ask <person> | | | |
| Check a source | | | |
| Waits on <person / run> | | | |
| Nothing to do | | | |
```

## Status note

```markdown
<Paper>: status <YYYY-MM-DD>. Deadline <YYYY-MM-DD> (<source>).

Done since <last note's date>:
- <fact> (<evidence>)

Blocked:
- <what> — on <person or run>

Decisions waiting:
- <question> — <person who answers>

Scope changes:
- <change> — decided by <person>, <date>

Against the why: <still serves it / has drifted, and how>.

Status: <left for the owner to pick: on track / at risk / off track>
```

## Revision round

```markdown
# <journal> <manuscript number>, round <n>: <decision> (<letter date>); due <YYYY-MM-DD> (<source>)

Read <YYYY-MM-DD>: decision letter, response draft <file, date>, manuscript <submitted file> → <current file>.
Answered <a> of <n>; changed in the manuscript <c>; flagged <f>.

| Point | Reviewer asks | Response entry | Manuscript change | Flag |
|---|---|---|---|---|
| R1.1 | "<short quote>" | <section or "none"> | <where, or "none found"> | <no response / no change / quote not in manuscript / ok> |
```

## Pre-mortem prompt

> It's the day after <the deadline> and the paper didn't go in, or went in and came back
> unreviewed. What went wrong?

Each answer becomes a submission-checklist item, an open question naming who answers, or is dropped with
the reason written beside it in the README. A list of risks nobody acts on is worse than no list.
