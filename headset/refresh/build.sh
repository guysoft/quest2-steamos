#!/bin/bash
# Build the optional v0.1 120 Hz overlay. No sysroot or device access needed.
set -euo pipefail
umask 022
[[ $# == 2 ]] || { echo "usage: $0 v0.1/q2vrdisplay.c OUTPUT.tar" >&2; exit 2; }
src=$(realpath -e "$1")
out=$(realpath -m "$2")
cd "$(dirname "$0")/../.."
[[ $(sha256sum < "$src" | cut -d' ' -f1) == fde21e37055b8358b46194e6531e7e14a4f4536f9e8eda3c3beecbbee12dc1bd ]] ||
    { echo 'Expected upstream v0.1 q2vrdisplay.c' >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
lib=$work/usr/local/lib
mkdir -p "$lib/q2-hz" "$lib/q2-boot"
patch --batch --fuzz=0 -o "$work/q2vrdisplay.c" "$src" < headset/refresh/layer.patch
cc=(clang --target=aarch64-linux-gnu -shared -nostdlib -ffreestanding -fuse-ld=lld)
"${cc[@]}" -Wl,-soname,libc.so.6 -o "$work/libc.so.6" image/src/layer/libcstub.c
"${cc[@]}" -O2 -fPIC -fno-stack-protector -fvisibility=hidden -I"${VULKAN_INCLUDE:-/usr/include}" \
    -Wl,-soname,libq2vrdisplay.so -Wl,-z,defs -o "$lib/q2-hz/libq2vrdisplay.so" "$work/q2vrdisplay.c" "$work/libc.so.6"
install -m 755 headset/refresh/{run-vr,read-ipd} headset/q2hz.py "$lib/q2-hz/"
install -m 775 headset/rootfs/usr/local/lib/q2-boot/start-vr "$lib/q2-boot/"
tar --sort=name --owner=0 --group=0 --mtime=@0 -C "$work" -cf "$out" usr/local/lib/q2-boot/start-vr usr/local/lib/q2-hz
sha256sum "$out"
