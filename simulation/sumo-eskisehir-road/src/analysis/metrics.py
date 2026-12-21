"""
METRICS (SRS FR-20; Scenario Plan "performance measures")

Produces from the raw SUMO outputs of one run (in the run folder):
    segment_metrics.csv   SRS App. A.1 format: run_id, sim_time_s, segment_id, direction, start_km,
                          mean_speed_kmh, flow_veh_h, density_veh_km_lane, occupancy_pct, valid
    cell_metrics.csv      100 m cells (all lanes) every 10 s
    waves.csv             congestion / stop-and-go events found by waves.py
    accident_timeline.csv (accident runs) queue length, speeds near the scene in both directions, every 10 s
    accident_merges.csv   (accident runs) every lane change out of a blocked lane: where, who
    run_summary.json/csv  summary measures (below)

Measurement window: [warmup, warmup + measure] (no warm-up). Trip measures use vehicles DEPARTING in this window;
flow measures use vehicles leaving the road in it.

Pure Python (no numpy): runs both in the Flatpak SUMO Python and in the system Python.
Re-compute a finished run (Flatpak Python, sumolib needed for the accident conflicts):
    flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/analysis/metrics.py outputs/2.4_M/uncontrolled_s1
"""
import csv
import gzip
import json
import math
import os
import xml.etree.ElementTree as ET

try:
    from . import waves
except ImportError:
    import waves


def _open(path):
    return gzip.open(path, "rb") if path.endswith(".gz") else open(path, "rb")


def _mean(x):
    return sum(x) / len(x) if x else None


def _std(x):
    if len(x) < 2:
        return None
    m = _mean(x)
    return math.sqrt(sum((a - m) ** 2 for a in x) / (len(x) - 1))


def _round(d, n=3):
    return {k: (round(v, n) if isinstance(v, float) else v) for k, v in d.items()}


def vclass(vtype):
    return (vtype or "").split("_")[0]


HEAVY_PREFIX = ("bus", "artbus", "truck", "semi")
MERGE_ZONE_M = 450          # lane changes out of a blocked lane this far before the scene count as merges


def driver_class(vtype):
    """Driver class from the vType id: car_aggressive_distracted -> aggressive; moto/courier -> motorcycle;
    bus/artbus/truck/semi -> heavy, *_reckless -> heavy-reckless."""
    p = (vtype or "").split("_")
    if p[0] in ("moto", "courier"):
        return "motorcycle"
    if p[0] in HEAVY_PREFIX:
        return "heavy-reckless" if "reckless" in p else "heavy"
    return p[1] if len(p) > 1 and p[1] in ("calm", "normal", "aggressive") else "normal"


# ------------------------------------------------------------------ segment measurements
def segment_metrics(edgedata, segments, run_id, out_csv):
    info = {s["segment_id"]: s for s in segments}
    rows = []
    for _, el in ET.iterparse(edgedata, events=("end",)):
        if el.tag != "interval":
            continue
        t0, t1 = float(el.get("begin")), float(el.get("end"))
        for e in el.findall("edge"):
            sid = e.get("id")
            if sid not in info:
                continue
            s = info[sid]
            sampled = float(e.get("sampledSeconds", 0))
            v = float(e.get("speed")) * 3.6 if e.get("speed") is not None and sampled > 0 else None
            left = int(e.get("left", 0)) + int(e.get("arrived", 0))
            rows.append({
                "run_id": run_id, "sim_time_s": t1, "segment_id": sid, "direction": s["direction"],
                "start_km": round(s["start_m"] / 1000, 3),
                "mean_speed_kmh": None if v is None else round(v, 2),
                "flow_veh_h": round(left / (t1 - t0) * 3600, 1),
                "density_veh_km_lane": round(float(e.get("laneDensity", 0)), 2),
                "occupancy_pct": round(float(e.get("occupancy", 0)), 2),
                "valid": True,
            })
        el.clear()
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def cell_metrics(e2_file, cells, period, out_csv):
    """Cell speeds from E2 lane-area detectors (~100 m in every lane). Lanes are weighted by sampled
    vehicle-seconds; standing vehicles are included (speed drops to 0 in a jam, it does not look empty)."""
    info = {c["cell_id"]: c for c in cells}
    acc = {}
    for _, el in ET.iterparse(_open(e2_file), events=("end",)):
        if el.tag != "interval":
            continue
        cid = el.get("id").rsplit("_", 1)[0]
        ss = float(el.get("sampledSeconds", 0))
        v = float(el.get("meanSpeed", -1))
        a = acc.setdefault((float(el.get("end")), cid), [0.0, 0.0])
        if ss > 0 and v >= 0:
            a[0] += ss
            a[1] += v * ss
        el.clear()
    rows = []
    for (t, cid), (ss, vss) in sorted(acc.items()):
        c = info[cid]
        rows.append({"sim_time_s": t, "cell_id": cid, "segment_id": c["segment_id"], "direction": c["direction"],
                     "start_km": c["start_km"],
                     "mean_speed_kmh": round(vss / ss * 3.6, 2) if ss > 0 else None,
                     "density_veh_km_lane": round(ss / (period * c["length_m"] / 1000 * c["lanes"]), 2)})
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


