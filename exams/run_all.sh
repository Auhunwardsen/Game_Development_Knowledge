#!/usr/bin/env bash
# Hands-on exams on fresh random briefs. Use a new WORK_DIR for each round; run the same command again to resume a stopped round. Usage: exams/run_all.sh APPS_DIR WORK_DIR FIRST_SEED COUNT   (run lab/run_lab.sh APPS_DIR first; needs ffmpeg, ffprobe, numpy, scipy and Pillow)
set -euo pipefail
A=$(cd "$1" && pwd); H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$2"; W=$(cd "$2" && pwd)
python3 "$H/app_guard.py" --check || { echo "BLOCKED: an engine or Blender is open; ask the user"; exit 1; }
for s in $(seq "$3" $(($3+$4-1))); do
  D="$W/$s"; if [ -f "$W/$s.done" ]; then continue; fi; rm -rf "$D"
  for m in models animations; do "$A/bpy/bin/python" "$H/make_$m.py" "$D" "$s" > "$W/make.log" 2>&1 || { tail -5 "$W/make.log"; exit 1; }; done
  for m in audio effects video release plans unreal interchange audiotech audio_realism shaders systems game_feel ai_contracts economy_save netcode_contracts story_ops performance vram_compression runtime_budgets pipeline mesh3d deformation_topology depth uv_forensics lod_chain bake_fidelity character_rig environment_kit scene_budget 2d_ui locomotion_camera audio_systems unity lookdev reference_pack; do python3 "$H/make_$m.py" "$D" "$s"; done
  timeout 300 "$A/godot" --headless --path "$H/../lab/godot" --fixed-fps 60 -s "$H/runtime.gd" -- "$D" "$D/runtime.json" > "$W/runtime.log" 2>&1; touch "$W/$s.done"
done
python3 "$H/run.py" --record "$W"
# Recording can change the exam links shown in the skill guides.
python3 "$H/../tools/concepts.py" --write > "$W/concepts.log"
python3 "$H/../tools/scope.py" --write > "$W/scope.log"
