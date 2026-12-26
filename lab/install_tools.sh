#!/usr/bin/env bash
# Optional programs for `exams/run.py --tier b`. Usage: lab/install_tools.sh APPS_DIR   then: export APPS_DIR=...
# Run lab/run_lab.sh APPS_DIR first for Blender and Godot. Anything that cannot be installed is simply SKIPPED later.
set -uo pipefail
A=$(mkdir -p "$1" && cd "$1" && pwd); ok(){ echo "installed $1"; }; no(){ echo "not installed: $1"; }
if command -v apt-get > /dev/null && [ "$(id -u)" = 0 ]; then
  apt-get update -qq > /dev/null 2>&1
  for p in glslang-tools spirv-tools fluidsynth timgm6mb-soundfont puredata-core sox assimp-utils xvfb; do apt-get install -y -qq --no-install-recommends "$p" > /dev/null 2>&1 && ok "$p" || no "$p"; done
else echo "skipping system packages (needs root and apt): glslang-tools spirv-tools fluidsynth timgm6mb-soundfont puredata-core sox assimp-utils xvfb"; fi
if command -v npm > /dev/null; then mkdir -p "$A/node" && (cd "$A/node" && npm install --silent gltf-validator @gltf-transform/cli > /dev/null 2>&1) && ok "gltf-validator, gltf-transform" || no "gltf-validator, gltf-transform"; else no "gltf-validator, gltf-transform (needs npm)"; fi
[ -x "$A/usd/bin/python" ] || { python3 -m venv "$A/usd" && "$A/usd/bin/pip" -q install usd-core numpy > /dev/null 2>&1; } && ok usd-core || no usd-core
[ -x "$A/naga/bin/naga" ] || { command -v cargo > /dev/null && cargo install --quiet naga-cli --root "$A/naga" > /dev/null 2>&1; } && ok naga || no "naga (needs cargo)"
echo "By hand: Unreal Engine (set UE_ROOT) and dxc (set DXC_BIN)."
APPS_DIR=$A python3 "$(cd "$(dirname "$0")" && pwd)/../exams/run.py" --tools
