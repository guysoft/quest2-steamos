#!/usr/bin/env python3
"""Replay Quest v59 head motion on the host. Input: q2motion_capture.py output."""
import argparse

import numpy as np


def norm(v):
    return np.linalg.norm(v, axis=-1)


def rotate(q, v):
    xyz = q[:, :3]
    t = 2*np.cross(xyz, v)
    return v + q[:, 3:]*t + np.cross(xyz, t)


def delta(a, b):
    """Shortest world rotation vector from a to b, in radians (xyzw)."""
    v = b[:, :3]*a[:, 3:] - a[:, :3]*b[:, 3:] + np.cross(a[:, :3], b[:, :3])
    w = np.sum(a*b, axis=1)
    length = norm(v)
    scale = 2*np.arctan2(length, abs(w))/np.maximum(length, 1e-15)
    return v * np.where(w < 0, -scale, scale)[:, None]


def pairs(t, valid, horizon):
    # Never bridge a tracking loss or a hole in the recording.
    segment = np.cumsum((~valid) | (np.diff(t, prepend=t[0]) > .012))
    j = np.searchsorted(t, t + horizon)
    i = np.flatnonzero(valid & (j < len(t)))
    keep = (segment[i] == segment[j[i]]) & (t[j[i]]-t[i] <= horizon[i]+.006)
    return i[keep], j[i[keep]]


def fit_pivot(q, p, i, j):
    # p = fixed pivot + R(q) * r. Differencing eliminates the pivot.
    matrix = np.stack([rotate(q[j], e)-rotate(q[i], e) for e in np.eye(3)], axis=2)
    r, _, _, sv = np.linalg.lstsq(matrix.reshape(-1, 3), (p[j]-p[i]).ravel(), rcond=None)
    residual = norm(p[j]-p[i]-matrix @ r)
    return r, sv[-1]/max(sv[0], 1e-9), np.median(residual)


def analyze(rows, ms=16):
    if rows.shape[1] != 13 or not np.isfinite(rows).all() or np.any(np.diff(rows[:, 0]) <= 0):
        raise ValueError("Expected 13 finite columns with increasing tracker timestamps")
    t = (rows[:, 0]-rows[0, 0])*1e-9
    age = (rows[:, 1]-rows[:, 0])*1e-9
    q, p, raw = rows[:, 3:7], rows[:, 7:10], rows[:, 10:]
    q = q/norm(q)[:, None]
    valid = rows[:, 2] == 0x8f
    print(f"{len(t)} samples in {t[-1]:.2f}s; fully tracked {valid.mean():.1%}")
    print("Sample age at read (ms) median/p95:", np.round(np.percentile(age*1000, [50, 95]), 2))
    print("Capture gap (ms) median/p95/max:", np.round(np.percentile(np.diff(t)*1000, [50, 95, 100]), 2))
    i, j = pairs(t, valid, np.full_like(t, .008))
    measured = delta(q[i], q[j])/(t[j]-t[i])[:, None]
    moving = norm(measured) > .3
    if moving.sum() < 200:
        print("Insufficient tracked head motion; no frame or prediction recommendation.")
        return
    rates = {"room": raw, "head": rotate(q, raw)}
    for name, rate in rates.items():
        err = np.degrees((rate[i]+rate[j])/2-measured)[moving]
        print(f"{name}: rate RMS deg/s {np.sqrt(np.mean(norm(err)**2)):.2f}; "
              f"XYZ {np.sqrt(np.mean(err**2, axis=0)).round(2)}")
    # Pure yaw about world up has zero component along the horizontal gaze axis.
    forward = rotate(q[i], [0., 0., -1.])
    forward[:, 1] = 0
    forward /= np.maximum(norm(forward)[:, None], 1e-9)
    yaw = (abs(measured[:, 1]) > .4) & (abs(measured[:, 1]) > .9*norm(measured))
    if yaw.sum() >= 100:
        roll = np.sum(measured[yaw]*forward[yaw], axis=1)
        print("Observed roll during yaw (deg per 30 deg, signed):",
              round(30*np.median(roll/measured[yaw, 1]), 2), "(includes physical tilt)")
    # Approximate v0.1's full-rate extrapolation to now, then scale the
    # additional SteamVR interval. Compare to actual future tracker poses.
    i, j = pairs(t, valid, age + ms/1000)
    moving = norm(raw[i]) > .3
    i, j = i[moving], j[moving]
    if len(i) >= 200:
        future = delta(q[i], q[j])
        for name, rate in rates.items():
            for pct in (100, 75, 50, 0):
                dt = age[i]+(t[j]-t[i]-age[i])*pct/100
                errors = np.degrees(norm(future-rate[i]*dt[:, None]))
                print(f"{name} {pct:3}% at {ms:g} ms: mean {errors.mean():.3f}°, "
                      f"p95 {np.percentile(errors,95):.3f}°")
    i, j = pairs(t, valid, np.full_like(t, .2))
    turn = norm(delta(q[i], q[j])) > .12
    if turn.sum() >= 100:
        r, ratio, residual = fit_pivot(q, p, i[turn], j[turn])
        print(f"Pivot fit: axis coverage {ratio:.2f}, median residual {1000*residual:.1f} mm")
        if ratio > .2 and residual < .015:
            print("Approx. pivot to tracked point XYZ (cm):", (r*100).round(1))
        else:
            print("Unreliable pivot: too little axis variety or too much translation.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture")
    parser.add_argument("--ms", type=float, default=16)
    args = parser.parse_args()
    analyze(np.loadtxt(args.capture, ndmin=2), args.ms)
