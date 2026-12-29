# OpenXR controller positions on v0.1

The dashboard uses OpenVR. An OpenVR laser can move in space even when
SteamVR reports only rotation to an OpenXR app. In the v0.1 driver, each
Meta-tracked pose already has `willDriftInYaw = false`, but the device
property `Prop_WillDriftInYaw_Bool` stays true after activation.

This backports the desk-404 fix from `image/src/hmd/driver_q2hmd.cpp` to
the [v0.1 headset](../README.md). Each hand updates its own property on
source changes. Meta tracking with or without button data clears the flag;
falling back to buttons, a mouse or no tracking sets it again.

Activation must finish before the 500 Hz pose thread sees the controller ID.
Otherwise a hand already tracked at startup can publish its first position
before activation sets the default rotation-only flag. With no subsequent
source change, that hand stays at the OpenXR origin. The driver publishes
the ID with release/acquire ordering and resets the cached source on activation.

## Build and install

From the repository root with Bash, clang, lld, GNU patch and tar:

```sh
curl -fL https://raw.githubusercontent.com/URFAVF3MBOY/quest2-steamos/0a7efbd3734ab4289d4b36f77002a0877d75adef/image/src/hmd/driver_q2hmd.cpp -o ../driver-v01.cpp
headset/controllers/build.sh ../driver-v01.cpp ../controllers.tar
tar -tvf ../controllers.tar
```

The builder checks the source hash. Transfer `controllers.tar` to the
headset. With SteamVR stopped, run as root from the transfer directory:

```sh
(
  set -e
  test ! -e /usr/local/lib/q2-controllers
  test ! -e /usr/local/lib/systemd/system/q2-vr.service.d/controllers.conf
  echo 'b44f582fe6fc626c3d6b35b93599eb6d1ebb707bd45d9de229cfdfa875edf621  /usr/share/q2vr/driver_q2hmd.so' | sha256sum -c -
  tar -xpf controllers.tar -C /
  systemctl reboot
)
```

The `q2-vr` service sees the new driver through a read-only bind mount.
Its launcher copies that file into the runtime directory at each start.
The original driver stays in `/usr/share/q2vr` outside the service.
To revert, move `controllers.conf` to a backup directory outside the
drop-in directory and reboot.

## Check

With SteamVR running, compare the installed and runtime drivers from the PC:

```sh
tools/q2sh 'cmp /usr/local/lib/q2-controllers/driver_q2hmd.so /var/lib/q2/vr/q2hmd/bin/linuxarm64/driver_q2hmd.so && grep -a "hand now" /var/log/q2/vrlogs/vrserver.txt | tail -6'
```

Wake both controllers in view of the headset. Look for `Meta's tracking`
on each hand. In Tempo's menu, move each controller sideways and forward
without turning your wrist. Each glove should follow its own controller.
Check again after losing and regaining tracking.

On the reference headset, a temporary test fed moving controller poses
to the service while tracing `xrLocateSpace` in Tempo. All 600 original
hand samples reported `0x5` (orientation valid and tracked). After the
patch all four action spaces per tracked hand reported `0xf` (position
also valid and tracked). X ranged from −0.44 to −0.20 m on the left and
+0.20 to +0.44 m on the right. Dropping one hand's tracking changed only
that hand to `0x5`; it returned to `0xf` on reacquisition. The simulated
poses and tracing layer are not part of the overlay.
