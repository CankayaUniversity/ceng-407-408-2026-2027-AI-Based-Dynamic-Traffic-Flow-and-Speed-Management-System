"""
LAYER 4 — EVENT SYSTEM

Applies the scenario's "events" list with TraCI during the simulation and logs every event to events.csv.

Events:
    sudden_braking  (1.7) A random vehicle in the given segments brakes hard, drives slowly for a short time and
                    returns to normal. The trigger of phantom jams (stop-and-go waves without a crash or junction).
                    Settings: directions, segments [first, last] (index), interval_s [min, max], target_speed_kmh,
                    brake_s, slow_s, all_lanes

    accident        (2.x) A crash in the middle of a segment: in each blocked lane one vehicle brakes hard
                    (~7.5 m/s²) and stays there (SUMO stop, so it is never teleported). The followers must brake
                    and merge into the open lanes. Lanes can reopen in stages (tow truck / police) and the scene is
                    cleared at clear_s.
                    Settings: direction, km (from the start of the direction), lanes (0 = right, 1 = middle,
                    2 = left), start_s, clear_s, reopen [{"t": ..., "lanes": [...]}] (optional)
                    While the scene is on the road two driver behaviours act (parameters: drivers.py):
                      MERGE TIMING  a driver in a blocked lane asks to move to the nearest open lane once the
                                    distance to the obstacle is below its merge_warning_m (calm 300 m ...
                                    aggressive 40 m = drives up and dives in at the last moment).
                      RUBBERNECKING every driver passing the scene (same direction AND opposite carriageway) looks
                                    with its profile's rubberneck_share; a looker slows to a fraction of its speed
                                    for a few seconds. Lanes next to the crash (same direction) and the median-side
                                    left lane (opposite direction) slow more (Knoop et al. 2008). A distracted
                                    (phone) driver films: looks longer and slows more.

To add a new event: add a class (start / step methods) to EVENTS.
Planned later: side-road / ramp demand surge (3.6, 4.6), slow vehicle (6.4).
"""
import math

import traci
from traci import constants as tc

RED = (255, 0, 0, 255)
ORANGE = (255, 140, 0, 255)


class Corridor:
    """Conversions between 'metres from the start of a direction' and (edge, lane position)."""

    def __init__(self, segments, edge_lengths):
        self.segs = {}
        for s in segments:
            self.segs.setdefault(s["direction"], []).append(s)
        for v in self.segs.values():
            v.sort(key=lambda s: s["index"])
        self.by_id = {s["segment_id"]: s for s in segments}
        self.edge_len = edge_lengths            # lane length of each edge (slightly shorter than drawn length)

    def to_edge(self, direction, m):
        for s in self.segs[direction]:
            if s["start_m"] <= m < s["end_m"] or s is self.segs[direction][-1]:
                frac = (m - s["start_m"]) / s["length_m"]
                return s["segment_id"], max(0.1, min(self.edge_len[s["segment_id"]] - 0.1,
                                                     frac * self.edge_len[s["segment_id"]]))
        raise ValueError(m)

    def to_m(self, edge, pos):
        s = self.by_id.get(edge)
        if s is None:
            return None
        return s["start_m"] + pos / self.edge_len[edge] * s["length_m"]

    def edges_between(self, direction, m0, m1):
        return [s["segment_id"] for s in self.segs[direction] if s["end_m"] > m0 and s["start_m"] < m1]


class _Pending:
    """Actions scheduled for later (time, function)."""

    def __init__(self):
        self.items = []

    def add(self, t, fn):
        self.items.append((t, fn))

    def run(self, t):
        keep = []
        for when, fn in self.items:
            if t >= when:
                try:
                    fn()
                except traci.TraCIException:
                    pass            # the vehicle may have left the road in the meantime
            else:
                keep.append((when, fn))
        self.items = keep


