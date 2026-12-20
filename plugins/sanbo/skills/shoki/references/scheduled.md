# The weekly run

`scripts/weekly.sh` runs the sweep headless once a week, so the review has drafts waiting when
the user opens shoki. It sweeps from the last Friday through today with every source in `log.md`, The sweep, except
any the user's rules file leaves out, on a mid-tier model, merges draft entries into the log, records praise, stamps
`Checked shoki`, and posts a notification with the count. It sends nothing and posts nowhere.

- **Range.** By default from the last Friday to today (a week back on a Friday);
  `weekly.sh FROM TO` sweeps any range. Arguments after `--` go to `claude` as they are: a check
  sets `COS_WORKLOG` to a scratch log in the environment and passes
  `-- --settings '{"env":{"COS_BOARD":"<scratch>/board.md","COS_WORKLOG":"<scratch log>"}}'`,
  so the run writes only the scratch record.
- **Output.** Each run's transcript goes to `~/Library/Logs/shoki/`, and its scratch file to
  `.sweep/` beside the log. A source that failed shows as a `<!-- not swept: … -->` line under its
  week; sweep that gap by hand in a shoki session (`sweep <from> <to>`).
- **The log's path.** The run reads `COS_WORKLOG` from the environment, else from the `env` block
  of `~/.claude/settings.json` (a scheduled job doesn't load it), else beside the board. Keep the
  log outside `~/.claude`: Claude Code asks before a file tool writes in a `.claude` folder, and a
  run with no one to answer can't write its scratch file there, so for a log inside one the
  scratch files go to `~/.local/state/shoki/sweep` instead.
- **What it may run.** Reading, the log's `merge`, `praise`, `results`, `commits`, `sessions` and
  `check`, the `Checked shoki` stamp, `gh` searches and the connectors' read tools, and writing
  only in its scratch folder; never `confirm`, `fix` or `drop`, which wait for the user's words.
  It runs in `dontAsk` mode, so anything else is refused rather than asked about, but allow rules
  in the user's own settings still add to the list: keep broad ones (`git push`, say) out of
  `~/.claude/settings.json` or accept that the run may use them. It reads untrusted text
  (mail, chat, documents), so the list stays this narrow: no general file writes and no `git`
  beyond what `worklog.py commits` runs itself.
- **Sign-in.** The run first tries the normal sign-in, which reaches the claude.ai connectors but
  expires every few weeks. When that fails, it falls back to a long-lived `claude setup-token`
  token saved in the keychain as `claude-oauth-token` (`security
  add-generic-password -U -a "$USER" -s claude-oauth-token -w` asks for it, and replaces an old
  one), which signs in but reaches no connectors: that run sweeps code, finished
  tasks and transcripts only, and the notification says so. Then run `claude auth login`, and
  sweep the week again in a shoki session. Each transcript's first line records `auth=`.
- **Connectors.** The allowed tools in `weekly.sh` name the common claude.ai connectors' read
  tools. Edit the list for the connectors you use.

## Installing it (macOS)

Save this as `~/Library/LaunchAgents/LABEL.plist`, with LABEL your reverse-DNS label (such as
`com.example.shoki-weekly`), HOME your home folder's full path and the script's full path (the
kit's checkout, or the installed skill's folder), then load it:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/zsh</string><string>/FULL/PATH/TO/shoki/scripts/weekly.sh</string></array>
  <key>StartCalendarInterval</key>
  <dict><key>Weekday</key><integer>5</integer><key>Hour</key><integer>15</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>HOME/Library/Logs/shoki/launchd.out</string>
  <key>StandardErrorPath</key><string>HOME/Library/Logs/shoki/launchd.err</string>
</dict>
</plist>
```

```bash
plutil -lint ~/Library/LaunchAgents/LABEL.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/LABEL.plist
```

If the Mac is asleep at the hour, the job runs on wake. To change the time, edit
`StartCalendarInterval`, then `launchctl bootout gui/$(id -u)/LABEL` and bootstrap it again. On
Linux, a crontab line does the same: `0 15 * * 5 /usr/bin/zsh /FULL/PATH/TO/weekly.sh`.

Installing, moving or removing the job changes the user's own machine: do it only on their word.
