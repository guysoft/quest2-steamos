# PC-side USB shell

On Linux run `tools/q2sh 'id; cat /proc/1/comm'` as a user with access to
the Quest serial port. It waits for the device, locks it, retries only the
handshake and sends the command once. `systemd` indicates SteamOS; `init`
indicates the early fallback console. It requires an existing root prompt.

`Q2_WAIT` is the discovery/handshake deadline (60 seconds by default).
`Q2_TIMEOUT` is the idle read timeout (30 seconds). A disconnect after a
command is sent does not tell you whether the command finished.

## Stereo screenshot

Run `tools/q2panelshot.py game.png` on the PC while SteamVR is displaying
the scene. Use a new filename for each shot. This reads the active KMS
buffer over USB, including SteamVR overlays and lens distortion. The PNG
shows both eyes upright, left then right with the reference `eyeswap=1`
setting. At 45% compositor scale it is 1648×864, before panel upscaling.
Standby can leave a stale frame. This is a snapshot, not a frame counter.

Requires Python 3 on the PC and the v0.1 SteamOS `q2kms` scaled display.
The reader uses its own DRM descriptor and sends the compressed image via
`Q2_BULK=1` (buffered USB shell reads). It does not change display modes,
save images on the headset, or require network access.

## Optional Wi-Fi snapshots

On this v0.1 development image, run `tools/q2-panelshot-pair` once with
USB connected. It installs a separate SSH endpoint on IPv4 port 2222,
authorizes this PC's `~/.ssh/id_ed25519.pub`, and pins the new host key
over USB in `~/.config/q2panelshot/known_hosts`. Use the matching private
key or SSH agent. No passwords, shell sessions, PTYs or forwarding are
enabled. The forced command only returns one frame for `snapshot`.

```sh
tools/q2panelshot.py --wifi view.png
Q2_HOST=192.0.2.1 tools/q2panelshot.py --wifi another.png
```

The default host is `frame.local`. Substitute the current headset address
if mDNS is unavailable. The headset runs the reader as root because
the DRM device only gives a readable handle to a privileged caller.
The Wi-Fi and USB tools decode the same compressed scanout on the PC.

To stop Wi-Fi capture run `tools/q2sh 'systemctl stop q2-panelshot'`.
To keep it off after reboot, also move the `q2-panelshot.service` symlink
out of `/usr/local/lib/systemd/system/multi-user.target.wants/`. The
private host key and paired public key live in `/var/lib/q2/panelshot/`.
