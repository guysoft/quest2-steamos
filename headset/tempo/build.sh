#!/bin/bash
set -euo pipefail
if [[ $# != 3 || -e $3 ]]; then
    echo "usage: $0 tempovr.apk linux_release.arm64 NEW_DIRECTORY" >&2
    exit 2
fi
src=$(dirname "$(realpath "$0")")
out=$3
mkdir -p "$out/layers"
python3 "$src/pack.py" "$1" "$out/TempoVR.pck"
install -m755 "$2" "$out/TempoVR"
for name in play icon; do
    rsvg-convert "$src/$name.svg" -o "$out/$name.png"
done
cp "$src"/{play,menu.py,scale.c,override.cfg,TempoVRWorkout.desktop,q2-tempo.service,tempo.conf,install.sh} "$out/"
cp "$src/scale.json" "$out/layers/"
