"""Demand that changes during the run (Category 5, src/corridor_demand.py). Needs neither SUMO nor a network."""
import os
import sys

import pytest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "src"))
import corridor_demand as cd  # noqa: E402

RAMP = [[900, 0.4], [4500, 1.0]]


def test_curve_is_constant_outside_and_straight_inside():
    assert cd.curve_value(RAMP, 0) == 0.4
    assert cd.curve_value(RAMP, 2700) == pytest.approx(0.7)
    assert cd.curve_value(RAMP, 9999) == 1.0


def test_two_points_at_the_same_second_make_a_jump():
    c = [[0, 1.0], [600, 1.0], [600, 0.1], [1200, 0.1], [1200, 1.0]]
    assert cd.curve_value(c, 599) == 1.0
    assert cd.curve_value(c, 600) == 0.1
    assert cd.curve_mean(c, 540, 660) == pytest.approx(0.55, abs=1e-4)


def test_minute_slices_keep_the_number_of_vehicles():
    slices = sum(cd.curve_mean(RAMP, t, t + 60) * 60 for t in range(0, 6000, 60))
    exact = 900 * 0.4 + 3600 * 0.7 + 1500 * 1.0
    assert slices == pytest.approx(exact, rel=1e-6)


@pytest.mark.parametrize("direction", ["east", "west"])
def test_platoons_keep_the_mean_flow(direction):
    p = {"cycle_s": 120, "on_s": 60, "on": 1.8, "shift_s": {"west": 45}}
    k = [cd.pulse_mean(p, t, t + 15, direction) for t in range(0, 1200, 15)]
    assert sum(k) / len(k) == pytest.approx(1.0)
    assert max(k) == pytest.approx(1.8) and min(k) == pytest.approx(0.2)


def test_side_roads_can_follow_their_own_curve():
    dc = {"east": RAMP, "west": RAMP, "side": [[0, 1.0]]}
    assert cd.curve_of(dc, "east_main", "east") is RAMP
    assert cd.curve_of(dc, "umitkoy_2", "east") == [[0, 1.0]]
    assert cd.curve_of({"east": RAMP, "west": RAMP}, "umitkoy_2", "west") is RAMP
