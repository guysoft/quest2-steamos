# SteamVR startup display

`headset/rootfs/` mirrors the persistent SteamOS paths. The `q2-desktop`
drop-in inserts a wrapper ahead of `xterm` in the service's search path.
Only the original startup banner is replaced, once per boot. The display
shows elapsed kernel uptime, tracking, SteamVR and dashboard progress.
After two minutes it reports the delay and returns to the desktop.
Desktop-only mode and ordinary terminals still use the system executable.

Keep the symlink as a link when staging the tree. To disable this feature,
move `q2-desktop.service.d/q2-boot.conf` out of `/usr/local/lib/systemd/system/`
and reboot. The early location matters: `/etc` is overlaid too late.
