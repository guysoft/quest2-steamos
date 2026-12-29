# Floor height on the v0.1 headset

Steam Frame sets the floor from its **Playspace** menu in the VR dashboard.
The menu also exists in this headset's dashboard, but it cannot save a
height without a room boundary. With a temporary boundary it moved a 1.6 m headset to
3.2 m. `q2hmd` has no chaperone universe, so the menu's own calibration is
unusable here.

This adds a **Floor** tab to the same dashboard. It measures the bottom of
a Touch controller resting on the floor and applies that height to the
headset and both hands. Steam Frame's own instructions are the same:
touch the floor with a controller.

Why a measurement is needed: `q2metapose` puts the first good headset pose
of each tracking session at 1.6 m. A headset that starts on a desk, or a
player who is taller or shorter than 1.6 m, gets a floor in the wrong
place. The correction is a translation in the tracking space, so it works
for any player who measures once per session.

## Use

1. Press right Oculus, select **Floor** (down arrow), then **Measure**.
2. Release the trigger and look down. Touch the floor with either or both
   controllers. The blue grid follows the lowest point and stays there
   when you lift your hands. There is no countdown.
3. Press either trigger to save. No need to aim at a button. Leaving the
   tab before confirming cancels the measurement. **Eye −2 cm** and
   **Eye +2 cm** trim the result; **Reset** removes the correction.

The grid is a height guide, not a room boundary. The tab samples both
controller models at about 50 Hz, requiring two consecutive readings to
reject isolated dips. Only the preview moves until you confirm.

The value is stored as millimetres for the current tracking session.
A new session has a new origin, so measure again after a reboot.

## Build and install

From the repository root with Bash, clang, lld, GNU patch and tar:

```sh
curl -fL https://raw.githubusercontent.com/URFAVF3MBOY/quest2-steamos/0a7efbd3734ab4289d4b36f77002a0877d75adef/image/src/hmd/driver_q2hmd.cpp -o ../driver-v01.cpp
headset/controllers/build.sh ../driver-v01.cpp ../floor.tar --floor
tar -tvf ../floor.tar
```

`--floor` adds this feature to the [controller fix](../controllers/README.md).
Transfer the tarball, then as root with SteamVR stopped:

```sh
tar -xpf floor.tar -C /
systemctl daemon-reload
systemctl reboot
```

The tarball includes the service enablement symlink. To revert to the
controller-only fix, disable `q2-floor` and reinstall the controller
archive built without `--floor`, then reboot.

## Check

With SteamVR running:

```sh
tools/q2sh 'systemctl is-active q2-floor; journalctl -u q2-floor | grep "Floor tab ready"'
```

The panel prints `Floor: <mm> mm` when it saves. `q2vrd` logs nothing about
the offset; check the result with any OpenXR app or by reading the pose.

The driver polls the file from `RunFrame`, never from the 500 Hz pose
thread. It recomputes `q2metapose`'s head and controller records with the
same translation, so hands and head stay together.

On the reference headset a temporary setup fed known poses and clicked the
panel through the OpenVR overlay API. Measure reported a 216 mm floor for
a controller 0.26 m above the tracking origin (0.216 m after the model's
lowest vertex), and the headset moved from 1.60 m to 1.384 m in SteamVR.
After a SteamVR restart the same 216 mm was applied again. Reset restored
1.60 m. The panel draws with cairo, which the image already provides.
