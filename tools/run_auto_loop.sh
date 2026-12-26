#!/usr/bin/env bash
# Unattended outer loop: one random skill task per run, a fresh agent each time with one read-only researcher, gates after each, then a commit or a full undo.
# Usage: tools/run_auto_loop.sh [--dry-run] [--runs N] [--max-fails N] [--agent codex|claude|gemini] [--seed N] [--branch TEXT]
# Same settings as variables: MAX_RUNS=25 MAX_FAILS=3 AGENT_MODE=codex SEED= BRANCH= RUN_TIMEOUT=3600 AGENT_ARGS="extra options for the agent"
# It starts only with a clean copy on a work branch, never pushes, and never runs an agent with its safety checks turned off.
# A failed run is undone with git reset --hard and git clean -fd, back to the commit before that run. Logs: .git/auto-loop/
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
MAX_RUNS=${MAX_RUNS:-25}; MAX_FAILS=${MAX_FAILS:-3}; AGENT_MODE=${AGENT_MODE:-codex}; SEED=${SEED:-$RANDOM$RANDOM}; BRANCH=${BRANCH:-}; RUN_TIMEOUT=${RUN_TIMEOUT:-3600}; AGENT_ARGS=${AGENT_ARGS:-}; DRY=0
need() { [ $# -ge 2 ] || { echo "$1 needs a value"; exit 2; }; }
while [ $# -gt 0 ]; do case "$1" in
  --dry-run) DRY=1;; --runs) need "$@"; MAX_RUNS=$2; shift;; --max-fails) need "$@"; MAX_FAILS=$2; shift;; --agent) need "$@"; AGENT_MODE=$2; shift;;
  --seed) need "$@"; SEED=$2; shift;; --branch) need "$@"; BRANCH=$2; shift;; -h|--help) sed -n '2,7p' "$0" | cut -c3-; exit 0;; *) echo "unknown option $1"; exit 2;; esac; shift; done
for v in "$MAX_RUNS" "$MAX_FAILS" "$SEED" "$RUN_TIMEOUT"; do case "$v" in ''|*[!0-9]*) echo "not a whole number: $v"; exit 2;; esac; done
[ "$MAX_RUNS" -ge 1 ] && [ "$MAX_FAILS" -ge 1 ] || { echo "runs and fails must be 1 or more"; exit 2; }
case "$AGENT_MODE" in codex|claude|gemini) ;; *) echo "AGENT_MODE must be codex, claude or gemini"; exit 2;; esac
HERE=$(git symbolic-ref --quiet --short HEAD || true)
case "$HERE" in main|master|learned/latest|'') echo "refused: switch to a work branch first, not '${HERE:-a detached commit}'"; exit 1;; esac
pick() { python3 tools/pick_random_prompt.py --seed "$1" --branch "$BRANCH" ${USED[@]+--exclude "${USED[@]}"} ${2:+"$2"}; }
USED=()
if [ "$DRY" = 1 ]; then echo "# dry run on $HERE: agent $AGENT_MODE, up to $MAX_RUNS runs, seed $SEED. Nothing is run or changed."
  for i in $(seq 1 "$MAX_RUNS"); do echo; echo "===== $i of $MAX_RUNS ====="; T=$(pick $((SEED+i-1))) || exit 1; printf '%s\n' "$T"; ID=${T%%$'\n'*}; USED+=("${ID#Skill: }"); done; exit 0; fi
