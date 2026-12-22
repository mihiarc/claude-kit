# staff

A thinking partner to talk to, with two helpers that read for it. One of them, `shoki`, also keeps the record of your finished work.

Install it with `/plugin install staff --marketplace mihiarc/claude-kit`, then:

```
claude --agent staff:sanbo
claude --agent staff:shoki
```

- `sanbo` is the session you talk to. It runs in place of Claude Code's usual instructions. It talks a question through with you, and hands a task that can be framed as a `/goal` to a fresh session. It settles the spec with `/task:start`, tells you the model and effort it chose by its own judgement, and once you agree it launches the session in the background with `claude --bg` and tells you the id. `claude attach <id>` opens that session and `claude stop <id>` stops it. When a session it launched is waiting on you, it says so and, on macOS, opens that session in a new Terminal window. Its instructions don't stop it making a change itself; your permission settings do.
- `hisho` reads mail and calendar for `sanbo`. Its tool list names the reading tools of the Gmail and Google Calendar connectors of claude.ai and nothing that sends, drafts or changes. With no connector in the session it says so and reports nothing.
- `shoki` keeps your record of finished work (below). `sanbo` calls it to ask what got finished, and it answers from the record first, then from the sources. It runs on the calling session's model. Its tool list can write, since it keeps the record; when `sanbo` calls it, its instructions, and your permission settings, keep it from changing anything.

`sanbo` can call `hisho` and `shoki` and no other agent. `hisho` is written to be called by `sanbo`, not opened as a session.

## shoki's record

The record has layers. One-line entries in a work log build to a weekly note, weekly notes to a monthly note, monthly to quarterly, quarterly to yearly. All of it stays on your machine.

- **The work log** is a Markdown file you name in your own CLAUDE.md. `scripts/worklog.py` is its only writer: it locks the file, keeps the newest 20 backups beside it, and refuses a malformed entry. `worklog.py --help` gives the entry format.
- **`rules.md`**, beside the log, is yours: what your record covers, what is internal, where your sources are (the folders that hold your clones and your task records), facts a sweep must never reintroduce, and how your notes read. `shoki` reads it before every sweep, and adds to it only what your edits to its notes show.
- **`notes/`**, beside the log: `work-log_monday-note_<date>.md`, `work-log_month_<YYYY-MM>.md`, `work-log_quarter_<YYYY>-Q<n>.md`, `work-log_year_<YYYY>.md`. A week runs Monday to Sunday and belongs to the month, quarter and year that hold its Thursday, the rule ISO 8601 uses for years, so no week is split between two months.
- **There is no confirm step.** Edit a note to correct it. At the next Monday run `shoki` compares the note with the copy it kept and writes what you changed into `rules.md`, so the next sweep doesn't make the same mistake.

### The Monday run

`scripts/monday.sh --log <path to the work log>` runs `shoki` headless for the last whole Monday-to-Sunday week. It reads your Claude Code sessions (each one's prompts and its last words), your task records (`SPEC.md`, `progress.txt`, `CLAUDE.local.md`), your commits, GitHub, and through the claude.ai connectors your mail, calendar, Slack, Notion and Drive. It hands each source to a Sonnet helper, writes the week's draft entries to the log, writes the Monday note and any monthly, quarterly or yearly note the week completes, then opens the note in Typora (or your default app) and posts a notification. The note says which sources it read and which it couldn't. It sends nothing and posts nowhere.

- **What it may run.** `claude -p --agent staff:shoki --model opus --effort high --permission-mode dontAsk` with a fixed list of allowed tools: reading any file; editing only in `notes/`, `.sweep/` and `rules.md`; `worklog.py`'s commands; read-only `gh` commands; and the connectors' reading tools. The job sets `SHOKI_LOG`, and while it is set `worklog.py` refuses any other log and any file outside the log's folder. Anything else is refused, not asked. The run and its Sonnet helpers read untrusted text from mail, chat and documents with the whole machine readable: your settings' deny rules still apply, and allow rules in your own settings still add to the list, so keep broad ones (`git push`, say) out of `~/.claude/settings.json`, or accept that the run could use them. It doesn't write to `shoki`'s memory folder.
- **Sign-in.** The normal claude.ai sign-in reaches the connectors but expires every few weeks. When it has expired, the run falls back to a `claude setup-token` token saved in the keychain as `claude-oauth-token`, which signs in but reaches no connectors: the note then covers sessions, task records and code only, and says so. Run `claude auth login`, then the run again. With neither, it writes no note and the notification tells you to sign in.
- **Its output.** Each run's output is in `~/Library/Logs/shoki/`. The notification says "Written, but …" when the run ended with an error or a rollup it named is missing.
- **A missed Monday.** If the Mac was off all that day, run `monday.sh --log <path> --date <that Monday>` by hand: the date decides the week and the rollups it completes.

### Installing the Monday job (macOS)

Save this as `~/Library/LaunchAgents/<label>.plist`, with your own reverse-DNS label, your home folder's full path and your log's path. The job runs the newest installed copy of `monday.sh` (`(om[1])` picks the newest match), so it keeps working after `claude plugin update staff@claude-kit`. If you installed from another marketplace, change `claude-kit` in the path.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/zsh</string><string>-c</string>
    <string>exec /bin/zsh ~/.claude/plugins/cache/claude-kit/staff/*/scripts/monday.sh(om[1]) "$@"</string>
    <string>monday</string>
    <string>--log</string><string>/FULL/PATH/TO/work-log.md</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>HOME/Library/Logs/shoki/launchd.out</string>
  <key>StandardErrorPath</key><string>HOME/Library/Logs/shoki/launchd.err</string>
</dict>
</plist>
```

```bash
mkdir -p ~/Library/Logs/shoki
plutil -lint ~/Library/LaunchAgents/LABEL.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/LABEL.plist
launchctl kickstart gui/$(id -u)/LABEL   # a run now, to check it
```

If the Mac is asleep at 7:00, the job runs when it wakes. To change the time, edit the plist, then `launchctl bootout gui/$(id -u)/LABEL` and bootstrap it again. To stop the job, boot it out and delete the plist.

## Notes

Each agent keeps notes with Claude Code's agent memory, in its own folder: `~/.claude/agent-memory/staff-sanbo/`, `staff-hisho/` and `staff-shoki/`. The start of each `MEMORY.md` is loaded when that agent starts. `sanbo` saves what you decided and why, and side thoughts you want kept. `shoki` keeps standing facts about your sources, never the work itself. Nothing is shared between the three, and nothing leaves the machine. Turning the plugin off leaves the folders in place.

## Needs

- The `task` plugin, listed under `dependencies`, so it is installed with this one.
- A repo you have opened in Claude Code before, for the background launch. In one you haven't, the launch stops at "Workspace not trusted" and `sanbo` gives you the command.
- For `hisho`: the Gmail and Google Calendar connectors of claude.ai. For `shoki`: `python3`, `git`, `gh` signed in, and for mail, calendar, Slack, Notion and Drive the claude.ai connectors. The Monday job is written for macOS: launchd, the keychain, notifications and `open`.
- Its tests: `python3 -m unittest discover plugins/staff/tests` from the kit's root.

## Set when you start it

An agent file can't set the effort of a session started with `--agent`, so pass it yourself when you want one: `claude --agent staff:sanbo --effort high`. The model is the session's own unless you pass `--model`. The Monday job passes both.
