"""
Known gaps between the current safety filter and SRS v2.1.

SRS v2.1 (Appendix B, safety filter procedure) already notes that the current code checks the temporal rule
before the spatial one and must be revised and tested before controlled D3 runs. The tests below describe the
behaviour the SRS asks for. They are marked xfail(strict=True):
  - today they fail, and pytest reports them as "xfailed" (expected),
  - once the filter is fixed they pass, pytest reports XPASS as an ERROR, and the xfail marker must be removed.
So this file is a to-do list that checks itself.
"""
import pytest

from safety_filter import SafetyFilter
from helpers import make_segments


@pytest.mark.xfail(strict=True, reason="snapping to 82 after the neighbour pass leaves a 22 km/h gap "
                                       "although 80 was reachable within the step rule")
def test_nfr10_holds_after_quantisation_near_82(make_filter):
    safe, _ = make_filter(["A", "B"]).apply({"A": 82, "B": 62}, {"A": 82, "B": 70}, {})
    assert abs(safe["A"] - safe["B"]) <= 20


@pytest.mark.xfail(strict=True, reason="NFR-12 puts the spatial rule (NFR-10) before the temporal rule (NFR-9); "
                                       "the code keeps the step rule and logs neighbour_violation instead")
def test_nfr12_spatial_rule_has_priority_over_temporal_rule(make_filter):
    safe, _ = make_filter(["A", "B"]).apply({"A": 82, "B": 40}, {"A": 82, "B": 60}, {})
    assert abs(safe["A"] - safe["B"]) <= 20


@pytest.mark.xfail(strict=True, reason="NFR-13 anti-oscillation (raise only after two consecutive higher targets) "
                                       "is not implemented; the filter keeps no history")
def test_nfr13_raise_needs_two_consecutive_higher_targets(make_filter):
    f = make_filter(["A"])
    first, _ = f.apply({"A": 70}, {"A": 60}, {})
    assert first["A"] == 60                     # first higher target: hold
    second, _ = f.apply({"A": 70}, {"A": first["A"]}, {})
    assert second["A"] == 70                    # second consecutive higher target: raise


@pytest.mark.xfail(strict=True, reason="NFR-8 asks to reject infeasible configurations; the constructor "
                                       "accepts them and the filter silently holds the previous limit")
@pytest.mark.parametrize("overrides, legal", [
    ({"discrete_limits_kmh": []}, 82),           # no allowed value at all
    ({}, 20),                                    # legal limit below the smallest allowed value (30)
])
def test_nfr8_infeasible_configuration_is_rejected(cfg, overrides, legal):
    with pytest.raises(ValueError):
        SafetyFilter(make_segments(["A"], legal), {**cfg, **overrides})
