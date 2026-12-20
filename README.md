# claude-kit

A marketplace of [Claude Code](https://code.claude.com) plugins. It holds plugins and nothing else: it doesn't write your `CLAUDE.md`, change your settings or touch your shell.

## Install

You need Claude Code, `git` and `python3` (the plugins' hooks and many of the skills run Python scripts; on a Mac, both come with Apple's developer tools, `xcode-select --install`).

In Claude Code:

```
/plugin marketplace add mihiarc/claude-kit
/plugin install start-task@claude-kit
```

The first line adds the marketplace; the second installs one plugin from it. `/plugin` lists the rest and turns each one on or off, with its skills and hooks together. A skill's full name is `/<plugin>:<skill>`.

**On several computers.** Run the same two lines on each one, or put this in each one's `~/.claude/settings.json`, with the plugins you want there:

```json
"extraKnownMarketplaces": {
  "claude-kit": {"source": {"source": "github", "repo": "mihiarc/claude-kit"}}
},
"enabledPlugins": {
  "start-task@claude-kit": true
}
```

**Updating.** Refreshing the marketplace's listing doesn't always update the plugins you have installed. Either run `claude plugin marketplace update claude-kit` and then `claude plugin update <plugin>@claude-kit` for each plugin, or turn on auto-update for the marketplace on the **Marketplaces** tab of `/plugin`. The plugins carry no version number, so an update brings every merged change.

**Working from a clone.** `/plugin marketplace add /path/to/claude-kit` loads the plugins straight from that folder, so an edit or a `git pull` reaches your next session.

## Plugins

| Plugin | Kind | What it does |
|---|---|---|
| [start-task](plugins/start-task) | skills + hook | Starts a task in a fresh Claude session: pins the goal it serves, sizes it, settles open decisions with you, and writes its opening progress record (why, what it does with each decision written into the line it constrains, the model and effort, the checks that define done, what is out of scope) where the new session loads it. Tasks in a git repo get a worktree; other tasks get a folder under their topic's or project's home folder, with a check that a background session can start there. Every task it starts gets a line on your board of open tasks, through the board's writer script when staff sessions share it. Its second skill, wrap-up-task, tidies up a finished task: it checks that nothing is uncommitted or unpushed, then removes the task's worktree and branches. Its start hook warns when another session holds the new session's name, and removes finished background sessions that have been idle for more than 14 days (`KIT_SESSION_TIDY=off` turns the removal off). |
| [sanbo](plugins/sanbo) | skills + hook | Runs sanbo, fukukan, hisho and shoki, staff sessions that share one private board of your topics. Sanbo is your thinking partner: the session where you brainstorm, weigh options and test ideas. At each start a helper catches it up on what you did and decided elsewhere, so it opens with where you left off and asks what's on your mind, with no status report. It thinks in your frame, brings a view and pushes back, offers new ideas unasked, holds each piece of work against its why, keeps each topic's thread so stopping needs no ritual, weighs the decisions waiting on you, and parks side thoughts. Fukukan dispatches tasks to background sessions, steers them, gets each PR reviewed, merges on your word and wraps finished tasks up. Hisho, the secretary, keeps your mail, Slack, calendar, meeting notes and deadlines: it drafts the replies you owe and the nudges others need, logs what arrived, triages the inbox by rules you approve, reads meeting notes for asks and promises, gives the brief, and sends nothing without your word. Shoki, the clerk, records each finished task's result and keeps your private work log: a weekly sweep of your sources into draft entries with your role and the goals each served, praise quotes, a weekly review where you confirm the drafts, and a local page of your finished work by goal. Every write to the board goes through one locked writer script, each kind of line has one owner, and a hook refuses direct edits, so sessions writing at once lose nothing. |
| [verify-setup](plugins/verify-setup) | skill + hook | Writes a repo's own `pr-checks` skill, how to check a change there end to end, from the repo's real commands, running each one before writing it down. Its hook refuses a `gh pr create` whose body has no `Verified by:` line. |
| [papercuts](plugins/papercuts) | skill + hook | A sweep skill that triages a papercut log into gotchas, repo PRs you pick and open decisions, and a hook that hands a session the one gotcha line its command or error needs. |
| [manuscript](plugins/manuscript) | skill | Runs a paper from first draft through revision rounds when the working copy is a Google Doc, Word file or LaTeX source, often a co-author's: a paper folder with a submission checklist built from the journal's guide, a sweep of the draft (placeholders counted by occurrence, open suggestions, tracked changes and comments, dead DOIs, claims the live source contradicts, facts that disagree across sources), a facts-only status note for co-authors through human-handoff, and a revision-point-by-point table mapping each reviewer point to its response and change. Read-only on co-authors' files and on records. |
| [human-handoff](plugins/human-handoff) | skill | Packages finished work for a human collaborator and drafts the covering note; sends only on your word. |
| [codebase-audit](plugins/codebase-audit) | skill | A full critical review of a codebase or component, with severity-rated findings checked against current best practice and filed as GitHub issues once you confirm. |
| [residue-sweep](plugins/residue-sweep) | skill | Removes development residue (history-narrating comments, stale names, dead code, doc drift) without changing behavior. |
| [speaker-prep](plugins/speaker-prep) | skill | Turns a deck or brief into talking points or a timed script, with print-ready PDFs. |
| [visual-inventory](plugins/visual-inventory) | skill | Report pages read at a glance: an items × checks grid on a fixed five-status scale, findings by kind, the top five and per-item detail, rendered from one JSON file into one self-contained HTML page. [Example](plugins/visual-inventory/skills/visual-inventory/assets/example.html). |
| [word-test](plugins/word-test) | skill | Tests what a word, name, label or rule makes a Claude session assume: fresh sessions in safe mode (none of your files loaded) answer one question per candidate, scored against what you wanted, so a name is chosen on evidence, or the fault is shown to lie in the instructions around it. |
| [decision-review](plugins/decision-review) | skill | Questions every decision in force in one project or topic in one pass: each one's recorded reason (or none), a Keep, Change, Drop or Ask recommendation against the topic's newest direction, a page where you rule by exception, and parallel sessions that correct every record your rulings touch. Works with start-task, and with sanbo when it keeps your state files. |
| [design-flow](plugins/design-flow) | skill | Brings you a design choice to decide by eye: 2 or 3 real directions with a lean on a review page (desktop, dark and a real phone view, a timing chart for motion, each limit with its source), your small asks as takes beside the originals, then your pick built and sent for your merge. Words are shown in the places they will live. |
| [app-ux-walkthrough](plugins/app-ux-walkthrough) | skill | Uses an app as the person who depends on it would: about three of their real jobs, on a safe copy with every private detail replaced, on desktop and phone, before reading any code. Brings at most 10 findings about what got in the way, then does the same jobs again after a build. Written from one trial and tried on a second app. |
| [terminal-theme](plugins/terminal-theme) | skill | Tunes macOS Terminal.app for Claude Code by comparison: rounds of up to six live windows, one setting at a time (palette, font, letter height, weight, spacing, cursor, translucency), then applies your pick to your profile and open sessions, and matches Claude Code to it with a custom theme, bell notifications and clean window titles. macOS only. |
| [github-docs](plugins/github-docs) | skill | Teaches a session to read GitHub's own docs exactly before it configures GitHub or answers a feature, permission or plan question: quote the sentence with its URL and date, name where pages disagree, and let the API's answer settle plan gates. |

**Skills you start yourself.** `verify-setup` and `papercut-sweep` run only when you type their command. Claude doesn't start them on its own, so they take up no context in a session that doesn't use them; their plugins' hooks run either way.

**The hooks stay quiet.** Each stops when you turn its plugin off, and does nothing if its script is missing. The gotcha hook speaks only when a command or error matches a line in your gotchas file. The PR hook speaks only to refuse a `gh pr create` whose body lacks a `Verified by:` line.

## What each skill reads from your CLAUDE.md

Your own `CLAUDE.md` is where skills find your specifics. Each skill works without them, using the default shown or asking you, but works best once they're written down.

| Skill | What it reads from your `CLAUDE.md` | Without it |
|---|---|---|
| start-task | Your goals (a task that serves none doesn't start); whether you work in git (if not, every task gets a plain folder); your topics' or projects' home folders, and where other task folders go; where progress records go; where your board lives; any rule for choosing the model and effort; how you launch sessions | Skips the goal check; asks whether a task uses git; task folders at `~/claude-tasks/<task>`; the record in the task folder's `CLAUDE.local.md`; the board line goes to `~/.claude/sanbo/board.md` under the task's project, and is skipped when there is no board there |
| sanbo | Your goals, which every task is held against; where the board lives; your index of topics and each topic's state file, if you keep them; where the progress and parked lists live; a deadline calendar, only if you want deadlines kept as events (you create it once); where your meeting notes are, if you want hisho to read them; where your work log lives, and your rules for it (what it covers, what counts as public, which sources to sweep) in `rules.md` beside it; a launcher for the sessions; which topics keep their decisions in a shared tool; your drafting rules; your verification rules | `~/.claude/sanbo/board.md`, `progress.md` and `parked.md` beside it (set `COS_BOARD`, `COS_PROGRESS` and `COS_PARKED` when your CLAUDE.md names other paths, so the writer and its hook find them), hisho's mail rules in `mail-rules.md` beside it (`COS_MAIL_RULES`), shoki's work log in `work-log.md` beside it (`COS_WORKLOG`; keep it outside `~/.claude` if the weekly run sweeps it), no weekly run installed, no meeting notes read, and no deadline calendar; with no goals, each task is held against its own Why line; with no index of topics, every project you name is a topic, so no task waits for one |
| papercut-sweep | Where the papercut log and gotchas file are; where your repos live and their GitHub owners; what must never reach GitHub; your rules for commit and PR text; any command that records what a session is working on | Asks where the log is |
| manuscript | Where your paper folders live; how your own editing copy is named beside a co-author's; which files are records; where replaced drafts go; where your board is; where documents for you go; your goals | Asks where papers live and how to name your copy; treats decision letters, reviewer reports and submitted files as records; no board line; the sweep report as a Markdown file in the paper's folder |
| human-handoff | Your rules for drafting in your voice; where the handoff tally goes | Tally at `~/.claude/human-handoff/tally.md` |
| visual-inventory | Where report pages go, who opens them, and what must not appear in them | Saves the page in a folder named for its subject |
| word-test | Nothing: it runs its sessions in safe mode precisely so they don't read your files | |
| decision-review | Your projects or topics, each one's home folder and the state file it names (what is true now, and the decisions in force); the goal each serves; any standing rules for judging that kind of work; which topics are private or local-only; where pages for you go; whether you want an independent review before a merge | Asks which folder and file hold the decisions; keeps the page a local file |
| design-flow | Where your brand rules live; where review pages go; where approved copy lives; your list of pages you've judged, yes or no, if you keep one; the phone to show | Asks for brand rules; picks the real pages it looks at itself; serves the page locally; a 440 × 956 phone at 3× |
| app-ux-walkthrough | Which data may be copied, what is confidential and where a copy may live; who the app's people are; where pages for you go | Asks before copying any real data; made-up data if there is none; findings as a local file |
| verify-setup, codebase-audit, residue-sweep | Nothing of yours: they read the repo's own `CLAUDE.md` and README | |
| speaker-prep | Nothing | |
| terminal-theme | Where you log papercuts, if anything costs time | Skips the log |

The gotcha hook reads no `CLAUDE.md`: it finds your gotchas file at `~/.claude/gotchas.md`, or wherever the `GOTCHAS_FILE` setting points.

## Platforms

The plugins are developed and tested on macOS. Some have Linux fallbacks (the PDF builder's Chrome path), but no one has run them all on Linux yet. `terminal-theme` is macOS only. Windows is untested.

## Working on the kit

[`CLAUDE.md`](CLAUDE.md) holds the rules for changing the kit, and [`.claude/skills/pr-checks/SKILL.md`](.claude/skills/pr-checks/SKILL.md) how to check a change before a PR. A release is a git tag `v<version>`, and `git describe --tags` in your checkout shows the nearest one.

Until December 2026 the kit also held an installer, shared `CLAUDE.md` rules, base settings and shell extras. They are in the git history before the change that removed them.

## License

MIT.
