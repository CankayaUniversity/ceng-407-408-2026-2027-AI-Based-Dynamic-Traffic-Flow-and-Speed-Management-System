"""
Helpers shared by the safety filter tests.

The simulation code does not use packages; it puts src/ and src/control/ on sys.path (see src/simulation.py).
The tests do the same, so `from safety_filter import SafetyFilter` works without SUMO being installed.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src", "control"))

DEFAULTS = os.path.join(ROOT, "scenarios", "defaults.json")

ALLOWED = [30, 40, 50, 60, 70, 80, 82]       # SRS v2.1 allowed speed set (km/h)
STATUSES = {"accepted", "limited", "fallback", "neighbour_violation"}


def load_control_cfg():
    """The "control" block of scenarios/defaults.json, the same settings the simulation uses."""
    with open(DEFAULTS, encoding="utf-8") as f:
        return json.load(f)["control"]


def make_segments(ids, legal=82):
    """One direction of road in driving order: ids[0] -> ids[1] -> ... (each segment knows its downstream one).
    legal: one legal limit for all segments, or {segment_id: km/h}."""
    limits = legal if isinstance(legal, dict) else {s: legal for s in ids}
    return [{"segment_id": s, "legal_limit_kmh": limits[s],
             "downstream": ids[i + 1] if i + 1 < len(ids) else None}
            for i, s in enumerate(ids)]
