"""
MOTORCYCLE FILTERING: motorcycles and couriers ride past the standing cars of a queue.

SUMO's sublane model was tried first and locks this road artificially (peak hour, one seed: delay 193 -> 380-680 s, moving
collisions 27 -> 190-4,400), because the waiting CARS slide sideways and block two lanes at once. Instead the road has a 1 m
strip for motorcycles only, beside the leftmost lane (build_filter_lane.py). This class sets its speed every 5 s:
  queue beside it (< below_kmh)  -> speed of the queue + extra_kmh
  traffic flows                  -> same speed as the lane beside it, so the strip is no extra lane in free flow
Both numbers are ASSUMPTIONS.
"""
import traci
from traci import constants as tc


class MotorcycleFilter:
    def __init__(self, cfg, filter_lanes):
        self.c = cfg
        self.pairs = {f"{e}_{k - 1}": f"{e}_{k}" for e, k in filter_lanes.items()}
        self.v = {}
        for beside in self.pairs:
            traci.lane.subscribe(beside, [tc.LAST_STEP_MEAN_SPEED, tc.VAR_MAXSPEED, tc.LAST_STEP_VEHICLE_NUMBER])

    def step(self):
        for beside, r in traci.lane.getAllSubscriptionResults().items():
            strip = self.pairs.get(beside)
            if strip is None:
                continue
            limit = r[tc.VAR_MAXSPEED]
            v = min(limit, r[tc.LAST_STEP_MEAN_SPEED]) if r[tc.LAST_STEP_VEHICLE_NUMBER] else limit
            if v * 3.6 < self.c["below_kmh"]:
                v = min(limit, v + self.c["extra_kmh"] / 3.6)
            v = max(2.0, v)
            if abs(v - self.v.get(strip, -9)) > 0.3:
                traci.lane.setMaxSpeed(strip, v)
                self.v[strip] = v
