"""The control settings in scenarios/defaults.json match the safety rules of SRS v2.1 (Section 8.3)."""
from helpers import ALLOWED


def test_allowed_speed_set_matches_srs(cfg):
    assert sorted(cfg["discrete_limits_kmh"]) == ALLOWED


def test_temporal_step_is_10_kmh(cfg):          # NFR-9
    assert cfg["max_step_change_kmh"] == 10


def test_neighbour_difference_is_20_kmh(cfg):   # NFR-10
    assert cfg["max_neighbour_diff_kmh"] == 20


def test_unchanged_allowed_proposal_is_accepted(make_filter):
    safe, status = make_filter(["A"]).apply({"A": 70}, {"A": 70}, {"A": True})
    assert safe == {"A": 70}
    assert status == {"A": "accepted"}
