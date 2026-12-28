# Start SteamVR when KMS and tracking are ready

The v0.1 launcher waits up to 60 seconds for `q2blit -G` and `q2warp`.
On the tested headset `q2blit -K` is already serving the display. The
`q2-vr` drop-in in `headset/rootfs/` runs a wrapper that adds an alternate
readiness check to a temporary copy of `q2vrd`. It checks the KMS socket,
ready file, GL setup, blitter, tracker process and pose log. The original
GPU test and timeout remain in place.

On two consecutive boots, Steam attached at 88 s before the change and
65 s after it. Look for `KMS and tracking ready` in `kmsg-current.log`.
These are observations, not a startup guarantee. To revert, move
`/usr/local/lib/systemd/system/q2-vr.service.d/q2-boot.conf` aside and reboot.
