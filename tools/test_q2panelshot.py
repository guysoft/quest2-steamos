import struct
import zlib

import pytest

import q2panelshot
from q2panelshot import stereo_png


def test_stereo_order_and_padding():
    # 2x4 portrait scanout with one unused pixel per row.
    red, blue = b"\0\0\xff", b"\xff\0\0"
    pixels = b"".join(color + b"\xff" + b"\0" * 8 for color in (blue, blue, red, red))
    png = stereo_png(2, 4, 12, pixels)
    assert struct.unpack_from(">II", png, 16) == (4, 2)
    data = zlib.decompress(png[png.index(b"IDAT") + 4:])
    assert data == b"\0" + b"\xff\0\0" * 2 + b"\0\0\xff" * 2 + b"\0" * 13


def test_incomplete_frame():
    with pytest.raises(ValueError):
        stereo_png(2, 4, 8, bytes(31))


def test_transfer_integrity(monkeypatch):
    frame = 2, 4, 8, bytes(range(32))
    monkeypatch.setattr(q2panelshot, "snapshot", lambda: frame)
    payload = q2panelshot.frame_bytes()
    assert q2panelshot.decode(payload) == stereo_png(*frame)
    with pytest.raises(zlib.error):
        q2panelshot.decode(payload[:-1])
