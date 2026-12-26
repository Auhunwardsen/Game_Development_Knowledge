#!/usr/bin/env bash
# Unattended outer loop: one random skill task per run, a fresh agent each time with one read-only researcher, gates after each, then a commit or a full undo.
# Usage: tools/run_auto_loop.sh [--dry-run] [--runs N] [--max-fails N] [--agent codex|claude|gemini] [--seed N] [--branch TEXT]
# Same settings as variables: MAX_RUNS=25 MAX_FAILS=3 AGENT_MODE=codex SEED= BRANCH= RUN_TIMEOUT=3600 AGENT_ARGS="extra options for the agent"
# It works in its own folder next to this one, on its own new branch auto-loop/DATE made from your last commit, so your folder is never changed.
# A failed run is undone there with git reset --hard and git clean -fd. It never pushes and never turns off an agent's safety checks. Logs: .git/auto-loop/
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)"
MAX_RUNS=${MAX_RUNS:-25}; MAX_FAILS=${MAX_FAILS:-3}; AGENT_MODE=${AGENT_MODE:-codex}; SEED=${SEED:-$RANDOM$RANDOM}; BRANCH=${BRANCH:-}; RUN_TIMEOUT=${RUN_TIMEOUT:-3600}; AGENT_ARGS=${AGENT_ARGS:-}; DRY=0
need() { [ $# -ge 2 ] || { echo "$1 needs a value"; exit 2; }; }
while [ $# -gt 0 ]; do case "$1" in
  --dry-run) DRY=1;; --runs) need "$@"; MAX_RUNS=$2; shift;; --max-fails) need "$@"; MAX_FAILS=$2; shift;; --agent) need "$@"; AGENT_MODE=$2; shift;;
  --seed) need "$@"; SEED=$2; shift;; --branch) need "$@"; BRANCH=$2; shift;; -h|--help) sed -n '2,8p' "$0" | cut -c3-; exit 0;; *) echo "unknown option $1"; exit 2;; esac; shift; done
for v in "$MAX_RUNS" "$MAX_FAILS" "$SEED" "$RUN_TIMEOUT"; do case "$v" in ''|*[!0-9]*) echo "not a whole number: $v"; exit 2;; esac; done
[ "$MAX_RUNS" -ge 1 ] && [ "$MAX_FAILS" -ge 1 ] || { echo "runs and fails must be 1 or more"; exit 2; }
case "$AGENT_MODE" in codex|claude|gemini) ;; *) echo "AGENT_MODE must be codex, claude or gemini"; exit 2;; esac
HERE=$(git symbolic-ref --quiet --short HEAD || true)
case "$HERE" in main|master|learned/latest|'') echo "refused: switch to a work branch first, not '${HERE:-a detached commit}'"; exit 1;; esac
pick() { python3 tools/pick_random_prompt.py --seed "$1" --branch "$BRANCH" ${USED[@]+--exclude "${USED[@]}"} ${2:+"$2"}; }
USED=()
if [ "$DRY" = 1 ]; then echo "# dry run on $HERE: agent $AGENT_MODE, up to $MAX_RUNS runs, seed $SEED. Nothing is run or changed."
  for i in $(seq 1 "$MAX_RUNS"); do echo; echo "===== $i of $MAX_RUNS ====="; T=$(pick $((SEED+i-1))) || exit 1; printf '%s\n' "$T"; ID=${T%%$'\n'*}; USED+=("${ID#Skill: }"); done; exit 0; fi
command -v "$AGENT_MODE" > /dev/null || { echo "refused: $AGENT_MODE is not installed"; exit 1; }
LIMIT=(); for t in timeout gtimeout; do if command -v $t > /dev/null; then LIMIT=($t "$RUN_TIMEOUT"); break; fi; done
[ ${#LIMIT[@]} -gt 0 ] || echo "note: no timeout command found, so runs have no time limit"
[ -z "$(git status --porcelain --untracked-files=all)" ] || echo "note: your uncommitted changes are left alone and are not part of the loop"
STAMP=$(date +%Y%m%d-%H%M%S); HOMEDIR=$PWD; LOGS="$(cd "$(git rev-parse --git-common-dir)" && pwd)/auto-loop/$STAMP"; mkdir -p "$LOGS"
WORK="$(dirname "$HOMEDIR")/$(basename "$HOMEDIR")-auto-loop-$STAMP"; LOOP="auto-loop/$STAMP"
[ ! -e "$WORK" ] || { echo "refused: $WORK exists"; exit 1; }
git worktree add -q -b "$LOOP" "$WORK" HEAD; cd "$WORK"; echo "working in $WORK on branch $LOOP"
KEEP="tests tools/audit_repository.py tools/run_auto_loop.sh tools/pick_random_prompt.py harness/gate.py harness/verify.py harness/sync.py harness/benchmarks.json" # what judges the work may not be changed by it
agent() { # each agent edits files and runs commands within its own sandbox or allow list
  case "$AGENT_MODE" in
    codex) ${LIMIT[@]+"${LIMIT[@]}"} codex exec --sandbox workspace-write $AGENT_ARGS - < "$1";;
    claude) ${LIMIT[@]+"${LIMIT[@]}"} claude -p --permission-mode acceptEdits --allowedTools "Read,Edit,Write,Glob,Grep,Bash(python3 *),Bash(exams/run_all.sh *),Bash(git status*),Bash(git diff*),Agent(skill-researcher)" --disallowedTools "Agent(general-purpose),Agent(Explore),Agent(Plan)" $AGENT_ARGS < "$1";;
    gemini) ${LIMIT[@]+"${LIMIT[@]}"} gemini --approval-mode auto_edit $AGENT_ARGS -p "Do the task given on standard input." < "$1";;
  esac; }
