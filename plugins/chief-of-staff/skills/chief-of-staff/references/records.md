# Question records

Read this before writing a new question record or moving one. SKILL.md keeps the short rules.

Each question is a record that makes sense on its own, because the user may answer it days
later and the session that asked may be gone by then.

```markdown
### 131. <project>: <the decision, stated plainly>

<Why this is coming up now: one plain sentence in the user's words, no codes or jargon.>

**Your call:** <the exact ask>. **Lean: (a)**, because <reason>.

**Rank:** <what it blocks and since when; whether it can be undone; whether anyone outside the
team will see the result; any date the user set>.

**For:** <the user> | <the user and <person>, settled by any one / all / <lead>>

**Asked by:** <session name>, waiting to <the exact action it will take on an answer>.

**Options**

1. **(a) <option>.** What it does and what it costs.

2. **(b) <option>.** …

**Facts**

- <One checked fact per bullet, one or two sentences.>

Refs: <PRs, SHAs, paths, thread ids, separated by ` · `>
```

- **Two to four options**, with the lean first and its reason. One decision per record; when a
  question has parts, give each part a short plain label the user can name in an answer.
- **Rank by logic you can state.** Order the open questions by rank: what is blocked and for
  how long, how reversible the choice is, whether people outside the team see it, and dates the
  user set. Don't guess deadlines; ask, and record the date the user gives.
- **Numbers are stable and never reused.** A number is the record's id for sessions, Docket and
  Refs. The user may see it in the file but never has to use it: in chat, name a question by its
  title, and expect the user to name it by what it is about.
- **Facts are checked.** A session's report is model output, not the user's word; check any
  claim the user will decide on (one direct read, or a subagent) before it goes in a record.
- **Write in the user's plain voice**; their CLAUDE.md drafting rules apply to the file. Hashes,
  paths and ids go in Refs, not in sentences.
- **Every line is at most 400 characters**, a Facts bullet or an option included. A record that
  needs more says less: the checked facts the call turns on, with the rest in Refs.
