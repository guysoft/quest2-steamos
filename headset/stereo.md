# Stereo preset

The driver already supports eye swapping. This preset puts `1` in
`/var/lib/q2/eyeswap`, placing the left eye on the lower half of the
rotated panel. The test headset uses the middle physical lens position
and the driver's default `ipdpos=2` (63 mm). No IPD override is installed.

Restart SteamVR after a change and check `eyes: IPD` in
`/var/log/q2/vrlogs/vrserver.txt`. Set `eyeswap` to `0` to compare with
the upstream default. This improved alignment on one headset; it is
not a universal optical calibration.
