# Head rotation prediction on the reference v59 headset

The named `TrackingServiceHeadTracker` on this device reports head-relative
angular velocity. The v0.1 bridge interpreted it as world-relative before
extrapolating orientation, then converted it to head coordinates a second
time for the driver. This can make a turn look like a roll.

This backports the angular frame check from [desk-420](https://github.com/URFAVF3MBOY/quest2-steamos/commit/a8c22af221f5c1c42051561973cfda0a1e6e0602)
to the v0.1 bridge. It compares angular velocity against quaternion changes
in both frames. Unlike upstream, this overlay starts in head coordinates
based on the measured v59 recording, and requires a 1% score margin after
200 moving samples. An ambiguous window starts another comparison. Once
decided, it logs the result and holds it until the bridge restarts.
The correction runs before extrapolation. Linear velocity, controller
poses, eye offsets and the driver's full turn-rate prediction are unchanged.

## Install

Run `headset/head-motion/build.sh head-motion.tar` from the repository root
with clang and lld. Transfer the archive to the headset, verify its SHA-256
against the build output, and run as root with games closed:

```sh
(
  set -e
  echo '32d2dfa433dbebfa76aa5772fc0fac7343ccf976b86f73ebc46cf93fa5ee93ba  /usr/share/q2vr/island/q2metapose' | sha256sum -c -
  test ! -e /usr/local/lib/q2-motion
  test ! -e /usr/local/lib/systemd/system/q2-island.service.d/angular-frame.conf
  tar -xpf head-motion.tar -C /
  systemctl daemon-reload
  systemctl reboot
)
```

The read-only bind is scoped to `q2-island.service`. Compare
`sha256sum /proc/$(pgrep -xo q2metapose)/exe /usr/local/lib/q2-motion/q2metapose`.
After turning and nodding while facing different directions, check
`grep desk-420 /var/log/q2/metapose.txt`. To roll back, move
`angular-frame.conf` outside the drop-in directory and reboot.

## Replay

Build `cc -O2 headset/head-motion/replay.c -o /tmp/q2-replay` on the host.
Run `/tmp/q2-replay < motion.txt > world.txt` with a recording from
`tools/q2motion_capture.py` on the integration branch. Compare the **room**
rows of `python3 tools/q2motion.py` on both files: the converted output
already uses the world frame. No recordings are included.

On the reference 24,930-row recording the detector selected HEAD at
row 705, and WORLD on the converted data. Moving, fully tracked samples
gave 50.51 → 0.80 °/s RMS rate error and 0.725 → 0.117° mean extrapolation
error at 16 ms. These are offline tracker comparisons, not measurements
of optical distortion or motion-to-photon latency.
