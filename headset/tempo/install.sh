#!/bin/bash
# Run from the trusted build directory on the v0.1 headset as root.
set -euo pipefail
cd "$(dirname "$0")"
units=/usr/local/lib/systemd/system
app=/home/steamos/Games/TempoVRWorkout
desktop=/home/steamos/.local/share/applications/TempoVRWorkout.desktop
dash=/usr/local/lib/q2-tempo/q2vrdash
test "$EUID" = 0
test ! -e "$app"
test ! -e "$desktop"
test ! -e "$dash"
test ! -e "$units/q2-tempo.service"
test ! -e "$units/q2-vr.service.d/tempo.conf"
test ! -e "$units/q2-vr-dashboard.service.d/tempo.conf"
test -x /opt/steamvr/bin/linuxarm64/vrcmd
test -x ./TempoVR && test -s TempoVR.pck || exit 1
echo 'f2db01a1c9abf72a307bc6153eb4763fef158b8fd4e91951783a76ece9854bed  /usr/bin/q2vrdash' | sha256sum -c -
gcc -Wall -Werror -fPIC -shared -O2 -o layers/scale.so scale.c
runuser -u steamos -- mkdir -p "$app/layers" "$(dirname "$desktop")"
install -o steamos -g steamos -m755 TempoVR play "$app/"
install -o steamos -g steamos -m644 menu.py *.png override.cfg TempoVR.pck "$app/"
install -o steamos -g steamos -m644 layers/scale.{json,so} "$app/layers/"
install -o steamos -g steamos -m644 TempoVRWorkout.desktop "$desktop"

# Only the SteamVR service sees this copy of the boot-generated helper.
# Left Menu opens Tempo directly; right Oculus opens the normal dashboard.
install -d "$(dirname "$dash")" "$units/q2-vr.service.d"
sed -e '/^import ctypes/a import subprocess\ndef hide():\n    subprocess.run(["/opt/steamvr/bin/linuxarm64/vrcmd", "--hidedashboard"], check=False)' \
    -e 's/show(None); log/hide(); log/' \
    -e "s/show(b''); log/show(b'q2.tempovr.workout' if h == 'left' else b''); log/" \
    -e "s/show(b'' if rq\\[1\\] == 'open' else None)/show(b'') if rq[1] == 'open' else hide()/" \
    /usr/bin/q2vrdash > "$dash"
python3 -m py_compile "$dash"
printf '[Service]\nBindReadOnlyPaths=%s:/usr/bin/q2vrdash\n' "$dash" > "$units/q2-vr.service.d/tempo.conf"
install -Dm644 tempo.conf "$units/q2-vr-dashboard.service.d/tempo.conf"
install -m644 q2-tempo.service "$units/"
ln -s ../q2-tempo.service "$units/multi-user.target.wants/q2-tempo.service"
touch /var/lib/q2/extlinear
systemctl daemon-reload
echo "Reboot to start the dashboard tab with the matching SteamVR image layout."
