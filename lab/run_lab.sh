#!/usr/bin/env bash
# Install Blender (PyPI bpy) and Godot (official release, checksum verified), rebuild assets and run every engine check.
# Usage: lab/run_lab.sh APPS_DIR   Needs Python 3.13, ffmpeg and network access to PyPI and GitHub releases. Without GitHub, run lab/godot_from_ubuntu.sh APPS_DIR first.
set -euo pipefail
A=$(mkdir -p "$1" && cd "$1" && pwd); L=$(cd "$(dirname "$0")" && pwd); V=4.8; Z=Godot_v$V-stable_linux.x86_64.zip; U=https://github.com/godotengine/godot/releases/download/$V-stable
python3 "$L/../exams/app_guard.py" --check || { echo "BLOCKED: an engine or Blender is open; ask the user"; exit 1; }
if [ ! -x "$A/godot" ]; then
  curl -fsSL -o "$A/$Z" "$U/$Z"; curl -fsSL "$U/SHA512-SUMS.txt" | grep "  $Z\$" | (cd "$A" && sha512sum -c -)
  python3 -m zipfile -e "$A/$Z" "$A"; mv "$A/Godot_v$V-stable_linux.x86_64" "$A/godot"; chmod +x "$A/godot"
fi
[ -x "$A/bpy/bin/python" ] || { python3.13 -m venv "$A/bpy"; "$A/bpy/bin/pip" -q install bpy==5.3.1 numpy; }
"$A/bpy/bin/python" "$L/blender/build_assets.py" "$L/godot/assets" "$L/previews" > "$A/blender.log" 2>&1
python3 "$L/audio_check.py" "$L/godot/assets" > /dev/null
python3 "$L/export_predictor.py"
python3 "$L/export_gated.py"
"$A/bpy/bin/python" "$L/tool_checks.py" "$L/report_tools.json" > "$A/tools.log" 2>&1 || { tail -5 "$A/tools.log"; exit 1; }
cd "$L/godot"; "$A/godot" --headless --import > "$A/import.log" 2>&1
trap 'rm -f "$L/godot/override.cfg"' EXIT
"$A/godot" --headless --path . --fixed-fps 60 -s lab.gd -- ../report_jolt.json | tail -1
printf '[physics]\n3d/physics_engine="GodotPhysics3D"\n' > override.cfg
"$A/godot" --headless --path . --fixed-fps 60 -s lab.gd -- ../report_godot_physics.json | tail -1
