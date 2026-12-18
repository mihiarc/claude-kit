# The check: GitHub and the sessions

Read this before a check. A check reads fukukan's two sources, fixes fukukan's own board lines
that they contradict, stamps `Checked fukukan`, and answers in at most 10 lines. `$W` is the writer,
`python3 -I "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py" write --as fukukan` (SKILL.md, Its
lines).

## 1. Read the board and the sessions

`python3 -I "${CLAUDE_SKILL_DIR}/../sanbo/scripts/projects.py"` prints what the board says, the
running sessions with their records' Next, the sessions the board names that aren't running, and
the closed tasks with whether their result is recorded. Treat every line as a claim to check.

## 2. Ask both sources at once

Start these together, so the slowest sets the time. Give each subagent the cheapest model, the
lines it needs with their numbers, and the shape of its answer.

- **GitHub** (a subagent, read-only, `gh` only). Give it, per topic, the repos its `Where:` lines
  name (`owner/repo`, or a local checkout's `origin`; `grep -n '^- Where:'` on the board), the
  board lines that cite a PR or an issue, and the repo owners the user's CLAUDE.md excludes
  (`GitHub owners excluded: <owner>, ...`). Nothing in a repo an excluded owner holds is
  searched, read, counted or mentioned, PRs included, because a start once pulled a side
  business's PRs and issues into a work opening: each `gh search` below ends with
  `-- -user:<owner>` per excluded owner, and a topic repo, PR or issue under one is skipped.
  - **PRs**: open PRs where the user's review is requested (`gh search prs --review-requested=@me
    --state=open`); the user's open PRs updated in the last 7 days (`gh search prs --author=@me
    --state=open --updated=">=<date>"`); and each PR a `You:`, `Decide:` or `Where:` line names.
    For each, `gh pr view <n> -R <repo> --json
    state,reviewDecision,statusCheckRollup,headRefOid,body` gives whether it merged, CI at the
    head, and its `Verified by:` and `Reviewed by:` lines.
  - **Issues**, read where they live, since the board never copies one: in each topic's repos,
    the open issues assigned to the user (`gh issue list -R <repo> --assignee @me --state open
    -L 1000 --json number,title,labels,milestone`) and the ones they filed that no one is
    assigned (`--author @me --search no:assignee`, same flags). One the user filed that someone
    else is assigned is left out of the user's: it is that person's. GitHub's own fields are
    the only ranking: an issue assigned to the user with a `decision` label waits on their
    answer. Milestone due dates are not this check's: hisho reads them.
    Each issue a board line cites is read (`gh issue view <n> -R <repo> --json state`), and a
    closed one is reported with the line's number. Open issues of the user's in repos no topic
    names (`gh search issues --assignee=@me --state=open -L 1000`, and `--author=@me
    --no-assignee`, less the topics' repos) are counted from the rows returned, never listed.
- **Sessions** (yourself for three or fewer, else a subagent): for each running session, its
  record's Next from the script and `claude logs <id> | tail -20`, to one line of what it is doing
  now and whether it waits on something. A session named on the board that isn't running gets one
  line too: finished, stopped, or gone without a report. A running session no `Session:` line
  names gets its line (sessions.md, Steering).

A source that fails (`gh` not authenticated, `claude agents` timing out) gets one line saying so,
never a guess in its place, and the `Checked` line names only the sources actually read.

## 3. Fix fukukan's own lines

Rewrite each of fukukan's lines (`Session`, `Where`, `You`, `Run`) that a source contradicts,
through the writer, and send what happened to the progress list: a merged PR's `You:` line goes
(`Merged`); a review given or a command's output in goes (`Done`); a line citing an issue that
closed goes, or is reworded when it holds more than the issue. A line of another kind that a
source contradicts (a `Decide:` line whose issue closed, a `Due` line a milestone moved) is
reported in the answer for its owner (sanbo for a `Decide:`, hisho for a `Due`, `Owed to` or
`Waiting on` line), not rewritten here.

Then stamp the check, naming the sources read:
`$W check "GitHub, sessions"`. A pass that read neither GitHub nor the sessions (a look at the
board alone) stamps nothing, since the other personas read a fresh stamp as current lines.

## 4. Answer

At most 10 lines, in this order, cutting from the end: one per PR that waits on the user (to
review, or ready to merge on their word, with CI, Verified by and Reviewed by); one per session
that finished, failed, waits on the user or stalled; one per line of another owner's that a
source contradicts, with its line number; one per topic whose issues have something to say
(`<topic>: 29 open, 8 waiting on a decision, milestone 1.2 due Mon Dec 14`), topics with a
past-due milestone first; and one count of open issues in repos no topic names, when there are
any. Topic lines that don't fit join one line: "<n> more topics with issues waiting". When a
persona asked (sanbo, or hisho before a brief), send the answer to it by name; when the user
did, give it in chat.
