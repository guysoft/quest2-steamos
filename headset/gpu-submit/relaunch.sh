#!/bin/bash
# Run on the headset as root with SteamVR up and Tempo closed.
# Use the installed launcher, but ask Godot to exit normally after 1100 frames.
set -euo pipefail
cd /home/steamos/Games/TempoVRWorkout
count=${1:-6}
[[ $count =~ ^[1-9][0-9]?$ ]]
grep -qx running /tmp/q2vr/state
! pgrep -x TempoVR || exit 1
pid=$(pgrep -xo vrcompositor)
start=$(date +%s)
dir=$(mktemp -d /var/log/q2/cycle.XXXX)
echo "$dir"
user() { runuser -u steamos -- env HOME=/home/steamos XDG_RUNTIME_DIR=/run/user/1000 DISPLAY=:2 "$@"; }
audio() { user pactl "$@" 2>/dev/null; }
mute=$(audio get-sink-mute @DEFAULT_SINK@)
grep -qF -- '--print-fps >play.log 2>&1' play
finish() {
    echo "cycle$start-end set power pauseCompositorOnStandby 1" >/tmp/q2dashreq
    journalctl -k --since "@$start" >"$dir/kernel"
    cp /var/log/q2/vrlogs/{vrcompositor,vrserver-stdout,vrdash}.txt "$dir/" || :
    if [[ $mute == 'Mute: no' ]]; then audio set-sink-mute @DEFAULT_SINK@ 0; fi
}
trap finish EXIT
audio set-sink-volume @DEFAULT_SINK@ 3%
audio set-sink-mute @DEFAULT_SINK@ 1
echo "cycle$start set power pauseCompositorOnStandby 0" >/tmp/q2dashreq
sleep 1
for i in $(seq 1 "$count"); do
    grep -qx running /tmp/q2vr/state
    kill -0 "$pid"
    ! pgrep -x TempoVR || exit 1
    temp=$(cat /sys/class/power_supply/battery/temp)
    echo "$(date +%T) launch=$i temp=$temp compositor=$pid"
    test "$temp" -lt 440
    cat /proc/buddyinfo
    echo "cycle$start-$i open" >/tmp/q2dashreq
    sleep 3
    user env LD_LIBRARY_PATH=/opt/steamvr/bin/linuxarm64:/opt/q2gpu/lib /opt/steamvr/bin/linuxarm64/vrcmd --hidedashboard
    sed -e 's|^cd .*|cd /home/steamos/Games/TempoVRWorkout|' \
        -e 's/--print-fps >play.log 2>\&1/--print-fps --quit-after 1100/' play |
        user timeout 45 bash >"$dir/$i.log" 2>&1
    grep -q 'OpenXR focused state' "$dir/$i.log"
    grep 'Project FPS:' "$dir/$i.log" | tail -3
    sleep 5
done
test "$(pgrep -xo vrcompositor)" = "$pid"
if journalctl -k --since "@$start" | grep -E 'gem_submit failed|vrcompositor: .*fatal signal'; then exit 1; fi
