"""
METRICS of the corridor with junctions. Reads the raw SUMO files of one run, writes into the same folder:
    segment_metrics.csv   500 m segment x 10 s: speed, flow, density (same columns as Weeks 1-2, plus vehicles, lanes)
    cell_metrics.csv      100 m cell x 10 s mean speed of the carriageway (from the 10 s vehicle snapshots)
    ramp_timeline.csv     side road x 60 s: vehicles waiting, queue length, vehicles that could not enter the map yet
    ramp_metrics.csv      one row per side road: demand, served, delay before the merge, longest queue, longest stop
    od_travel_times.csv   mean travel time / delay per origin-destination pair
    waves.csv             congestion events (waves.py)
    run_summary.json      summary measures
Pure Python, runs in the Flatpak SUMO Python and in the system Python:
    python3 src/analysis/corridor_metrics.py outputs/3.3/uncontrolled_s1
"""
import csv
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

try:
    from . import metrics as M, waves
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import metrics as M
    import waves

SLOW = 10 / 3.6          # queueing vehicle
JAM_KMH = 40             # congested segment
CELL = 100


def _rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _it(path, tag):
    with gzip.open(path, "rb") as f:
        for _, el in ET.iterparse(f, events=("end",)):
            if el.tag == tag:
                yield el
                el.clear()


