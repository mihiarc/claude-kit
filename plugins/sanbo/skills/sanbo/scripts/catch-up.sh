#!/bin/sh
# sanbo's scheduled catch-up: an unattended `claude -p` run that reads the record and the user's
# own words since the last catch-up and rewrites the catch-up note beside the board. It writes
# nothing else (references/catch-up.md).
#
#   catch-up.sh                 run the catch-up now
#   catch-up.sh install HH:MM   run it every day at HH:MM (macOS launchd; prints a crontab line elsewhere)
#   catch-up.sh uninstall       stop the daily run
#
# COS_BOARD names the board (default ~/.claude/sanbo/board.md) and COS_CATCHUP the note (default
# catch-up.md beside the board). `install` records them, and COS_PROGRESS, COS_PARKED, COS_RISK_WINDOW and
# COS_TRANSCRIPTS when set, in the job, so the run finds them.
#
# The run reads untrusted text (transcripts, records), so it is confined: it loads no settings
# file and no MCP server, only this plugin (from this script's own checkout, so the skill and the
# script are one version), and may use only the tools named below, in dontAsk mode, so anything
# else is refused, not asked. Since that skips the user's CLAUDE.md, the prompt has it read it.
# SANBO_CATCHUP_MODEL picks the model; with none, the CLI's default model runs it.
# SANBO_CATCHUP_ARGS adds arguments to the claude call, for a check (e.g. --output-format json).
set -u
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:${PATH:-}"
# Physical paths: the skill folder is often reached through a link (~/.claude/skills/sanbo), and
# the plugin is three folders above the script in the checkout, not above the link.
HERE=$(cd -P "$(dirname "$0")" && pwd)
PLUGIN=$(cd -P "$HERE/../../.." && pwd)
SELF="$HERE/catch-up.sh"
BOARD=${COS_BOARD:-${COS_PROJECTS:-$HOME/.claude/sanbo/board.md}}
case "$BOARD" in "~/"*) BOARD="$HOME/${BOARD#"~/"}" ;; esac
DIR=$(dirname "$BOARD")
NOTE=${COS_CATCHUP:-$DIR/catch-up.md}
case "$NOTE" in "~/"*) NOTE="$HOME/${NOTE#"~/"}" ;; esac
xml() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
LABEL=sanbo.catch-up
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$DIR/.catch-up.log"

case "${1:-run}" in
install)
  hm=${2:-}
  case "$hm" in
    [0-9]:[0-5][0-9]|[01][0-9]:[0-5][0-9]|2[0-3]:[0-5][0-9]) ;;
    *) echo "usage: catch-up.sh install HH:MM (24-hour, local time)" >&2; exit 2 ;;
  esac
  h=$(echo "$hm" | cut -d: -f1 | sed 's/^0\([0-9]\)$/\1/')
  m=$(echo "$hm" | cut -d: -f2 | sed 's/^0\([0-9]\)$/\1/')
  if [ "$(uname)" != Darwin ]; then
    echo "Not macOS: add this line with 'crontab -e':"
    envs=""
    for v in COS_BOARD COS_CATCHUP COS_PROGRESS COS_PARKED COS_TRANSCRIPTS COS_RISK_WINDOW SELF; do
      case $v in COS_BOARD) val=$BOARD ;; COS_CATCHUP) val=$NOTE ;; *) eval "val=\${$v:-}" ;; esac
      case "$val" in *"'"*|*%*) echo "$val holds ' or %, which a crontab line can't carry: move it, or write the line by hand." >&2; exit 2 ;; esac
      [ -n "$val" ] && [ $v != SELF ] && envs="$envs$v='$val' "
    done
    echo "$m $h * * * $envs/bin/sh '$SELF' run"
    exit 0
  fi
  mkdir -p "$(dirname "$PLIST")"
  cat >"$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/sh</string><string>$(xml "$SELF")</string><string>run</string></array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>COS_BOARD</key><string>$(xml "$BOARD")</string>
    <key>COS_CATCHUP</key><string>$(xml "$NOTE")</string>