class SuddenBraking:
    def __init__(self, cfg, ctx):
        self.cfg = cfg
        self.rng = ctx["rng"]
        self.log = ctx["log"]
        first, last = cfg["segments"]
        self.candidates = {d: [s["segment_id"] for s in ctx["segments"] if s["direction"] == d and first <= s["index"] <= last]
                           for d in cfg["directions"]}
        self.next = {}
        self.pending = _Pending()

    def start(self, t):
        for d in self.candidates:
            self.next[d] = t + self.rng.uniform(*self.cfg["interval_s"])

    def step(self, t):
        self.pending.run(t)
        target = self.cfg["target_speed_kmh"] / 3.6
        for d, when in self.next.items():
            if t < when:
                continue
            seg = self.rng.choice(self.candidates[d])
            vehs = [v for v in traci.edge.getLastStepVehicleIDs(seg) if traci.vehicle.getSpeed(v) > target + 20 / 3.6]
            if not vehs:
                self.next[d] = t + 1          # no suitable vehicle, try again in 1 s
                continue
            if self.cfg.get("all_lanes"):
                # cross-section braking: at a random point, the vehicle nearest to it in every lane
                point = traci.vehicle.getLanePosition(self.rng.choice(vehs))
                nearest = {}
                for v in vehs:
                    ln, dist = traci.vehicle.getLaneIndex(v), abs(traci.vehicle.getLanePosition(v) - point)
                    if ln not in nearest or dist < nearest[ln][1]:
                        nearest[ln] = (v, dist)
                chosen = [v for v, _ in nearest.values()]
            else:
                chosen = [self.rng.choice(vehs)]
            v0 = sum(traci.vehicle.getSpeed(v) for v in chosen) / len(chosen) * 3.6
            for vid in chosen:
                color = traci.vehicle.getColor(vid)
                traci.vehicle.slowDown(vid, target, self.cfg["brake_s"])
                traci.vehicle.setColor(vid, RED)
                t_slow = t + self.cfg["brake_s"]
                t_free = t_slow + self.cfg["slow_s"]
                self.pending.add(t_slow, lambda v=vid: traci.vehicle.setSpeed(v, target))
                self.pending.add(t_free, lambda v=vid, c=color: (traci.vehicle.setSpeed(v, -1),
                                                                 traci.vehicle.setColor(v, c)))
            self.log(t, seg, "sudden_braking", " ".join(chosen),
                     f"{len(chosen)} vehicles, mean {v0:.0f} km/h -> {self.cfg['target_speed_kmh']} km/h")
            self.next[d] = t + self.rng.uniform(*self.cfg["interval_s"])


