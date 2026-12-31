import numpy as np
import pytest

from q2motion import analyze, fit_pivot, pairs, rotate
from q2motion_capture import latest, STATE, upright


def test_newest_valid_slot():
    data = bytearray(288)
    STATE.pack_into(data, 24, 1, 0x8f, 0, 0, 0, 1, *([0]*6), 100)
    STATE.pack_into(data, 184, 1, 0x8f, 1, 0, 0, 0, *([0]*6), 200)
    assert not upright(latest(data, 201))
    data[184] = 0
    assert upright(latest(data, 201))
    assert latest(data, 200_000_000) is None


@pytest.mark.parametrize("frame", ["head", "room"])
def test_pitch_after_quarter_turn(frame, capsys):
    # Yaw 90°, then pitch at 1 rad/s: head +X points along world -Z.
    t = np.arange(0, 2, .002)
    s, c = np.sin(t/2), np.cos(t/2)
    q = np.column_stack((s, c, -s, c))/np.sqrt(2)
    q[500:] *= -1  # equivalent quaternion, no jump
    rate = [1, 0, 0] if frame == "head" else [0, 0, -1]
    rows = np.column_stack((t*1e9, (t+.004)*1e9, np.full(len(t), 143),
                            q, np.zeros((len(t), 3)), np.tile(rate, (len(t), 1))))
    analyze(rows)
    text = capsys.readouterr().out
    assert f"{frame}: rate RMS deg/s 0.00;" in text
    assert f"{frame} 100% at 16 ms: mean 0.000°" in text
    assert "Unreliable pivot" in text


def test_pivot_and_tracking_loss():
    t = np.arange(100)*.005
    valid = np.ones(100, bool)
    valid[50] = False
    i, j = pairs(t, valid, np.full_like(t, .05))
    assert not np.any((i <= 50) & (j >= 50))
    q = np.random.default_rng(5).normal(size=(100, 4))
    q /= np.linalg.norm(q, axis=1)[:, None]
    arm = [.01, .075, -.08]
    pos = rotate(q, arm)+[2, 1.6, -3]
    r, ratio, residual = fit_pivot(q, pos, i, j)
    np.testing.assert_allclose(r, arm)
    assert ratio > .2 and residual < 1e-8
