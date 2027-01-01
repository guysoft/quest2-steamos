#!/bin/bash
set -euo pipefail
out=$(realpath -m "${1:?usage: build.sh OUTPUT.tar}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for name in play icon; do
    rsvg-convert "$name.svg" -o "$work/$name.png"
done
sed -e 's/TempoVRWorkout/OpticsLab/g' -e 's/menu.py$/menu.py --optics/' \
    ../tempo/q2-tempo.service > "$work/q2-optics.service"
cp ../tempo/menu.py play project.godot *.gd *.gdshader lab.tscn optics.json views.c install.sh "$work/"
tar --owner=0 --group=0 --sort=name --mtime=@0 -C "$work" -cf "$out" .
sha256sum "$out"
