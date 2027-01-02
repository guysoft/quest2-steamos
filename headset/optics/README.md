# Optics Lab

Standalone local OpenXR test scene for the SteamOS v0.1 headset. Requires
the Linux Godot player installed with Tempo, the matching Vulkan overlay,
OpenXR headers and `cc`. Run `headset/optics/build.sh optics.tar` on the
host with `rsvg-convert`, transfer and verify the printed SHA-256, extract
in a new directory and run `bash install.sh` there as root. The tab uses
the same launch lock as Tempo. Its scene adjustments affect only the lab.

Open the crosshair tab and press Start. Face forward and press X. The
mint sights are 0.5 m away; white marks and blue grid are 2 m away. The
amber cross and skyline ignore translation. The center marks align for a
single **central** viewpoint, not simultaneously for both eyes. Some
relative motion is natural; judge whether objects seem fixed in the room.

* Either stick up/down selects a control, left/right changes one step.
  Alternatively hold the left trigger: A increases, B decreases, X
  selects the next control and Y selects the previous one.
  Release between steps. A toggles base/test. B bookmarks the displayed
  state. Y zeros all controls. X recenters. Hold both grips to exit.
* Right trigger compares the entire test vector against zero in random
  order. Follow two 10-second prompts, turning and nodding about equally.
  A votes first, B second, X tie, Y cancels. Loss of focus or reported
  head tracking cancels the trial. Repeat before drawing conclusions.
* Try one variable at a time. Start with Forward +20 mm, then −20 mm,
  with the same physical lens stop. A repeatable preference can guide
  further tests. It does not measure a physical eye offset directly.

Each launch creates a private directory under
`/home/steamos/Games/OpticsLab/sessions/`. After exiting, before relaunching:

```sh
headset/optics/collect /path/to/new-directory
python3 tools/q2optics.py /path/to/new-directory
```

The NumPy report checks submitted IPD and FOV, lists bookmarks and votes,
and replays both settings on each interval's recorded eye poses. Reported
spans are predicted changes in near-minus-infinite ray angle, not errors
or measurements through the lenses. Radial is an experimental slope
adjustment, not the compositor's lens polynomial. Compare similar motion
spans and check for interruptions before interpreting votes.

`events.jsonl` records elapsed ms, Unix seconds and deltas in this order:
forward mm, up mm, magnification %, radial % at unit slope, total extra
eye spacing mm. `adjusted=false` means zero applied. `poses.csv` logs head
and controller transforms in metres and xyzw, confidence and FPS during
focused use after centering. The last eight columns compare OpenXR and
raw stick axes (right XY then left XY for each). `views.csv` samples every fourth submission:
Unix seconds, XR display time, frame, result, eye, xyz, xyzw, FOV left,
right, up, down in radians, width and height. `runtime.txt` records the
driver lens and refresh diagnostics. Keep recordings out of git.
