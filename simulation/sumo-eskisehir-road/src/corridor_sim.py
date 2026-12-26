"""
SIMULATION of the corridor with junctions (Categories 3-4). Same five layers as simulation.py, but a segment is a list
of edges (the road keeps its real lane changes) and the side roads are part of the model.

    ./run.sh corridor 3.3 --seed 1 [--controller rule] [--gui]
Output folder: outputs/<scenario>/<controller>_s<seed>/
Vehicle positions: fcd_1s.xml.gz every second (animation), fcd.xml.gz every 10 s (the measurements read this one).
"""
import argparse
import csv
import gzip
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "control"))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402
import traci  # noqa: E402
from traci import constants as tc  # noqa: E402

import controllers  # noqa: E402
import corridor_demand  # noqa: E402
from drivers import MERGE  # noqa: E402
from filtering import MotorcycleFilter  # noqa: E402
from safety_filter import SafetyFilter  # noqa: E402
from analysis import corridor_metrics  # noqa: E402


class PhantomBraking:
    """Everyday braking without a visible reason (a glance at the phone, a hesitation): one driver eases from its speed
    to `drop_kmh` less for a few seconds. In dense traffic the followers brake a little harder each time, which is how
    a phantom jam starts. cfg: every_s [min, max] per direction, drop_kmh [min, max], hold_s [min, max]."""

    def __init__(self, cfg, cor, rng, log):
        self.c, self.rng, self.log = cfg, rng, log
        self.edges = {d: seq[3:-3] for d, seq in cor["main_edges"].items()}
        self.next = {d: rng.uniform(*cfg["every_s"]) for d in self.edges}
        self.free = []

    def step(self, t):
        for when, v in [x for x in self.free if x[0] <= t]:
            self.free.remove((when, v))
            try:
                traci.vehicle.setSpeed(v, -1)
            except traci.TraCIException:
                pass
        for d, when in self.next.items():
            if t < when:
                continue
            self.next[d] = t + self.rng.uniform(*self.c["every_s"])
            for _ in range(12):
                e = self.rng.choice(self.edges[d])
                vs = [v for v in traci.edge.getLastStepVehicleIDs(e) if traci.vehicle.getSpeed(v) > 45 / 3.6]
                if vs:
                    v = self.rng.choice(vs)
                    v0 = traci.vehicle.getSpeed(v)
                    v1 = max(20 / 3.6, v0 - self.rng.uniform(*self.c["drop_kmh"]) / 3.6)
                    hold = self.rng.uniform(*self.c["hold_s"])
                    traci.vehicle.slowDown(v, v1, hold)
                    self.free.append((t + hold, v))
                    self.log(t, e, "phantom_brake", v, f"{v0 * 3.6:.0f} -> {v1 * 3.6:.0f} km/h in {hold:.1f} s")
                    break


