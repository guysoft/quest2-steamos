# Recover the SteamVR dashboard

On this SteamOS build `vrwebhelper` failed to get a GLX visual on Xvfb
`:0`. Gamescope's GPU-backed Xwayland display `:2` worked with the Quest
Vulkan layer enabled. The fallback unit in `headset/rootfs/` waits for
Steam, dashboard input and the X socket and leaves a running helper alone.
The display number, SteamOS account and library paths are build-specific.

The relative link under `multi-user.target.wants` enables the unit early.
Check `systemctl status q2-vr-dashboard` and the `InitialOverlayToAutoShow`
entry in `/var/log/q2/vrlogs/vrwebhelper_systemui.txt`. To revert, move
the enablement link aside and reboot.
