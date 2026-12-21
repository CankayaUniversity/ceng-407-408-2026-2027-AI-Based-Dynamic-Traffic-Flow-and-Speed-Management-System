"""NFR-12: the filter is deterministic and breaks ties towards the LOWER value (the safer one)."""
import pytest


@pytest.mark.parametrize("previous, raw, expected", [(70, 65, 60), (60, 55, 50), (82, 81, 80)])
def test_equal_distance_picks_the_lower_value(make_filter, previous, raw, expected):
    safe, _ = make_filter(["A"]).apply({"A": raw}, {"A": previous}, {})
    assert safe["A"] == expected


def test_nearest_allowed_value_wins_when_there_is_no_tie(make_filter):
    safe, _ = make_filter(["A"]).apply({"A": 67}, {"A": 70}, {})
    assert safe["A"] == 70


def test_same_input_gives_same_output(make_filter):
    f = make_filter(["A", "B", "C"])
    raw, previous = {"A": 78, "B": 41, "C": 66}, {"A": 80, "B": 50, "C": 60}
    assert f.apply(raw, previous, {}) == f.apply(raw, previous, {})
