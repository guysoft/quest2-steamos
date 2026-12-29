# TempoVRWorkout on the standalone Quest 2

With SteamVR running, short-press **Menu on the left controller** to
open the TempoVRWorkout tab, then point at **Play** and pull the trigger.
If the dashboard is already open, select the pulse icon in the dashboard,
or close it first. The right Oculus button toggles the usual dashboard.
Holding a button still recenters. Play starts the game's own menu without
a time limit. The first launch can spend over a minute compiling shaders.
The launcher sets the default output to 3% and respects mute.

This targets the [v0.1 development headset](../README.md) with SteamVR
2.17.10, the [120 Hz overlay](../refresh/README.md) and Xwayland `:2`.
The local dashboard tab needs no Steam login. A desktop shortcut is also
installed for sessions with SteamVR already running.

## Rebuild

Use your own [TempoVRWorkout](https://github.com/guysoft/TempoVRWorkout)
Godot 4.6 APK, a Godot 4.7.2 Linux ARM64 release template, Python 3 and
`rsvg-convert`. From the repository root on the PC:

```sh
headset/tempo/build.sh /path/to/tempovr.apk \
    ~/.local/share/godot/export_templates/4.7.2.stable/linux_release.arm64 \
    ../tempo-out
tar -C ../tempo-out -cf ../tempo.tar .
```

`pack.py` writes a Godot PCK from the exported assets, omitting the
Android command line, vendor extension and unavailable editor helper.
It keeps the packaged main scene. The build contains your game data;
keep it private. No game assets or engine binaries are in this repo.

Transfer the archive to a trusted root-owned directory on the headset.
For a **new** installation, extract it there and run `bash install.sh`
as root, then reboot. The install needs the headset's gcc and OpenXR
headers. It checks the v0.1 dashboard helper hash and expects unused
installation paths. Back up any previous installation first.

## How it works

- `q2-tempo.service` registers a SteamVR dashboard overlay using OpenVR
  `IVROverlay_028`. Play calls `vrcmd --hidedashboard` before launch.
  `ShowDashboard(NULL)` showed the last tab on this build, leaving
  OpenXR visible but unfocused. A service-local copy of `q2vrdash`
  uses the same fix for controller and bench close requests.
- The dashboard helper can start even if the Steam client exits.
  `/var/lib/q2/extlinear` and the game and dashboard environments select
  the same external Vulkan image layout. Mismatched images showed static.
- `scale.c` changes only this game's recommended OpenXR eye size.
  The desktop multiplier otherwise produces 2160×2310 per eye. The
  default `TEMPO_PERCENT=28` yields 604×646 per eye. The requested
  320×180 X11 window is separate; the game may resize it after XR
  initialization. `taskset` keeps the game on CPUs 4–5 and leaves
  CPUs 6–7 for the compositor. `override.cfg` disables synthesis,
  depth submission, foveation and MSAA.

## Measurements

45-second runs of the bundled Expert test on the same headset, with
OpenXR focus, 120 Hz physics, 120 Hz panel and 45% compositor scale.
The test harness counted successful stereo `xrEndFrame` submissions.
The p95 column uses Godot process intervals after the first five seconds.

| Eye size | Setup | Stereo submissions/s | p95 interval |
| --- | --- | ---: | ---: |
| 604×646 | Default window | 104.0 | 16.85 ms |
| 604×646 | `--windowed --resolution 320x180` | 113.6 | 13.15 ms |
| 604×646 | Windowed, CPUs 4–5 | 118.1 | 9.94 ms |
| 561×600 | Windowed, CPUs 4–5 | 118.7 | 10.13 ms |
| 604×646 | Windowed, synthesis + depth, default CPUs | 75.4 | 18.78 ms |

At 604×646 on CPUs 4–5 the compositor reported 120.1, 120.0 and 120.0
flips/s in consecutive ten-second windows. Some game frames were still
repeated or missed. These are short unattended measurements, not a
controller latency test or a comparison with stock Quest OS.
With the installed affinity, 1.83% of sampled process intervals exceeded
12.5 ms after warm-up, down from 14.07% with the default window and CPU
placement. The SteamVR dashboard by itself can still fall below 120
flips/s. Reducing the compositor to 40% did not resolve that, so the
reference setup keeps the sharper 45% setting.

## Verify or revert

Check `journalctl -u q2-tempo` for `TempoVRWorkout tab ready`. After
launch, look for `OpenXR focused state` and the target size in
`/home/steamos/Games/TempoVRWorkout/play.log`. Use
[`q2panelshot.py`](../usb-shell.md) while wearing the headset to see
what is actually in view.

To revert, stop `q2-tempo`, move the following aside under
`/usr/local/lib/systemd/system/` and reboot:

- `multi-user.target.wants/q2-tempo.service` and `q2-tempo.service`
- `q2-vr.service.d/tempo.conf` and `q2-vr-dashboard.service.d/tempo.conf`

Also move aside `/var/lib/q2/extlinear` if created for this app,
`/usr/local/lib/q2-tempo`, `~/Games/TempoVRWorkout` and
`~/.local/share/applications/TempoVRWorkout.desktop` (home of `steamos`).
Keep the game directory and user data if you have added levels or saves.
