"""
LAYER 5 — SPEED CONTROL SYSTEM: controllers

Every controller implements the same interface (SRS NFR-13: adding a method does not change other modules):
    c = Controller(segments, control_cfg)
    raw = c.decide(t, measurement, limits)   -> {segment_id: raw proposal km/h} or None (no intervention)
        measurement: {segment_id: {"speed": km/h | None, "vehicles": n, "valid": bool}}  (period mean)
        limits     : limits currently applied
A raw proposal always passes the safety filter (safety_filter.py); the controller need not know about it.

Controllers:
    uncontrolled  fixed legal limit (SRS FR-18 i)
    rule          rule-based VSL of the earlier demo: stepped limit from the forecast speed of the next
                  2 downstream segments. (SPECIALIST-like and MTFC baselines come later.)
NOTE: this phase runs uncontrolled only.
"""
import forecast


class Uncontrolled:
    name = "uncontrolled"

    def __init__(self, segments, cfg):
        pass

    def decide(self, t, measurement, limits):
        return None


class Rule:
    name = "rule"
    # lowest forecast speed downstream -> target limit (km/h). ASSUMPTION: demo values.
    THRESHOLDS = [(35, 50), (55, 60), (70, 70)]
    RAISE_WAIT = 2               # periods the target must stay high before the limit is raised
    SMOOTHING = 0.5              # exponential smoothing of period measurements

    def __init__(self, segments, cfg):
        self.legal = {s["segment_id"]: s["legal_limit_kmh"] for s in segments}
        self.down = {s["segment_id"]: s["downstream"] for s in segments}
        self.forecaster = forecast.DampedTrend(upper=max(self.legal.values()))
        self.history = {s: [] for s in self.legal}
        self.raise_count = {s: 0 for s in self.legal}
        self.last_forecast = {}

    def _target(self, v):
        for th, limit in self.THRESHOLDS:
            if v < th:
                return limit
        return None

    def decide(self, t, measurement, limits):
        for s, o in measurement.items():
            v = o["speed"] if o["speed"] is not None else self.legal[s]     # no vehicle = free flow
            h = self.history[s]
            h.append(v if not h else self.SMOOTHING * v + (1 - self.SMOOTHING) * h[-1])
            del h[:-10]
        self.last_forecast = self.forecaster.predict(self.history)

        raw = {}
        for s in self.legal:
            ahead, a = [], self.down[s]
            while a is not None and len(ahead) < 2:
                ahead.append(self.last_forecast[a])
                a = self.down[a]
            h = self._target(min(ahead)) if ahead else None
            h = self.legal[s] if h is None else h
            if h > limits[s]:
                self.raise_count[s] += 1
                if self.raise_count[s] < self.RAISE_WAIT:
                    h = limits[s]                  # avoid flicker: do not raise at once
            else:
                self.raise_count[s] = 0
            raw[s] = h
        return raw


class Predictive(Rule):
    """Rule + a look at the ramps (Scenario Plan 4.6: lower the speed BEFORE the jam).
    Expected flow at a merge = flow on the main road just before it + vehicles already on the ramp (they arrive within
    about a minute). If that is more than the road after the merge can carry, the segments before the merge are slowed
    although the speed is still high. The simulation passes the counts in measurement["_ramps"]."""
    name = "predictive"
    CAPACITY = 1850              # veh/h per lane after the merge. ASSUMPTION
    LEVELS = [(1.10, 50), (1.0, 60), (0.9, 70)]          # expected flow / capacity -> limit of the segments before it
    REACH = 3                    # segments before the merge

    def __init__(self, segments, cfg):
        super().__init__(segments, cfg)
        self.up = {s["segment_id"]: s["upstream"] for s in segments}

    def decide(self, t, measurement, limits):
        ramps = measurement.pop("_ramps", {})
        raw = super().decide(t, measurement, limits)
        for r in ramps.values():
            x = (r["main_flow"] + r["ramp_flow"]) / (self.CAPACITY * r["lanes"])
            h = next((v for k, v in self.LEVELS if x >= k), None)
            s = r["segment"]
            for _ in range(self.REACH):
                if h is None or s is None:
                    break
                if h < raw[s]:
                    raw[s], self.raise_count[s] = h, 0
                s = self.up[s]
        return raw


CONTROLLERS = {c.name: c for c in (Uncontrolled, Rule, Predictive)}


def create(name, segments, cfg):
    if name not in CONTROLLERS:
        raise ValueError(f"Unknown controller: {name} (defined: {list(CONTROLLERS)})")
    return CONTROLLERS[name](segments, cfg)
