"""Inspect a completed Optics Lab recording on the USB host."""
import json
from pathlib import Path
import sys

import numpy as np

from q2motion import delta, norm, rotate


def stereo(rows):
    left, right = rows[::2], rows[1::2]
    if (len(left) != len(right) or np.any(left[:, 2] != right[:, 2])
            or np.any(left[:, 4] != 0) or np.any(right[:, 4] != 1)):
        raise ValueError("incomplete stereo pairs")
    return 1000 * norm(right[:, 5:8] - left[:, 5:8])


def parallax(rows, center, changes, eye):
    """Near sight minus distant cross, as horizontal and vertical ray angles."""
    forward, up, scale, radial, spacing = changes
    q = rows[:, 8:12] * [-1, -1, -1, 1]
    yaw = center["yaw"]
    far = np.array([-np.sin(yaw), 0, -np.cos(yaw)])
    near = center["origin"] + 0.5 * far
    shift = np.array([eye * spacing / 2, up, -forward]) / 1000

    def angles(ray):
        slope = ray[:, :2] / np.maximum(.03, -ray[:, 2:])
        radius = np.minimum(2, norm(slope)**2)
        gain = (1 + scale / 100) * (1 + radial * radius / 100)
        return np.degrees(np.arctan(slope * gain[:, None]))

    return angles(rotate(q, near - rows[:, 5:8]) - shift) - angles(rotate(q, far))


def report(folder):
    events = [json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()]
    views = np.loadtxt(folder / "views.csv", delimiter=",", ndmin=2)
    ipd = stereo(views)
    print("Submitted IPD mm (min/median/max):", np.round(np.percentile(ipd, [0, 50, 100]), 3))
    print("Left/right FOV edges L R U D (deg):", np.round(np.degrees(views[:2, 12:16]), 2))
    print("Nonzero submission results:", np.count_nonzero(views[::2, 3]))
    center = None
    for event in events:
        kind = event["event"]
        if kind == "center":
            center = event
        if kind in ("bookmark", "vote", "interrupted", "tracking_lost", "cancel"):
            print(kind, event["trial"], event["delta"], event.get("preferred",
                  "test" if event["adjusted"] else "base"))
        if kind != "vote" or not center:
            continue
        for start in events:
            if start["trial"] != event["trial"] or start["event"] != "interval":
                continue
            t = views[:, 0] - start["unix"]
            rows = views[(t >= 2) & (t < 10) & (views[:, 3] == 0)]
            if len(rows) < 320 or np.max(np.diff(rows[:, 0])) > .15:
                print("Insufficient continuous view data")
                continue
            turns = np.degrees(delta(rows[:1, 8:12], rows[:, 8:12]))
            yaw = center["yaw"]
            pitch = turns @ [np.cos(yaw), 0, -np.sin(yaw)]
            span = np.array([np.ptp(pitch), np.ptp(turns[:, 1])])
            print("  interval", start["phase"] + 1, "pitch/yaw span (deg)", np.round(span, 1))
            if np.min(span) < 5:
                print("  Too little motion on one or both axes for comparison")
                continue
            for eye in (0, 1):
                v = rows[rows[:, 4] == eye]
                diff = parallax(v, center, event["delta"], 2*eye-1) - parallax(
                    v, center, [0]*5, 2*eye-1)
                print("  eye", eye, "test minus base parallax span XY (deg)",
                      np.round(np.ptp(diff, axis=0), 3))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