[ -z "$(git status --porcelain)" ] || { echo "refused: uncommitted work here, and a failed run would delete it. Commit it first."; exit 1; }
command -v "$AGENT_MODE" > /dev/null || { echo "refused: $AGENT_MODE is not installed"; exit 1; }
LIMIT=(); for t in timeout gtimeout; do if command -v $t > /dev/null; then LIMIT=($t "$RUN_TIMEOUT"); break; fi; done
[ ${#LIMIT[@]} -gt 0 ] || echo "note: no timeout command found, so runs have no time limit"
LOGS="$(cd "$(git rev-parse --git-dir)" && pwd)/auto-loop/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$LOGS"
agent() { # each agent edits files and runs commands within its own sandbox or allow list
  case "$AGENT_MODE" in
    codex) ${LIMIT[@]+"${LIMIT[@]}"} codex exec --sandbox workspace-write $AGENT_ARGS - < "$1";;
    claude) ${LIMIT[@]+"${LIMIT[@]}"} claude -p --permission-mode acceptEdits --allowedTools "Read,Edit,Write,Glob,Grep,Bash(python3 *),Bash(exams/run_all.sh *),Bash(git status*),Bash(git diff*),Agent(skill-researcher)" --disallowedTools "Agent(general-purpose),Agent(Explore),Agent(Plan)" $AGENT_ARGS < "$1";;
    gemini) ${LIMIT[@]+"${LIMIT[@]}"} gemini --approval-mode auto_edit $AGENT_ARGS -p "Do the task given on standard input." < "$1";;
  esac; }
gates() { python3 tools/audit_repository.py && python3 -m unittest && python3 harness/verify.py; }
save() { local n e; n=$(git config user.name || true); e=$(git config user.email || true); git add -A && git -c user.name="${n:-GameDev-Agent}" -c user.email="${e:-agent@localhost}" commit -q -m "$1"; }
undo() { git reset -q --hard "$START" && git clean -fdq; }
OK=0; FAILED=0; SAME=0; FAIL_STREAK=0; BENCH=$(git hash-object harness/benchmarks.json)
trap 'echo "stopped; the last run may be unfinished. See git status. Logs: $LOGS"; exit 130' INT TERM
for i in $(seq 1 "$MAX_RUNS"); do
  START=$(git rev-parse HEAD); P="$LOGS/$i.prompt.md"; pick $((SEED+i-1)) > "$P" || { echo "no skill left for this filter"; break; }
  ID=$(sed -n '1s/^Skill: //p' "$P"); ACT=$(sed -n '2s/^Action: //p' "$P"); USED+=("$ID"); WHY=''
  echo "[$i/$MAX_RUNS] $ACT ${ID#game-dev/}"
  agent "$P" > "$LOGS/$i.agent.log" 2>&1 || WHY="agent ended with an error or ran out of time"
  if [ "$(git symbolic-ref --quiet --short HEAD || true)" != "$HERE" ]; then echo "stopped: the agent changed the Git branch. Nothing was undone; look before going on."; exit 1; fi
  if [ -z "$WHY" ] && [ "$(git rev-parse HEAD)" != "$START" ]; then WHY="the agent made its own commit"; fi
  if [ -z "$WHY" ] && [ "$(git hash-object harness/benchmarks.json 2>/dev/null || true)" != "$BENCH" ]; then WHY="harness/benchmarks.json was changed"; fi
  if [ -z "$WHY" ] && [ -z "$(git status --porcelain)" ]; then SAME=$((SAME+1)); echo "  no change"; echo "$i none $ACT $ID" >> "$LOGS/summary.txt"; continue; fi
  if [ -z "$WHY" ] && ! gates > "$LOGS/$i.gates.log" 2>&1; then WHY="gates failed"; fi
  if [ -z "$WHY" ] && ! save "Auto loop $ACT: ${ID##*/}"; then WHY="commit failed"; fi
  if [ -z "$WHY" ]; then OK=$((OK+1)); FAIL_STREAK=0; echo "  kept"; echo "$i kept $ACT $ID" >> "$LOGS/summary.txt"
  else undo; FAILED=$((FAILED+1)); FAIL_STREAK=$((FAIL_STREAK+1)); echo "  undone: $WHY ($FAIL_STREAK of $MAX_FAILS in a row)"; echo "$i failed $ACT $ID: $WHY" >> "$LOGS/summary.txt"
    if [ "$FAIL_STREAK" -ge "$MAX_FAILS" ]; then echo "stopped after $MAX_FAILS failures in a row"; break; fi
  fi
done
echo "kept $OK, undone $FAILED, unchanged $SAME. Logs: $LOGS"; echo "Look at git log, then share it with: python3 harness/sync.py finish \"Auto loop\""
[ "$FAIL_STREAK" -lt "$MAX_FAILS" ]
