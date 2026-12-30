#!/bin/zsh
# shoki's Monday run: sweep last week into the work log, write the Monday note and any rollup the
# week completes, then open the note.
#
# Usage: monday.sh --log PATH [--date YYYY-MM-DD | --rollup month:YYYY-MM|quarter:YYYY-Qn|year:YYYY]
#                  [--no-open] [-- <claude args>]
#   --log      the work log; rules.md, notes/ and .sweep/ are beside it
#   --date     the day of the run (default today); the week swept is the last whole Monday-to-Sunday
#              week before it
#   --rollup   write that one monthly, quarterly or yearly note instead, as a backfill
#   --no-open  don't open the note or post a notification
#   after --   arguments for `claude` as they are, such as --plugin-dir <checkout> for a check
#
# A scheduler runs it (launchd on a Mac; the work-log plugin's README says how). It runs `claude -p`
# with a fixed list of allowed tools in dontAsk mode, so nothing is asked and nothing else runs.
# Each run's output goes to ~/Library/Logs/shoki/.
set -u
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

SCRIPTS="${0:A:h}"
WORKLOG_PY="$SCRIPTS/worklog.py"

LOG="" DATE="" ROLLUP="" OPEN=1
EXTRA=()
while (( $# )); do
  case $1 in
    --log) LOG=$2; shift 2 ;;
    --date) DATE=$2; shift 2 ;;
    --rollup) ROLLUP=$2; shift 2 ;;
    --no-open) OPEN=0; shift ;;
    --) shift; EXTRA=("$@"); break ;;
    *) print -u2 "monday.sh: unknown argument $1"; exit 2 ;;
  esac
done
if [[ -z $LOG ]]; then print -u2 "monday.sh: give --log PATH"; exit 2; fi
LOG="${LOG/#\~/$HOME}"
LOG="${LOG:A}"
DIR="${LOG:h}"
DATE="${DATE:-$(date +%F)}"
# worklog.py refuses any other log, and any file outside the log's folder, while this is set.
export SHOKI_LOG="$LOG"
LOGDIR="$HOME/Library/Logs/shoki"
mkdir -p "$LOGDIR" "$DIR/.sweep" "$DIR/notes"
OUT="$LOGDIR/$(date +%F_%H%M%S)_run-${${ROLLUP//:/-}:-$DATE}.log"

notify() {  # title, message
  (( OPEN )) && command -v osascript >/dev/null 2>&1 &&
    osascript -e "display notification \"${2//\"/'}\" with title \"$1\"" >/dev/null 2>&1
}

# Sign-in. The normal claude.ai sign-in reaches the connectors (mail, calendar, Slack, Notion,
# Drive) but expires every few weeks. A `claude setup-token` token saved in the keychain as
# `claude-oauth-token` keeps signing in but reaches no connectors, so with it the note covers code,
# task records and sessions only, and says so.
AUTH=normal
if ! env -u CLAUDE_CODE_OAUTH_TOKEN claude -p "Reply with the single word OK." --model haiku </dev/null 2>/dev/null | grep -qxE '[[:space:]]*OK\.?[[:space:]]*'; then
  if security find-generic-password -s claude-oauth-token >/dev/null 2>&1; then
    export CLAUDE_CODE_OAUTH_TOKEN="$(security find-generic-password -s claude-oauth-token -w)"
    AUTH=token
  else
    print "== no sign-in: run claude auth login" >"$OUT"
    notify "Monday note" "Not written: sign in with claude auth login, then run monday.sh again"
    exit 1
  fi
fi

