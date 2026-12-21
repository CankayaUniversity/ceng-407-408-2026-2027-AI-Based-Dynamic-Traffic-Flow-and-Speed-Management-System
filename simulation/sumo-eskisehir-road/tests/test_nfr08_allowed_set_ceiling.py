"""NFR-8: applied limits belong to the allowed set and never exceed the legal limit (ceiling) of the segment."""
import pytest

from helpers import ALLOWED


def test_proposal_above_legal_limit_is_capped(make_filter):
    safe, status = make_filter(["A"]).apply({"A": 100}, {"A": 82}, {})
    assert safe["A"] == 82
    assert status["A"] == "limited"


def test_lower_legal_limit_of_one_segment_is_respected(make_filter):
    f = make_filter(["A", "B"], legal={"A": 82, "B": 70})
    safe, status = f.apply({"A": 82, "B": 82}, {"A": 82, "B": 70}, {})
    assert safe == {"A": 82, "B": 70}
    assert status == {"A": "accepted", "B": "limited"}


@pytest.mark.parametrize("raw", [33, 47, 58, 61, 74, 79])
def test_value_outside_allowed_set_is_snapped_into_it(make_filter, raw):
    safe, status = make_filter(["A"]).apply({"A": raw}, {"A": 60}, {})
    assert safe["A"] in ALLOWED
    assert status["A"] == "limited"


@pytest.mark.parametrize("previous, raw", [(82, 80), (80, 70), (70, 60), (60, 70), (70, 80), (80, 82)])
def test_allowed_value_within_one_step_is_accepted_as_is(make_filter, previous, raw):
    safe, status = make_filter(["A"]).apply({"A": raw}, {"A": previous}, {})
    assert safe["A"] == raw
    assert status["A"] == "accepted"
