#!/usr/bin/env bash
# Godot without GitHub: takes the newest Godot 4 from Ubuntu's own archive (packages are signature checked) and leaves it in APPS_DIR/godot, where run_lab.sh finds it.
# Usage: lab/godot_from_ubuntu.sh APPS_DIR [UBUNTU_SERIES]   Needs root, about 1 GB and archive.ubuntu.com. The version can be a little behind the official one; note it in the report.
set -euo pipefail
A=$(mkdir -p "$1" && cd "$1" && pwd); R="$A/godot_root"; M=http://archive.ubuntu.com/ubuntu; N=${2:-tenacious}
if [ -x "$A/godot" ]; then "$A/godot" --version; exit; fi
command -v debootstrap > /dev/null || apt-get install -y -qq debootstrap ubuntu-keyring > /dev/null
[ -e "/usr/share/debootstrap/scripts/$N" ] || ln -s gutsy "/usr/share/debootstrap/scripts/$N"
debootstrap --keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg --variant=minbase --components=main,universe --include=godot "$N" "$R" "$M" > "$A/godot_root.log" 2>&1 || { tail -3 "$A/godot_root.log"; exit 1; }
L="$R/usr/lib/x86_64-linux-gnu"; printf '#!/bin/sh\nexec "%s" --library-path "%s:%s/pulseaudio" "%s" "$@"\n' "$L/ld-linux-x86-64.so.2" "$L" "$L" "$R/usr/bin/godot" > "$A/godot"; chmod +x "$A/godot"; "$A/godot" --version