gates() { python3 tools/audit_repository.py && python3 -m unittest && python3 harness/verify.py && python3 harness/gate.py; }
save() { local n e; n=$(git config user.name || true); e=$(git config user.email || true); git add -A && git -c user.name="${n:-GameDev-Agent}" -c user.email="${e:-agent@localhost}" commit -q -m "$1"; }
mine() { [ "$(pwd -P)" = "$(cd "$WORK" && pwd -P)" ] && [ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] && [ "$(git symbolic-ref --quiet --short HEAD || true)" = "$LOOP" ]; } # checked again before every commit and every undo
undo() { mine || return 1; git reset -q --hard "$START" && git clean -fdq; }
OK=0; FAILED=0; SAME=0; FAIL_STREAK=0
trap 'echo "stopped; the last run may be unfinished in $WORK. Logs: $LOGS"; exit 130' INT TERM
for i in $(seq 1 "$MAX_RUNS"); do
  START=$(git rev-parse HEAD); P="$LOGS/$i.prompt.md"; pick $((SEED+i-1)) > "$P" || { echo "no skill left for this filter"; break; }
  ID=$(sed -n '1s/^Skill: //p' "$P"); ACT=$(sed -n '2s/^Action: //p' "$P"); USED+=("$ID"); WHY=''
  echo "[$i/$MAX_RUNS] $ACT ${ID#game-dev/}"
  agent "$P" > "$LOGS/$i.agent.log" 2>&1 || WHY="agent ended with an error or ran out of time"
  if ! mine; then echo "stopped: the branch in $WORK was changed. Nothing was undone; look there before going on."; exit 1; fi
  if [ -z "$WHY" ] && [ "$(git rev-parse HEAD)" != "$START" ]; then WHY="the agent made its own commit"; fi
  if [ -z "$WHY" ] && [ -n "$(git status --porcelain --untracked-files=all -- $KEEP)" ]; then WHY="it changed the tests, the gates or harness/benchmarks.json"; fi
  if [ -z "$WHY" ] && [ -z "$(git status --porcelain --untracked-files=all)" ]; then SAME=$((SAME+1)); echo "  no change"; echo "$i none $ACT $ID" >> "$LOGS/summary.txt"; continue; fi
  if [ -z "$WHY" ] && ! gates > "$LOGS/$i.gates.log" 2>&1; then WHY="gates failed"; fi
  if ! mine; then echo "stopped: the branch in $WORK was changed during the gates. Nothing was committed or undone."; exit 1; fi
  if [ -z "$WHY" ] && ! save "Auto loop $ACT: ${ID##*/}"; then WHY="commit failed"; fi
  if [ -z "$WHY" ]; then OK=$((OK+1)); FAIL_STREAK=0; echo "  kept"; echo "$i kept $ACT $ID" >> "$LOGS/summary.txt"
  else undo || { echo "stopped: could not undo in $WORK"; exit 1; }; FAILED=$((FAILED+1)); FAIL_STREAK=$((FAIL_STREAK+1)); echo "  undone: $WHY ($FAIL_STREAK of $MAX_FAILS in a row)"; echo "$i failed $ACT $ID: $WHY" >> "$LOGS/summary.txt"
    if [ "$FAIL_STREAK" -ge "$MAX_FAILS" ]; then echo "stopped after $MAX_FAILS failures in a row"; break; fi
  fi
done
echo "kept $OK, undone $FAILED, unchanged $SAME. Logs: $LOGS"; cd "$HOMEDIR"
if [ "$OK" -gt 0 ]; then echo "The kept work is on branch $LOOP. Look: git log $LOOP. Take it over: git merge $LOOP. Then: python3 harness/sync.py finish \"Auto loop\""; fi
git worktree remove "$WORK" 2>/dev/null || echo "folder left in place: $WORK"
[ "$OK" -gt 0 ] || git branch -q -d "$LOOP" 2>/dev/null || true
[ "$FAIL_STREAK" -lt "$MAX_FAILS" ]
