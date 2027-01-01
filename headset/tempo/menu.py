#!/usr/bin/python3
"""SteamVR dashboard tab for an offline app beside this script."""
import ctypes as c
from pathlib import Path
import struct
import subprocess
import sys
import time


KEY = b"q2.tempovr.workout"
TITLE = b"TempoVRWorkout"
ROOT = Path(__file__).resolve().parent


def handle_click(child, launch=subprocess.Popen):
    if child is None or child.poll() is not None:
        child = launch([str(ROOT / "play")], cwd=ROOT)
    return child


def dashboard(vr, show_tab):
    # IVROverlay_028, OpenVR v2.12.14. Like q2vrdash, use the flat ABI.
    err = c.c_int()
    vr.VR_GetGenericInterface.restype = c.POINTER(c.c_void_p)
    table = vr.VR_GetGenericInterface(b"FnTable:IVROverlay_028", c.byref(err))
    if not table or err.value:
        raise RuntimeError(f"IVROverlay_028: {err.value}")

    def func(index, result, *args):
        return c.CFUNCTYPE(result, *args)(table[index])

    def check(code):
        if code:
            raise RuntimeError(f"OpenVR overlay error {code}")

    handle = c.c_uint64
    create = func(67, c.c_int, c.c_char_p, c.c_char_p, c.POINTER(handle), c.POINTER(handle))
    image = func(63, c.c_int, handle, c.c_char_p)
    input_method = func(50, c.c_int, handle, c.c_int)
    poll = func(48, c.c_bool, handle, c.c_void_p, c.c_uint32)
    show = func(72, None, c.c_char_p)
    active = func(69, c.c_bool, handle)
    panel, icon = handle(), handle()
    check(create(KEY, TITLE, c.byref(panel), c.byref(icon)))
    check(image(icon, bytes(ROOT / "icon.png")))
    check(image(panel, bytes(ROOT / "play.png")))
    check(input_method(panel, 1))  # VROverlayInputMethod_Mouse
    print(f"{TITLE.decode()} tab ready", flush=True)
    if show_tab:
        show(KEY)
    child = None
    # VREvent_t: Linux packs the 48-byte data union at offset 12.
    event = c.create_string_buffer(60)
    while Path("/tmp/q2vr/pid").exists():
        if child is not None and child.poll() is not None:
            print(f"{TITLE.decode()} exited: {child.returncode}", flush=True)
            child = None
        while poll(panel, event, len(event)):
            kind, = struct.unpack_from("<I", event)
            if kind == 700:  # VREvent_Quit
                return
            if kind == 301 and active(panel):  # VREvent_MouseButtonDown
                # ShowDashboard(NULL) opens the last tab on SteamVR 2.17.
                # The game needs FOCUSED, not just VISIBLE, to receive input.
                subprocess.run(["/opt/steamvr/bin/linuxarm64/vrcmd", "--hidedashboard"],
                               check=False)
                child = handle_click(child)
        time.sleep(0.05)


def main():
    vr = c.CDLL("/opt/steamvr/bin/linuxarm64/libopenvr_api.so")
    err = c.c_int()
    vr.VR_InitInternal2(c.byref(err), 2, None)  # VRApplication_Overlay
    if err.value:
        sys.exit(f"SteamVR not ready: {err.value}")
    try:
        dashboard(vr, "--show" in sys.argv)
    finally:
        vr.VR_ShutdownInternal()


if __name__ == "__main__":
    if "--optics" in sys.argv:
        KEY, TITLE = b"q2.optics.lab", b"Optics Lab"
    main()
