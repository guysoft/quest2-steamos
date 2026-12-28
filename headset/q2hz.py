#!/usr/bin/python3
"""Check or switch the v0.1 headset's dual-DSI scanout via the running q2kms."""

import argparse
import contextlib
import ctypes
import io
import os
from pathlib import Path
import re
import runpy
import socket
import struct
import time


def measure(kms, fd, seconds):
    def vblank():
        data = kms["ioctl"](fd, kms["IOWR"](0x3A, 24), struct.pack("<IIQ8x", 1, 1, 0))
        _, seq, sec, usec = struct.unpack("<IIqq", data)
        return seq, sec * 1_000_000 + usec

    first, start = vblank()
    time.sleep(seconds)
    last, end = vblank()
    return ((last - first) & 0xffffffff) * 1_000_000 / (end - start)


def underruns(encoder):
    status = Path(f"/sys/kernel/debug/dri/0/encoder{encoder}/status").read_text()
    counts = re.findall(r"underrun:\s*(\d+).*mode: video", status)
    if len(counts) != 2:
        raise RuntimeError("expected two DSI video interfaces")
    return tuple(map(int, counts))


def mode_blob(con, hz):
    for i, m in enumerate(con["modes"]):
        if (m["hdisplay"], m["vdisplay"], m["vrefresh"]) == (1920, 3664, hz):
            return con["modes_raw"][i * 68:(i + 1) * 68]
    raise RuntimeError(f"no matching {hz} Hz panel mode")


def commit(kms, master, crtc, prop, raw, apply):
    buf = ctypes.create_string_buffer(raw, 68)
    # DRM_IOCTL_MODE_CREATEPROPBLOB. The master belongs to q2kms, so explicitly
    # drop our blob reference even on a failed TEST_ONLY or modeset.
    data = kms["ioctl"](master, kms["IOWR"](0xBD, 16),
                        struct.pack("<QII", ctypes.addressof(buf), 68, 0))
    blob, = struct.unpack_from("<I", data, 12)
    try:
        request = {crtc: [(prop, blob)]}
        kms["atomic"](master, request, 0x0500)  # TEST_ONLY | ALLOW_MODESET
        if apply:
            kms["atomic"](master, request, 0x0400)  # blocking, no flip event
    finally:
        kms["ioctl"](master, kms["IOWR"](0xBE, 4), struct.pack("<I", blob))


@contextlib.contextmanager
def kms_master():
    # Same root-only descriptor handoff as q2blit. Never consume flip events.
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(2)
        sock.connect("/run/q2kms.sock")
        msg, fds, _, _ = socket.recv_fds(sock, 256, 1)
    if not fds:
        raise RuntimeError("no q2kms master")
    try:
        if not msg.startswith(b"OFF ") or os.readlink(f"/proc/self/fd/{fds[0]}") != "/dev/dri/card0":
            raise RuntimeError("unexpected q2kms handoff")
        yield fds[0]
    finally:
        os.close(fds[0])


def run(kms, fd, action, seconds):
    with contextlib.redirect_stdout(io.StringIO()):
        info = kms["report"](fd)
    con, = [c for c in info["cons"] if c["conn"] == 1 and c["type"] == 16]
    crtc = con["props"]["CRTC_ID"][1]
    if crtc != info["crtcs"][0] or len([p for p in info["planes"] if p["crtc"] == crtc and p["fb"]]) != 2:
        raise RuntimeError("expected split scanout on the first CRTC")
    current = info["crtcmode"][crtc][1]["vrefresh"]
    timing = kms["intf_timing"]()
    before = underruns(con["enc"])
    rate = measure(kms, fd, 0.5)
    print(f"DRM {current} Hz, INTF {timing}, measured {rate:.3f} Hz, underruns {before}", flush=True)
    if action != "status":
        if timing[:2] != (1, 432) or current not in (90, 120):
            raise RuntimeError("unexpected panel configuration")
        prop = kms["getprops"](fd, crtc, 0xcccccccc)["MODE_ID"][0]
        modes = {hz: mode_blob(con, hz) for hz in (90, 120)}
        with kms_master() as master:
            if action == "check":
                for hz, raw in modes.items():
                    commit(kms, master, crtc, prop, raw, False)
                    print(f"{hz} Hz TEST_ONLY accepted")
                return
            target = int(action)
            # At splash handover the software mode may already say 120 even
            # though the display is at 90. A same-mode commit is then a no-op.
            if current == target and abs(rate - target) > 0.5:
                if target != 120 or abs(rate - 90) > 0.5:
                    raise RuntimeError("unrecognized handover timing")
                commit(kms, master, crtc, prop, modes[90], True)
                time.sleep(0.2)
            commit(kms, master, crtc, prop, modes[target], True)
            time.sleep(0.25)
    start = underruns(con["enc"])
    rate = measure(kms, fd, seconds)
    after = underruns(con["enc"])
    timing = kms["intf_timing"]()
    print(f"INTF {timing}, measured {rate:.3f} Hz, underruns {start} -> {after}")
    if start != after or (action != "status" and abs(rate - int(action)) > 0.5):
        raise RuntimeError("unstable scanout or requested rate not reached")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "check", "90", "120"), default="status", nargs="?")
    parser.add_argument("--seconds", type=float, default=2)
    args = parser.parse_args()
    with open("/dev/dri/card0", "rb+", buffering=0) as card:
        run(runpy.run_path("/usr/bin/q2kms"), card.fileno(), args.action, args.seconds)
