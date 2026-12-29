# GPU submit allocation on the internal v0.1 image

The v0.1 `q2msm` module uses a contiguous `kmalloc` with `__GFP_NORETRY`
for the object and command lists on each GPU submission. A large submission
can fail with `-12` (`ENOMEM`) even when free memory remains. Turnip reports
device loss (`-4`) and SteamVR can then crash in its render thread.

Use [upstream f05afd0](https://github.com/URFAVF3MBOY/quest2-steamos/commit/f05afd0237b34aa57bb82b04c1daa2ecb8382177):
`kvmalloc` can fall back to non-contiguous pages, paired with `kvfree`.
This is the first upstream build with the change, before the GPU preemption
experiments. The artifact is for the specific v0.1 kernel below.

## Package and install

From the repository root, with GitHub CLI authenticated:

```sh
gh api repos/URFAVF3MBOY/quest2-steamos/actions/artifacts/13282838166/zip > q2msm.zip
headset/gpu-submit/build.sh q2msm.zip gpu-submit.tar
```

The builder checks the upstream Actions archive digest and the module hash.
Keep the archive locally since Actions artifacts expire. Transfer the tar to
the headset. As root, with the game closed:

```sh
(
  set -e
  test "$(uname -r)" = 4.19.325-cip128-st12-g6e428607392d-dirty
  echo '182212c307349de7a1a6b5c7037b097257c751e85fe01ca8e0348d0ee4e1ad60  /usr/lib/q2/q2msm.ko' | sha256sum -c -
  test ! -e /var/lib/q2/q2msm_try
  test ! -e /usr/local/lib/q2-gpu
  test ! -e /usr/local/lib/systemd/system/q2-desktop.service.d/gpu-submit.conf
  echo 'b54686bfafaf2483857020505958d15f8608e9ab917e857936dadea4ace018b9  gpu-submit.tar' | sha256sum -c -
  tar -xpf gpu-submit.tar -C /
  systemctl daemon-reload
  systemctl reboot
)
```

`q2desktop-start` loads the module once after staging firmware. Only that
service sees the replacement file; the loaded driver serves the whole system.
The boot partition and the original module stay intact. To roll back, move
`gpu-submit.conf` out of the service directory and reboot.

## Verify

Check the loaded build ID, not the original file on disk:

```sh
od -An -tx1 /sys/module/q2msm/notes/.note.gnu.build-id
```

The last eight bytes should be `c2 29 ee 5a d0 2d 5e 91` instead of
`51 9e 46 dc e0 28 42 49`. Launch Tempo, play, exit normally and relaunch
through the dashboard. Check that `vrcompositor` keeps its PID and inspect
`journalctl -k -b` for `msm_ioctl_gem_submit failed -12` and
`/var/log/q2/vrlogs/vrcompositor.txt` for `vkGetFenceStatus failed with -4`.

For an unattended menu smoke test on the reference setup, transfer
`relaunch.sh` and run `bash relaunch.sh 6` as root with normal standby
enabled. This uses the installed Tempo launcher, mutes at 3%, and exits
Godot after 1100 frames per run. It restores standby and the original mute
state and saves logs under `/var/log/q2/cycle.*`. It does not simulate a
fragmented allocator or a full workout; clean runs alone cannot prove
that an intermittent failure has been eliminated.