class Accident:
    HARD_DECEL = 7.5             # m/s², crash-like stop of the involved vehicle
    SEARCH_M = (25, 350)         # look for the involved vehicle this far upstream of the crash point
    COMFORT_DECEL = 2.0          # m/s², braking of a driver who has seen the hazard / slows down to look
    SCENE_RADIUS_M = 520         # context subscription radius (merge zone 450 m + margin)

    def __init__(self, cfg, ctx):
        self.cfg = cfg
        self.rng = ctx["rng"]
        self.log = ctx["log"]
        self.cor = ctx["corridor"]
        self.types = ctx["incident"]                # vtype -> {rubberneck_share, merge_warning_m, filming}
        self.rb = ctx["rubbernecking"]
        self.nlanes = ctx["lanes"]
        self.dir = cfg["direction"]
        self.m = cfg["km"] * 1000
        self.edge, self.pos = self.cor.to_edge(self.dir, self.m)
        self.opp_dir = "west" if self.dir == "east" else "east"
        self.opp_m = ctx["opposite_m"](self.dir, self.m)
        # reopening schedule: lane -> time it reopens
        self.reopen_at = {ln: cfg["clear_s"] for ln in cfg["lanes"]}
        for r in cfg.get("reopen", []):
            for ln in r["lanes"]:
                self.reopen_at[ln] = r["t"]
        self.crashed = {}                            # lane -> vehicle id
        self.stopped = set()
        self.blocked = set()                         # lanes currently blocked by a standing vehicle
        self.decided = {}                            # (vehicle, relation) -> looked?
        self.merge_asked = {}
        self.capped = set()
        self.pending = _Pending()
        self.cleared = False
        self.next_scan = 0.0

    def start(self, t):
        # one context subscription around the scene delivers position/lane/speed/type of every nearby vehicle in
        # both directions in a single call per step (per-vehicle TraCI calls made the runs 3x slower)
        x, y = traci.simulation.convert2D(self.edge, self.pos, 0)
        traci.poi.add("accident_scene", x, y, (255, 0, 0, 255), "accident", 10)
        traci.poi.subscribeContext("accident_scene", tc.CMD_GET_VEHICLE_VARIABLE, self.SCENE_RADIUS_M,
                                   [tc.VAR_ROAD_ID, tc.VAR_LANEPOSITION, tc.VAR_LANE_INDEX, tc.VAR_SPEED, tc.VAR_TYPE])
        self.near = {}
        self.log(t, self.edge, "accident_planned", "",
                 f"direction {self.dir}, km {self.m / 1000:.3f}, lanes {self.cfg['lanes']}, "
                 f"start {self.cfg['start_s']} s, clear {self.cfg['clear_s']} s; opposite km {self.opp_m / 1000:.3f}")

    # ---------------------------------------------------------------- the crash itself
    def _involve(self, t, lane):
        """Picks a vehicle in `lane` that can still stop at the crash point with hard braking."""
        best = None
        for e in self.cor.edges_between(self.dir, self.m - self.SEARCH_M[1], self.m):
            for v in traci.edge.getLastStepVehicleIDs(e):
                if traci.vehicle.getLaneIndex(v) != lane or v in self.crashed.values():
                    continue
                vm = self.cor.to_m(e, traci.vehicle.getLanePosition(v))
                dist = self.m - vm
                spd = traci.vehicle.getSpeed(v)
                need = spd * spd / (2 * self.HARD_DECEL) + 2
                if self.SEARCH_M[0] <= dist <= self.SEARCH_M[1] and dist >= need and spd > 3:
                    if best is None or dist < best[1]:
                        best = (v, dist)
        if best is None:
            return False
        vid = best[0]
        try:
            traci.vehicle.setDecel(vid, self.HARD_DECEL)
            traci.vehicle.setLaneChangeMode(vid, 0)
            traci.vehicle.setStop(vid, self.edge, pos=self.pos, laneIndex=lane, duration=1.0,
                                  until=float(self.reopen_at[lane]))
        except traci.TraCIException:
            return False
        traci.vehicle.setColor(vid, RED)
        self.crashed[lane] = vid
        self.log(t, self.edge, "accident_vehicle", vid, f"lane {lane}, {best[1]:.0f} m before the crash point, "
                 f"{traci.vehicle.getSpeed(vid) * 3.6:.0f} km/h")
        return True

    def _release(self, t, lane):
        vid = self.crashed.get(lane)
        self.blocked.discard(lane)
        self.log(t, self.edge, "lane_reopened", vid or "", f"lane {lane}")
        if vid:
            try:
                tp = traci.vehicle.getTypeID(vid)
                traci.vehicle.setDecel(vid, traci.vehicletype.getDecel(tp))
                traci.vehicle.setLaneChangeMode(vid, 1621)
                traci.vehicle.setColor(vid, ORANGE)
            except traci.TraCIException:
                pass

    # ---------------------------------------------------------------- driver behaviours
    def _vehicles_in(self, direction, m0, m1):
        """(vehicle, metres along direction, {lane, speed, type, edge}) for vehicles of `direction` in [m0, m1]."""
        for v, r in self.near.items():
            e = r[tc.VAR_ROAD_ID]
            if not e.startswith(direction + "_"):
                continue
            vm = self.cor.to_m(e, r[tc.VAR_LANEPOSITION])
            if vm is not None and m0 <= vm <= m1:
                yield v, vm, {"lane": r[tc.VAR_LANE_INDEX], "speed": r[tc.VAR_SPEED], "type": r[tc.VAR_TYPE], "edge": e}

    def _merge(self, t):
        """Merge timing without forcing a lane change: a driver who has noticed the obstacle in its lane (distance
        below its merge_warning_m) approaches slowly (hazard_speed_kmh). The faster neighbour lane then makes SUMO's
        own lane-change model move it over, with its own gap checks. (A TraCI changeLane in the sublane model
        ignores lateral safety and produced ~10x more side collisions in tests.) Aggressive drivers notice late
        (40 m), keep their speed and dive in at the last moment."""
        cap = self.cfg.get("hazard_speed_kmh", 40) / 3.6
        crashed = set(self.crashed.values())
        seen = set()
        for v, vm, inf in self._vehicles_in(self.dir, self.m - 450, self.m - 1):
            if v in crashed:
                continue
            ln = inf["lane"]
            if ln not in self.blocked:
                continue
            inc = self.types.get(inf["type"])
            warn = inc["merge_warning_m"] if inc else 150
            if self.m - vm > warn:
                continue
            seen.add(v)
            if v not in self.merge_asked:
                self.merge_asked[v] = t
                self.log(t, inf["edge"], "merge_request", v,
                         f"noticed the obstacle in lane {ln}, {self.m - vm:.0f} m before it")
                if v not in self.capped:
                    # gentle braking (COMFORT_DECEL), not an emergency stop
                    dur = max(1.0, (inf["speed"] - cap) / self.COMFORT_DECEL)
                    traci.vehicle.slowDown(v, min(inf["speed"], cap), dur)
                    self.pending.add(t + dur, lambda x=v: traci.vehicle.setSpeed(x, cap) if x in self.capped else None)
                    self.capped.add(v)
        for v in list(self.capped - seen):          # left the blocked lane or passed the scene: back to normal
            self.capped.discard(v)
            try:
                traci.vehicle.setSpeed(v, -1)
            except traci.TraCIException:
                pass

    def _rubberneck(self, t):
        rb = self.rb
        crashed = set(self.crashed.values())
        zones = [("same", self.dir, self.m)]
        if rb.get("opposite_direction", True) and self.opp_m is not None:
            zones.append(("opposite", self.opp_dir, self.opp_m))
        near_same = {ln for b in self.blocked for ln in (b - 1, b + 1) if 0 <= ln < self.nlanes} - self.blocked
        for relation, direction, m in zones:
            for v, vm, inf in self._vehicles_in(direction, m - rb["before_m"], m + rb["after_m"]):
                key = (v, relation)
                if key in self.decided or v in crashed:
                    continue
                inc = self.types.get(inf["type"], {"rubberneck_share": 0.2, "filming": False})
                looks = self.rng.random() < inc["rubberneck_share"]
                self.decided[key] = looks
                if not looks:
                    continue
                spd = inf["speed"]
                if spd * 3.6 < rb["min_speed_kmh"] + 5:
                    continue                      # already crawling in the queue
                ln = inf["lane"]
                factor = self.rng.uniform(*rb["speed_factor"])
                near = (ln in near_same) if relation == "same" else (ln == self.nlanes - 1)
                if near:
                    factor -= rb["near_lane_extra_slowdown"]
                dur = self.rng.uniform(*rb["duration_s"])
                if inc.get("filming"):
                    factor -= rb["filming_extra_slowdown"]
                    dur *= rb["filming_duration_mult"]
                target = max(rb["min_speed_kmh"] / 3.6, spd * factor)
                ramp = max(1.0, (spd - target) / self.COMFORT_DECEL)     # eases off the gas / brakes lightly
                traci.vehicle.slowDown(v, target, ramp)
                self.pending.add(t + ramp, lambda x=v, s=target: traci.vehicle.setSpeed(x, s))
                self.pending.add(t + ramp + dur, lambda x=v: traci.vehicle.setSpeed(x, -1))
                self.log(t, inf["edge"], "rubberneck", v,
                         f"{relation}; lane {ln}{' near' if near else ''}; {spd * 3.6:.0f} -> {target * 3.6:.0f} km/h; "
                         f"{dur:.1f} s{'; filming' if inc.get('filming') else ''}")

    # ---------------------------------------------------------------- step
    def step(self, t):
        self.pending.run(t)
        if self.cleared or t < self.cfg["start_s"]:
            return
        for ln in self.cfg["lanes"]:
            if ln not in self.crashed and t < self.reopen_at[ln]:
                self._involve(t, ln)
        for ln, vid in self.crashed.items():
            if vid in self.stopped:
                continue
            try:
                if traci.vehicle.isStopped(vid):
                    self.stopped.add(vid)
                    self.blocked.add(ln)
                    m = self.cor.to_m(traci.vehicle.getRoadID(vid), traci.vehicle.getLanePosition(vid))
                    self.log(t, self.edge, "lane_blocked", vid, f"lane {ln} at km {m / 1000:.3f}")
            except traci.TraCIException:
                pass
        for ln in list(self.blocked):
            if t >= self.reopen_at[ln]:
                self._release(t, ln)
        if t >= self.next_scan:
            self.next_scan = t + 1.0
            self.near = traci.poi.getContextSubscriptionResults("accident_scene") or {}
            if self.blocked:
                if self.cfg.get("merge_requests", True):
                    self._merge(t)
                if self.rb.get("enabled", True):
                    self._rubberneck(t)
        if t >= self.cfg["clear_s"] and not self.blocked:
            self.cleared = True
            self.log(t, self.edge, "accident_cleared", "", "scene cleared, all lanes open")


