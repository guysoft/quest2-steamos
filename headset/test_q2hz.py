from contextlib import nullcontext
import struct

import pytest

import q2hz


@pytest.fixture
def panel(monkeypatch):
    # The splash mode says 120 while scanout is still at 90.
    con = dict(conn=1, type=16, enc=28, props={"CRTC_ID": (1, 129)},
               modes=[dict(hdisplay=1920, vdisplay=3664, vrefresh=hz) for hz in (120, 90)],
               modes_raw=b"A" * 68 + b"B" * 68)
    info = dict(cons=[con], crtcs=[129], crtcmode={129: (None, {"vrefresh": 120})},
                planes=[dict(crtc=129, fb=263)] * 2)
    kms = dict(report=lambda fd: info, intf_timing=lambda: (1, 432, 4916),
               getprops=lambda *args: {"MODE_ID": (17, 3)})
    calls = []
    monkeypatch.setattr(q2hz, "kms_master", lambda: nullcontext(5))
    monkeypatch.setattr(q2hz, "commit", lambda *args: calls.append(args[-2:]))
    monkeypatch.setattr(q2hz, "underruns", lambda enc: (18, 18))
    monkeypatch.setattr(q2hz.time, "sleep", lambda delay: None)
    return kms, calls


def test_splash_requires_intermediate_mode(panel, monkeypatch):
    kms, calls = panel
    rates = iter([89.999, 120.031])
    monkeypatch.setattr(q2hz, "measure", lambda *args: next(rates))
    q2hz.run(kms, 4, "120", 1)
    assert calls == [(b"B" * 68, True), (b"A" * 68, True)]


def test_rejected_if_counter_stays_at_90(panel, monkeypatch):
    kms, _ = panel
    monkeypatch.setattr(q2hz, "measure", lambda *args: 90)
    with pytest.raises(RuntimeError, match="rate not reached"):
        q2hz.run(kms, 4, "120", 1)


def test_check_never_commits(panel, monkeypatch):
    kms, calls = panel
    monkeypatch.setattr(q2hz, "measure", lambda *args: 90)
    q2hz.run(kms, 4, "check", 1)
    assert calls == [(b"B" * 68, False), (b"A" * 68, False)]


def test_vblank_counter_rollover():
    replies = iter([struct.pack("<IIqq", 0, 2**32 - 60, 7, 500000),
                    struct.pack("<IIqq", 0, 60, 8, 500000)])
    kms = {"IOWR": lambda *args: 0, "ioctl": lambda *args: next(replies)}
    assert q2hz.measure(kms, 4, 0) == 120