# What the run may use. Read is open; writes go only to the notes, the scratch folder and rules.md;
# the shell runs only the script's commands and read-only gh commands.
TOOLS=(
  Read Glob Grep ToolSearch Agent
  "Edit(/$DIR/notes/**)" "Edit(/$DIR/.sweep/**)" "Edit(/$DIR/rules.md)"   # an Edit rule covers Write
  "Bash(gh search *)" "Bash(gh pr view *)" "Bash(gh pr list *)" "Bash(gh issue view *)"
  "Bash(gh release list *)"
  mcp__claude_ai_Gmail__search_threads mcp__claude_ai_Gmail__get_thread
  mcp__claude_ai_Google_Calendar__list_events mcp__claude_ai_Google_Calendar__search_events
  mcp__claude_ai_Google_Calendar__get_event
  mcp__claude_ai_Slack__slack_search_public_and_private mcp__claude_ai_Slack__slack_read_thread
  mcp__claude_ai_Slack__slack_search_users
  mcp__claude_ai_Notion__notion-search mcp__claude_ai_Notion__notion-fetch
  mcp__claude_ai_Google_Drive__search_files mcp__claude_ai_Google_Drive__get_file_metadata
  mcp__claude_ai_Google_Drive__read_file_content
)
for SUB in plan merge keep praise check entries public commits sessions records dated; do
  TOOLS+=("Bash(python3 -I $WORKLOG_PY $SUB *)")
done
TOOLS+=("Bash(python3 -I $WORKLOG_PY --help)")

SIGNIN="Sign-in: $AUTH$([[ $AUTH == token ]] && print -n ' (no connectors: mail, calendar, Slack, Notion and Drive are not read)')."
if [[ -n $ROLLUP ]]; then
  if [[ ! $ROLLUP =~ '^(month:[0-9]{4}-[0-9]{2}|quarter:[0-9]{4}-Q[1-4]|year:[0-9]{4})$' ]]; then
    print -u2 "monday.sh: --rollup is month:YYYY-MM, quarter:YYYY-Qn or year:YYYY"; exit 2
  fi
  PROMPT="shoki: unattended Monday run, a rollup on request. Work log: $LOG. Scratch folder: $DIR/.sweep. $SIGNIN Write the ${ROLLUP%%:*} note for ${ROLLUP#*:} (worklog.py plan --${ROLLUP%%:*} ${ROLLUP#*:}), from the layer below it and the log, as your Rollups section says. Sweep nothing. End with the NOTE, ROLLUPS, READ and NOT READ lines, with the rollup's path as NOTE."
else
  PROMPT="shoki: unattended Monday run. Date: $DATE. Work log: $LOG. Scratch folder: $DIR/.sweep. $SIGNIN Follow your Monday run."
fi

cd "$DIR"
{
  print "== shoki Monday run $(date '+%F %T') date=$DATE auth=$AUTH log=$LOG"
  claude -p "$PROMPT" --agent work-log:shoki --model opus --effort high \
    --permission-mode dontAsk --allowedTools "${TOOLS[@]}" "${EXTRA[@]}" </dev/null
  print "== exit $? at $(date '+%T')"
} >"$OUT" 2>&1

# The run's closing lines, as the agent writes them (bold or indented forms accepted).
field() { grep -E "^[[:space:]*]*$1:" "$OUT" | tail -1 | sed -E "s/^[[:space:]*]*$1:[*]*[[:space:]]*//" }
CODE=$(grep -o '^== exit [0-9]*' "$OUT" | tail -1 | grep -o '[0-9]*$')
NOTE=$(field NOTE)
MISSED=$(field 'NOT READ')
ROLLS=$(field ROLLUPS)
PROBLEMS=()
[[ $CODE != 0 ]] && PROBLEMS+=("the run ended with exit ${CODE:-unknown}")
if [[ -n $ROLLS && $ROLLS != none ]]; then
  for R in ${(s:, :)ROLLS}; do [[ -f $R ]] || PROBLEMS+=("no rollup at $R"); done
fi
if [[ -n $NOTE && -f $NOTE ]]; then
  if (( OPEN )); then
    if [[ -d /Applications/Typora.app ]]; then open -a Typora "$NOTE"; else open "$NOTE"; fi
  fi
  if (( ${#PROBLEMS} )); then
    notify "Monday note" "Written, but ${(j:; :)PROBLEMS}. See $OUT"
    print -u2 "${(j:; :)PROBLEMS}; see $OUT"
    print "$NOTE"
    exit 1
  fi
  notify "Monday note" "Written. Not read: ${MISSED:-none}"
  print "$NOTE"
  exit 0
fi
notify "Monday note" "The run wrote no note; see $OUT"
print -u2 "no note written; see $OUT"
exit 1
