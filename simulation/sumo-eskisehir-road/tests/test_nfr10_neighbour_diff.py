"""NFR-10: adjacent segments of one direction differ by at most 20 km/h. The filter fixes a violation by lowering
the HIGHER segment (safe direction); it never raises the lower one."""
from helpers import make_segments
from safety_filter import SafetyFilter


def test_higher_upstream_segment_is_lowered(make_filter):
    safe, status = make_filter(["A", "B"]).apply({"A": 80, "B": 50}, {"A": 80, "B": 60}, {})
    assert safe == {"A": 70, "B": 50}
    assert status == {"A": "limited", "B": "accepted"}


def test_higher_downstream_segment_is_lowered(make_filter):
    safe, status = make_filter(["A", "B"]).apply({"A": 50, "B": 80}, {"A": 60, "B": 80}, {})
    assert safe == {"A": 50, "B": 70}
    assert status == {"A": "accepted", "B": "limited"}


def test_correction_propagates_along_a_chain(make_filter):
    safe, _ = make_filter(["A", "B", "C"]).apply({"A": 80, "B": 80, "C": 40}, {"A": 80, "B": 70, "C": 50}, {})
    assert safe == {"A": 80, "B": 60, "C": 40}
    assert abs(safe["A"] - safe["B"]) <= 20 and abs(safe["B"] - safe["C"]) <= 20


def test_opposite_directions_are_not_neighbours(cfg):
    """Eastbound E1 -> E2 and westbound W1 -> W2 share no link, so a low E2 does not pull W1 down."""
    f = SafetyFilter(make_segments(["E1", "E2"]) + make_segments(["W1", "W2"]), cfg)
    safe, status = f.apply({"E1": 70, "E2": 50, "W1": 82, "W2": 82},
                           {"E1": 70, "E2": 60, "W1": 82, "W2": 82}, {})
    assert safe["W1"] == 82 and safe["W2"] == 82
    assert status["W1"] == "accepted"
