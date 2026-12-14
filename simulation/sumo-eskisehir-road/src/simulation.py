"""
SIMULATION — puts the 5 layers together and runs one scenario (SUMO + TraCI).

    ./run.sh sim 1.3                          # uncontrolled, seed 1
    ./run.sh sim 2.4_M --seed 2 --trajectories
    ./run.sh sim 1.1 --gui                    # watch in sumo-gui

Flow:
    scenarios/defaults.json + scenarios/<code>.json  -> settings
    LAYER 1  sumo/network/<net>.net.xml (built with src/build_network.py if missing)
    LAYER 2+3 demand.py -> demand.rou.xml in the run folder (vehicle class × driver profile × demand)
             + vtypes.json (rubbernecking / merge behaviour per vType)
    loop: every step     LAYER 4 events (sudden braking, accident + merge + rubbernecking), driver compliance
          every 10 s     measurement (segment speed/vehicles), FR-10 neighbour speed-drop warning
          every period   LAYER 5 controller -> safety filter -> apply limits -> control_log.csv
    at the end           analysis/metrics.py -> segment_metrics.csv, cell_metrics.csv, waves.csv, run_summary.json

Run folder: outputs/<scenario>/<controller>[_u<compliance>]_s<seed>/
"""
import argparse
import csv
import os
import random
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "control"))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402
import traci  # noqa: E402
from traci import constants as tc  # noqa: E402

import demand  # noqa: E402
import events  # noqa: E402
import controllers  # noqa: E402
from safety_filter import SafetyFilter  # noqa: E402
from compliance import Compliance  # noqa: E402
from analysis import metrics  # noqa: E402


def prepare_network(scenario):
    n = scenario["network"]
    name = common.network_name(scenario)
    net = os.path.join(common.SUMO_DIR, "network", f"{name}.net.xml")
    if not os.path.exists(net):
        print(f"Network missing, building: {name}")
        subprocess.run([sys.executable, os.path.join(common.SRC_DIR, "build_network.py"), "--lanes", str(n["lanes"]),
                        "--segment", str(n["segment_m"]), "--limit", str(n["legal_limit_kmh"]),
                        "--east-upstream-km", str(n.get("east_upstream_km") or 0)], check=True)
    return net, common.read_json(os.path.join(common.SUMO_DIR, "network", f"{name}.segments.json"))["segments"]


