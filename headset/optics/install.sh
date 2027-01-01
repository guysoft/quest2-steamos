#!/bin/bash
# Extract the archive in a new directory and run this script there as root.
set -euo pipefail
cd "$(dirname "$0")"
app=/home/steamos/Games/OpticsLab
player=/home/steamos/Games/TempoVRWorkout/TempoVR
unit=/usr/local/lib/systemd/system/q2-optics.service
test ! -e "$app"
test ! -e "$unit"
test -x "$player"
cc -Wall -Werror -O2 -shared -fPIC views.c -o views.so
install -d "$app/layers" "$app/.godot"
install -d -o steamos -g steamos -m700 "$app/cache" "$app/sessions"
install -m755 "$player" "$app/OpticsLab"
install -m755 play "$app/"
install -m644 menu.py project.godot *.gd *.gdshader lab.tscn *.png "$app/"
install -m644 views.so optics.json "$app/layers/"
printf '[global]\nlist=[]\n' >"$app/.godot/global_script_class_cache.cfg"
install -m644 q2-optics.service "$unit"
ln -s ../q2-optics.service "$(dirname "$unit")/multi-user.target.wants/q2-optics.service"
systemctl daemon-reload
systemctl start q2-optics.service
