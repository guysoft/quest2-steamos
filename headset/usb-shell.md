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
