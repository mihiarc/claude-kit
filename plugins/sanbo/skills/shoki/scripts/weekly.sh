#!/bin/zsh
# shoki's weekly sweep: read last Friday through today into draft work-log entries.
# Usage: weekly.sh [FROM TO] [-- <claude args>]   (dates YYYY-MM-DD; default: last Friday to today)
# Arguments after the first `--` go to `claude` as they are: a check sets COS_WORKLOG (and the other
# COS_* paths) in the environment AND passes `--settings` with a scratch record and `--plugin-dir`
# with a checkout, so the run never touches the real log or board.
# Run it from a scheduler (launchd on a Mac, cron elsewhere); the shoki skill's references say how.
# It runs headless: `claude -p` with a fixed list of allowed tools, so nothing is asked and nothing
# outside the list runs.
set -u
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# This skill's scripts, found from this file's own location (symlinks followed).
SELF="${0:A}"
SCRIPTS="$(cd -P "$(dirname "$SELF")" && pwd -P)"
WORKLOG_PY="$SCRIPTS/worklog.py"
PROJECTS_PY="$SCRIPTS/../../sanbo/scripts/projects.py"
PROJECTS_PY="$(cd -P "$(dirname "$PROJECTS_PY")" 2>/dev/null && pwd -P)/projects.py"
# The skill's folder as the user's install names it (a symlink such as ~/.claude/skills/shoki is
# not followed): the session types its commands from this spelling, so its rules must allow it too.
UNRESOLVED="${0:a:h:h}"

# The log's path. launchd does not load the user's shell or ~/.claude/settings.json env, so read
# COS_WORKLOG, else COS_BOARD, from that file here.
setting() {
  python3 -I -c '
import json, os, sys
try:
    env = json.load(open(os.path.expanduser("~/.claude/settings.json"))).get("env", {})
except Exception:
    env = {}
print(env.get(sys.argv[1], ""))' "$1" 2>/dev/null
}
LOG="${COS_WORKLOG:-}"
[[ -z $LOG ]] && LOG="$(setting COS_WORKLOG)"
if [[ -z $LOG ]]; then
  BOARD="${COS_BOARD:-}"
  [[ -z $BOARD ]] && BOARD="$(setting COS_BOARD)"
  if [[ -n $BOARD ]]; then LOG="${BOARD:h}/work-log.md"; else LOG="$HOME/.claude/sanbo/work-log.md"; fi
