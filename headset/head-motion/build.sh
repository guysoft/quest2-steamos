#!/bin/bash
set -euo pipefail
umask 022
out=$(realpath -m "${1:?usage: build.sh OUTPUT.tar}")
cd "$(dirname "$0")"
src=../../tracking-kit/source/metapose.c
echo "2d2a87f9add2ecbe2cbfcd6d63c0a46ca118c55f703d94cf6fdd5652ca61424b  $src" | sha256sum -c -
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
lib=$work/usr/local/lib
mkdir -p "$lib/q2-motion" "$lib/systemd/system/q2-island.service.d"
patch --batch --fuzz=0 -o "$work/metapose.c" "$src" <metapose.patch
clang --target=aarch64-linux-gnu -O2 -static -nostdlib -ffreestanding \
    -fno-stack-protector -fno-builtin -fuse-ld=lld -fno-math-errno -I. \
    -o "$lib/q2-motion/q2metapose" "$work/metapose.c"
cat >"$lib/systemd/system/q2-island.service.d/angular-frame.conf" <<'EOF'
[Service]
BindReadOnlyPaths=-/usr/local/lib/q2-motion/q2metapose:/usr/share/q2vr/island/q2metapose
EOF
tar --sort=name --owner=0 --group=0 --mtime=@0 -C "$work" -cf "$out" \
    usr/local/lib/q2-motion/q2metapose usr/local/lib/systemd/system/q2-island.service.d/angular-frame.conf
sha256sum "$lib/q2-motion/q2metapose" "$out"