$(for v in COS_PROGRESS COS_PARKED COS_TRANSCRIPTS COS_RISK_WINDOW; do
    eval "val=\${$v:-}"
    [ -n "$val" ] && printf '    <key>%s</key><string>%s</string>\n' "$v" "$(xml "$val")"
  done)
  </dict>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>$h</integer><key>Minute</key><integer>$m</integer></dict>
  <key>StandardOutPath</key><string>$(xml "$LOG")</string>
  <key>StandardErrorPath</key><string>$(xml "$LOG")</string>
</dict>
</plist>
EOF
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
  launchctl bootstrap "gui/$(id -u)" "$PLIST" || exit 1
  echo "Installed $LABEL: every day at $hm, writing $NOTE. Check: launchctl print gui/$(id -u)/$LABEL"
  ;;
uninstall)
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
  rm -f "$PLIST"
  echo "Removed $LABEL."
  ;;
run)
  cd "$DIR" || { echo "no board folder: $DIR" >&2; exit 1; }
  [ -f "$PLUGIN/.claude-plugin/plugin.json" ] || { echo "== no plugin at $PLUGIN (the script must sit in the kit's plugins/sanbo/skills/sanbo/scripts)"; exit 1; }
  export COS_BOARD="$BOARD" COS_CATCHUP="$NOTE"
  PROMPT="Use the sanbo:sanbo skill. This is the unattended catch-up run (references/catch-up.md, The run). This run loads no CLAUDE.md: first read the user's, $HOME/.claude/CLAUDE.md, and the files it imports (lines starting with @). Write the catch-up note to $NOTE and nothing else. End with one line: CATCHUP-RESULT: <n> topics moved, <n> ideas."
  ABS=$(echo "$NOTE" | sed 's#^/#//#')  # an Edit rule covers every file-writing tool
  # Only the skill's own script, by its full path, quoted or not; the run reads untrusted text
  # (transcripts, records), so nothing wider is allowed.
  set -- -p "$PROMPT" --permission-mode dontAsk --setting-sources "" --strict-mcp-config \
    --plugin-dir "$PLUGIN" --tools Read,Grep,Glob,Bash,Edit,Write,Skill \
    --allowedTools Read Grep Glob Skill "Edit($ABS)"
  for dir in "$HERE" "$(cd "$HERE" && pwd -P)"; do
    for cmd in gather record --no-sessions; do
      set -- "$@" "Bash(python3 -I $dir/projects.py $cmd*)" "Bash(python3 -I \"$dir/projects.py\" $cmd*)"
    done
  done
  [ -n "${SANBO_CATCHUP_MODEL:-}" ] && set -- "$@" --model "$SANBO_CATCHUP_MODEL"
  # shellcheck disable=SC2086
  [ -n "${SANBO_CATCHUP_ARGS:-}" ] && set -- "$@" $SANBO_CATCHUP_ARGS
  echo "== catch-up $(date '+%Y-%m-%d %H:%M') board=$BOARD"
  MARK="$DIR/.catch-up.started"
  : >"$MARK"
  claude "$@" </dev/null
  rc=$?
  if [ $rc -ne 0 ]; then
    # An expired CLI sign-in: retry with a long-lived token saved in the keychain, if there is one.
    TOKEN=$(security find-generic-password -s claude-oauth-token -w 2>/dev/null || true)
    if [ -n "$TOKEN" ]; then
      echo "== retrying with the saved token"
      CLAUDE_CODE_OAUTH_TOKEN=$TOKEN claude "$@" </dev/null
      rc=$?
    else
      echo "== the run failed and no saved token (claude-oauth-token) is in the keychain; sign in with 'claude auth login'"
    fi
  fi
  # claude exits 0 even when a refused tool left the note unwritten: check the note itself.
  if [ $rc -eq 0 ] && ! { [ "$NOTE" -nt "$MARK" ] && head -1 "$NOTE" | grep -q '^Caught up: '; }; then
    echo "== the run ended without writing a new note (a refused tool? see the output above)"
    rc=1
  fi
  rm -f "$MARK"
  echo "== exit $rc at $(date '+%H:%M')"
  exit $rc
  ;;
*)
  echo "usage: catch-up.sh [run | install HH:MM | uninstall]" >&2; exit 2 ;;
esac
