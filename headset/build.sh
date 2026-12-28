#!/bin/bash
# Rebuild the reference headset locally. No root, flashing or device access.
set -euo pipefail
export LC_ALL=C
[[ $# == 2 ]] || { echo "usage: $0 path/to/boot_steamos.img NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
base=$(realpath -e "$1")
out=$(realpath -m "$2")
cd "$(dirname "$0")/.."
source_hash=9a36770c9292afd9a415ec1bba084bfcf58b3026f61bef573f9c539b89fce137
[[ $(sha256sum < "$base" | cut -d' ' -f1) == "$source_hash" ]] ||
    { echo 'Expected upstream v0.1 internal boot_steamos.img' >&2; exit 1; }
mkdir "$out"
work=$(mktemp -d "$out/.build.XXXXXX")
trap 'rm -rf -- "$work"' EXIT

python3 scripts/unpack_boot.py "$base" "$work" > "$work/header.txt"
gzip -dc "$work/ramdisk.cpio.gz" | cpio --quiet -i --to-stdout init |
    sed -f headset/boot/slot.sed -f headset/boot/usb.sed > "$work/init"
sh -n "$work/init"
grep -qx 'ExecStart=/usr/bin/q2usbpc --serial' "$work/init"
grep -q '^until q2_mark_boot_a .*q2-slot.log' "$work/init"
grep -q 'automatic serial on' "$work/init"
island=image/src/island/q2island.sh
sh -n "$island"
grep -q 'unshare -m -n' "$island"
python3 image/tools/inject_boot.py --in "$base" --out "$work/layered.img" \
    --file "$work/init:init:755" --file "$island:usr/share/q2vr/island/q2island.sh:755"
python3 image/tools/flatten_boot.py --in "$work/layered.img" --out "$out/boot.img"
[[ $(stat -c %s "$out/boot.img") -le $((80*1024*1024)) ]]

# Git tracks the executable bit but not all of the installed permission bits.
# Store only the payload and the three links, not their parent directories.
cp -a headset/rootfs "$work/rootfs"
(
    cd "$work/rootfs"
    chmod 775 usr/local/lib/q2-boot/{xterm,start-vr}
    chmod 664 usr/local/lib/q2-boot/*.service.d/boot.conf
    chmod 644 usr/local/lib/systemd/system/q2-vr-dashboard.service var/lib/q2/eyeswap
    find usr var \( -type f -o -type l \) -print0 | sort -z |
        tar --no-recursion --format=gnu --owner=0 --group=0 --mtime=@0 -cf "$out/overlay.tar" --null -T -
)
(
    cd "$out"
    sha256sum boot.img overlay.tar | tee SHA256SUMS
)
