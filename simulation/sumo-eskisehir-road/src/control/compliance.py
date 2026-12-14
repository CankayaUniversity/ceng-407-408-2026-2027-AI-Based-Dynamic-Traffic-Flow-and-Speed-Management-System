"""
DRIVER COMPLIANCE (Scenario Plan: compliance 25/50/75/100%; SRS A-05)

In SUMO, when a segment's limit is lowered EVERYONE on it follows the new limit (100% compliance).
With compliance u < 1, a share (1-u) of vehicles is marked "non-compliant" at departure; they ignore the dynamic
limit and keep driving relative to the legal limit:
    speedFactor = own_speedFactor * legal_limit / segment_limit
The segment of non-compliant vehicles is tracked by TraCI subscription and updated when it or the limit changes.
Not applied in uncontrolled runs.
"""
import traci
from traci import constants as tc


class Compliance:
    def __init__(self, share, rng, legal):
        self.share = share
        self.rng = rng
        self.legal = legal               # {segment_id: km/h}
        self.noncompliant = {}           # vid -> [own speedFactor, current segment]
        self.total = 0

    @property
    def active(self):
        return self.share < 1.0

    def _set(self, vid, seg, limits):
        sf, _ = self.noncompliant[vid]
        self.noncompliant[vid][1] = seg
        if seg in limits:
            traci.vehicle.setSpeedFactor(vid, sf * self.legal[seg] / limits[seg])

    def step(self, limits):
        if not self.active:
            return
        for vid in traci.simulation.getDepartedIDList():
            self.total += 1
            if self.rng.random() >= self.share:
                self.noncompliant[vid] = [traci.vehicle.getSpeedFactor(vid), None]
                traci.vehicle.subscribe(vid, [tc.VAR_ROAD_ID])
        for vid in traci.simulation.getArrivedIDList():
            self.noncompliant.pop(vid, None)
        res = traci.vehicle.getAllSubscriptionResults()
        for vid, (sf, seg) in list(self.noncompliant.items()):
            road = res.get(vid, {}).get(tc.VAR_ROAD_ID)
            if road is not None and road != seg and not road.startswith(":"):
                self._set(vid, road, limits)

    def limits_changed(self, changed, limits):
        if not self.active:
            return
        for vid, (sf, seg) in self.noncompliant.items():
            if seg in changed:
                self._set(vid, seg, limits)
