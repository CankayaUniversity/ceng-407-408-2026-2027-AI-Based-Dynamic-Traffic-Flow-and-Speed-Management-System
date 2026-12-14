"""
SAFETY FILTER (SRS FR-15, NFR-5..NFR-8)

Raw speed proposals of any controller pass through here. Order (SRS guide 9.4):
    1) NFR-8 fallback : a segment with an invalid measurement gets the legal limit (alarm logged)
    2) NFR-5 legal    : a proposal cannot exceed the legal limit
    3) NFR-6 step     : at most ±10 km/h change between two consecutive control steps of a segment
    4) NFR-7 neighbour: at most 20 km/h difference between consecutive segments; on violation the HIGHER one is
                        lowered (safe direction), but not below the step constraint
    5) discrete set   : snap to values a sign can show (nearest value within the step constraint)

Conflict rule (open issue D-18 in the SRS; our choice): the step constraint (NFR-6) always holds. The fallback
also returns to the legal limit within the step constraint. If the neighbour constraint cannot be met because
of the step constraint, the status is logged as "neighbour_violation".
"""


class SafetyFilter:
    def __init__(self, segments, cfg):
        self.legal = {s["segment_id"]: s["legal_limit_kmh"] for s in segments}
        self.down = {s["segment_id"]: s["downstream"] for s in segments}
        self.step = cfg["max_step_change_kmh"]
        self.neighbour = cfg["max_neighbour_diff_kmh"]
        self.discrete = sorted(cfg["discrete_limits_kmh"])

    def apply(self, raw, previous, valid):
        """raw, previous: {segment_id: km/h}; valid: {segment_id: bool}.
        Returns ({segment_id: safe km/h}, {segment_id: status})"""
        status, v = {}, {}
        for s, h in raw.items():
            if not valid.get(s, True):
                h, status[s] = self.legal[s], "fallback"
            v[s] = min(h, self.legal[s])
            lo, hi = previous[s] - self.step, previous[s] + self.step
            v[s] = max(lo, min(hi, v[s]))

        for _ in range(100):                       # neighbour constraint: until stable
            changed = False
            for s, a in self.down.items():
                if a is None or s not in v or a not in v:
                    continue
                high, low = (s, a) if v[s] > v[a] else (a, s)
                if v[high] - v[low] > self.neighbour:
                    new = max(v[low] + self.neighbour, previous[high] - self.step)
                    if new < v[high]:
                        v[high], changed = new, True
            if not changed:
                break

        for s in v:                                 # snap to the discrete set
            cands = [k for k in self.discrete if abs(k - previous[s]) <= self.step + 1e-9 and k <= self.legal[s]]
            v[s] = min(cands, key=lambda k: (abs(k - v[s]), k)) if cands else previous[s]

        for s, a in self.down.items():
            if a is not None and s in v and a in v and abs(v[s] - v[a]) > self.neighbour + 1e-9:
                status.setdefault(s, "neighbour_violation")
        for s in v:
            status.setdefault(s, "accepted" if abs(v[s] - raw[s]) < 1e-9 else "limited")
        return v, status
