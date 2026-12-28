# Restore the boot success bit on the tested Quest 2

On the unlocked v59 headset, flashing `boot_a` cleared GPT attribute 54.
After several reboots the bootloader exhausted its retries and fell back
to USB Update Mode. The early init fragment handles the one observed
transition from `GUID:48,49,50,52,53` to `GUID:48,49,50,52,53,54`.
It checks the partition label, skips USB disks, verifies the disk before
and after the write and reads the attributes back. Already marked slots
need no write. Unexpected states go to the fallback shell.

This writes GPT metadata **before SteamOS starts**. It is specific to an
unlocked Quest 2 running the internal v0.1 image from slot A. It is not a
general A/B boot-success policy and does not test userspace health.

`sed -f headset/boot/slot.sed init > init.new` inserts the fragment once
into an unmodified v0.1 `init` from the repository root. The ordinary
upstream build does not enable it. Inspect `/run/q2-slot.log` after boot.
PID 1 needs explicit standard descriptors or `sfdisk --verify` can fail
on a healthy GPT.
