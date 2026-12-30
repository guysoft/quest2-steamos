# 120 Hz SteamVR on the v0.1 Quest 2 headset

This optional overlay targets the [internal v0.1 setup](../README.md).
The headset starts with the bootloader's 90 Hz scanout even though the
active DRM mode says 120 Hz. Re-selecting that same mode does nothing.
The launcher requests the driver's 90 Hz mode first, then its 120 Hz mode.
Both are atomic mode changes on the existing split display, using the
descriptor that `q2kms` already shares with `q2blit`.

The launcher checks the measured vblank rate and both encoder underrun
counters before starting SteamVR at 120 Hz. The v0.1 Vulkan layer normally
assumes 11.111 ms between KMS flips without the GPU warp's shared clock.
The patch uses 8.333 ms at 120 Hz, including for the present histogram.
The HMD driver and SteamVR preference both use 120. This does not force
applications to render 120 frames per second or enable frame synthesis.

At 120 Hz the default compositor scale is 45% (864 x 1648, upscaled to
1920 x 3664). This trades sharpness for time to finish each frame. An
explicit `/var/lib/q2/panelscale` still wins. For example, set it to `65`
to compare at the original resolution. The default in 90 Hz mode is 65%.

At 120 Hz the launcher also halves the driver's recommended width from
1440 to 720 for dashboard rendering. SteamVR's app supersampling uses pixel
area, so the launcher sets it to 4.0 to preserve the 1440 x 1540 app target.
An existing `/var/lib/q2/vrscale` or explicit `Q2VR_RT` bypasses the pair.
To compare with the previous defaults, create `vrscale` containing `1.0`
if absent and reboot. Move it aside and reboot to re-enable the pair.

With the dashboard open on a stationary Quest 2, the original target gave
about 96 flips/s and 960 wide gave 101–103. At 720 wide, eight 128-frame
samples over two boots showed four dropped frames in total, with 119.4–120.0
flips/s in the corresponding ten-second windows. Check text clarity and
motion while wearing the headset. Tempo Expert still submitted 604 x 646
per eye at 28% (114.1 and 117.7 FPS in two 45-second runs).

## Physical IPD slider

At 120 Hz, `read-ipd` samples the Quest 2 slider at SteamVR startup.
It reads the three factory ADC values from the tracking process's
read-only persist mount. At least 14 of 21 readings must fall within
one third of the smallest stop spacing from the same factory value.
On missing or ambiguous data the launcher keeps the stock position 2.
An explicit `/var/lib/q2/ipdpos` takes precedence; `/var/lib/q2/ipdmm`
overrides eye separation independently. Move overrides aside to use
the sensor, then restart SteamVR. Restart again after moving the lenses.

Check `/run/q2-hz.log` for the selected stop and `vrserver.txt` for the
active projection and separation. The driver uses its existing 58/63/68 mm
profiles, not per-unit optical offsets. The narrow stop was verified
physically and via OpenVR; the other stops were tested with synthetic ADC
samples only.

## Build and install

From the checkout root with Bash, clang, lld, GNU patch, tar and Vulkan
headers (`VULKAN_INCLUDE` defaults to `/usr/include`):

```sh
curl -fL https://raw.githubusercontent.com/URFAVF3MBOY/quest2-steamos/0a7efbd3734ab4289d4b36f77002a0877d75adef/image/src/layer/q2vrdisplay.c -o ../q2vrdisplay-v01.c
headset/refresh/build.sh ../q2vrdisplay-v01.c ../refresh.tar
tar -tvf ../refresh.tar
```

The build checks the upstream source hash. It does not flash the headset.
Transfer `refresh.tar` to the headset. Back up `/usr/local/lib/q2-boot/start-vr`
and any existing `/usr/local/lib/q2-hz` or `/var/lib/q2/panelhz` first.
As root on the headset, with the base overlay already installed:

```sh
tar -xpf refresh.tar -C /
echo 120 > /var/lib/q2/panelhz
systemctl reboot
```

## Verify and revert

From the PC with SteamVR running:

```sh
tools/q2sh 'cat /run/q2-hz.log; /usr/local/lib/q2-hz/q2hz.py status --seconds 10'
tools/q2sh 'grep -ahE "vblank ticks|zero-copy:|present intervals" /var/log/q2/vrlogs/*stdout.txt | tail -12'
```

Check the measured rate, the 8.333 ms KMS tick and actual flip counts
separately. SteamVR can pause presentation in standby. `q2hz.py check`
does DRM TEST_ONLY checks. Leave live switches to the launcher at session
boundaries; manual switches do not retime an already running compositor.

On the reference headset, the first 90 Hz transition logged a DSI command
timeout and FIFO underflow. The subsequent 120 Hz mode measured 120.03 Hz,
with unchanged encoder underrun counters and a clean lens-camera picture.
Stopping SteamVR returned to 90.04 Hz. In uninterrupted SteamVR samples
with standby paused, 45% scale reached 119.9–120 flips/s in steady 10-second
windows (116.6/s in the first minute including startup), 50% reached 115
and 55% about 107. These are compositor measurements on an idle scene,
not game FPS or a thermal endurance test. On two successive boots SteamVR
selected 120 Hz and the panel measured 120.03 Hz.

The launcher restores the driver's 90 Hz mode on normal SteamVR exit.
To return to stock startup timing, set `panelhz` to `90` and reboot:

```sh
tools/q2sh 'echo 90 > /var/lib/q2/panelhz && sync && systemctl reboot'
```

With the option off or absent the stock v0.1 launcher reads its usual
`vrhz` setting (90 by default). The USB console remains available.