fi
LOG="${LOG/#\~/$HOME}"
export COS_WORKLOG="$LOG"
DIR="${LOG:h}"
SCRATCH="$DIR/.sweep"
# A headless run can't write under a .claude folder, so a log kept there sweeps into the state folder.
if [[ "/$DIR/" == */.claude/* ]]; then SCRATCH="${XDG_STATE_HOME:-$HOME/.local/state}/shoki/sweep"; fi
LOGDIR="$HOME/Library/Logs/shoki"
mkdir -p "$LOGDIR" "$SCRATCH"

EXTRA=()
i=${@[(ie)--]}   # the first `--`; $#+1 when there is none
if (( i <= $# )); then
  EXTRA=("${@[$(( i + 1 )),-1]}")
  set -- "${@[1,$(( i - 1 ))]}"
fi
if [[ $# -ge 2 ]]; then FROM=$1; TO=$2
else
  # today, and the last Friday (a week back when today is a Friday)
  read -r FROM TO <<<"$(python3 -I -c '
import datetime as dt
t = dt.date.today()
print(t - dt.timedelta(days=(t.weekday() - 4) % 7 or 7), t)')"
fi
OUT="$LOGDIR/$(date +%F_%H%M)_${FROM}_${TO}.log"

# Auth. The normal sign-in reaches the claude.ai connectors (calendar, Slack, mail, Notion, Drive)
# but expires every few weeks. A `claude setup-token` token, saved in the keychain as
# `claude-oauth-token`, keeps signing in but reaches no connectors. So: use the normal sign-in
# while it works; fall back to the token for a code-only sweep.
AUTH=normal
if ! env -u CLAUDE_CODE_OAUTH_TOKEN claude -p "Reply with the single word OK." --model haiku 2>/dev/null | grep -q OK; then
  if command -v security >/dev/null 2>&1 && security find-generic-password -s claude-oauth-token >/dev/null 2>&1; then
    export CLAUDE_CODE_OAUTH_TOKEN="$(security find-generic-password -s claude-oauth-token -w)"
    AUTH=token
  else
    AUTH=none
  fi
fi

# What the sweep may run (the skill's own folder is allowed under its install spelling too). Edit the connector names to match the ones you have connected: a tool
# named here that you lack is ignored, and a source you want swept must be listed.
TOOLS=(
  ToolSearch Skill Read Glob Grep
  "Edit(/$SCRATCH/**)"   # `//` marks an absolute path in a permission rule; Edit's rule covers Write
  "Bash(python3 -I $PROJECTS_PY write --as shoki check *)"
  "Bash(gh search *)" "Bash(gh release list *)" "Bash(gh pr list *)"
  mcp__claude_ai_Google_Calendar__list_events mcp__claude_ai_Google_Calendar__search_events
  mcp__claude_ai_Slack__slack_search_public_and_private mcp__claude_ai_Slack__slack_search_users
  mcp__claude_ai_Slack__slack_read_thread
  mcp__claude_ai_Gmail__search_threads mcp__claude_ai_Gmail__get_thread
  mcp__claude_ai_Notion__notion-search mcp__claude_ai_Notion__notion-fetch
  mcp__claude_ai_Google_Drive__search_files mcp__claude_ai_Google_Drive__get_file_metadata
)

# worklog.py: one rule per subcommand the unattended run may use. confirm, fix, drop, review and
# view are the user's (the weekly review), so they are never listed here.
for SUB in merge praise results commits sessions check; do
  TOOLS+=("Bash(python3 -I $WORKLOG_PY $SUB *)" "Bash(python3 $WORKLOG_PY $SUB *)")
done
if [[ $UNRESOLVED != ${SCRIPTS:h} ]]; then
  for SUB in merge praise results commits sessions check; do
    TOOLS+=("Bash(python3 -I $UNRESOLVED/scripts/worklog.py $SUB *)")
  done
  TOOLS+=("Bash(python3 -I $UNRESOLVED/../sanbo/scripts/projects.py write --as shoki check *)")
fi

PROMPT="Use the shoki skill. This is the unattended weekly sweep for $FROM to $TO (references/log.md, The sweep): query every source in references/log.md, The sweep, except any the user's rules file leaves out. Write the scratch file to $SCRATCH/${FROM}_${TO}.md, merge it with worklog.py, record praise with worklog.py praise, run worklog.py check --from $FROM --to $TO and fix what it names in the scratch file and merge again; never use confirm, fix or drop, then stamp Checked shoki. Run the scripts with exactly these commands and no other spelling of the paths: python3 -I $WORKLOG_PY <command> ... and python3 -I $PROJECTS_PY write --as shoki check \"<sources>\". Send nothing and post nothing. If a source fails, say so in a <!-- not swept: … --> line under that week's heading and go on. End with one line: 'SWEEP-RESULT: <n> entries added for <weeks>; not swept: <sources or none>'."

cd "$DIR"
{
  echo "== shoki sweep $(date '+%F %T') range $FROM..$TO auth=$AUTH"
  claude -p "$PROMPT" --model sonnet --allowedTools "${TOOLS[@]}" --permission-mode dontAsk "${EXTRA[@]}" </dev/null
  echo "== exit $? at $(date '+%T')"
} >"$OUT" 2>&1

RESULT=$(grep -o 'SWEEP-RESULT:.*' "$OUT" | tail -1)
SUB="Drafts ready: open shoki for the weekly review"
if [[ $AUTH != normal ]]; then
  SUB="Code only. Run: claude auth login, then rerun weekly.sh $FROM $TO"
fi
MSG=${RESULT:-run finished; see $OUT}
if command -v osascript >/dev/null 2>&1; then
  osascript -e "display notification \"${MSG//\"/'}\" with title \"Work log\" subtitle \"${SUB}\"" >/dev/null 2>&1
fi
exit 0
