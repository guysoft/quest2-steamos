#!/bin/bash
# Compare a local build with the running headset, without writing to it.
set -euo pipefail
[[ $# == 1 ]] || { echo "usage: $0 OUTPUT_DIRECTORY" >&2; exit 2; }
out=$(realpath -e "$1")
cd "$(dirname "$0")/.."
size=$(stat -c %s "$out/boot.img")
[[ $size -gt 0 && $size -le $((80*1024*1024)) ]]
hash=$(sha256sum < "$out/boot.img" | cut -d' ' -f1)
checks=$(
    cd headset/rootfs
    find usr var -type f -print0 | sort -z | xargs -0 sha256sum | base64 -w0
)
links=$(
    cd headset/rootfs
    find usr var -type l -printf '%p %l\n' | sort | base64 -w0
)
audit=$(base64 -w0 <<EOF
set -eo pipefail
cd /
test "\$(cat /proc/1/comm)" = systemd
head -c $size /dev/disk/by-partlabel/boot_a | sha256sum | grep -F '$hash  -'
echo $checks | base64 -d | sha256sum -c -
echo $links | base64 -d | while read -r path target; do
    test "\$(readlink "\$path")" = "\$target" && test -e "\$path" || exit 1
    echo "\$path: OK"
done
test ! -e /var/lib/q2/usb-host
systemctl is-active --quiet q2-vr-dashboard
EOF
)
tools/q2sh "echo $audit | base64 -d | bash"