EVENTS = {"sudden_braking": SuddenBraking, "accident": Accident}


class EventManager:
    def __init__(self, event_list, ctx):
        """ctx: segments, rng, log(t, segment_id, event_type, vehicle, description), corridor, incident,
        rubbernecking, lanes, opposite_m."""
        self.events = []
        for cfg in event_list:
            if cfg["type"] not in EVENTS:
                raise ValueError(f"Unknown event type: {cfg['type']} (defined: {list(EVENTS)})")
            self.events.append(EVENTS[cfg["type"]](cfg, ctx))
        self.started = False

    def step(self, t, warmed_up):
        if not self.events or not warmed_up:
            return
        if not self.started:
            for e in self.events:
                e.start(t)
            self.started = True
        for e in self.events:
            e.step(t)


def opposite_position(net, corridor, direction, m):
    """Metres along the opposite direction that are closest to the point m of `direction` (map geometry)."""
    from sumolib import geomhelper
    edge, pos = corridor.to_edge(direction, m)
    shape = net.getEdge(edge).getLanes()[0].getShape()
    xy = geomhelper.positionAtShapeOffset(shape, pos)
    other = "west" if direction == "east" else "east"
    best = None
    for s in corridor.segs[other]:
        lane_shape = net.getEdge(s["segment_id"]).getLanes()[0].getShape()
        off = geomhelper.polygonOffsetWithMinimumDistanceToPoint(xy, lane_shape, perpendicular=False)
        p = geomhelper.positionAtShapeOffset(lane_shape, off)
        d = math.dist(p, xy)
        if best is None or d < best[0]:
            best = (d, corridor.to_m(s["segment_id"], off))
    return best[1] if best else None
