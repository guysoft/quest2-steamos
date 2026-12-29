#!/bin/bash
# Backport the controller fix without changing the v0.1 display or pose pipeline.
set -euo pipefail
umask 022
[[ $# == 2 || ( $# == 3 && $3 == --floor ) ]] ||
    { echo "usage: $0 v0.1/driver_q2hmd.cpp OUTPUT.tar [--floor]" >&2; exit 2; }
src=$(realpath -e "$1")
out=$(realpath -m "$2")
cd "$(dirname "$0")/../.."
[[ $(sha256sum < "$src" | cut -d' ' -f1) == a280b2de0dbe92f87bbad04b99da9401730919b3a05724423dc1482a2563efda ]] ||
    { echo 'Expected upstream v0.1 driver_q2hmd.cpp' >&2; exit 1; }
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
lib=usr/local/lib
driver=$lib/q2-controllers/driver_q2hmd.so
conf=$lib/systemd/system/q2-vr.service.d/controllers.conf
mkdir -p "$work/$lib/q2-controllers"
install -Dm644 headset/controllers/controllers.conf "$work/$conf"
patch --batch --fuzz=0 -o "$work/driver.cpp" "$src" < headset/controllers/position.patch
files=("$driver" "$conf")
if [[ ${3:-} == --floor ]]; then
    patch --batch --fuzz=0 "$work/driver.cpp" < headset/floor/driver.patch
    install -m644 headset/floor/floor.py "$work/$lib/q2-controllers/"
    units=$lib/systemd/system
    install -m644 headset/floor/q2-floor.service "$work/$units/"
    mkdir -p "$work/$units/multi-user.target.wants"
    ln -s ../q2-floor.service "$work/$units/multi-user.target.wants/"
    files+=("$lib/q2-controllers/floor.py" "$units/q2-floor.service" "$units/multi-user.target.wants/q2-floor.service")
fi
hmd=image/src/hmd
flags=(--target=aarch64-linux-gnu -shared -nostdlib -ffreestanding -fuse-ld=lld)
clang "${flags[@]}" -Wl,-soname,libc.so.6 -o "$work/libc.so.6" "$hmd/libcstub.c"
clang++ "${flags[@]}" -O2 -fPIC -fno-exceptions -fno-rtti -fno-threadsafe-statics \
    -fno-math-errno -fno-stack-protector -fvisibility=hidden -std=c++17 \
    -isystem "$hmd/stub" -I"$hmd" -Wl,--version-script="$hmd/exports.map" \
    -Wl,-soname,driver_q2hmd.so -Wl,-z,defs -o "$work/$driver" "$work/driver.cpp" "$work/libc.so.6"
tar --owner=0 --group=0 --mtime=@0 -C "$work" -cf "$out" "${files[@]}"
sha256sum "$out"
