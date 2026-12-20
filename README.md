# claude-kit

claude-kit keeps your [Claude Code](https://code.claude.com) setup current and makes it shareable. Claude Code, claude.ai and the Claude platform change quickly, and so do the best ways to use them, so a setup kept by hand falls behind and stays on one computer. The kit writes the setup down as files: shared working rules and cautious default settings, which one installer applies to `~/.claude`, and plugins, which Claude Code loads from the kit itself. To stay current, you pull the kit and rerun the installer. To share it, the general part is this public kit, which anyone can install, and your own rules and settings live in a personal layer that the setup never changes without your approval and that you can keep in a private repo and carry to another computer. Every feature the kit ships must add value beyond what Claude Code does out of the box.

Claude Code is the version of Claude that works with the files on your computer. The kit gives Claude a short set of working rules, cautious default settings, and skills for starting tasks, keeping one coordinating session (sanbo), checking changes before they ship, and logging what slows you down. It works whether or not you keep your work in git, and you can set it up without opening a terminal.

## Getting started

There are two ways in. Both write the same files, so you can start on one and switch to the other later.

| | Guided | Terminal |
|---|---|---|
| **For** | Anyone, including people who have never opened a terminal | People comfortable with a shell and git |
| **How it goes** | You answer a few questions inside Claude Code; it shows you what it would write, and writes only when you say yes | You clone the kit and run `install.sh` |
| **You need** | Claude Code. On a Mac, the setup helps you get Apple's free developer tools, which it needs; on Linux, `python3` and, for the desktop app, `git` | Claude Code, `git` and `python3` |

### The guided route

1. **Get Claude Code.** If you don't use a terminal, get the desktop app: the [quickstart](https://code.claude.com/docs/en/quickstart) has the download and says which Claude plans include Claude Code. Open the app and sign in with your Claude account. Claude Code is in the app's **Code** tab.
2. **Add the kit.** In the Code tab, start a new session (a session is one conversation; earlier ones stay listed in the app), then type each line below into the message box exactly as shown, starting with the `/`, and press Return after each:

   ```
   /plugin marketplace add mihiarc/claude-kit
   /plugin install kit-setup@claude-kit
   ```

   The first line tells Claude Code where the kit is; the second installs its setup skill (a skill is a set of instructions Claude follows for one kind of job). Claude Code replies to each line. If it answers the `/plugin` lines as ordinary chat instead of acting on them, this route won't work in your version of the app; ask someone comfortable with a terminal to help with the terminal route below.
3. **Start a new session and ask for the setup.** Claude Code picks up a newly installed skill in a new session. Start one, then type `set up the kit` and press Return. (The skill's command, `/kit-setup:kit-setup`, does the same; a plugin's commands are named `<plugin>:<skill>`, which is why the name appears twice.)

   If a window appears asking to install Apple's command line developer tools, click Install and wait for it to finish. The setup needs `python3`, which comes with those tools, and it tells you when to carry on.
4. **Answer the questions.** It asks, one at a time, what you use Claude for, whether you keep your work in git (if you don't, each task gets a plain folder), where documents for you should go, what must stay private, and how you like drafts written. Each question has a suggested answer, and any of them can be skipped and answered later. Last, it offers the extras one at a time, each optional: a status line (a line under the message box showing the session's name, how full its memory is, and how much of your usage limits is left) and session names.
5. **Read the preview, then say yes.** It shows your new `CLAUDE.md` (the file of your own rules and details that Claude reads every session), the settings in plain words, and every file it would create or replace. Nothing is written until you say yes; if you say stop, nothing has changed.
6. **Start a new session** so Claude reads your new files. The setup ends with a short tour: what each plugin you now have does, with a request to try. Ask "what can the kit do?" or "how do I use start-task?" any time later for the tour again; it changes nothing.

Run the setup again any time to change an answer, or edit your own `CLAUDE.md` (`~/.claude/me/CLAUDE.md`) directly. That's the whole guided route; the rest of this page is reference.

In the desktop app, the setup may ask to download its own copy of the kit. That is expected: it can't reach the copy from step 2 from inside the app, so it downloads one with git and runs git for you. On a Mac, git comes with the same developer tools as `python3`; on Linux, install `git` first if you don't have it.

### The terminal route

1. **Clone the kit** to a folder whose path has no spaces:

   ```sh
   git clone https://github.com/mihiarc/claude-kit ~/src/claude-kit
   ```

2. **Preview, then install:**

   ```sh
   ~/src/claude-kit/install.sh --dry-run   # say what would change, and change nothing
   ~/src/claude-kit/install.sh
   ```

   With no profile, the first run uses the defaults: your own folder at `~/.claude/me`, the start-task, sanbo, verify-setup, papercuts and setup-check plugins, and your login shell (zsh or bash). It leaves two files there for you to edit:
   - **`~/.claude/me/CLAUDE.md`**, from [`starter/personal.md.template`](starter/personal.md.template): replace each `<placeholder>`, delete the sections you don't use, and delete the HTML comments when you're done. If you already had a `~/.claude/CLAUDE.md` of your own, your rules are moved here instead.
   - **`~/.claude/me/profile`**, every setting commented out at its default. Uncomment a line to change it: `plugins` (names, or `all`), `shell`, `gotchas`, `papercuts` (your papercut log, created on the next run; name the same path in your `CLAUDE.md`), and `repos` with `repos_dir` (a file listing one `owner/repo` per line, cloned into that folder). [`installer/README.md`](installer/README.md) describes each one.

3. **Run `install.sh` again** after editing. It applies what you changed and leaves everything else as it is, so it is safe to rerun any time. Then open a new terminal (from now on, `claude` names each session after its repo or folder) and start a new Claude Code session.

Options: `--profile <path>` uses a profile kept elsewhere, `--skip-repos` skips cloning the profile's repos, and `--help` lists them.

**Changing settings.** The installer rebuilds `~/.claude/settings.json` on every run, so put your own settings in `~/.claude/me/settings.overrides.json`, which is merged over the kit's defaults. The kit's plugins are the exception: turn one on or off with `/plugin`, and later runs keep your choice. Any other setting Claude Code wrote into `settings.json` itself (from `/config`, or a `/plugin install` from another marketplace) is listed by the run so you can move it into your overrides. The merge rules are in [`installer/README.md`](installer/README.md#settings-overrides).

### Switching routes, rerunning, a second computer

- **Guided to terminal.** Clone the kit and run the clone's `install.sh`; it reads the profile the guided setup left in `~/.claude/me`. If that profile has a live `kit =` line naming another copy of the kit, the installer stops and says so: change the line to the clone's path and run it again.
- **Terminal to guided.** Install kit-setup with `/plugin` as in the guided route and run it. It starts from your existing files and asks only what you want to change.
- **A second computer.** Keep `~/.claude/me` in a private git repo (the guided setup offers to make one). On the other computer, clone it to `~/.claude/me` and install the kit; the installer finds your profile there.

## What the setup writes

Whichever route you take, you get the same files, most of them in `~/.claude`, the folder Claude Code reads at the start of every session. The kit and your personal layer are the two sources; the installer reads your profile and builds `~/.claude` from both:

```mermaid
flowchart LR
  subgraph kit["claude-kit (this repo)"]
    core["starter/core.md<br/>shared rules"]
    base["starter/settings.json<br/>safe defaults and hooks"]
    plugins["plugins/*<br/>skills and hooks"]
    gstart["starter/gotchas.md<br/>empty starter"]
  end
  subgraph me["Your personal layer<br/>(~/.claude/me, or a private repo)"]
    prof["profile<br/>installer choices"]
    mine["CLAUDE.md<br/>your own rules"]
    over["settings.overrides.json<br/>your settings"]
  end
  inst(["install.sh"])
  prof -- read by --> inst
  subgraph home["~/.claude"]
    cm["CLAUDE.md<br/>two imports"]
    st["settings.json<br/>rebuilt every run"]
    got["gotchas file<br/>created once"]
  end
  inst -- writes --> cm
  inst -- rebuilds --> st
  base -- merged --> st
  over -- merged over the base --> st
  plugins -. "loaded in place, when settings.json turns them on" .-> cc(["Claude Code"])
  st -. "read at session start" .-> cc
  gstart -- copied if missing --> got
  cm -. "imports 1st" .-> core
  cm -. "imports 2nd" .-> mine
```

- **`~/.claude/CLAUDE.md`**: two import lines that load the kit's shared rules (`starter/core.md`) and then your own.
- **Your own `CLAUDE.md`**, in a folder of your own (`~/.claude/me` by default), where you write who you are, where your files live, what stays private and how you write. Several skills read it (see [What each skill reads from your CLAUDE.md](#what-each-skill-reads-from-your-claudemd)). The folder also holds your `profile` (the installer's choices) and, if you have one, `settings.overrides.json`. `install.sh` never overwrites them (it creates your `CLAUDE.md` and profile only when they're missing); the guided setup replaces them only with the version you approved in its preview, backing up the old one first. You can keep this folder in a private repo to use it on a second computer.
- **`~/.claude/settings.json`**, built from the kit's [safe defaults](#safe-defaults) plus any changes you ask for.
- **The kit's plugins**, turned on in `settings.json`, which also names the kit's folder as their marketplace. Claude Code loads each plugin, with its skills and hooks, straight from that folder, so an update to the kit reaches the next session. (When the guided route installs from the copy that `/plugin marketplace add` made, Claude Code loads its own copies instead: type `/reload-plugins` once after the setup, and after a kit update choose **Update marketplace** on the **Marketplaces** tab of `/plugin`.) `/plugin` lists them and turns each on or off. A skill's full name is `/<plugin>:<skill>`, and its plain name (`/start-task`) works too, unless another command has it.
- **`~/.claude/gotchas.md`**, an empty file for settled answers to tooling problems, and your papercut log if you name one. Neither is ever overwritten.
- **Outside `~/.claude`:** one line in `~/.zshrc` or `~/.bashrc` (unless you choose no shell) that loads the session names and `kit-secret`, and four entries in git's global ignore file (`CLAUDE.local.md`, `**/.claude/settings.local.json`, `.playwright-mcp/` and `.claude/worktrees/`) so per-person files never get committed.

Any file that is replaced is first moved aside as `<file>.bak-<timestamp>`, so nothing you had is lost.

## Safe defaults

The kit's base settings ([`starter/settings.json`](starter/settings.json)) start cautious, and you loosen them only on purpose:

- **Nothing is pre-approved.** There are no allow rules, so Claude asks before `git push` and `gh pr merge` as it would without the kit.
- **Outbound actions ask first.** Pushes that force or delete, and connected tools that send, share, forward or trash, always ask, even if you add allow rules later.
- **No model, effort or permission mode is set**, so Claude Code's own defaults apply until you choose.
- **The hooks stay quiet.** Each comes with its plugin and stops when you turn that plugin off. The gotcha hook says something only when a command or error matches a line in your gotchas file, which starts empty. It does nothing if its script is missing. The PR hook speaks only to refuse a `gh pr create` whose body lacks a `Verified by:` line.

## Platforms

The kit is developed and tested on macOS. The installer's tests also run its bash setup, and the plugins have Linux fallbacks (the PDF builder's Chrome path), but no one has run the whole kit on Linux yet. `kit-secret` uses the macOS keychain, or `secret-tool` on Linux. Windows is untested.

## Plugins

| Plugin | Kind | What it does |
|---|---|---|
| [kit-setup](plugins/kit-setup) | skill | Guided setup of the kit from inside Claude Code, no terminal needed: interviews you, shows the `CLAUDE.md` and settings it would write, writes them only on your yes through the kit's installer, backs up what it replaces, and offers the extras. |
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

The installer turns on start-task, sanbo, verify-setup, papercuts and setup-check by default; set `plugins = all`, or name the ones you want, in your profile (kit-setup asks).

**Just one plugin, without the setup.** Any plugin can also be installed on its own with `/plugin install <name>@claude-kit` after adding the marketplace. Installed that way, it doesn't get the kit's shared rules, and the skills below that read your `CLAUDE.md` will ask you for what it would have told them. If you later run the setup, it keeps the plugin on.

**Skills you start yourself.** `verify-setup`, `setup-check` and `papercut-sweep` run only when you type their command. Claude doesn't start them on its own, so they take up no context in a session that doesn't use them; their plugins' hooks run either way.

## What each skill reads from your CLAUDE.md

Your own `CLAUDE.md` is where skills find your specifics. Each skill works without them, using the default shown or asking you, but works best once they're written down. The kit's shared rules ([`starter/core.md`](starter/core.md)) also read it for where your papercut log and gotchas file are, where documents for you go, and how you launch sessions. The section names below are those of [`starter/personal.md.template`](starter/personal.md.template).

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
| kit-setup | Writes your `CLAUDE.md`; on a rerun it starts from the one you have | |

The gotcha hook reads no `CLAUDE.md`: it finds your gotchas file at `~/.claude/gotchas.md`, or wherever the `GOTCHAS_FILE` setting points.

## Extras

The installer and kit-setup set these up when you choose them. Without either, set them up by hand as below.

- **[Status line](extras/statusline/statusline.sh)** shows the session name, folder, branch, model and effort, plus context use as Claude Code reports it and the 5-hour and 7-day rate limits with a projection to reset. It needs `jq`. The kit's base settings turn it on; to set it by hand, point your `~/.claude/settings.json` at it:

  ```json
  "statusLine": {"type": "command", "command": "/path/to/claude-kit/extras/statusline/statusline.sh", "refreshInterval": 30}
  ```

- **Session names** ([zsh](extras/zsh/claude-names.zsh), [bash](extras/bash/claude-names.bash)) start every interactive `claude` in a terminal with a stable `--name`: the repo name in a main checkout, `<repo>--<task>` in a worktree, and the folder name elsewhere. Sessions use these names as messaging addresses. The installer's line in `~/.zshrc` or `~/.bashrc` loads it, along with `kit-secret`.

- **[kit-secret](extras/secrets/README.md)** sets secrets without anyone pasting them into a chat: from a hidden prompt, or a generator, into the macOS keychain or `secret-tool`, and from there through a pipe to `gh secret set`.

## Working on the kit

[`CLAUDE.md`](CLAUDE.md) holds the rules for changing the kit, and [`.claude/skills/pr-checks/SKILL.md`](.claude/skills/pr-checks/SKILL.md) how to check a change before a PR. The installer's own tests run with `python3 -m unittest discover installer/tests`. The kit's plugins carry no version number, so an install follows merged commits; a release is a git tag `v<version>`, and `git describe --tags` in your checkout shows the nearest one.

## License

MIT.
