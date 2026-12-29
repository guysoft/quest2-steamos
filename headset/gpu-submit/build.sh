#!/bin/bash
# Package just the upstream submit allocation fix for the v0.1 headset.
set -euo pipefail
[[ $# == 2 ]] || { echo "usage: $0 q2msm.zip OUTPUT.tar" >&2; exit 2; }
echo "476fc29864e43c2d586cf706138e69cd0f93193b56f11b2dc6fe4d1bed4b0b2e  $1" | sha256sum -c -
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
module=usr/local/lib/q2-gpu/q2msm.ko
conf=usr/local/lib/systemd/system/q2-desktop.service.d/gpu-submit.conf
mkdir -p "$work/$(dirname "$module")" "$work/$(dirname "$conf")"
unzip -p "$1" kernel/q2msm/q2msm.ko > "$work/$module"
echo "f2e248f1b7c494a2f3c6b69a9099f67e859e0993fbfe21e6f6913ef7f9aea358  $work/$module" | sha256sum -c -
cat > "$work/$conf" <<'EOF'
[Service]
# q2desktop-start loads the GPU module after staging the Adreno firmware.
BindReadOnlyPaths=-/usr/local/lib/q2-gpu/q2msm.ko:/usr/lib/q2/q2msm.ko
EOF
chmod 644 "$work/$module" "$work/$conf"
tar --owner=0 --group=0 --mtime=@0 -C "$work" -cf "$2" "$module" "$conf"
sha256sum "$2"