class ImpatientDrivers:
    """What a driver does who stands in the wrong lane before a fork or a merge. SUMO's lane-change model waits for a
    polite gap; two such cars side by side, each wanting the other's lane, then block the road for minutes.
      1. patience over           -> noses into the next lane as soon as the car physically fits (forced lane change)
      2. twice the patience over -> gives up and follows the lane: takes the exit by mistake, or misses it and drives on
    Patience = lcTimeToImpatience of the driver profile (drivers.MERGE). Both are written to events.csv."""
    FORCE_MODE = 1365                      # SUMO default 1621, but a requested change only avoids immediate collisions

    def __init__(self, cor, net, log):
        self.log, self.asked = log, {}
        self.main = {e: seq[i:] for seq in cor["main_edges"].values() for i, e in enumerate(seq)}
        self.exit_path = {r["path"][0]: r["path"] for r in cor["ramps"] if r["kind"] == "out"}
        self.lanes, edges = {}, set(self.main) | {e for r in cor["ramps"] for e in r["path"]}
        for e in net.getEdges():
            fork = len(e.getOutgoing()) > 1
            if e.getLaneNumber() < 2 or not (fork or e.getID() in edges):
                continue
            for ln in e.getLanes():
                nxt = [c.getTo().getID() for c in ln.getOutgoing()]
                self.lanes[ln.getID()] = (e.getID(), ln.getIndex(), ln.getLength(), nxt if fork else [])
                traci.lane.subscribe(ln.getID(), [tc.LAST_STEP_VEHICLE_HALTING_NUMBER])

    @staticmethod
    def patience(vt):
        parts = vt.split("_")
        return next((m["lcTimeToImpatience"] for p, m in MERGE.items() if p in parts), MERGE["heavy"]["lcTimeToImpatience"])

    def step(self, t):
        for ln, r in traci.lane.getAllSubscriptionResults().items():
            if ln not in self.lanes or not r[tc.LAST_STEP_VEHICLE_HALTING_NUMBER]:
                continue
            edge, idx, length, nxt = self.lanes[ln]
            ahead = None
            for v in reversed(traci.lane.getLastStepVehicleIDs(ln)):
                front, ahead = ahead, v
                wait = traci.vehicle.getWaitingTime(v)
                if wait < 4:
                    continue
                vt = traci.vehicle.getTypeID(v)
                pat = self.patience(vt)
                if wait < pat or t - self.asked.get(v, -99) < pat:
                    continue
                best = next((b for b in traci.vehicle.getBestLanes(v) if b[0] == ln), None)
                pos = traci.vehicle.getLanePosition(v)
                if best is None or best[3] == 0 or best[1] - pos > 300:
                    continue                                       # right lane, or still far from the fork
                if wait >= 2 * pat and nxt and self.give_up(t, v, vt, edge, nxt, length - pos, front, pos):
                    continue
                traci.vehicle.setLaneChangeMode(v, self.FORCE_MODE)
                traci.vehicle.changeLane(v, idx + (1 if best[3] > 0 else -1), pat)
                self.asked[v] = t
                self.log(t, edge, "forced_lane_change", v, f"waited {wait:.0f} s")

    def give_up(self, t, v, vt, edge, nxt, to_end, front, pos):
        if front is None:
            if to_end > 60:
                return False
        elif traci.vehicle.getLanePosition(front) - pos < 15:
            return False                                           # normal queue, the car in front decides first
        route, i = traci.vehicle.getRoute(v), traci.vehicle.getRouteIndex(v)
        if i < 0 or i + 1 >= len(route) or route[i] != edge or route[i + 1] in nxt:
            return False
        to = nxt[-1]
        new = list(traci.simulation.findRoute(to, route[-1], vt).edges)
        if to in self.exit_path and not any(e in self.main for e in new):
            new = self.exit_path[to]                               # left the corridor by mistake
        elif to in self.main and (not new or any(e not in self.main for e in new[:2])):
            new = self.main[to]                                    # missed the exit and drives on
        if not new:
            return False
        try:
            traci.vehicle.setRoute(v, [edge] + list(new))
        except traci.TraCIException:
            return False
        self.log(t, edge, "missed_turn", v, f"wanted {route[i + 1]}, follows the lane to {to}")
        return True


def ramp_watch(cor, segs):
    """Per on-ramp: the segment just before its merge and the number of lanes the merged flow has to pass through
    (narrowest main-road edge within 600 m after the merge, where the acceleration lane has ended)."""
    out = {}
    for d, seq in cor["main_edges"].items():
        mine = [s for s in segs if s["direction"] == d]
        pos = [(a, s, n) for s in mine for a, n in zip(s["edge_start_m"], s["lanes"])]
        for r in cor["ramps"]:
            if r["kind"] != "in" or r["direction"] != d or r["road_type"] in ("tertiary", "residential"):
                continue
            x = r["km"] * 1000
            before = [s for a, s, _ in pos if a < x - 1]
            if before:
                s = before[-1]
                out[r["id"]] = {"segment": s["segment_id"], "seg_km": s["length_m"] / 1000, "path": r["path"],
                                "lanes": min(n for a, _, n in pos if x <= a <= x + 600),
                                "ramp_time_s": r["storage_m"] / (45 / 3.6)}
    return out


