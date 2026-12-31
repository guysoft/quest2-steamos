#!/usr/bin/env python3
"""Read only the two v59 HeadTrackingState slots. Run on the headset."""
import argparse
import math
import os
from pathlib import Path
import struct
import time


STATE = struct.Struct("<II8x10f40xq")  # valid, flags, xyzw, xyz, angular rate, time
OFFSETS = (24, 184)


def latest(data, now):
    best = None
    for offset in OFFSETS:
        valid, flags, *values, stamp = STATE.unpack_from(data, offset)
        if valid != 1 or not 0 <= now - stamp < 100_000_000:
            continue
        if not (0.98 < sum(x*x for x in values[:4]) < 1.02 and
                all(math.isfinite(x) for x in values)):
            continue
        if best is None or stamp > best[0]:
            best = (stamp, now, flags, *values)
    return best


def upright(row):
    x, _, z = row[3:6]
    return row[2] == 0x8f and 1 - 2*(x*x + z*z) > 0.8


def capture(target, seconds, wait):
    pid = int(Path("/run/q2island/tracking.pid").read_text())
    root = Path(f"/proc/{pid}")
    areas = [line.split()[0] for line in (root / "maps").read_text().splitlines()
             if line.endswith(" /dev/ashmem/TrackingServiceHeadTracker (deleted)")]
    if len(areas) != 1:
        raise SystemExit("Expected one v59 TrackingServiceHeadTracker mapping")
    deadline = time.monotonic() + wait
    ready = end = None
    last = count = 0
    with (root / "map_files" / areas[0]).open("rb", buffering=0) as tracker, \
            target.open("x", buffering=65536) as out:
        print("armed" if wait else "starting", flush=True)
        while end is None or time.monotonic() < end:
            if end is None and wait and time.monotonic() > deadline:
                raise SystemExit("No upright tracked pose before timeout")
            time.sleep(0.02 if wait and end is None else 0.002)
            data = os.pread(tracker.fileno(), 288, 0)
            now = time.monotonic_ns()
            if data != os.pread(tracker.fileno(), 288, 0):
                continue
            row = latest(data, now)
            if not row or row[0] <= last:
                if now-last > 1_000_000_000 and (last or not wait):
                    raise SystemExit("No fresh tracking samples")
                continue
            last = row[0]
            if end is None:
                if wait and not upright(row):
                    ready = None
                    continue
                ready = ready or now
                if wait and now-ready < 1_000_000_000:
                    continue
                end = time.monotonic() + seconds
                print("recording", flush=True)
            print(*row, file=out)
            count += 1
    print(f"complete: {count} samples", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=int, default=55, choices=range(1, 121), metavar="1..120")
    parser.add_argument("--wait", type=int, default=0, help="seconds to wait for upright tracking")
    args = parser.parse_args()
    os.umask(0o077)
    capture(args.output, args.seconds, args.wait)
