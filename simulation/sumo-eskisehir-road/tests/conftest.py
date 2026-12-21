import pytest

from helpers import load_control_cfg, make_segments
from safety_filter import SafetyFilter


@pytest.fixture
def cfg():
    return load_control_cfg()


@pytest.fixture
def make_filter(cfg):
    """make_filter(["A", "B"], legal=82, **cfg_overrides) -> SafetyFilter for one direction A -> B."""
    def _make(ids, legal=82, **overrides):
        return SafetyFilter(make_segments(ids, legal), {**cfg, **overrides})
    return _make