def compute(rdir, sc, cor, flows):
    p = lambda n: os.path.join(rdir, n)
    t0, t1 = sc["time"]["warmup_s"], sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    run_id = sc["code"] + "_" + os.path.basename(rdir)
    segs = cor["segments"]
    where = {e: (s["direction"], a, L, s["segment_id"]) for s in segs
             for e, a, L in zip(s["edges"], s["edge_start_m"], s["edge_len_m"])}
    lanes = {e: n for s in segs for e, n in zip(s["edges"], s["lanes"])}

    # ---- segments (exact edge averages)
    agg, rows = defaultdict(lambda: [0.0, 0.0, 0.0]), []
    for iv in _it(p("edgedata.xml.gz"), "interval"):
        t = float(iv.get("end"))
        dt = t - float(iv.get("begin"))
        for e in iv.findall("edge"):
            w = where.get(e.get("id"))
            if w is None:
                continue
            ss, v = float(e.get("sampledSeconds", 0)), float(e.get("speed", 0))
            a = agg[(t, w[3])]
            a[0] += ss
            a[1] += ss * v                      # vehicle-metres
        for s in segs:
            ss, vm, _ = agg.pop((t, s["segment_id"]), [0, 0, 0])
            L = s["length_m"]
            lane_km = sum(x * n for x, n in zip(s["edge_len_m"], s["lanes"])) / 1000
            rows.append({"run_id": run_id, "sim_time_s": t, "segment_id": s["segment_id"], "direction": s["direction"],
                         "start_km": round(s["start_m"] / 1000, 3),
                         "mean_speed_kmh": round(vm / ss * 3.6, 2) if ss else None,
                         "flow_veh_h": round(vm / dt / L * 3600, 1), "density_veh_km_lane": round(ss / dt / lane_km, 2),
                         "vehicles": round(ss / dt, 2), "mean_lanes": round(lane_km * 1000 / L, 2), "valid": True})
    _rows(p("segment_metrics.csv"), rows)

    # ---- side roads: position of every path edge measured back from the merge
    ins = [r for r in cor["ramps"] if r["kind"] == "in" and not r.get("collector_end")]
    path_pos, ramp_len = {}, {}
    tn = {}
    net = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "sumo", "network",
                       sc["corridor"] + ".net.xml")
    need = {e for r in ins for e in r["path"]}
    for _, el in ET.iterparse(net, events=("end",)):
        if el.tag == "edge" and el.get("id") in need:
            tn[el.get("id")] = float(el.find("lane").get("length"))
        if el.tag in ("edge", "junction", "connection"):
            el.clear()
    for r in ins:
        d = 0.0
        for e in reversed(r["path"]):
            path_pos.setdefault(e, []).append((r["id"], d + tn[e]))    # distance of the edge start to the merge
            d += tn[e]
        ramp_len[r["id"]] = d

    # ---- snapshots
    cell = defaultdict(lambda: [0, 0.0])
    kind = defaultdict(lambda: [0, 0.0, 0, 0.0])            # the same cells: motorcycles n, speed; cars n, speed
    tl = defaultdict(lambda: [0, 0.0, 0])
    origin_of = {f["id"]: f["origin"] for f in flows}
    stopped, longest, onramp_secs = {}, defaultdict(float), defaultdict(float)
    present = defaultdict(int)
    for ts in _it(p("fcd.xml.gz"), "timestep"):
        t = float(ts.get("time"))
        slow_by_ramp = defaultdict(list)
        for v in ts.findall("vehicle"):
            e = v.get("lane").rsplit("_", 1)[0]
            s = float(v.get("speed"))
            w = where.get(e)
            if w:
                key = (t, w[0], int((w[1] + float(v.get("pos"))) // CELL))
                c = cell[key]
                c[0] += 1
                c[1] += s
                ty = v.get("type", "").split("_")[0]
                if ty in ("moto", "courier"):
                    kind[key][0] += 1
                    kind[key][1] += s
                elif ty == "car":
                    kind[key][2] += 1
                    kind[key][3] += s
                continue
            if e in path_pos:
                o = origin_of.get(v.get("id").rsplit(".", 1)[0])
                for rid, start in path_pos[e]:
                    if rid != o:
                        continue
                    dist = start - float(v.get("pos"))
                    present[rid] += 1
                    if s < SLOW:
                        slow_by_ramp[rid].append(dist)
                        if s < 0.3:
                            stopped.setdefault(v.get("id"), [rid, t])
                            longest[rid] = max(longest[rid], t - stopped[v.get("id")][1])
                        else:
                            stopped.pop(v.get("id"), None)
                    else:
                        stopped.pop(v.get("id"), None)
        for rid, ds in slow_by_ramp.items():
            ds.sort()
            q = 0.0
            for x in ds:                                    # contiguous queue counted from the merge backwards
                if x - q > 80:
                    break
                q = x
            k = tl[(int(t // 60) * 60, rid)]
            k[0] += len(ds)
            k[1] = max(k[1], q)
            k[2] += 1
    cells = [{"sim_time_s": t, "direction": d, "start_km": c * CELL / 1000, "vehicles": n,
              "mean_speed_kmh": round(v / n * 3.6, 1)} for (t, d, c), (n, v) in sorted(cell.items())]
    _rows(p("cell_metrics.csv"), cells)
    # in queues (cell mean < 20 km/h, both present): how much faster are motorcycles than cars? (filtering)
    qk = [kind[k] for k, (n, v) in cell.items() if k in kind and k[0] >= t0 and v / n < 20 / 3.6 and kind[k][0] and kind[k][2]]
    nm = sum(k[0] for k in qk)
    queue_speed = (round(sum(k[1] for k in qk) / nm * 3.6, 1), round(sum(k[3] / k[2] * k[0] for k in qk) / nm * 3.6, 1)) \
        if nm >= 30 else (None, None)

    # ---- trips
    dem, served, ins_delay = defaultdict(int), defaultdict(int), defaultdict(list)
    od = defaultdict(list)
    loss, waits, durs = [], [], []
    flow_info = {f["id"]: f for f in flows}
    backlog = defaultdict(int)
    with open(p("events.csv"), encoding="utf-8") as fh:             # did not go where they wanted: not in the OD table
        ev_rows = [r for r in csv.DictReader(fh) if float(r["sim_time_s"]) >= t0]
    missed = [r["vehicle"] for r in ev_rows if r["event_type"] == "missed_turn"]
    s_forced = len({r["vehicle"] for r in ev_rows if r["event_type"] == "forced_lane_change"})
    missed_set = set(missed)
    for tr in _it(p("tripinfo.xml.gz"), "tripinfo"):
        f = flow_info.get(tr.get("id").rsplit(".", 1)[0])
        if f is None:
            continue
        dep, dly = float(tr.get("depart")), float(tr.get("departDelay"))
        planned = (dep if dep >= 0 else t1) - dly
        if dep < 0:                                          # still waiting outside the map at the end
            planned = t1 - dly
        for b in range(int(planned // 60) * 60, int((dep if dep >= 0 else t1) // 60) * 60, 60):
            backlog[(b, f["origin"])] += 1
        if planned < t0:
            continue
        dem[f["origin"]] += 1
        ins_delay[f["origin"]].append(dly)
        if dep < 0:
            continue
        served[f["origin"]] += 1
        arr = float(tr.get("arrival"))
        loss.append(float(tr.get("timeLoss")) + dly)
        if arr >= 0:
            durs.append(float(tr.get("duration")))
            if tr.get("id") in missed_set:
                continue
            od[(f["direction"], f["origin"], f["dest"], f["via"])].append(
                (float(tr.get("duration")) + dly, float(tr.get("timeLoss")) + dly, float(tr.get("routeLength"))))

    rt = []
    info = {r["id"]: r for r in ins}
    for r in ins:
        for b in range(0, t1, 60):
            n, q, k = tl.get((b, r["id"]), [0, 0.0, 0])
            rt.append({"sim_time_s": b, "ramp": r["id"], "direction": r["direction"], "km": r["km"], "area": r["area"],
                       "waiting_vehicles": round(n / 6, 1), "queue_m": round(q),
                       "waiting_outside_map": backlog.get((b, r["id"]), 0)})
    _rows(p("ramp_timeline.csv"), rt)

    # time actually spent on the ramp (Little's law on the snapshots) against free flow at 50 km/h
    rr = []
    for r in ins:
        rid = r["id"]
        n_all = max(1, sum(1 for _ in ins_delay[rid]))
        mine = [x for x in rt if x["ramp"] == rid and x["sim_time_s"] >= t0]
        q_h = dem[rid] / (t1 - t0) * 3600
        mean_ramp_s = present[rid] * sc["measurement"]["interval_s"] / max(1, served[rid] * t1 / (t1 - t0))
        rr.append({"ramp": rid, "direction": r["direction"], "area": r["area"], "km": r["km"], "lanes": r["lanes"],
                   "merge": r["merge"], "demand_veh_h": round(q_h), "entered_veh_h": round(served[rid] / (t1 - t0) * 3600),
                   "served_share": round(served[rid] / n_all, 3) if dem[rid] else None,
                   "mean_ramp_time_s": round(mean_ramp_s, 1),
                   "mean_ramp_delay_s": round(max(0, mean_ramp_s - ramp_len[rid] / (50 / 3.6)), 1),
                   "mean_wait_outside_map_s": round(sum(ins_delay[rid]) / n_all, 1),
                   "max_queue_m": max((x["queue_m"] for x in mine), default=0), "storage_m": round(ramp_len[rid]),
                   "longest_stop_s": longest[rid]})
    _rows(p("ramp_metrics.csv"), rr)
    _rows(p("od_travel_times.csv"), [
        {"direction": k[0], "origin": k[1], "dest": k[2], "via": k[3], "trips": len(v),
         "mean_time_s": round(sum(x[0] for x in v) / len(v), 1), "mean_delay_s": round(sum(x[1] for x in v) / len(v), 1),
         "mean_length_m": round(sum(x[2] for x in v) / len(v))} for k, v in sorted(od.items())])

    # ---- congestion events on 100 m cells
    ev = []
    grid_stats = {}
    for d in cor["main_edges"]:
        nc = max(c for (t, dd, c) in cell if dd == d) + 1
        times = sorted({t for (t, dd, c) in cell if t0 <= t < t1})
        g = [[(lambda x: x[1] / x[0] * 3.6 if x[0] else None)(cell.get((t, d, c), [0, 0])) for c in range(nc)] for t in times]
        for o in waves.find_events(g, times, [c * CELL / 1000 for c in range(nc)], 40, 60, 82):
            if o["n_units"] >= 3:
                ev.append(dict(direction=d, **o))
        jam = [sum(1 for x in row if x is not None and x < 30) * CELL / 1000 for row in g]
        grid_stats[d] = (max(jam), sum(jam) / len(jam))
    with open(p("waves.csv"), "w", newline="") as f:
        if ev:
            w = csv.DictWriter(f, fieldnames=list(ev[0]))
            w.writeheader()
            w.writerows(ev)

    win = [r for r in rows if t0 < r["sim_time_s"] <= t1]
    s = {"run_id": run_id, "scenario": sc["code"], "vehicles": sum(dem.values()),
         "served_share": round(sum(served.values()) / max(1, sum(dem.values())), 4),
         "mean_delay_s": round(sum(loss) / max(1, len(loss)), 1),
         "total_delay_vehh": round(sum(loss) / 3600 + sum(sum(v) for v in []) , 1)}
    unserved = sum(sum(v) for v in ins_delay.values())
    s["wait_outside_map_vehh"] = round(unserved / 3600, 1)
    for d in cor["main_edges"]:
        w = [r for r in win if r["direction"] == d and r["mean_speed_kmh"] is not None]
        vh = sum(r["vehicles"] for r in w) or 1
        s[f"speed_{d}_kmh"] = round(vh / sum(r["vehicles"] / max(1, r["mean_speed_kmh"]) for r in w), 1) if w else None
        s[f"mean_speed_{d}_kmh"] = round(sum(r["vehicles"] * r["mean_speed_kmh"] for r in w) / vh, 1)
        s[f"jam_share_{d}"] = round(sum(r["mean_speed_kmh"] < JAM_KMH for r in w) / max(1, len(w)), 4)
        s[f"max_jam_km_{d}"], s[f"mean_jam_km_{d}"] = (round(x, 2) for x in grid_stats[d])
        s[f"vkt_{d}"] = round(sum(r["flow_veh_h"] * 10 / 3600 * 0.5 for r in w))
        thr = [x for k, v in od.items() if k[0] == d and k[1] == f"{d}_main" and k[2] == "end" and k[3] == "" for x in v]
        s[f"through_time_{d}_min"] = round(sum(x[0] for x in thr) / len(thr) / 60, 2) if thr else None
        s[f"through_trips_{d}"] = len(thr)
        s[f"waves_{d}"] = sum(o["direction"] == d and o["kind"] == "backward_wave" for o in ev)
        s[f"congestion_events_{d}"] = sum(o["direction"] == d for o in ev)
    side = [r for r in rr if r["demand_veh_h"] > 0]
    q = sum(r["demand_veh_h"] for r in side) or 1
    s["ramp_delay_s"] = round(sum(r["mean_ramp_delay_s"] * r["demand_veh_h"] for r in side) / q, 1)
    s["ramp_wait_outside_s"] = round(sum(r["mean_wait_outside_map_s"] * r["demand_veh_h"] for r in side) / q, 1)
    s["ramp_max_queue_m"] = max((r["max_queue_m"] for r in side), default=0)
    s["ramp_longest_stop_s"] = max((r["longest_stop_s"] for r in side), default=0)
    s["queue_speed_moto_kmh"], s["queue_speed_car_kmh"] = queue_speed
    s["ramp_served_share"] = round(sum(r["entered_veh_h"] for r in side) / q, 3)
    s["drivers_forcing_in"] = s_forced
    s["missed_turns"], s["missed_turn_share"] = len(missed), round(len(missed_set) / max(1, sum(dem.values())), 4)
    st = ET.parse(p("statistics.xml")).getroot()
    s["teleports"] = int(st.find("teleports").get("total"))
    s["collisions"] = int(st.find("safety").get("collisions"))
    s["collisions_moving"] = sum(max(float(c.get("colliderSpeed")), float(c.get("victimSpeed"))) > 2
                                 for c in ET.parse(p("collisions.xml")).getroot().findall("collision"))
    s["emergency_braking"] = int(st.find("safety").get("emergencyBraking"))
    measured = os.path.exists(p("ssm.xml.gz"))  # 3.7_day has no conflict devices: near misses are empty, not zero
    ttc = 0 if measured else None
    for c in _it(p("ssm.xml.gz"), "conflict") if measured else ():
        m = c.find("minTTC")
        if m is not None and m.get("value") not in (None, "NA") and float(m.get("value")) < 1.5:
            ttc += 1
    s["near_misses"] = ttc
    with open(p("run_summary.json"), "w") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)
    keys = ("served_share", "mean_delay_s", "speed_east_kmh", "speed_west_kmh", "max_jam_km_east", "max_jam_km_west",
            "ramp_delay_s", "ramp_wait_outside_s", "ramp_max_queue_m", "ramp_longest_stop_s", "drivers_forcing_in", "missed_turns", "teleports", "collisions", "collisions_moving",
            "near_misses")
    print("   " + "  ".join(f"{k}={s[k]}" for k in keys), flush=True)
    return s


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, os.path.join(root, "src"))
    import common
    import corridor_demand
    for d in sys.argv[1:]:
        m = json.load(open(os.path.join(d, "manifest.json")))["scenario"]
        c = json.load(open(os.path.join(root, "sumo", "network", m["corridor"] + ".json")))
        corridor_demand.prepare(c)
        compute(d, m, c, json.load(open(os.path.join(d, "flows.json"))))
