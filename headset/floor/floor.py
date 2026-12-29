#!/usr/bin/python3
"""Set the Quest 2 tracking floor from the bottom of either Touch controller."""
import ctypes as c
from functools import cache
import math
import os
from pathlib import Path
from statistics import median
import struct
import time


TRACKER = Path("/run/q2island/tracking.pid")
POSE = Path("/dev/shm/q2pose")
MODELS = Path("/opt/steamvr/resources/rendermodels")
WIDTH, HEIGHT = 1024, 512


@cache
def vertices(hand):
    name = f"oculus_quest2_controller_{hand}"
    with (MODELS / name / f"{name}.obj").open() as model:
        return [tuple(map(float, line.split()[1:4])) for line in model if line.startswith("v ")]


def bottom(y, rotation, points):
    # Y row of the controller's model-to-tracking rotation. A ring resting
    # sideways touches at a different distance from the origin than the grip.
    w, a, b, d = rotation
    row = 2*(a*b + w*d), 1 - 2*(a*a + d*d), 2*(b*d - w*a)
    return y + min(row[0]*x + row[1]*v + row[2]*z for x, v, z in points)


def sample(data, now):
    if len(data) != 512 or data[96:100] != b"META":
        raise ValueError("Waiting for headset tracking")
    head = struct.unpack_from("<d", data, 80)[0]
    stamp = struct.unpack_from("<d", data, 104)[0]
    if not -0.01 <= now - stamp < 0.1 or not math.isfinite(head):
        raise ValueError("Waiting for fresh tracking")
    hands = {}
    for hand, start in (("left", 256), ("right", 384)):
        if data[start:start+4] != b"MCTL":
            continue
        t, w, x, y, z, px, py, pz = struct.unpack_from("<8d", data, start+8)
        if abs(t-stamp) < .01 and .98 < w*w+x*x+y*y+z*z < 1.02 and math.isfinite(py):
            hands[hand] = py, (w, x, y, z)
    return head, hands


def read_pose():
    with POSE.open("rb", buffering=0) as stream:
        for _ in range(10):
            data = os.pread(stream.fileno(), 512, 0)
            if data and not data[0] & 1 and data[:4] == os.pread(stream.fileno(), 4, 0):
                return sample(data, time.monotonic())
    raise ValueError("Tracking busy - try again")


def measure(frames):
    values = []
    for hand in ("left", "right"):
        if not all(hand in hands for _, hands in frames):
            continue
        heights = [bottom(*hands[hand], vertices(hand)) for _, hands in frames]
        if max(heights) - min(heights) <= .02:
            values.append(median(heights))
    if not values:
        raise ValueError("Hold a tracked controller still on the floor")
    floor = min(values)
    if not .25 < frames[-1][0] - floor < 2.6:
        raise ValueError("Keep your head above the controller")
    return round(1000 * floor)


def setting():
    pid = int(TRACKER.read_text())
    return Path(os.environ["XDG_RUNTIME_DIR"]) / f"q2-floor-{pid}"


def save(path, mm):
    if abs(mm) > 2500:
        raise ValueError("Out of range - measure again")
    tmp = path.with_suffix(".new")
    tmp.write_bytes(struct.pack("<i", mm))
    tmp.replace(path)
    print(f"Floor: {mm} mm ({path.name})", flush=True)


def render(icon, message="", primary="", height=""):
    import cairo
    size = 256 if icon else WIDTH
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size if icon else HEIGHT)
    ctx = cairo.Context(surface)

    def box(x, y, w, h, color):
        ctx.set_source_rgb(*color)
        ctx.rectangle(x, y, w, h)
        ctx.fill()

    def label(x, y, text, font, color=(1, 1, 1)):
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(font)
        ctx.set_source_rgb(*color)
        ctx.move_to(x - ctx.text_extents(text).x_advance / 2, y)
        ctx.show_text(text)

    dark, mint = (.055, .09, .17), (.26, .94, .78)
    box(0, 0, size, surface.get_height(), dark)
    if icon:
        box(27, 195, 202, 19, mint)
        box(117, 37, 22, 112, mint)
        ctx.set_line_width(20)
        ctx.move_to(73, 104)
        ctx.line_to(128, 159)
        ctx.line_to(183, 104)
        ctx.stroke()
    else:
        label(512, 70, "Floor height", 52, mint)
        label(512, 128, message, 35)
        for i, text in enumerate((primary, "Eye −2 cm", "Eye +2 cm", "Reset")):
            box(i*256+8, 185, 240, 142, mint if not i else (.14, .24, .38))
            label(i*256+128, 268, text, 36, dark if not i else (1, 1, 1))
        label(512, 394, "Measure: rest one controller on the floor.", 35)
        label(512, 462, height, 34, mint)
    # Cairo stores opaque BGRA on arm64; OpenVR expects RGBA.
    pixels = bytearray(surface.get_data())
    pixels[0::4], pixels[2::4] = pixels[2::4], pixels[0::4]
    return bytes(pixels), size, surface.get_height()


