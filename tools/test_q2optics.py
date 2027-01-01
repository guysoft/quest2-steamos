import numpy as np
import pytest

from q2optics import parallax, stereo


def test_submitted_pair_and_missing_eye():
    rows = np.zeros((2, 18))
    rows[:, 4] = [0, 1]
    rows[:, 5] = [-.029, .029]
    np.testing.assert_allclose(stereo(rows), [58])
    with pytest.raises(ValueError):
        stereo(rows[:1])


def test_turn_about_eye_and_forward_shift():
    rows = np.zeros((2, 18))
    rows[0, 11] = 1
    half = np.radians(15)
    rows[1, 9:12] = [np.sin(half), 0, np.cos(half)]
    center = {"yaw": 0, "origin": [0, 0, 0]}
    np.testing.assert_allclose(parallax(rows, center, [0]*5, 1), 0, atol=1e-10)
    shifted = parallax(rows, center, [20, 0, 0, 0, 0], 1)
    expected = np.degrees(np.arctan2(.25, .5*np.cos(2*half)-.02)) - 30
    np.testing.assert_allclose(shifted, [[0, 0], [expected, 0]], atol=1e-10)


def test_spacing_opposite_in_each_eye():
    rows = np.zeros((1, 18))
    rows[:, 11] = 1
    center = {"yaw": 0, "origin": [0, 0, 0]}
    for eye in (-1, 1):
        change = parallax(rows, center, [0, 0, 0, 0, 4], eye)
        np.testing.assert_allclose(change, [[-eye*np.degrees(np.arctan(.004)), 0]])
