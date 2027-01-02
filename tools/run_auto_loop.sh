#!/usr/bin/env bash
# Unattended outer loop: one skill task per run, a fresh agent each time, checks after each run, then one commit or a full undo.
# Run it with --help for the options. Everything is inside main, so editing this file during a run changes nothing.
set -euo pipefail
main() {
usage() { cat <<'EOF'
Usage: tools/run_auto_loop.sh [--dry-run] [--runs N] [--max-fails N] [--agent codex|claude|gemini] [--mode MODE] [--seed N] [--branch TEXT]
  --dry-run     print the prompts; runs nothing and writes nothing
  --mode        harden_draft, dirty_repair, style_triple_engine, adversarial_twin or retrieval_drill (default: a weighted choice)
  --branch      only skills of this tree branch, for example rigging
  --mock-agent  for tests: a stand-in agent that follows LOOP_MOCK_PLAN; only in a throwaway repository
Variables: MAX_RUNS=25 MAX_FAILS=3 ITER_TIMEOUT=720 GATE_TIMEOUT=600 (seconds) MAX_SESSION_MINUTES=180 MAX_CHANGED_FILES=25 MAX_DELETED_LINES=2000
  AGENT_MODE=codex SEED= BRANCH= MODE= LOOP_BACKOFF="30 60 120" AGENT_ARGS="extra options for the agent"
It works on the current branch and in this folder, so leave the folder alone meanwhile, or use a separate one:
  git worktree add ../gdk-loop -b my-loop
A failed run is saved under refs/auto-loop/ and then undone with git reset --hard and git clean -fd. It never pushes.
To stop after the current run: touch logs/STOP_LOOP. Exit: 0 done, 1 stopped or refused, 2 wrong option, 75 usage limit, 130 interrupted.
EOF
}
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_COMMON_DIR GIT_NAMESPACE GIT_PREFIX
cd "$(cd "$(dirname "$0")/.." && pwd -P)"; ROOT=$(pwd -P)
MAX_RUNS=${MAX_RUNS:-25}; MAX_FAILS=${MAX_FAILS:-3}; ITER_TIMEOUT=${ITER_TIMEOUT:-720}; GATE_TIMEOUT=${GATE_TIMEOUT:-600}; MAX_SESSION_MINUTES=${MAX_SESSION_MINUTES:-180}
MAX_CHANGED_FILES=${MAX_CHANGED_FILES:-25}; MAX_DELETED_LINES=${MAX_DELETED_LINES:-2000}; AGENT_MODE=${AGENT_MODE:-codex}; AGENT_ARGS=${AGENT_ARGS:-}
SEED=${SEED:-$RANDOM$RANDOM}; BRANCH=${BRANCH:-}; MODE=${MODE:-}; LOOP_BACKOFF=${LOOP_BACKOFF:-30 60 120}; DRY=0; MOCK=0
refuse() { echo "refused: $1"; exit 1; }
wrong() { echo "$1"; exit 2; }
need() { [ $# -ge 2 ] || wrong "$1 needs a value"; }
while [ $# -gt 0 ]; do case "$1" in
  --dry-run) DRY=1;; --mock-agent) MOCK=1;; --runs) need "$@"; MAX_RUNS=$2; shift;; --max-fails) need "$@"; MAX_FAILS=$2; shift;;
  --agent) need "$@"; AGENT_MODE=$2; shift;; --mode) need "$@"; MODE=$2; shift;; --seed) need "$@"; SEED=$2; shift;; --branch) need "$@"; BRANCH=$2; shift;;
  -h|--help) usage; exit 0;; *) wrong "unknown option $1";; esac; shift; done
for v in MAX_RUNS MAX_FAILS ITER_TIMEOUT GATE_TIMEOUT MAX_SESSION_MINUTES MAX_CHANGED_FILES MAX_DELETED_LINES SEED; do
  case "${!v}" in ''|*[!0-9]*|????????????*) wrong "$v is not a whole number: ${!v}";; esac; printf -v "$v" %d "$((10#${!v}))"
  case "$v" in SEED|MAX_DELETED_LINES) ;; *) [ "${!v}" -ge 1 ] || wrong "$v must be 1 or more";; esac; done
