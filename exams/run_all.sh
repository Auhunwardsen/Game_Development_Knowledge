#!/usr/bin/env bash
# Hands-on exams on fresh random briefs. Usage: exams/run_all.sh APPS_DIR WORK_DIR FIRST_SEED COUNT   (run lab/run_lab.sh APPS_DIR first; needs ffmpeg, numpy, scipy and Pillow)
set -euo pipefail
A=$(cd "$1" && pwd); H=$(cd "$(dirname "$0")" && pwd); rm -rf "$2"; mkdir -p "$2"; W=$(cd "$2" && pwd)
for s in $(seq "$3" $(($3+$4-1))); do
  D="$W/$s"
  for m in models animations; do "$A/bpy/bin/python" "$H/make_$m.py" "$D" "$s" > "$W/make.log" 2>&1 || { tail -5 "$W/make.log"; exit 1; }; done
  for m in audio effects video; do python3 "$H/make_$m.py" "$D" "$s"; done
  timeout 300 "$A/godot" --headless --path "$H/../lab/godot" --fixed-fps 60 -s "$H/runtime.gd" -- "$D" "$D/runtime.json" > "$W/runtime.log" 2>&1
done
python3 "$H/run.py" --record "$W"
