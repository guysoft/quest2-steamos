# Quest 2 development headset

`integration/headset` combines the twenty-two branches below. The reference device
is an unlocked Quest 2 on v59, running SteamOS from internal storage on
slot A. Its **boot image** is based on the upstream [v0.1 release](https://github.com/URFAVF3MBOY/quest2-steamos/releases/tag/v0.1).
The **SteamOS overlay** contains the additional files installed on the root
filesystem. Both parts are needed to reproduce the setup.

The reference device also uses the [120 Hz SteamVR overlay](refresh/README.md).
Build the base below, then install the additional overlay and set `panelhz`
to `120`. Without it the base boots at 90 Hz.

The [GPU submit fix](gpu-submit/README.md), [OpenXR controller fix](controllers/README.md),
[floor measurement](floor/README.md), [TempoVRWorkout dashboard tab](tempo/README.md) and
[Wi-Fi snapshots](usb-shell.md#optional-wi-fi-snapshots) are separate
installs. USB screenshots work directly from this checkout.

## Review one feature

Each branch link opens its diff. The headset changes start at upstream
`cdda29c`. The audit builds on the PC USB shell, and the Wi-Fi test builds
on the audit. The 120 Hz branch builds on the previous integration (`5b6ba64`).

| Branch | What it contributes |
| --- | --- |
| [privacy/isolate-tracking](https://github.com/guysoft/quest2-steamos/compare/cdda29c...privacy/isolate-tracking) | Private network namespace for tracking, retry and timed test. [Draft PR #12](https://github.com/URFAVF3MBOY/quest2-steamos/pull/12) |
| [fix/boot-slot](https://github.com/guysoft/quest2-steamos/compare/cdda29c...fix/boot-slot) | [Restore the observed boot success flag](slot.md) |
| [feat/usb-debug-mode](https://github.com/guysoft/quest2-steamos/compare/cdda29c...feat/usb-debug-mode) | [Automatic serial gadget](usb.md) |
| [feat/boot-progress](https://github.com/guysoft/quest2-steamos/compare/cdda29c...feat/boot-progress) | [In-headset startup status](boot-progress.md) |
| [perf/steamvr-startup](https://github.com/guysoft/quest2-steamos/compare/cdda29c...perf/steamvr-startup) | [KMS readiness instead of a fixed wait](steamvr-startup.md) |
| [fix/dashboard-recovery](https://github.com/guysoft/quest2-steamos/compare/cdda29c...fix/dashboard-recovery) | [SteamVR dashboard on Gamescope](dashboard.md) |
| [fix/stereo-alignment](https://github.com/guysoft/quest2-steamos/compare/cdda29c...fix/stereo-alignment) | [Eye order preset for the rotated panel](stereo.md) |
| [feat/usb-shell](https://github.com/guysoft/quest2-steamos/compare/cdda29c...feat/usb-shell) | [PC command runner](usb-shell.md) |
| [feat/privacy-audit](https://github.com/guysoft/quest2-steamos/compare/feat/usb-shell...feat/privacy-audit) | [Live isolation checks](privacy-audit.md) |
| [test/isolated-wifi](https://github.com/guysoft/quest2-steamos/compare/feat/privacy-audit...test/isolated-wifi) | [Local-only access point and packet capture](wifi-lab.md) |
| [feat/120hz-display](https://github.com/guysoft/quest2-steamos/compare/5b6ba64...feat/120hz-display) | [Panel switching, SteamVR pacing and verification](refresh/README.md) |
| [feat/usb-panelshot](https://github.com/guysoft/quest2-steamos/compare/d76af0e...feat/usb-panelshot) | [Stereo screenshots over USB](usb-shell.md#stereo-screenshot) |
| [feat/tempo-launcher](https://github.com/guysoft/quest2-steamos/compare/a5df267...feat/tempo-launcher) | [Offline SteamVR game launcher and timing measurements](tempo/README.md) |
| [feat/wifi-panelshot](https://github.com/guysoft/quest2-steamos/compare/a5df267...feat/wifi-panelshot) | [USB pairing and snapshot-only SSH](usb-shell.md#optional-wi-fi-snapshots) |
| [fix/openxr-controller-position](https://github.com/guysoft/quest2-steamos/compare/4e532d5...fix/openxr-controller-position) | [Positional tracking for OpenXR hands on v0.1](controllers/README.md) |
| [feat/floor-calibration](https://github.com/guysoft/quest2-steamos/compare/09afe83...feat/floor-calibration) | [Dashboard Floor tab and driver offsets](floor/README.md) |
| [fix/gpu-submit-allocation](https://github.com/guysoft/quest2-steamos/compare/0e263aa...fix/gpu-submit-allocation) | [Use upstream's fragmentation-tolerant GPU submit allocation](gpu-submit/README.md) |
| [perf/dashboard-pacing](https://github.com/guysoft/quest2-steamos/compare/46b920f...perf/dashboard-pacing) | [Reduce dashboard GPU time at 120 Hz while preserving app resolution](refresh/README.md) |
| [fix/auto-ipd-position](https://github.com/guysoft/quest2-steamos/compare/098f122...fix/auto-ipd-position) | [Detect physical lens position at 120 Hz SteamVR startup](refresh/README.md#physical-ipd-slider) |
| [tools/head-motion-review](https://github.com/guysoft/quest2-steamos/compare/739a435...tools/head-motion-review) | [Record and analyze v59 head motion](../tools/q2motion.py) |
| [fix/head-angular-frame](https://github.com/guysoft/quest2-steamos/compare/739a435...fix/head-angular-frame) | [Detect and correct head rotation coordinates before prediction](head-motion/README.md) |
| [feat/optics-lab](https://github.com/guysoft/quest2-steamos/compare/8e32e78...feat/optics-lab) | [Compare near/far motion and record OpenXR eye views](optics/README.md) |

## Build the two artifacts

Run from the checkout root on Linux with Bash, Python 3, GNU coreutils,
sed, cpio, gzip and tar. Download `boot_steamos.img` from the **upstream
v0.1 release** above. Use a new output directory.

```sh
headset/build.sh /path/to/boot_steamos.img ../headset-out
tar -tvf ../headset-out/overlay.tar
```

The builder checks the input hash, modifies the release's `init` and
`q2island.sh` using the fork's existing image tools, and preserves the
release kernel, device tree and command line. This avoids substituting
the much newer `main` init for the one tested on hardware. The regular
`image/build.sh` is for upstream builds, not this configuration.

- `boot.img` includes the tracking, slot and USB changes. **This image
  writes boot_a GPT attributes in the specific case described in [slot.md](slot.md)
  and exposes a passwordless root shell on USB.** It is a development
  build for a trusted physical environment.
- `overlay.tar` contains six files and three symlinks relative to the
  SteamOS root. Preserve ownership, modes and symlinks when staging it on
  the persistent filesystem. Review and back up any conflicting paths
  first. It includes no accounts, network profiles, controller IDs,
  calibration data, applications or games. The reference has no `usb-host`,
  `noautostart` or `ipdpos` override under `/var/lib/q2`.
- `SHA256SUMS` covers both files. Building does not install or flash them.

## Check the reference device

With the USB console connected and SteamVR running:

```sh
headset/verify.sh ../headset-out
tools/q2-audit
```

The verifier reads the image-length prefix of `boot_a` and compares its
SHA-256 with the local build. It checks the six persistent files against
`headset/rootfs`, the targets of all three symlinks, automatic USB mode
and dashboard service status. Neither command changes the installation.

The tested image was 66,207,744 bytes. The reference build used Python
3.14.7 with `1.3.1.zlib-ng`; other compressors can produce different bytes.

```text
601dad6073f1070743c4aaeb52b7a39ecd462cbfe985813436d71e4f62b37d94  boot.img
ee493c568b22bf4d3594a9c61a7f4b62686fe133d3935dc98054065d8aad92a3  overlay.tar
```