def thin_positions(src, dst, every):
    """Copies the timesteps at multiples of `every` seconds, so the measurements keep their sampling interval."""
    keep = True
    with gzip.open(src, "rt", encoding="utf-8") as fi, gzip.open(dst, "wt", encoding="utf-8", compresslevel=6) as fo:
        for line in fi:
            if "<timestep " in line:
                keep = float(line.split('time="', 1)[1].split('"', 1)[0]) % every == 0
            if keep or "</fcd-export>" in line:
                fo.write(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario")
    ap.add_argument("--controller", default=None, choices=list(controllers.CONTROLLERS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--output-dir", default=common.OUTPUT_DIR, help="write the run folder somewhere else")
    a = ap.parse_args()
    sc = common.deep_merge(common.load_scenario("corridor_defaults"),
                           common.read_json(os.path.join(common.SCENARIO_DIR, f"{a.scenario}.json")))
    ctl = a.controller or sc.get("controller", "uncontrolled")
    run_id = f"{sc['code']}_{ctl}_s{a.seed}"
    rdir = os.path.join(os.path.abspath(a.output_dir), sc["code"], f"{ctl}_s{a.seed}")
    os.makedirs(rdir, exist_ok=True)

    netdir = os.path.join(common.SUMO_DIR, "network")
    name = sc["corridor"] + ("_moto" if sc["filtering"]["enabled"] else "")
    net = os.path.join(netdir, name + ".net.xml")
    cor = common.read_json(os.path.join(netdir, name + ".json"))
    netobj = sumolib.net.readNet(net)
    flows = corridor_demand.write(os.path.join(rdir, "demand.rou.xml"), sc, cor, netobj.hasEdge)
    segs = cor["segments"]
    tm, meas = sc["time"], sc["measurement"]
    end = tm["warmup_s"] + tm["measure_s"]
    every = meas.get("position_s", meas["interval_s"])       # seconds between two recorded vehicle positions
    fine = every < meas["interval_s"]
    fcd = os.path.join(rdir, f"fcd_{every}s.xml.gz" if fine else "fcd.xml.gz")
    with open(os.path.join(rdir, "measurement.add.xml"), "w") as f:
        f.write(f'<additional>\n  <edgeData id="e" period="{meas["interval_s"]}" file="edgedata.xml.gz" '
                'excludeEmpty="true"/>\n</additional>\n')
    cmd = ["sumo-gui" if a.gui else "sumo", "-n", net, "-r", os.path.join(rdir, "demand.rou.xml"),
           "-a", os.path.join(rdir, "measurement.add.xml"), "--end", str(end), "--step-length", str(tm["step_s"]),
           "--seed", str(a.seed), "--time-to-teleport", str(sc["teleport_s"]), "--max-depart-delay", "-1",
           "--tripinfo-output", os.path.join(rdir, "tripinfo.xml.gz"), "--tripinfo-output.write-unfinished", "true",
           "--tripinfo-output.write-undeparted", "true", "--statistic-output", os.path.join(rdir, "statistics.xml"),
           "--lanechange-output", os.path.join(rdir, "lanechanges.xml.gz"),
           "--collision.action", "warn", "--collision-output", os.path.join(rdir, "collisions.xml"),
           "--fcd-output", fcd, "--device.fcd.period", str(every),
           "--fcd-output.attributes", "speed,lane,pos,type",
           "--device.ssm.probability", str(sc["ssm_share"]), "--device.ssm.measures", "TTC DRAC",
           "--device.ssm.thresholds", f"{meas['ttc_threshold_s']} 3.0", "--device.ssm.range", "50",
           "--device.ssm.file", os.path.join(rdir, "ssm.xml.gz"), "--no-step-log", "true", "--no-warnings", "true"]
    if sc["sublane"]["enabled"]:                       # motorcycles filter between the lanes
        cmd += ["--lateral-resolution", str(sc["sublane"]["resolution_m"])]
    if a.gui:
        cmd += ["--start", "--delay", "20", "-g", os.path.join(common.SUMO_DIR, "gui_settings.xml")]
    common.write_json(os.path.join(rdir, "manifest.json"), {"run_id": run_id, "controller": ctl, "seed": a.seed,
                                                            "scenario": sc, "command": cmd})
    common.write_json(os.path.join(rdir, "flows.json"),
                      [{k: f[k] for k in ("id", "origin", "dest", "direction", "via", "begin", "end", "q")} for f in flows])
    traci.start(cmd)
    wall = time.time()
    fe = open(os.path.join(rdir, "events.csv"), "w", newline="", encoding="utf-8")
    we = csv.writer(fe)
    we.writerow(["run_id", "sim_time_s", "edge", "event_type", "vehicle", "description"])

    def log(t, e, kind, v, text):
        we.writerow([run_id, t, e, kind, v, text])

    phantom = PhantomBraking(sc["phantom_braking"], cor, random.Random(a.seed + 1000), log) \
        if sc["phantom_braking"]["enabled"] else None
    impatient = ImpatientDrivers(cor, netobj, log) if sc["impatient_drivers"] else None
    filtering = MotorcycleFilter(sc["filtering"], cor["filter_lanes"]) if sc["filtering"]["enabled"] else None
    ctrl = controllers.create(ctl, segs, sc["control"])
    sfilter = SafetyFilter(segs, sc["control"])
    limits = {s["segment_id"]: s["legal_limit_kmh"] for s in segs}
    ramps = ramp_watch(cor, segs) if ctl == "predictive" else {}
    fc = open(os.path.join(rdir, "control_log.csv"), "w", newline="", encoding="utf-8")
    wc = csv.writer(fc)
    wc.writerow(["run_id", "sim_time_s", "segment_id", "controller", "measured_speed_kmh", "raw_limit_kmh",
                 "safe_limit_kmh", "status"])
    if ctl != "uncontrolled":
        for s in segs:
            for e in s["edges"]:
                traci.edge.subscribe(e, [tc.LAST_STEP_MEAN_SPEED, tc.LAST_STEP_VEHICLE_NUMBER])
    blocks = [(b["edge"], b["begin"], b["end"], b["speed_kmh"]) for b in sc.get("exit_blocks", [])]
    state, acc, t, nchg = {}, {s["segment_id"]: [0.0, 0] for s in segs}, 0.0, 0
    period = sc["control"]["period_s"]
    while t < end:
        traci.simulationStep(t + 1.0)
        t = traci.simulation.getTime()
        if phantom:
            phantom.step(t)
        if filtering and t % 5 == 0:
            filtering.step()
        if impatient and t % 2 == 0:
            impatient.step(t)
        for e, b0, b1, v in blocks:                    # side road behind an exit is jammed (3.5)
            on = b0 <= t < b1
            if state.get(e, False) != on:
                traci.edge.setMaxSpeed(e, (v if on else 50) / 3.6)
                state[e] = on
                log(t, e, "exit_road_jam_start" if on else "exit_road_jam_end", "", f"limit {v if on else 50} km/h")
        if ctl == "uncontrolled":
            continue
        if t % 10 == 0:
            res = traci.edge.getAllSubscriptionResults()
            for s in segs:
                for e in s["edges"]:
                    n = res[e][tc.LAST_STEP_VEHICLE_NUMBER]
                    acc[s["segment_id"]][0] += n * res[e][tc.LAST_STEP_MEAN_SPEED] * 3.6
                    acc[s["segment_id"]][1] += n
        if t % period == 0 and t >= tm["control_start_s"]:
            m = {k: {"speed": v / n if n else None, "vehicles": n, "valid": True} for k, (v, n) in acc.items()}
            if ramps:                                  # vehicles on each ramp now and the flow just before its merge
                m["_ramps"] = {}
                for rid, r in ramps.items():
                    n = sum(traci.edge.getLastStepVehicleNumber(e) for e in r["path"])
                    x = m[r["segment"]]
                    dens = x["vehicles"] / (period / 10) / r["seg_km"]
                    m["_ramps"][rid] = dict(r, ramp_flow=n * 3600 / r["ramp_time_s"], main_flow=dens * (x["speed"] or 0))
            acc = {k: [0.0, 0] for k in acc}
            raw = ctrl.decide(t, m, limits)
            m.pop("_ramps", None)
            safe, status = sfilter.apply(raw, limits, {k: True for k in m})
            for s in segs:
                k = s["segment_id"]
                if safe[k] != limits[k]:
                    nchg += 1
                    for e in s["edges"]:
                        traci.edge.setMaxSpeed(e, safe[k] / 3.6)
                wc.writerow([run_id, t, k, ctl, "" if m[k]["speed"] is None else round(m[k]["speed"], 1), raw[k],
                             safe[k], status[k]])
            limits.update(safe)
    traci.close()
    fe.close()
    fc.close()
    print(f"{run_id}: simulated in {time.time() - wall:.0f} s, {nchg} limit changes", flush=True)
    if fine:
        thin_positions(fcd, os.path.join(rdir, "fcd.xml.gz"), meas["interval_s"])
    corridor_metrics.compute(rdir, sc, cor, flows)


if __name__ == "__main__":
    main()