def read_cell_metrics(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["sim_time_s"] = float(r["sim_time_s"])
            r["start_km"] = float(r["start_km"])
            r["mean_speed_kmh"] = float(r["mean_speed_kmh"]) if r["mean_speed_kmh"] not in ("", "None") else None
            r["density_veh_km_lane"] = float(r["density_veh_km_lane"])
            rows.append(r)
    return rows


def read_segment_metrics(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["sim_time_s"] = float(r["sim_time_s"])
            r["start_km"] = float(r["start_km"])
            r["mean_speed_kmh"] = float(r["mean_speed_kmh"]) if r["mean_speed_kmh"] not in ("", "None") else None
            for k in ("flow_veh_h", "density_veh_km_lane", "occupancy_pct"):
                r[k] = float(r[k])
            rows.append(r)
    return rows


def _grid(rows, units, key, t0, t1):
    order = {u[key]: j for j, u in enumerate(units)}
    times = sorted({r["sim_time_s"] for r in rows
                    if (t0 is None or r["sim_time_s"] > t0) and (t1 is None or r["sim_time_s"] <= t1)})
    ti = {t: i for i, t in enumerate(times)}
    g = [[None] * len(units) for _ in times]
    for r in rows:
        if r[key] in order and r["sim_time_s"] in ti:
            g[ti[r["sim_time_s"]]][order[r[key]]] = r["mean_speed_kmh"]
    return g, times


def segment_grid(rows, segments, direction, t0=None, t1=None):
    """Segment time–space speed grid. Returns (grid[t][seg], times, start_km, ids)"""
    segs = sorted((s for s in segments if s["direction"] == direction), key=lambda s: s["index"])
    g, times = _grid(rows, segs, "segment_id", t0, t1)
    return g, times, [s["start_m"] / 1000 for s in segs], [s["segment_id"] for s in segs]


def cell_grid(rows, cells, direction, t0=None, t1=None):
    """Cell time–space speed grid (ordered in the direction of travel)."""
    cs = sorted((c for c in cells if c["direction"] == direction), key=lambda c: c["start_km"])
    g, times = _grid(rows, cs, "cell_id", t0, t1)
    return g, times, [c["start_km"] for c in cs], [c["cell_id"] for c in cs]


# ------------------------------------------------------------------ summary
def summary(rdir, scenario, segments, run_id, rows=None, netobj=None, corridor=None):
    tm = scenario["time"]
    t0, t1 = tm["warmup_s"], tm["warmup_s"] + tm["measure_s"]
    meas = scenario["measurement"]
    legal = scenario["network"]["legal_limit_kmh"]
    dirs = sorted({s["direction"] for s in segments})
    if rows is None:
        rows = read_segment_metrics(os.path.join(rdir, "segment_metrics.csv"))

    # --- trips (tripinfo)
    trips = {y: [] for y in dirs}
    unfinished = 0
    n_out = {y: 0 for y in dirs}
    for _, el in ET.iterparse(os.path.join(rdir, "tripinfo.xml"), events=("end",)):
        if el.tag != "tripinfo":
            continue
        y = el.get("id").split("_")[0]
        dep, arr = float(el.get("depart")), float(el.get("arrival"))
        if el.get("vaporized") or arr < 0:
            if t0 <= dep <= t1:
                unfinished += 1
        else:
            if t0 < arr <= t1:
                n_out[y] += 1
            if t0 <= dep <= t1:
                trips[y].append({"duration": float(el.get("duration")), "length": float(el.get("routeLength")),
                                 "loss": float(el.get("timeLoss")), "stops": int(el.get("waitingCount")),
                                 "waiting": float(el.get("waitingTime")),
                                 "insertion_delay": float(el.get("departDelay")),
                                 "class": vclass(el.get("vType"))})
        el.clear()
    alltrips = [a for y in dirs for a in trips[y]]

    d = {"run_id": run_id, "scenario": scenario["code"], "scenario_name": scenario["name"],
         "controller": scenario["_run"]["controller"], "seed": scenario["_run"]["seed"],
         "compliance": scenario["_run"]["compliance"], "vehicles": len(alltrips), "unfinished_trips": unfinished}
    d["total_travel_time_h"] = sum(a["duration"] for a in alltrips) / 3600
    d["mean_travel_time_s"] = _mean([a["duration"] for a in alltrips])
    d["mean_speed_kmh"] = _mean([a["length"] / a["duration"] * 3.6 for a in alltrips if a["duration"] > 0])
    d["mean_time_loss_s"] = _mean([a["loss"] for a in alltrips])
    d["total_time_loss_h"] = sum(a["loss"] for a in alltrips) / 3600
    d["mean_stops"] = _mean([a["stops"] for a in alltrips])
    d["share_vehicles_stopped"] = _mean([1.0 if a["stops"] > 0 else 0.0 for a in alltrips])
    d["mean_insertion_delay_s"] = _mean([a["insertion_delay"] for a in alltrips])
    for y in dirs:
        d[f"{y}_mean_travel_time_s"] = _mean([a["duration"] for a in trips[y]])
        d[f"{y}_mean_time_loss_s"] = _mean([a["loss"] for a in trips[y]])
        d[f"{y}_total_time_loss_h"] = sum(a["loss"] for a in trips[y]) / 3600
        d[f"{y}_throughput_veh_h"] = n_out[y] / (tm["measure_s"] / 3600)
    d["throughput_veh_h"] = sum(n_out.values()) / (tm["measure_s"] / 3600)
    for c in sorted({a["class"] for a in alltrips}):     # per vehicle class
        ta = [a for a in alltrips if a["class"] == c]
        d[f"class_{c}_vehicles"] = len(ta)
        d[f"class_{c}_mean_speed_kmh"] = _mean([a["length"] / a["duration"] * 3.6 for a in ta if a["duration"] > 0])
        d[f"class_{c}_mean_time_loss_s"] = _mean([a["loss"] for a in ta])

    # --- speed variance, queues, waves (segment measurements)
    win = [r for r in rows if t0 < r["sim_time_s"] <= t1 and r["mean_speed_kmh"] is not None]
    d["speed_std_kmh"] = _std([r["mean_speed_kmh"] for r in win])
    temporal = []
    for s in segments:
        series = [r["mean_speed_kmh"] for r in win if r["segment_id"] == s["segment_id"]]
        if len(series) > 2:
            temporal.append(_std(series))
    d["within_segment_speed_fluctuation_kmh"] = _mean(temporal)
    cells_csv = os.path.join(rdir, "cell_metrics.csv")
    cells_json = os.path.join(rdir, "cells.json")
    cells, crows = None, None
    if os.path.exists(cells_csv) and os.path.exists(cells_json):
        with open(cells_json, encoding="utf-8") as f:
            cells = json.load(f)
        crows = read_cell_metrics(cells_csv)
        length = {c["cell_id"]: c["length_m"] / 1000 for c in cells}
        src, key = crows, "cell_id"
        get_grid = lambda y: cell_grid(crows, cells, y, t0, t1)  # noqa: E731
        d["wave_resolution"] = f"{meas.get('cell_m', 100)} m cell"
    else:
        length = {s["segment_id"]: s["length_m"] / 1000 for s in segments}
        src, key = rows, "segment_id"
        get_grid = lambda y: segment_grid(rows, segments, y, t0, t1)  # noqa: E731
        d["wave_resolution"] = "segment"
    queue_km, steps = {}, set()
    for r in src:
        if t0 < r["sim_time_s"] <= t1 and r["mean_speed_kmh"] is not None:
            steps.add(r["sim_time_s"])
            if r["mean_speed_kmh"] < 30:
                queue_km[r["sim_time_s"]] = queue_km.get(r["sim_time_s"], 0) + length[r[key]]
    d["mean_queue_km"] = sum(queue_km.values()) / (len(steps) or 1)
    d["max_queue_km"] = max(queue_km.values(), default=0.0)

    all_events = []
    for y in dirs:
        g, times, km, _ = get_grid(y)
        for o in waves.find_events(g, times, km, meas["wave_speed_threshold_kmh"], meas["wave_min_duration_s"], legal):
            o["direction"] = y
            all_events.append(o)
    with open(os.path.join(rdir, "waves.csv"), "w", newline="", encoding="utf-8") as f:
        fields = ["direction", "start_s", "end_s", "duration_s", "kind", "first_unit", "last_unit", "start_km",
                  "end_km", "n_units", "min_speed_kmh", "amplitude_kmh", "backward_speed_kmh"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(all_events)
    d["congestion_events"] = len(all_events)
    d["backward_waves"] = sum(1 for o in all_events if o["kind"] == "backward_wave")
    d["mean_wave_amplitude_kmh"] = _mean([o["amplitude_kmh"] for o in all_events])

    # --- safety (SSM: TTC; SUMO statistics)
    ssm = os.path.join(rdir, "ssm.xml.gz")
    ttc = 0
    if os.path.exists(ssm):
        for _, el in ET.iterparse(_open(ssm), events=("end",)):
            # type 111 = what SSM takes for a "collision" overlap. With the sublane model, vehicles sharing a lane
            # side by side (motorcycle + car) are counted like that regardless of lateral position; SUMO's own
            # counter gives real collisions (d["collisions"]). So 111 is excluded from the TTC count.
            if el.tag == "minTTC" and el.get("value") not in (None, "NA") and el.get("type") != "111":
                if float(el.get("value")) < meas["ttc_threshold_s"]:
                    ttc += 1
            if el.tag == "conflict":
                el.clear()
    equipped = max(1.0, meas["ssm_share"] * (len(alltrips) + unfinished))
    d["ttc_events_per_100veh"] = ttc / equipped * 100
    st = os.path.join(rdir, "statistics.xml")
    if os.path.exists(st):
        k = ET.parse(st).getroot()
        g = k.find("safety")
        d["collisions"] = int(g.get("collisions", 0)) if g is not None else None
        d["emergency_braking"] = int(g.get("emergencyBraking", 0)) if g is not None else None
        tp = k.find("teleports")
        d["teleports"] = int(tp.get("total", 0)) if tp is not None else None
    # collisions while moving (either vehicle faster than 7 km/h); slow touches inside a standing queue are mostly
    # an artefact of the sublane model squeezing vehicles side by side
    cpath = os.path.join(rdir, "collisions.xml")
    if os.path.exists(cpath):
        moving = side = 0
        for _, el in ET.iterparse(cpath, events=("end",)):
            if el.tag == "collision":
                moving += max(float(el.get("colliderSpeed", 0)), float(el.get("victimSpeed", 0))) > 2.0
                side += el.get("type") == "side"
            el.clear()
        d["collisions_moving"] = moving
        d["collisions_side"] = side
    d["emergency_braking_per_100veh"] = (d.get("emergency_braking") or 0) / max(1, len(alltrips)) * 100

    # --- lane changes
    lc = os.path.join(rdir, "lanechanges.xml.gz")
    if os.path.exists(lc):
        n = 0
        for _, el in ET.iterparse(_open(lc), events=("end",)):
            if el.tag == "change" and el.get("reason") != "sublane":   # lateral shifts within a lane not counted
                if t0 <= float(el.get("time")) <= t1:
                    n += 1
                el.clear()
        veh_km = sum(a["length"] for a in alltrips) / 1000
        d["lane_changes_per_100veh_km"] = n / veh_km * 100 if veh_km else None

    d.update(chaos_metrics(rdir, scenario, t0, t1, segments))
    acc = [e for e in scenario.get("events", []) if e["type"] == "accident"]
    if acc and crows is not None:
        d.update(accident_metrics(rdir, scenario, segments, acc[0], cells, crows, rows, trips, netobj, corridor))

    d = _round(d, 3)
    with open(os.path.join(rdir, "run_summary.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(rdir, "run_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(d.keys()))
        w.writeheader()
        w.writerow(d)
    return d


def chaos_metrics(rdir, scenario, t0, t1, segments=None):
    """MEASURED counterparts of the chaos ratio (measurement window, 10 s vehicle samples: fcd.xml.gz).
        chaos_ratio                    input: aggressive share of the driver mix
        chaos_above_tolerance_share    vehicle samples faster than legal limit + 10% (KTK art. 51)
        chaos_short_headway_share      samples following the leader with a time gap < 1 s
                                       (speed > 18 km/h and a leader within 150 m)
        chaos_left_lane_share          samples in the leftmost lane (even split over 3 lanes = 0.33)
        chaos_heavy_left_lane_share    heavy-vehicle (bus/truck/semi) samples in the leftmost lane
        chaos_right_pass_share         lane changes that are "move RIGHT to gain speed" (passing on the right)
    """
    mix = scenario["drivers"]
    if isinstance(mix, str):
        mix = scenario["driver_mixes"][mix]
    d = {"chaos_ratio": float(mix.get("aggressive", 0.0))}
    legal_default = scenario["network"]["legal_limit_kmh"] / 3.6
    legal_of = {sg["segment_id"]: sg["legal_limit_kmh"] / 3.6 for sg in (segments or [])}   # limits vary by segment
    left = scenario["network"]["lanes"] - 1
    fcd = os.path.join(rdir, "fcd.xml.gz")
    if os.path.exists(fcd):
        n = fast = foll = short = on_left = heavy = heavy_left = 0
        t = -1.0
        for ev, el in ET.iterparse(_open(fcd), events=("start", "end")):
            if ev == "start":
                if el.tag == "timestep":
                    t = float(el.get("time"))
                continue
            if el.tag == "vehicle":
                if t0 <= t <= t1:
                    v = float(el.get("speed"))
                    edge, ln = el.get("lane").rsplit("_", 1)
                    ln = int(ln)
                    n += 1
                    fast += v > 1.1 * legal_of.get(edge, legal_default)
                    on_left += ln == left
                    if el.get("type").startswith(HEAVY_PREFIX):
                        heavy += 1
                        heavy_left += ln == left
                    g = el.get("leaderGap")
                    if v > 5 and g not in (None, "", "None") and float(g) >= 0:
                        foll += 1
                        short += float(g) / v < 1.0
                el.clear()
            elif el.tag == "timestep":
                el.clear()
        d["chaos_above_tolerance_share"] = fast / n if n else None
        d["chaos_short_headway_share"] = short / foll if foll else None
        d["chaos_left_lane_share"] = on_left / n if n else None
        d["chaos_heavy_left_lane_share"] = heavy_left / heavy if heavy else None
    lc = os.path.join(rdir, "lanechanges.xml.gz")
    if os.path.exists(lc):
        total = right = 0
        for _, el in ET.iterparse(_open(lc), events=("end",)):
            if el.tag == "change" and t0 <= float(el.get("time")) <= t1 and el.get("reason") != "sublane":
                total += 1
                right += el.get("dir") == "-1" and "speedGain" in (el.get("reason") or "")
            el.clear()
        d["chaos_right_pass_share"] = right / total if total else None
    return d


# ------------------------------------------------------------------ accident (Category 2)
def read_events(rdir):
    path = os.path.join(rdir, "events.csv")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def accident_info(rdir, cfg):
    """Times of the accident from events.csv: block (first lane blocked), first reopening, clear."""
    ev = read_events(rdir)
    blocked = [float(e["sim_time_s"]) for e in ev if e["event_type"] == "lane_blocked"]
    reopened = [float(e["sim_time_s"]) for e in ev if e["event_type"] == "lane_reopened"]
    cleared = [float(e["sim_time_s"]) for e in ev if e["event_type"] == "accident_cleared"]
    planned = [e for e in ev if e["event_type"] == "accident_planned"]
    opp_km = None
    if planned and "opposite km" in planned[0]["description"]:
        opp_km = float(planned[0]["description"].rsplit("opposite km", 1)[1])
    return {"t_block": min(blocked) if blocked else None, "t_first_reopen": min(reopened) if reopened else None,
            "t_clear": max(cleared) if cleared else (max(reopened) if reopened else None),
            "km": cfg["km"], "direction": cfg["direction"], "lanes": cfg["lanes"],
            "opp_direction": "west" if cfg["direction"] == "east" else "east", "opp_km": opp_km, "events": ev}


def _queue_upstream(speeds, km0, threshold=30.0, gap_cells=1):
    """speeds: [(start_km, speed)] of one direction at one time, sorted by km. Length (km) of the slow stretch
    that extends upstream from the scene; up to `gap_cells` faster cells inside the queue are tolerated.
    The cell that contains the scene itself is skipped: the standing crash vehicle makes it slow even when no one
    is queuing behind it."""
    up = [(k, v) for k, v in speeds if k <= km0 + 1e-6]
    if not up:
        return 0.0
    up.sort(key=lambda x: -x[0])
    scene_start = up[0][0]
    up = up[1:]
    tail, gap, started = None, 0, False
    for k, v in up:
        slow = v is not None and v < threshold
        if slow:
            started, gap, tail = True, 0, k
        elif started:
            gap += 1
            if gap > gap_cells:
                break
        elif scene_start - k > 0.25:     # the queue must start within 250 m of the scene
            break
    return round(scene_start - tail, 2) if tail is not None else 0.0


def accident_metrics(rdir, scenario, segments, cfg, cells, crows, srows, trips, netobj=None, corridor=None):
    """Accident measures (keys start with acc_). See docs/accident_model.md."""
    info = accident_info(rdir, cfg)
    tb, tc_, tr = info["t_block"], info["t_clear"], info["t_first_reopen"]
    d = {"acc_blocked": tb is not None}
    if tb is None:
        return d
    tm = scenario["time"]
    t_end = tm["warmup_s"] + tm["measure_s"]
    km0, y, oy, okm = info["km"], info["direction"], info["opp_direction"], info["opp_km"]
    d["acc_start_s"], d["acc_clear_s"] = tb, tc_
    d["acc_duration_min"] = (tc_ - tb) / 60 if tc_ else None

    # time series near the scene (cells, 10 s)
    by_t = {}
    for r in crows:
        by_t.setdefault(r["sim_time_s"], {}).setdefault(r["direction"], []).append((r["start_km"], r["mean_speed_kmh"]))
    for v in by_t.values():
        for lst in v.values():
            lst.sort()

    def mean_speed(lst, a, b):
        vals = [v if v is not None else None for k, v in lst if a <= k < b]
        vals = [v for v in vals if v is not None]
        return _mean(vals)

    timeline = []
    for t in sorted(by_t):
        row = by_t[t]
        own = row.get(y, [])
        opp = row.get(oy, [])
        timeline.append({
            "sim_time_s": t,
            "queue_km": _queue_upstream(own, km0),
            # all slow road upstream of the scene, attached to it or not (after clearance the queue detaches from the
            # scene and moves away as a block; entry zone < 0.3 km excluded)
            "upstream_slow_km": round(0.1 * sum(1 for k, v in own if 0.3 <= k < km0 - 0.05 and v is not None
                                                and v < 30), 2),
            "upstream_speed_kmh": mean_speed(own, km0 - 3.0, km0 + 0.05),
            "scene_speed_kmh": mean_speed(own, km0 - 0.15, km0 + 0.1),
            "opposite_scene_speed_kmh": mean_speed(opp, okm - 0.2, okm + 0.1) if okm is not None else None,
            "opposite_queue_km": _queue_upstream(opp, okm + 0.05) if okm is not None else None,
        })
    with open(os.path.join(rdir, "accident_timeline.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(timeline[0].keys()))
        w.writeheader()
        w.writerows(timeline)

    before = [r for r in timeline if tb - 300 <= r["sim_time_s"] < tb]
    during = [r for r in timeline if tb <= r["sim_time_s"] < (tc_ or t_end)]
    base = _mean([r["upstream_speed_kmh"] for r in before if r["upstream_speed_kmh"] is not None])
    d["acc_baseline_speed_kmh"] = base
    d["acc_max_queue_km"] = max((r["queue_km"] for r in during), default=0.0)
    d["acc_max_upstream_slow_km"] = max((r["upstream_slow_km"] for r in timeline if r["sim_time_s"] >= tb), default=0.0)
    d["acc_mean_queue_km"] = _mean([r["queue_km"] for r in during])
    t_max = max(during, key=lambda r: r["queue_km"])["sim_time_s"] if during else tb
    d["acc_time_to_max_queue_min"] = (t_max - tb) / 60
    # queue growth: linear fit of queue length over the first 10 min (km/h = speed at which the tail moves back)
    first = [(r["sim_time_s"], r["queue_km"]) for r in during if r["sim_time_s"] <= tb + 600]
    if len(first) > 3:
        mt, mq = _mean([a for a, _ in first]), _mean([b for _, b in first])
        var = sum((a - mt) ** 2 for a, _ in first)
        d["acc_queue_growth_kmh"] = (sum((a - mt) * (b - mq) for a, b in first) / var * 3600) if var else None
    d["acc_min_upstream_speed_kmh"] = min((r["upstream_speed_kmh"] for r in during if r["upstream_speed_kmh"] is not None),
                                         default=None)
    # recovery: after the clearance, first time the 3 km upstream speed is back to >= 90% of the baseline AND no more
    # than 0.2 km of the road upstream is slow (< 30 km/h), for 3 minutes; queue dissipation: first time no more than
    # 0.2 km upstream is slow, for 1 minute
    d["acc_recovery_time_min"] = None
    d["acc_queue_dissipation_min"] = None
    if tc_ and base:
        after = [r for r in timeline if r["sim_time_s"] >= tc_]
        for i in range(len(after)):
            win = after[i:i + 18]
            if len(win) == 18 and all(r["upstream_speed_kmh"] is not None and r["upstream_speed_kmh"] >= 0.9 * base
                                      and r["upstream_slow_km"] <= 0.2 for r in win):
                d["acc_recovery_time_min"] = (after[i]["sim_time_s"] - tc_) / 60
                break
        for i in range(len(after)):
            win = after[i:i + 6]
            if len(win) == 6 and all(r["upstream_slow_km"] <= 0.2 for r in win):
                d["acc_queue_dissipation_min"] = (after[i]["sim_time_s"] - tc_) / 60
                break
    d["acc_recovered"] = d["acc_recovery_time_min"] is not None

    # bottleneck discharge: flow on the segment just downstream of the scene during the blockage vs before
    segs = sorted((s for s in segments if s["direction"] == y), key=lambda s: s["index"])
    seg_here = next((s for s in segs if s["start_m"] <= km0 * 1000 < s["end_m"]), segs[-1])
    seg_down = seg_here["downstream"] or seg_here["segment_id"]
    t_dis_end = tr if tr else (tc_ or t_end)
    fl_before = [r["flow_veh_h"] for r in srows if r["segment_id"] == seg_down and tb - 600 <= r["sim_time_s"] < tb]
    fl_during = [r["flow_veh_h"] for r in srows if r["segment_id"] == seg_down and tb + 300 <= r["sim_time_s"] < t_dis_end]
    d["acc_flow_before_veh_h"] = _mean(fl_before)
    d["acc_discharge_veh_h"] = _mean(fl_during)
    if d["acc_flow_before_veh_h"] and d["acc_discharge_veh_h"] is not None:
        d["acc_discharge_drop_share"] = 1 - d["acc_discharge_veh_h"] / d["acc_flow_before_veh_h"]

    # opposite direction (rubbernecking only, no lane blocked there)
    ob = [r["opposite_scene_speed_kmh"] for r in before if r["opposite_scene_speed_kmh"] is not None]
    od = [r["opposite_scene_speed_kmh"] for r in during if r["opposite_scene_speed_kmh"] is not None]
    d["acc_opposite_speed_before_kmh"] = _mean(ob)
    d["acc_opposite_speed_during_kmh"] = _mean(od)
    if ob and od:
        d["acc_opposite_speed_drop_kmh"] = _mean(ob) - _mean(od)
        d["acc_opposite_min_speed_kmh"] = min(od)
    d["acc_opposite_max_queue_km"] = max((r["opposite_queue_km"] or 0 for r in during), default=0.0)
    d["acc_dir_mean_time_loss_s"] = _mean([a["loss"] for a in trips.get(y, [])])
    d["acc_opp_mean_time_loss_s"] = _mean([a["loss"] for a in trips.get(oy, [])])

    # rubbernecking and merging (events.csv)
    ev = info["events"]
    rub = [e for e in ev if e["event_type"] == "rubberneck"]
    d["acc_rubberneckers"] = len(rub)
    d["acc_rubberneckers_same"] = sum(1 for e in rub if e["description"].startswith("same"))
    d["acc_rubberneckers_opposite"] = sum(1 for e in rub if e["description"].startswith("opposite"))
    d["acc_rubberneckers_filming"] = sum(1 for e in rub if "filming" in e["description"])
    d["acc_merge_requests"] = sum(1 for e in ev if e["event_type"] == "merge_request")

    # lane changes out of blocked lanes upstream of the scene (where, who)
    lc = os.path.join(rdir, "lanechanges.xml.gz")
    merges = []
    blocked_lanes = set(info["lanes"])
    seg_start = {s["segment_id"]: s["start_m"] for s in segments}
    seg_len = {s["segment_id"]: s["length_m"] for s in segments}
    lane_len = {}
    if netobj is not None:
        lane_len = {s["segment_id"]: netobj.getEdge(s["segment_id"]).getLanes()[0].getLength() for s in segments}
    if os.path.exists(lc):
        for _, el in ET.iterparse(_open(lc), events=("end",)):
            if el.tag == "change":
                t = float(el.get("time"))
                if tb <= t <= (tc_ or t_end) and el.get("reason") != "sublane":
                    seg, ln = el.get("from").rsplit("_", 1)
                    if seg in seg_start and seg.startswith(y) and int(ln) in blocked_lanes \
                            and int(el.get("to").rsplit("_", 1)[1]) not in blocked_lanes:
                        pos = float(el.get("pos"))
                        if lane_len.get(seg):
                            pos = pos / lane_len[seg] * seg_len[seg]
                        dist = km0 * 1000 - (seg_start[seg] + pos)
                        if -20 <= dist <= MERGE_ZONE_M:
                            merges.append({"t": t, "dist_m": round(dist, 1), "vtype": el.get("type"),
                                           "driver_class": driver_class(el.get("type")),
                                           "reason": el.get("reason")})
            el.clear()
    with open(os.path.join(rdir, "accident_merges.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["t", "dist_m", "vtype", "driver_class", "reason"])
        w.writeheader()
        w.writerows(merges)
    d["acc_merges"] = len(merges)
    d["acc_late_merge_share"] = (sum(1 for m in merges if m["dist_m"] < 50) / len(merges)) if merges else None
    d["acc_median_merge_dist_m"] = sorted(m["dist_m"] for m in merges)[len(merges) // 2] if merges else None

    # conflicts and collisions near the scene (accident direction, 1 km upstream .. 100 m downstream)
    near_ttc = 0
    ssm = os.path.join(rdir, "ssm.xml.gz")
    if netobj is not None and corridor is not None and os.path.exists(ssm):
        from sumolib import geomhelper
        cand = [(s["segment_id"], netobj.getEdge(s["segment_id"]).getLanes()[0].getShape()) for s in segments
                if s["direction"] == y and s["end_m"] > km0 * 1000 - 1100 and s["start_m"] < km0 * 1000 + 200]
        for _, el in ET.iterparse(_open(ssm), events=("end",)):
            if el.tag == "minTTC" and el.get("value") not in (None, "NA") and el.get("type") != "111" \
                    and float(el.get("value")) < scenario["measurement"]["ttc_threshold_s"]:
                t = float(el.get("time"))
                if tb <= t <= (tc_ or t_end) and el.get("position"):
                    xy = tuple(float(a) for a in el.get("position").split(","))
                    best = None
                    for sid, shp in cand:
                        off = geomhelper.polygonOffsetWithMinimumDistanceToPoint(xy, shp, perpendicular=False)
                        dist = math.dist(geomhelper.positionAtShapeOffset(shp, off), xy)
                        if best is None or dist < best[0]:
                            best = (dist, corridor.to_m(sid, off))
                    if best and best[0] < 8 and km0 * 1000 - 1000 <= best[1] <= km0 * 1000 + 100:
                        near_ttc += 1
            if el.tag == "conflict":
                el.clear()
        d["acc_near_ttc_events"] = near_ttc
    near_col = 0
    cpath = os.path.join(rdir, "collisions.xml")
    if os.path.exists(cpath):
        for _, el in ET.iterparse(cpath, events=("end",)):
            if el.tag == "collision":
                seg = el.get("lane").rsplit("_", 1)[0]
                if seg in seg_start and seg.startswith(y):
                    m = seg_start[seg] + float(el.get("pos"))
                    if km0 * 1000 - 1000 <= m <= km0 * 1000 + 100 and tb <= float(el.get("time")) <= (tc_ or t_end):
                        near_col += 1
            el.clear()
    d["acc_near_collisions"] = near_col
    return d


if __name__ == "__main__":
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(here))
    import common
    common.add_sumo_path()
    import sumolib
    import events
    rdir = os.path.abspath(sys.argv[1])
    man = common.read_json(os.path.join(rdir, "manifest.json"))
    sc = man["scenario"]
    net = os.path.join(common.SUMO_DIR, "network", f"{common.network_name(sc)}.net.xml")
    segs = common.read_json(os.path.join(common.SUMO_DIR, "network", f"{common.network_name(sc)}.segments.json"))["segments"]
    no = sumolib.net.readNet(net)
    cor = events.Corridor(segs, {s["segment_id"]: no.getEdge(s["segment_id"]).getLanes()[0].getLength() for s in segs})
    out = summary(rdir, sc, segs, man["run_id"], netobj=no, corridor=cor)
    print({k: v for k, v in out.items() if k.startswith("acc_")})