def dashboard(vr):
    error = c.c_int()
    vr.VR_GetGenericInterface.restype = c.POINTER(c.c_void_p)
    table = vr.VR_GetGenericInterface(b"FnTable:IVROverlay_028", c.byref(error))
    if not table or error.value:
        raise RuntimeError(f"OpenVR overlay interface: {error.value}")

    def fn(i, result, *args):
        return c.CFUNCTYPE(result, *args)(table[i])

    def check(code):
        if code:
            raise RuntimeError(f"OpenVR overlay: {code}")

    handle = c.c_uint64
    panel, icon = handle(), handle()
    create = fn(67, c.c_int, c.c_char_p, c.c_char_p, c.POINTER(handle), c.POINTER(handle))
    image = fn(62, c.c_int, handle, c.c_char_p, c.c_uint, c.c_uint, c.c_uint)
    visible = fn(45, c.c_bool, handle)
    poll = fn(48, c.c_bool, handle, c.c_void_p, c.c_uint)
    check(create(b"q2.floor", b"Floor", c.byref(panel), c.byref(icon)))
    check(image(icon, *render(True), 4))
    check(fn(11, c.c_int, handle, c.c_int, c.c_bool)(panel, 65536, True))
    check(fn(50, c.c_int, handle, c.c_int)(panel, 1))
    check(fn(52, c.c_int, handle, c.c_void_p)(panel, (c.c_float*2)(WIDTH, HEIGHT)))
    path = setting()
    mm = struct.unpack("<i", path.read_bytes())[0] if path.exists() else 0
    message = "Measure, then confirm with Apply"
    pending = deadline = previous = None
    event = c.create_string_buffer(60)
    print("Floor tab ready", flush=True)
    while Path("/tmp/q2vr/pid").exists():
        shown = visible(panel)
        if not shown and (deadline or pending is not None):
            pending = deadline = None
            message = "Measurement cancelled"
        try:
            while poll(panel, event, len(event)):
                kind, = struct.unpack_from("<I", event)
                if kind == 700:
                    return
                if kind != 301 or not shown:
                    continue
                x, y, button = struct.unpack_from("<ffI", event, 12)
                if button != 1 or not (0 <= x < WIDTH and 185 <= y <= 327):
                    continue
                index = int(x // 256)
                if deadline:
                    deadline = None
                    message = "Measurement cancelled"
                elif index == 0 and pending is None:
                    deadline = time.monotonic() + 6
                else:
                    if setting() != path:
                        return
                    value = (pending, mm + 20, mm - 20, 0)[index]
                    save(path, value)
                    mm, pending = value, None
                    message = "Floor updated" if index != 3 else "Back to initial height"
            if deadline:
                remaining = math.ceil(deadline - time.monotonic())
                message = f"Hold still on floor: {remaining} s"
                if remaining <= 0:
                    deadline = None
                    frames = []
                    for _ in range(11):
                        frames.append(read_pose())
                        time.sleep(.05)
                    pending = measure(frames)
                    message = "Stand upright and check eye height"
            if shown or previous is None:
                if setting() != path:
                    return
                head, _ = read_pose()
                offset = mm if pending is None else pending
                height = f'{"Current" if pending is None else "Proposed"} eye height: {head-offset/1000:.2f} m'
        except (ValueError, OSError) as exc:
            message = str(exc) if isinstance(exc, ValueError) else "Tracking or calibration unavailable"
            height = ""
            deadline = pending = None
        primary = "Cancel" if deadline else "Apply" if pending is not None else "Measure"
        state = (message, primary, height)
        if state != previous:
            check(image(panel, *render(False, *state), 4))
            previous = state
        time.sleep(.15 if shown else .3)


if __name__ == "__main__":
    api = c.CDLL("/opt/steamvr/bin/linuxarm64/libopenvr_api.so")
    err = c.c_int()
    api.VR_InitInternal2(c.byref(err), 2, None)
    if err.value:
        raise SystemExit(f"SteamVR not ready: {err.value}")
    try:
        dashboard(api)
    finally:
        api.VR_ShutdownInternal()