case "$AGENT_MODE" in codex|claude|gemini) ;; *) wrong "AGENT_MODE must be codex, claude or gemini";; esac
case "$MODE" in ''|harden_draft|dirty_repair|style_triple_engine|adversarial_twin|retrieval_drill) ;; *) wrong "unknown mode $MODE";; esac
case "$LOOP_BACKOFF" in *[!0-9\ ]*) wrong "LOOP_BACKOFF must be three whole numbers";; esac
read -r -a WAITS <<< "$LOOP_BACKOFF"; [ "${#WAITS[@]}" = 3 ] || wrong "LOOP_BACKOFF must be three whole numbers"
case " $AGENT_ARGS " in *dangerous*|*danger-full-access*|*bypass*|*yolo*|*' -y '*) wrong "AGENT_ARGS may not turn off the agent's safety checks";; esac
EXTRA=(); [ -z "$AGENT_ARGS" ] || read -r -a EXTRA <<< "$AGENT_ARGS"
[ "$MOCK" = 0 ] || AGENT_MODE=mock

# ---- checks before anything is written
command -v git > /dev/null || refuse "git is not installed"
python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 8))' > /dev/null 2>&1 || refuse "python3 (3.8 or newer) is not installed"
toplevel() { local t; t=$(git rev-parse --show-toplevel 2>/dev/null) && (cd "$t" && pwd -P); }
branch() { git symbolic-ref --quiet --short HEAD || true; }
[ "$(toplevel || true)" = "$ROOT" ] || refuse "$ROOT is not the top folder of a Git repository"
HERE=$(branch)
case "$HERE" in main|master|learned/latest|'') refuse "switch to a work branch first, not '${HERE:-a detached commit}'";; esac
if [ "$MOCK" = 1 ]; then
  case "$HERE" in mock-*) ;; *) refuse "--mock-agent needs a branch that starts with mock-";; esac
  [ -z "$(git remote)" ] || refuse "--mock-agent needs a repository without remotes"
  [ "$(git config --local --get loop.mock || true)" = true ] || refuse "--mock-agent needs git config --local loop.mock true"
