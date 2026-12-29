#!/usr/bin/env python3
"""Pull the Quest 2's current stereo scanout via USB or snapshot-only SSH."""

import base64
import binascii
import fcntl
import inspect
import mmap
import os
from pathlib import Path
import struct
import subprocess
import sys
import zlib


def snapshot():
    # Same GETFB path as q2record.py. GETFB2 isn't available on this kernel.
    with open("/dev/dri/card0", "r+b", buffering=0) as card:
        plane = int(Path("/run/q2kms.scale").read_text().split()[1])
        fcntl.ioctl(card, 0x4010640D, struct.pack("<QQ", 2, 1))  # universal planes
        info = fcntl.ioctl(card, 0xC02064B6, struct.pack("<I28x", plane))
        fb, = struct.unpack_from("<I", info, 8)
        if not fb:
            raise RuntimeError("no active framebuffer")
        info = fcntl.ioctl(card, 0xC01C64AD, struct.pack("<I24x", fb))
        _, w, h, pitch, bpp, depth, handle = struct.unpack("<7I", info)
        if (bpp, depth) != (32, 24) or not handle or pitch < w * 4:
            raise RuntimeError("expected a readable XRGB8888 framebuffer")
        info = fcntl.ioctl(card, 0xC01064B3, struct.pack("<I12x", handle))
        offset, = struct.unpack_from("<Q", info, 8)
        with mmap.mmap(card.fileno(), h * pitch, prot=mmap.PROT_READ, offset=offset) as buf:
            pixels = buf[:]
    return w, h, pitch, pixels


def stereo_png(w, h, pitch, pixels):
    # Rotate clockwise: the bottom half becomes the left eye (eyeswap=1).
    if not (w > 0 and h > 0 and pitch >= w * 4 and len(pixels) == h * pitch):
        raise ValueError("invalid scanout dimensions")
    raw = bytearray()
    row = bytearray(h * 3)
    for x in range(w):
        start = (h - 1) * pitch + x * 4
        for channel in range(3):
            row[channel::3] = pixels[start + 2 - channel::-pitch]
        raw.append(0)  # no PNG row filter
        raw.extend(row)

    def chunk(name, data):
        crc = zlib.crc32(name + data)
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", crc)

    header = struct.pack(">IIBBBBB", h, w, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw, 2)) + chunk(b"IEND", b""))


def frame_bytes():
    w, h, pitch, data = snapshot()
    return zlib.compress(struct.pack('<III', w, h, pitch) + data, 1)


def decode(frame):
    data = zlib.decompress(frame)
    w, h, pitch = struct.unpack_from("<III", data)
    return stereo_png(w, h, pitch, data[12:])


def wifi():
    known = Path.home() / ".config/q2panelshot/known_hosts"
    cmd = ["ssh", "-T", "-p", "2222", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
           "-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={known}",
           "-o", "HostKeyAlias=q2panelshot", "-o", "IdentitiesOnly=yes",
           "-i", str(Path.home() / ".ssh/id_ed25519"),
           "root@" + os.environ.get("Q2_HOST", "frame.local"), "snapshot"]
    try:
        return decode(subprocess.check_output(cmd, timeout=20))
    except (subprocess.SubprocessError, zlib.error) as exc:
        sys.exit(f"Wi-Fi snapshot failed: {exc}")


def pull():
    # Send just the reader. Compress before base64 for the line-oriented shell.
    source = "import base64,fcntl,mmap,struct,zlib\nfrom pathlib import Path\n"
    source += inspect.getsource(snapshot) + inspect.getsource(frame_bytes)
    source += """
encoded = base64.b64encode(frame_bytes())
for start in range(0, len(encoded), 4096):
    print(encoded[start:start+4096].decode())
"""
    code = base64.b64encode(zlib.compress(source.encode())).decode()
    cmd = f"""python3 -c 'import zlib,base64;exec(zlib.decompress(base64.b64decode("{code}")))'"""
    result = subprocess.run([Path(__file__).with_name("q2sh"), cmd], stdout=subprocess.PIPE,
                            env=dict(os.environ, Q2_BULK="1"))
    if result.returncode:
        sys.exit(result.stdout.decode(errors="replace") or "USB capture failed")
    return decode(base64.b64decode(b"".join(result.stdout.split()), validate=True))


if __name__ == "__main__":
    if sys.argv[1:] == ["--serve"]:
        if os.environ.get("SSH_ORIGINAL_COMMAND") != "snapshot":
            sys.exit("snapshot only")
        sys.stdout.buffer.write(frame_bytes())
        sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "--wifi":
        png = wifi()
    elif len(sys.argv) == 2:
        try:
            png = pull()
        except (binascii.Error, zlib.error):
            print("Damaged USB transfer; capturing a new frame", file=sys.stderr)
            png = pull()
    else:
        sys.exit("usage: q2panelshot.py [--wifi] OUT.png")
    with open(sys.argv[-1], "xb") as out:
        out.write(png)
