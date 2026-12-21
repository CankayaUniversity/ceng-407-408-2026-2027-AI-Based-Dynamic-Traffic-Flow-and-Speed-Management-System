"""Randomized checks: whatever a controller proposes (even nonsense like 0 or 120 km/h), the limits that leave
the filter always satisfy NFR-8 (allowed set, ceiling), NFR-9 (step) and NFR-11 (invalid -> fallback).
The seeds are fixed, so a failure can be reproduced with the seed printed in the message."""
import random

from helpers import ALLOWED, STATUSES, make_segments
from safety_filter import SafetyFilter


def random_case(rng):
    ids = [f"S{i:02d}" for i in range(rng.randint(1, 19))]       # up to 19 segments, as in one D3 direction
    legal = {s: rng.choice([70, 82]) for s in ids}
    previous = {s: rng.choice([v for v in ALLOWED if v <= legal[s]]) for s in ids}
    raw = {s: rng.uniform(0, 120) for s in ids}
    valid = {s: rng.random() > 0.1 for s in ids}
    return ids, legal, previous, raw, valid


def test_invariants_hold_for_random_proposals(cfg):
    for seed in range(1000):
        rng = random.Random(seed)
        ids, legal, previous, raw, valid = random_case(rng)
        safe, status = SafetyFilter(make_segments(ids, legal), cfg).apply(raw, previous, valid)
        for s in ids:
            msg = f"seed={seed} segment={s} previous={previous[s]} raw={raw[s]:.1f} safe={safe[s]}"
            assert safe[s] in ALLOWED, msg                       # NFR-8 allowed set
            assert safe[s] <= legal[s], msg                      # NFR-8 ceiling
            assert abs(safe[s] - previous[s]) <= 10, msg         # NFR-9 step
            assert status[s] in STATUSES, msg
            if not valid[s]:
                assert status[s] == "fallback", msg              # NFR-11 alert