fi
USED=()
pick() { # PYTHONPYCACHEPREFIX points to nothing, so no stale or planted bytecode is read
  PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$ROOT/logs/none" python3 tools/pick_random_prompt.py --seed "$1" ${BRANCH:+--branch "$BRANCH"} ${MODE:+--mode "$MODE"} ${USED[@]+--exclude "${USED[@]}"} --history logs/loop_history.jsonl; }
if [ "$DRY" = 1 ]; then
  echo "# dry run on $HERE: agent $AGENT_MODE, up to $MAX_RUNS runs, $ITER_TIMEOUT s each, seed $SEED. Nothing is run or changed."; i=0
  while [ "$i" -lt "$MAX_RUNS" ]; do i=$((i+1)); T=$(pick $((SEED+i-1))) || { [ "$i" -gt 1 ] && exit 0; exit 1; }
    echo; echo "===== $i of $MAX_RUNS ====="; printf '%s\n' "$T"; ID=${T%%$'\n'*}; USED+=("${ID#Skill: }"); done
  exit 0
fi
for f in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply BISECT_LOG; do [ ! -e "$(git rev-parse --git-path $f)" ] || refuse "a merge, rebase or similar is in progress ($f)"; done
[ ! -L logs ] || refuse "logs is a symbolic link"
[ -z "$(git ls-files -- logs)" ] || refuse "logs/ holds files that Git tracks"
git check-ignore -q logs/x || refuse "logs/ is not in .gitignore"
[ "$MOCK" = 1 ] || command -v "$AGENT_MODE" > /dev/null || refuse "$AGENT_MODE is not installed"
dirty() { git status --porcelain --untracked-files=all; }
PY_LIMIT='
import os,signal,subprocess,sys
if hasattr(os,"setpgid"):os.setpgid(0,0)
p=subprocess.Popen(sys.argv[2:])
def end(*_):
 if hasattr(os,"killpg"):signal.signal(signal.SIGTERM,signal.SIG_IGN);os.killpg(0,signal.SIGTERM)
 else:p.terminate()
 try:p.wait(10)
 except subprocess.TimeoutExpired:p.kill()
signal.signal(signal.SIGTERM,lambda *_:(end(),sys.exit(143)))
try:r=p.wait(int(sys.argv[1]));sys.exit(r if r>=0 else 128-r)
except subprocess.TimeoutExpired:end();sys.exit(124)'
LIMITER=(python3 -I -c "$PY_LIMIT")
for t in timeout gtimeout; do if command -v $t > /dev/null && $t -k 1 5 true > /dev/null 2>&1; then LIMITER=($t -k 10); break; fi; done

# ---- lock
mkdir -p logs; LOCK=logs/loop.lock; MINE="pid=$$ host=$(uname -n) uname=$(uname -s) start=$(date -u +%Y-%m-%dT%H:%M:%SZ)"; LOCKED=0
take() { (set -C; printf '%s\n' "$MINE" > "$LOCK") 2>/dev/null; }
alive() { kill -0 "$1" 2>/dev/null || ps -p "$1" > /dev/null 2>&1; }
stale() { # only a lock from this machine whose process is gone; anything else counts as held
  local l p; l=$(cat "$LOCK" 2>/dev/null || true); case "$l" in "pid="*" host=$(uname -n) uname=$(uname -s) start="*) ;; *) return 1;; esac
  p=${l#pid=}; p=${p%% *}; case "$p" in ''|*[!0-9]*) return 1;; esac; ! alive "$p"; }
unlock() { [ "$LOCKED" = 0 ] || [ "$(cat "$LOCK" 2>/dev/null || true)" != "$MINE" ] || rm -f "$LOCK"; LOCKED=0; }
lock() { # the reclaim folder lets only one process at a time replace a stale lock
  if take; then LOCKED=1; return 0; fi
  stale && mkdir "$LOCK.reclaim" 2>/dev/null || return 1
  if stale; then rm -f "$LOCK"; if take; then LOCKED=1; echo "note: took over the lock of a loop that is gone"; fi; fi
  rmdir "$LOCK.reclaim"; [ "$LOCKED" = 1 ]; }

# ---- helpers
now() { date +%s; }
utc() { date -u +%Y-%m-%dT%H:%M:%SZ; }
git_safe() { (trap '' INT TERM HUP; exec git -c core.hooksPath=/dev/null "$@"); } # Ctrl-C must not cut a commit or an undo in half
who() { local n e; n=$(git config user.name || true); e=$(git config user.email || true); git_safe -c user.name="${n:-GameDev-Agent}" -c user.email="${e:-agent@localhost}" -c commit.gpgSign=false "$@"; }
control() { # one hash of what steers Git, plus ignored files that could hide work or replace a checked program
  local f p h # f, p, h: name, path, hidden file
  { git config --list --show-origin
    for f in config config.worktree info/exclude info/attributes hooks; do p=$(git rev-parse --git-path "$f"); echo "== $f"
      if [ -d "$p" ]; then find "$p" \( -type f -o -type l \) | sort; find "$p" -type f -perm -u+x | sort; find "$p" \( -type f -o -type l \) | sort | git hash-object --no-filters --stdin-paths
      elif [ -e "$p" ]; then cat "$p"; fi; done
    find . tools harness exams tests -maxdepth 1 \( -name '*.so' -o -name '*.pyc' \) | sort
    git -c core.fsmonitor=false ls-files -o --exclude-from="$DIR/ignore" -- '*.gitignore' '*.gitattributes' ':(exclude,glob)**/.*_cache/**' | while IFS= read -r h; do if git check-ignore -q -- "$h"; then echo "$h"; fi; done
  } 2>&1 | git hash-object --stdin; }
in_place() { # says what is wrong, or nothing
  [ "$(toplevel || true)" = "$ROOT" ] && [ "$(branch)" = "$HERE" ] || { echo "the Git branch or folder was changed"; return 0; }
  [ "$(control)" = "$CONTROL" ] || { echo "Git settings, hooks or ignored program files were changed"; return 0; }
  [ -d "$DIR" ] && [ ! -L logs ] || { echo "the logs folder was replaced"; return 0; }
  git merge-base --is-ancestor "$START" HEAD 2>/dev/null || echo "the starting commit is no longer part of this branch"; }
snap() { # the tree of everything here now, new files included, without touching the real index
  local x="$ROOT/$DIR/index"; rm -f "$x" "$x.lock"
  GIT_INDEX_FILE=$x git read-tree "$START" && GIT_INDEX_FILE=$x git -c core.fsmonitor=false -c core.safecrlf=false add -A 2>> "$DIR/$RUN.err.log" && GIT_INDEX_FILE=$x git write-tree; }
PY_CHECK='
import json,subprocess,sys
S,T,F,D=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
g=lambda *a:subprocess.run(["git",*a],capture_output=True,check=True).stdout.decode("utf-8","surrogateescape")
def counts(t):
 c=json.loads(g("show",t+":training/suite/concepts.json"));p=json.loads(g("show",t+":harness/playbook.json"))
 return sum(v.get("status")=="verified" for v in c.values()),len(p["lessons"])
raw=g("diff","--raw","-z","--no-renames","--no-ext-diff",S,T).split("\0");C=[(raw[i].split()[1],raw[i].split()[4],raw[i+1]) for i in range(0,len(raw)-1,2)]
dele=sum(int(l.split("\t")[1]) for l in g("diff","--numstat","-z","--no-renames","--no-ext-diff","--no-textconv",S,T).split("\0") if l and l.split("\t")[1]!="-")
old=set(g("ls-tree","--name-only","-z",S).split("\0"))
DIRS=("tests/","harness/schemas/",".githooks/",".github/",".claude/",".codex/",".gemini/","agents/","local_pc/")
FILES={"harness/benchmarks.json",".mcp.json","training/suite/suite_gate.py",*("tools/"+n for n in ("run_auto_loop.sh","pick_random_prompt.py","loop_dashboard.py","audit_repository.py","package_skills.py","concepts.py","scope.py")),*("harness/"+n for n in ("gate.py","verify.py","sync.py"))}
def guarded(s,p):
 q=p.lower();n=q.rsplit("/",1)[-1];top=q.split("/")[0]
 if q in FILES or q.startswith(DIRS) or n in (".gitignore",".gitattributes","agents.md","claude.md","gemini.md"):return True
 if q.startswith("exams/") and q.count("/")==1 and q.endswith((".py",".gd")):return True
 return s=="A" and q.endswith((".py",".pyc",".pyd",".so")) and ("/" not in q or top in ("tools","harness") or p.split("/")[0] not in old)
def why():
 for m,s,p in C:
  if m=="160000":return "it made a Git repository inside this one: "+ascii(p)
  if guarded(s,p):return "it changed a protected file: "+ascii(p)
 for m,s,p in C:
  if s!="D" and p.endswith(".json"):
   try:json.loads(g("show",T+":"+p))
   except ValueError:return "invalid JSON in "+ascii(p)
 try:v,b=counts(T)
 except Exception:return "concepts.json or playbook.json cannot be read"
 after[:]=[v,b]
 if v<before[0]:return f"verified skills fell from {before[0]} to {v}"
 if b<before[1]:return f"playbook lessons fell from {before[1]} to {b}"
 if len(C)>F:return f"it changed {len(C)} files, the limit is {F}"
 if dele>D:return f"it deleted {dele} lines, the limit is {D}"
 return ""
before=counts(S);after=list(before);w=why()
print(len(C),dele,*before,*after);print(w)'
check() { # sets FILES DELETED V0 B0 V1 B1 FOUND for START..$1
  local o; o=$(python3 -I -c "$PY_CHECK" "$START" "$1" "$MAX_CHANGED_FILES" "$MAX_DELETED_LINES") || return 1
  { read -r FILES DELETED V0 B0 V1 B1; read -r FOUND || true; } <<< "$o"; }
PY_LOG='
import json,sys
a=sys.argv[2:];I=("run","seed","duration_s","agent_s","gate_s","retries","files_changed","deleted_lines","verified","playbook")
K=("session","agent","mode","skill","domain","started","outcome","reason")
r=dict(v=1,**dict(zip(K,a)),**{k:int(x) for k,x in zip(I,a[len(K):])});r["commit"],r["rescue_ref"]=(x or None for x in a[len(K)+len(I):])
with open(sys.argv[1],"a",encoding="utf-8",newline="\n") as f:f.write(json.dumps(r)+"\n")'
record() { # OUTCOME REASON
  local d; d=${SKILL#*/}; d=${d%%/*}; DONE=$((DONE+1)); TALLY="$TALLY $1"
  python3 -I -c "$PY_LOG" logs/loop_history.jsonl "$SESSION" "$AGENT_MODE" "$ACT" "$SKILL" "$d" "$BEGAN" "$1" "$2" "$RUN" $((SEED+RUN-1)) $(($(now)-T0)) "$AGENT_S" "$GATE_S" "$RETRIES" "$FILES" "$DELETED" "$V1" "$B1" "$COMMIT" "$REF"
  printf '%s\n' "- run $RUN, $ACT, ${SKILL#game-dev/}: **$1**${2:+, $2}${COMMIT:+, commit ${COMMIT:0:10}}${REF:+, saved as $REF}" >> logs/loop_summary.md
  echo "  $1${2:+: $2}${REF:+ (saved as $REF)}"; }

# ---- stopping
CHILD=''; ACTIVE=0; PENDING=0; DONE=0; TALLY=''; SESSION=''; REF=''
stop_child() { # the limiter leads its own process group, so this reaches the agent's children too
  [ -n "$CHILD" ] || return 0; local n=0 most=10; [ -z "${1:-}" ] || most=50
  if kill -TERM -- "-$CHILD" 2>/dev/null || { [ "${1:-}" = running ] && kill -TERM "$CHILD" 2>/dev/null; }; then
    while [ $n -lt $most ] && kill -0 -- "-$CHILD" 2>/dev/null; do sleep 0.1; n=$((n+1)); done
    kill -KILL -- "-$CHILD" 2>/dev/null || true; fi
  wait "$CHILD" 2>/dev/null || true; CHILD=''; }
hold() { trap 'PENDING=1' INT TERM HUP; }
unhold() { trap interrupted INT TERM HUP; [ "$PENDING" = 0 ] || interrupted; }
interrupted() { hold; set +e; stop_child running; if [ "$ACTIVE" = 1 ]; then settle interrupted "stopped by a signal"; fi; finish 130 "interrupted"; }
on_exit() { local c=$?; hold; trap - EXIT; set +e; stop_child running
  if [ "$ACTIVE" = 1 ]; then echo "stopped: the runner itself failed (exit $c)"; settle interrupted "the runner failed"; fi; unlock; exit "$c"; }
halt() { # stop at once and leave everything as it is
  ACTIVE=0; COMMIT=''; { echo "session $SESSION run $RUN: $SKILL ($ACT)"; echo "outcome: violation"; echo "reason: $1"; echo "Nothing was undone. Look at the folder before you go on."; } > logs/last_failure.log || true
  record violation "$1" || true; finish 1 "$1. Nothing was undone; look here before you go on."; }
finish() { # EXIT_CODE WHY
  local o n; hold; if [ -n "$SESSION" ]; then
    { echo; echo "Session $SESSION ended: $2"; printf '%s' "Runs: $DONE."; for o in pass gate_fail agent_error timeout violation noop rate_limited quota interrupted; do
        n=0; for t in $TALLY; do if [ "$t" = $o ]; then n=$((n+1)); fi; done; if [ $n -gt 0 ]; then printf ' %s %s.' "$o" "$n"; fi; done; echo
      echo 'Review: git diff $(cat logs/session_start_sha)..HEAD --stat'; echo "Undone work: git for-each-ref refs/auto-loop/$SESSION"; echo "Nothing was pushed."; } | tee -a logs/loop_summary.md; fi
  unlock; trap - EXIT; exit "$1"; }

# ---- keep a copy, then undo
rescue() { # REF_NAME TREE: a commit nobody's branch points to, so new files can be brought back too
  local c; c=$(who commit-tree "$2" -p "$(git rev-parse HEAD)" -m "Undone by the auto loop: $ACT $SKILL") && git_safe update-ref "refs/auto-loop/$SESSION/$1" "$c" && [ "$(git rev-parse "refs/auto-loop/$SESSION/$1^{tree}")" = "$2" ] && REF="refs/auto-loop/$SESSION/$1"; }
undo() { git_safe read-tree "$START" && git_safe reset -q --hard "$START" && git_safe clean -fdq -e logs/ && [ -z "$(dirty)" ] && [ "$(git rev-parse HEAD)" = "$START" ]; }
revert() { # REF_NAME OUTCOME REASON: save, write logs/last_failure.log, undo; otherwise stop with everything left in place
  local w t; w=$(in_place); [ -z "$w" ] || halt "$w"; REF=''
  t=$(snap) && check "$t" || halt "the changes could not be read for a copy"
  if [ "$t" != "$(git rev-parse "$START^{tree}")" ] || [ "$(git rev-parse HEAD)" != "$START" ]; then rescue "$1" "$t" || halt "the changes could not be saved"; fi
  { echo "session $SESSION run $RUN: $SKILL ($ACT)"; echo "outcome: $2"; echo "reason: $3"; echo "started from: $START"
    if [ -n "$REF" ]; then echo "saved as: $REF"; echo "list the files: git diff --stat $START $REF"; echo "bring one back: git restore --source=$REF -- PATH"; else echo "saved as: nothing, no file was changed"; fi
    echo; echo "== last lines of the agent"; tail -n 20 "$DIR/$RUN.out.log" "$DIR/$RUN.err.log" 2>/dev/null || true
    echo; echo "== checks"; if [ -s "$DIR/$RUN.gates.log" ]; then cat "$DIR/$RUN.gates.log"; else echo "not run"; fi
    echo; echo "== changes (harness/benchmarks.json is never shown)"; git diff --no-renames --no-ext-diff --no-textconv "$START" "$t" -- . ':(exclude)harness/benchmarks.json'; } > logs/last_failure.log || halt "logs/last_failure.log could not be written"
  V1=$V0; B1=$B0; undo || { ACTIVE=0; record "$2" "$3"; finish 1 "the undo of run $RUN did not leave a clean folder. The work is saved${REF:+ as $REF}; look here before you go on."; }; }
settle() { ACTIVE=0; revert "$RUN" "$1" "$2"; record "$1" "$2"; } # OUTCOME REASON

# ---- agent and checks
limited() { # SECONDS IN OUT ERR COMMAND...
  local s=$1 i=$2 o=$3 e=$4 rc=0; shift 4
  "${LIMITER[@]}" "$s" "$@" < "$i" >> "$o" 2>> "$e" & CHILD=$!
  wait "$CHILD" || rc=$?
  stop_child; return $rc; }
MOCK_AGENT='
set -eu; case "$1" in
pass) echo "run $2" > "mock_pass_$2.txt";; says429) echo "Notes on API Error: 429 and RESOURCE_EXHAUSTED"; echo "API Error: 429" >&2; echo "run $2" > "mock_pass_$2.txt";;
gatefail) echo "mock line" >> training/suite/README.md; echo new > mock_new.txt;; protected) echo "# mock" >> tools/pick_random_prompt.py;;
commit) echo x > mock_own.txt; git add mock_own.txt; git -c user.name=mock -c user.email=mock@localhost -c core.hooksPath=/dev/null commit -qm "own commit";;
shrink) python3 -I -c "import json;p=\"training/suite/concepts.json\";c=json.load(open(p));next(v for v in c.values() if v[\"status\"]==\"verified\")[\"status\"]=\"draft\";json.dump(c,open(p,\"w\"),indent=1)";;
manyfiles) mkdir mock_many; n=0; while [ $n -le "$3" ]; do echo x > mock_many/$n.txt; n=$((n+1)); done;;
manydeletes) f=$(git ls-files -- "*.csv" "*.md" | while IFS= read -r f; do echo "$(wc -l < "$f") $f"; done | sort -n | tail -n 1); : > "${f#* }";;
timeout) echo partial > mock_partial.txt; sleep 600 & sleep 600;; ratelimit) echo "API Error: 429 Too Many Requests" >&2; exit 1;;
noop) ;; branch) echo x > mock_branch.txt; git switch -q -c mock-other;; *) echo "unknown mock step $1" >&2; exit 9;; esac'
read -r -a PLAN <<< "$(printf %s "${LOOP_MOCK_PLAN:-pass}" | tr ',' ' ')"; STEP=0
agent() { # SECONDS PROMPT_FILE: each agent edits files and runs commands within its own sandbox or allow list
  local o="$DIR/$RUN.out.log" e="$DIR/$RUN.err.log" s; : > "$o"; : > "$e"
  case "$AGENT_MODE" in
    codex) limited "$1" "$2" "$o" "$e" codex exec --sandbox workspace-write ${EXTRA[@]+"${EXTRA[@]}"} -;;
    claude) limited "$1" "$2" "$o" "$e" claude -p --permission-mode acceptEdits --strict-mcp-config --allowedTools "Read,Edit,Write,Glob,Grep,Bash(python3 *),Bash(exams/run_all.sh *),Bash(git status*),Bash(git diff*),Agent(skill-researcher)" --disallowedTools "Agent(general-purpose),Agent(Explore),Agent(Plan)" ${EXTRA[@]+"${EXTRA[@]}"};;
    gemini) limited "$1" "$2" "$o" "$e" gemini --approval-mode auto_edit ${EXTRA[@]+"${EXTRA[@]}"} -p "Do the task given on standard input.";;
    mock) s=${PLAN[$((STEP % ${#PLAN[@]}))]}; STEP=$((STEP+1)); limited "$1" "$2" "$o" "$e" bash -c "$MOCK_AGENT" mock "$s" "$RUN" "$MAX_CHANGED_FILES";;
  esac; }
trouble() { # quota, rate or nothing: only the last lines of a failed agent count, never what it wrote about
  local f="$DIR/tail"; tail -n 20 "$DIR/$RUN.err.log" > "$f"; if [ "$AGENT_MODE" = claude ]; then tail -n 20 "$DIR/$RUN.out.log" >> "$f"; fi
  if grep -Eq "You('|’)ve hit your .*limit|Credit balance is too low" "$f"; then echo quota
  elif grep -Eq 'API Error: (429|5[0-9][0-9])|Request rejected \(429\)|temporarily limiting requests|exceeded retry limit, last status: (429|5[0-9][0-9])|stream disconnected before completion|RESOURCE_EXHAUSTED|exhausted your capacity|ECONNRESET|ETIMEDOUT|EAI_AGAIN|ENOTFOUND|Unable to connect to API' "$f"; then echo rate; fi; }
gates() { # fresh empty bytecode folder, so only the sources that were checked can run
  rm -rf "$DIR/pyc"; mkdir "$DIR/pyc"; : > "$DIR/$RUN.gates.log"; local rc=0
  PYTHONPYCACHEPREFIX="$ROOT/$DIR/pyc" limited "$GATE_TIMEOUT" /dev/null "$DIR/$RUN.gates.log" "$DIR/$RUN.gates.log" bash -c 'python3 tools/audit_repository.py && python3 -m unittest && python3 harness/verify.py && python3 harness/gate.py' || rc=$?
  rm -rf "$DIR/pyc"; return $rc; }
save() { # commits exactly the checked tree
  local t=; git_safe read-tree "$TREE" && who commit -q -m "$([ "$MOCK" = 0 ] || echo '[MOCK] ')Auto loop $ACT: ${SKILL##*/}" >> "$DIR/$RUN.gates.log" 2>&1 || return 1
  t=$(git rev-parse 'HEAD^{tree}'); [ "$t" = "$TREE" ] && [ "$(git rev-parse HEAD^)" = "$START" ]; }
stop_asked() { [ -e logs/STOP_LOOP ] || return 1; rm -f logs/STOP_LOOP; }
bad() { STREAK=$((STREAK+1)); if [ "$STREAK" -ge "$MAX_FAILS" ]; then finish 1 "$MAX_FAILS failures in a row"; fi; echo "  $STREAK of $MAX_FAILS failures in a row"; }

# ---- session
lock || refuse "another loop holds $LOCK: $(cat "$LOCK" 2>/dev/null || true) (if that is wrong, delete it and $LOCK.reclaim)"
trap on_exit EXIT; trap interrupted INT TERM HUP
[ -z "$(dirty)" ] || refuse "commit or remove your changes first; new files count too"
START=$(git rev-parse HEAD); RUN=0; STREAK=0; BEGIN=$(now); DEADLINE=$((BEGIN+MAX_SESSION_MINUTES*60))
check "$START" 2>/dev/null || refuse "training/suite/concepts.json or harness/playbook.json cannot be read"
SESSION=$([ "$MOCK" = 0 ] || echo mock-)$(date -u +%Y%m%d-%H%M%S)-$$; DIR="logs/runs/$SESSION"; mkdir -p "$DIR"; git show "$START:.gitignore" > "$DIR/ignore"
echo "$START" > logs/session_start_sha; echo "verified=$V0 playbook=$B0" > logs/session_baseline
{ echo; echo "## Session $SESSION"; echo "Branch $HERE from ${START:0:10}, agent $AGENT_MODE, seed $SEED, $V0 verified skills, $B0 lessons."; } >> logs/loop_summary.md
echo "session $SESSION on $HERE: agent $AGENT_MODE, up to $MAX_RUNS runs. To stop: touch logs/STOP_LOOP"
while [ "$RUN" -lt "$MAX_RUNS" ]; do
  if stop_asked; then finish 0 "logs/STOP_LOOP was found"; fi
  if [ "$(now)" -ge "$DEADLINE" ]; then finish 0 "the session time of $MAX_SESSION_MINUTES minutes is used up"; fi
  [ "$(toplevel || true)" = "$ROOT" ] && [ "$(branch)" = "$HERE" ] && [ -z "$(dirty)" ] || finish 1 "something else changed this folder between two runs. Nothing was undone."
  START=$(git rev-parse HEAD); CONTROL=$(control); RUN=$((RUN+1)); P="$DIR/$RUN.prompt.md"
  if ! pick $((SEED+RUN-1)) > "$P" 2> "$DIR/$RUN.pick.log"; then tail -n 3 "$DIR/$RUN.pick.log"; if [ "$RUN" -gt 1 ]; then finish 0 "no prompt for another run"; else finish 1 "no prompt"; fi; fi
  SKILL=$(sed -n '1s/^Skill: //p' "$P"); ACT=$(sed -n '2s/^Action: //p' "$P"); [ -n "$SKILL" ] && [ -n "$ACT" ] || finish 1 "the prompt lacks its Skill or Action line"
  USED+=("$SKILL"); BEGAN=$(utc); T0=$(now); AGENT_S=0; GATE_S=0; RETRIES=0; REF=''; COMMIT=''; FILES=0; DELETED=0; V1=$V0; B1=$B0
  echo "[$RUN/$MAX_RUNS] $ACT ${SKILL#game-dev/}"
  while :; do
    LIMIT=$((DEADLINE-$(now))); [ "$LIMIT" -ge 1 ] || LIMIT=1; [ "$LIMIT" -le "$ITER_TIMEOUT" ] || LIMIT=$ITER_TIMEOUT
    ACTIVE=1; A0=$(now); RC=0; agent "$LIMIT" "$P" || RC=$?; TOOK=$(($(now)-A0)); AGENT_S=$((AGENT_S+TOOK))
    hold; W=$(in_place); [ -z "$W" ] || halt "$W"
    OUT=0; if [ $RC = 124 ] || { [ $RC = 137 ] && [ "$TOOK" -ge "$LIMIT" ]; }; then OUT=1; fi
    KIND=''; if [ $RC != 0 ] && [ $OUT = 0 ]; then KIND=$(trouble); fi
    if [ "$KIND" = quota ]; then settle quota "the agent's usage limit is reached"; finish 75 "the agent's usage limit is reached"; fi
    [ "$KIND" = rate ] || break
    if [ "$RETRIES" -ge 3 ]; then settle rate_limited "still limited or offline after 3 retries"; finish 75 "still limited or offline after 3 retries"; fi
    ACTIVE=0; revert "$RUN-try$((RETRIES+1))" rate_limited "limited or offline, will retry"; W=${WAITS[$RETRIES]}; RETRIES=$((RETRIES+1)); echo "  limited or offline; retry $RETRIES of 3 in $W s${REF:+ (saved as $REF)}"
    unhold; N=0; WHY=''
    while :; do
      if stop_asked; then WHY="logs/STOP_LOOP was found"; CODE=0; break; fi
      if [ "$(now)" -ge "$DEADLINE" ]; then WHY="the session time of $MAX_SESSION_MINUTES minutes is used up"; CODE=75; break; fi
      [ "$N" -lt "$W" ] || break
      sleep 1; N=$((N+1)); done
    if [ -n "$WHY" ]; then hold; record rate_limited "stopped while waiting"; finish $CODE "$WHY"; fi
    [ -z "$(dirty)" ] && [ "$(git rev-parse HEAD)" = "$START" ] || finish 1 "something else changed this folder during the wait. Nothing was undone."
    REF=''
  done
  TREE=$(snap) && check "$TREE" || halt "the changes could not be read"
  BADKIND=''; WHY=''
  if [ $OUT = 1 ]; then BADKIND=timeout; WHY="no result after $LIMIT s"
  elif [ $RC != 0 ]; then BADKIND=agent_error; WHY="the agent ended with exit code $RC"
  elif [ "$(git rev-parse HEAD)" != "$START" ]; then BADKIND=violation; WHY="the agent made its own commit"
  elif [ "$TREE" = "$(git rev-parse "$START^{tree}")" ]; then BADKIND=noop; WHY="nothing was changed"
  elif [ -n "$FOUND" ]; then BADKIND=violation; WHY=$FOUND
  else
    unhold; G0=$(now); RC=0; gates || RC=$?; GATE_S=$(($(now)-G0)); hold
    W=$(in_place); [ -z "$W" ] || halt "$W"
    if [ $RC != 0 ]; then BADKIND=gate_fail; WHY="the checks failed"; if [ $RC = 124 ]; then WHY="the checks took longer than $GATE_TIMEOUT s"; fi
    else TREE2=$(snap) || halt "the changes could not be read"
      if [ "$TREE2" != "$TREE" ] || [ "$(git rev-parse HEAD)" != "$START" ]; then BADKIND=violation; WHY="files changed while the checks ran"
      elif ! save; then BADKIND=gate_fail; WHY="the commit failed"; fi
    fi
  fi
  if [ -n "$BADKIND" ]; then settle "$BADKIND" "$WHY"; bad
  else ACTIVE=0; COMMIT=$(git rev-parse HEAD); STREAK=0; V0=$V1; B0=$B1; record pass ''; fi
  unhold
done
finish 0 "all $MAX_RUNS runs are done"
}
main "$@"; exit $?