def write_measurement(path, netobj, segments, meas):
    """Two measurement layers:
      - segment (edgeData): every segment averaged over interval_s -> segment_metrics.csv (SRS App. A.1)
      - cell (E2 lane-area detectors): cell_m pieces of every lane -> cell_metrics.csv
        The controller does NOT see this; it is for evaluation/figures only (a 500 m mean hides short waves).
    Returns the cell table."""
    cells, lines = [], []
    for s in segments:
        e = netobj.getEdge(s["segment_id"])
        L = e.getLength()                       # slightly shorter than the drawn length (junction share)
        n = max(1, round(L / meas["cell_m"]))
        dl, scale = L / n, s["length_m"] / L
        for k in range(n):
            cid = f"{s['segment_id']}_c{k}"
            cells.append({"cell_id": cid, "segment_id": s["segment_id"], "direction": s["direction"],
                          "start_km": round((s["start_m"] + k * dl * scale) / 1000, 4),
                          "length_m": round(dl, 2), "lanes": e.getLaneNumber()})
            for ln in range(e.getLaneNumber()):
                lines.append(f'    <laneAreaDetector id="{cid}_{ln}" lane="{s["segment_id"]}_{ln}" '
                             f'pos="{k * dl:.2f}" endPos="{min(L, (k + 1) * dl) - 0.01:.2f}" '
                             f'period="{meas["interval_s"]}" file="cell.xml.gz"/>')
    with open(path, "w", encoding="utf-8") as f:
        f.write("<additional>\n")
        f.write(f'    <edgeData id="segment" period="{meas["interval_s"]}" file="edgedata.xml" '
                f'excludeEmpty="false"/>\n')
        f.write("\n".join(lines) + "\n</additional>\n")
    return cells


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario", help="scenario code, e.g. 1.3 or 2.4_M")
    ap.add_argument("--controller", default="uncontrolled", choices=list(controllers.CONTROLLERS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--compliance", type=float, default=None, help="share of drivers following the advice (0-1)")
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--measure-s", type=int, default=None, help="shorten the measurement window (quick test)")
    ap.add_argument("--trajectories", action="store_true",
                    help="log every vehicle's position once per second in the measurement window "
                         "(trajectories.csv.gz, trajectory figure)")
    args = ap.parse_args()

    sc = common.load_scenario(args.scenario)
    if args.measure_s:
        sc["time"]["measure_s"] = args.measure_s
    compliance = args.compliance if args.compliance is not None else sc["control"]["compliance"]
    if args.controller == "uncontrolled":
        compliance = 1.0                        # meaningless without control (Scenario Plan)
    sc["_run"] = {"controller": args.controller, "seed": args.seed, "compliance": compliance, "gui": args.gui}
    run_id = f"{sc['code']}_{args.controller}" + (f"_u{compliance:.2f}" if compliance < 1 else "") + f"_s{args.seed}"
    rdir = os.path.join(common.OUTPUT_DIR, sc["code"], common.run_dir_name(args.controller, compliance, args.seed))
    os.makedirs(rdir, exist_ok=True)

    net, segments = prepare_network(sc)
    netobj = sumolib.net.readNet(net)
    seg_ids = [s["segment_id"] for s in segments]
    legal = {s["segment_id"]: s["legal_limit_kmh"] for s in segments}
    down = {s["segment_id"]: s["downstream"] for s in segments}

    rou = os.path.join(rdir, "demand.rou.xml")
    incident = demand.write(rou, sc, segments)
    common.write_json(os.path.join(rdir, "vtypes.json"), incident)
    meas = sc["measurement"]
    cells = write_measurement(os.path.join(rdir, "measurement.add.xml"), netobj, segments, meas)
    common.write_json(os.path.join(rdir, "cells.json"), cells)

    tm = sc["time"]
    warmup, demand_end = tm["warmup_s"], tm["warmup_s"] + tm["measure_s"]
    end = demand_end + tm["drain_s"]
    cmd = ["sumo-gui" if args.gui else "sumo", "-n", net, "-r", rou,
           "-a", os.path.join(rdir, "measurement.add.xml"),
           "--begin", "0", "--end", str(end), "--step-length", str(tm["step_s"]),
           "--seed", str(args.seed),
           "--time-to-teleport", str(sc.get("teleport_s", 300)),
           "--tripinfo-output", os.path.join(rdir, "tripinfo.xml"),
           "--tripinfo-output.write-unfinished", "true",
           "--statistic-output", os.path.join(rdir, "statistics.xml"),
           "--lanechange-output", os.path.join(rdir, "lanechanges.xml.gz"),
           "--collision.action", "warn", "--collision.check-junctions", "true",
           "--collision-output", os.path.join(rdir, "collisions.xml"),
           "--device.ssm.probability", str(meas["ssm_share"]),
           "--device.ssm.measures", "TTC DRAC",
           "--device.ssm.thresholds", f"{meas['ttc_threshold_s']} 3.0",
           "--device.ssm.range", "50",
           "--device.ssm.file", os.path.join(rdir, "ssm.xml.gz"),
           "--no-step-log", "true", "--no-warnings", "true"]
    acc = [e for e in sc.get("events", []) if e.get("type") == "accident"]
    if acc or sc.get("category") == 2:
        # SSM keeps the full history of every open encounter in memory. In a long crash queue encounters last for
        # the whole blockage and SUMO grew past 4 GB (still growing) on the 30 km road. Category 2 therefore measures
        # conflicts only around the crash: 2 km before to 0.5 km after it, and the opposite carriageway within 700 m.
        a = acc[0] if acc else None
        km = a["km"] if a else 5.25 + (20.05 if sc["network"].get("east_upstream_km") else 0)
        m = km * 1000
        sel = [s["segment_id"] for s in segments if s["direction"] == "east" and s["end_m"] > m - 2000
               and s["start_m"] < m + 500]
        here = next(s for s in segments if s["direction"] == "east" and s["start_m"] <= m < s["end_m"])
        xy = sumolib.geomhelper.positionAtShapeOffset(netobj.getEdge(here["segment_id"]).getShape(),
                                                      m - here["start_m"])
        for s in segments:
            if s["direction"] == "west" and any(((p[0] - xy[0]) ** 2 + (p[1] - xy[1]) ** 2) ** 0.5 < 700
                                                for p in netobj.getEdge(s["segment_id"]).getShape()):
                sel.append(s["segment_id"])
        with open(os.path.join(rdir, "ssm_edges.txt"), "w") as f:
            f.write("".join(f"edge:{e}\n" for e in sel))
        cmd += ["--device.ssm.filter-edges.input-file", os.path.join(rdir, "ssm_edges.txt")]
    if sc.get("sublane", {}).get("enabled"):
        cmd += ["--lateral-resolution", str(sc["sublane"]["resolution_m"])]
    # chaos metrics: speed / lane / leader of every vehicle every 10 s (metrics.py)
    cmd += ["--fcd-output", os.path.join(rdir, "fcd.xml.gz"), "--device.fcd.period", str(meas["interval_s"]),
            "--fcd-output.max-leader-distance", "150",
            "--fcd-output.attributes", "speed,lane,type,leaderGap,leaderSpeed"]
    if args.gui:
        cmd += ["--start", "--delay", "20", "-g", os.path.join(common.SUMO_DIR, "gui_settings.xml")]

    print(f"Scenario {sc['code']}: {sc['name']}  |  controller={args.controller}  compliance={compliance:.2f}  "
          f"seed={args.seed}")
    print(f"  demand: {sc['demand']}  drivers: {sc['drivers']}  events: {[e['type'] for e in sc['events']]}")
    print(f"  network: {os.path.basename(net)} ({len(segments)} segments)  output: {os.path.relpath(rdir, common.ROOT)}")
    common.write_json(os.path.join(rdir, "manifest.json"), {"run_id": run_id, "scenario": sc, "command": cmd})

    traci.start(cmd)
    t_wall = time.time()

    f_ev = open(os.path.join(rdir, "events.csv"), "w", newline="", encoding="utf-8")
    w_ev = csv.writer(f_ev)
    w_ev.writerow(["run_id", "sim_time_s", "segment_id", "event_type", "vehicle", "description"])

    def log_event(t, seg, kind, vehicle, description):
        w_ev.writerow([run_id, t, seg, kind, vehicle, description])

    corridor = events.Corridor(segments, {s: netobj.getEdge(s).getLanes()[0].getLength() for s in seg_ids})
    ctx = {"segments": segments, "rng": random.Random(args.seed + 1000), "log": log_event, "corridor": corridor,
           "incident": incident, "rubbernecking": sc.get("rubbernecking", {}), "lanes": sc["network"]["lanes"],
           "opposite_m": lambda d, m: events.opposite_position(netobj, corridor, d, m)}
    ev = events.EventManager(sc["events"], ctx)
    ctrl = controllers.create(args.controller, segments, sc["control"])
    sfilter = SafetyFilter(segments, sc["control"])
    comp = Compliance(compliance, random.Random(args.seed + 2000), legal)
    limits = dict(legal)

    f_ctl = open(os.path.join(rdir, "control_log.csv"), "w", newline="", encoding="utf-8")
    w_ctl = csv.writer(f_ctl)
    w_ctl.writerow(["run_id", "sim_time_s", "segment_id", "controller", "measured_speed_kmh",
                    "raw_limit_kmh", "safe_limit_kmh", "status"])

    for s in seg_ids:
        traci.edge.subscribe(s, [tc.LAST_STEP_MEAN_SPEED, tc.LAST_STEP_VEHICLE_NUMBER])
    # trajectory log (optional): subscribe to every departing vehicle, write position/speed/lane once per second
    traj = None
    if args.trajectories:
        import gzip
        seg_info = {s["segment_id"]: s for s in segments}
        f_traj = gzip.open(os.path.join(rdir, "trajectories.csv.gz"), "wt", newline="", encoding="utf-8")
        traj = csv.writer(f_traj)
        traj.writerow(["t", "vehicle", "vtype", "direction", "km", "speed_kmh", "lane"])
        vtype_of = {}
        traj_every = round(1.0 / tm["step_s"])
        traj_vars = [tc.VAR_ROAD_ID, tc.VAR_LANEPOSITION, tc.VAR_SPEED, tc.VAR_LANE_INDEX]
        lane_len = corridor.edge_len
    meas_every = round(meas["interval_s"] / tm["step_s"])
    ctrl_every = round(sc["control"]["period_s"] / tm["step_s"])
    samples = {s: [] for s in seg_ids}          # (speed, vehicles) samples within the control period
    drop_active = set()
    n_changes = 0
    step = 0
    t = 0.0
    try:
        while t < end and (t < demand_end or traci.simulation.getMinExpectedNumber() > 0):
            traci.simulationStep()
            step += 1
            t = traci.simulation.getTime()
            ev.step(t, t >= warmup)
            comp.step(limits)
            if traj is not None:
                for v in traci.simulation.getDepartedIDList():
                    traci.vehicle.subscribe(v, traj_vars)
                    vtype_of[v] = traci.vehicle.getTypeID(v)
                if step % traj_every == 0 and warmup <= t <= demand_end:
                    for v, r in traci.vehicle.getAllSubscriptionResults().items():
                        sb = seg_info.get(r[tc.VAR_ROAD_ID])
                        if sb is None:
                            continue
                        km = (sb["start_m"] + r[tc.VAR_LANEPOSITION] / lane_len[sb["segment_id"]] * sb["length_m"]) / 1000
                        traj.writerow([t, v, vtype_of.get(v, ""), sb["direction"], round(km, 4),
                                       round(r[tc.VAR_SPEED] * 3.6, 1), r[tc.VAR_LANE_INDEX]])

            if step % meas_every == 0:
                res = traci.edge.getAllSubscriptionResults()
                now = {}
                for s in seg_ids:
                    n = res[s][tc.LAST_STEP_VEHICLE_NUMBER]
                    v = res[s][tc.LAST_STEP_MEAN_SPEED] * 3.6 if n else None
                    now[s] = v
                    samples[s].append((v, n))
                # FR-10: downstream segment clearly slower than upstream (online warning, onset is logged)
                for s in seg_ids:
                    a = down[s]
                    if a is None:
                        continue
                    vu = now[s] if now[s] is not None else legal[s]
                    va = now[a]
                    drop = (va is not None and vu - va > meas["neighbour_drop_threshold_kmh"]
                            and va < meas["wave_speed_threshold_kmh"])
                    if drop and a not in drop_active:
                        drop_active.add(a)
                        log_event(t, a, "speed_drop_start", "", f"{vu:.0f} -> {va:.0f} km/h (upstream {s})")
                    elif not drop and a in drop_active and (va is None or va >= meas["wave_speed_threshold_kmh"]):
                        drop_active.discard(a)
                        log_event(t, a, "speed_drop_end", "", "")

            if step % ctrl_every == 0 and t >= warmup:
                m = {}
                for s in seg_ids:
                    full = [(v, n) for v, n in samples[s] if v is not None]
                    total = sum(n for _, n in full)
                    m[s] = {"speed": sum(v * n for v, n in full) / total if total else None,
                            "vehicles": total / max(1, len(samples[s])), "valid": True}
                    samples[s] = []
                raw = ctrl.decide(t, m, limits)
                if raw is not None:
                    safe, status = sfilter.apply(raw, limits, {s: o["valid"] for s, o in m.items()})
                    changed = {s for s in seg_ids if safe[s] != limits[s]}
                    for s in changed:
                        traci.edge.setMaxSpeed(s, safe[s] / 3.6)
                    n_changes += len(changed)
                    limits.update(safe)
                    comp.limits_changed(changed, limits)
                    for s in seg_ids:
                        v = m[s]["speed"]
                        w_ctl.writerow([run_id, t, s, args.controller, "" if v is None else round(v, 1),
                                        raw[s], safe[s], status[s]])
                else:
                    for s in seg_ids:
                        v = m[s]["speed"]
                        w_ctl.writerow([run_id, t, s, args.controller, "" if v is None else round(v, 1),
                                        legal[s], legal[s], "no_control"])
            if step % 1200 == 0:
                print(f"  t={t:6.0f}s  vehicles on road={traci.vehicle.getIDCount():5d}  "
                      f"limit changes={n_changes}  ({time.time() - t_wall:.0f} s)", flush=True)
    except traci.exceptions.FatalTraCIError:
        print(f"  SUMO connection closed at t={t:.0f}s (GUI window closed?). Continuing with the data so far.")
    else:
        traci.close()
    f_ev.close()
    f_ctl.close()
    if traj is not None:
        f_traj.close()
    print(f"  simulation finished: t={t:.0f}s, took {time.time() - t_wall:.0f} s. Computing metrics...")

    rows = metrics.segment_metrics(os.path.join(rdir, "edgedata.xml"), segments, run_id,
                                   os.path.join(rdir, "segment_metrics.csv"))
    metrics.cell_metrics(os.path.join(rdir, "cell.xml.gz"), cells, meas["interval_s"],
                         os.path.join(rdir, "cell_metrics.csv"))
    d = metrics.summary(rdir, sc, segments, run_id, rows, netobj=netobj, corridor=corridor)
    print("  SUMMARY:")
    for k in ("vehicles", "mean_travel_time_s", "mean_speed_kmh", "throughput_veh_h", "speed_std_kmh",
              "mean_stops", "congestion_events", "backward_waves", "mean_queue_km", "ttc_events_per_100veh",
              "lane_changes_per_100veh_km", "collisions", "teleports", "mean_insertion_delay_s", "chaos_ratio",
              "acc_max_queue_km", "acc_recovery_time_min", "acc_rubberneckers", "acc_opposite_speed_drop_kmh",
              "acc_late_merge_share"):
        if k in d:
            print(f"    {k:34s} {d.get(k)}")


if __name__ == "__main__":
    main()
