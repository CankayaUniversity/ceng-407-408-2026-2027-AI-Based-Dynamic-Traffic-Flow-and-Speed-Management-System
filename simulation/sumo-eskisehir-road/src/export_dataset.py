"""
One learning table from all runs of Category 3, 4 or 5 (for the MARL state / an ANN that predicts the jam).
    python3 src/export_dataset.py 3|4|5      -> outputs/dataset_category<n>.csv.gz (one row = one 500 m segment, one minute)

State: speed, flow, density of the segment, the one before and the one after; waiting on the roads that join here.
Action: speed limit shown. Targets: speed 1 and 5 minutes later, jam (< 40 km/h) 5 minutes later.
Split by SEED (1-7 train, 8 validation, 9-10 test), never by row: rows of one run are not independent.
"""
import csv
import glob
import gzip
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

ROOT = common.ROOT if hasattr(common, "ROOT") else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLS = ["run_id", "scenario", "seed", "split", "minute", "segment_id", "direction", "start_km", "lanes", "speed_kmh",
        "flow_veh_h", "density_veh_km_lane", "up_speed_kmh", "up_density", "down_speed_kmh", "down_density", "joins", "exits",
        "ramp_queue_m", "limit_kmh", "speed_next_1min", "speed_next_5min", "jam_next_5min"]


def read(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(cat="3", outputs=f"{ROOT}/outputs"):
    cors = {n: json.load(open(f"{ROOT}/sumo/network/{n}.json", encoding="utf-8")) for n in ("corridor", "corridor_drop", "corridor_v2")
            if os.path.exists(f"{ROOT}/sumo/network/{n}.json")}
    out, n, nrun = f"{outputs}/dataset_category{cat}.csv.gz", 0, 0
    with gzip.open(out, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for man in sorted(glob.glob(f"{outputs}/{cat}.*/*/manifest.json") + glob.glob(f"{outputs}/sweep{cat}/*/*/manifest.json")):
            d = os.path.dirname(man)
            if not os.path.exists(f"{d}/run_summary.json"):
                continue
            sc = json.load(open(man, encoding="utf-8"))["scenario"]
            seed, cor = int(d.rsplit("_s", 1)[1]), cors[sc.get("corridor", "corridor")]
            split = "test" if seed >= 9 else "validation" if seed == 8 else "train"
            segs = {s["segment_id"]: s for s in cor["segments"]}
            acc = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0, 0, 0.0])
            for r in read(f"{d}/segment_metrics.csv"):
                a, v = acc[r["segment_id"], int((float(r["sim_time_s"]) - 1) // 60)], float(r["vehicles"])
                if r["mean_speed_kmh"]:
                    a[0] += v * float(r["mean_speed_kmh"])
                    a[1] += v
                a[2] += float(r["flow_veh_h"])
                a[3] += float(r["density_veh_km_lane"])
                a[4] += 1
                a[5] = float(r["mean_lanes"])
            joins, exits, where = defaultdict(int), defaultdict(int), {}
            for x in cor["ramps"]:
                s = next((s["segment_id"] for s in cor["segments"] if s["direction"] == x["direction"]
                          and s["start_m"] <= x["km"] * 1000 < s["end_m"]), None)
                (joins if x["kind"] == "in" else exits)[s] += 1
                where[x["id"]] = s
            queue, limit = defaultdict(float), {}
            for r in read(f"{d}/ramp_timeline.csv"):
                k = where.get(r["ramp"]), int(float(r["sim_time_s"]) // 60)
                queue[k] += float(r["queue_m"])
            for r in read(f"{d}/control_log.csv"):
                limit[r["segment_id"], int(float(r["sim_time_s"]) // 60)] = float(r["safe_limit_kmh"])
            sp = lambda s, m: round(acc[s, m][0] / acc[s, m][1], 1) if (s, m) in acc and acc[s, m][1] else ""
            de = lambda s, m: round(acc[s, m][3] / acc[s, m][4], 2) if (s, m) in acc and acc[s, m][4] else ""
            last = {}
            for s, m in sorted(acc, key=lambda k: (k[0], k[1])):
                g, a = segs[s], acc[s, m]
                last[s] = limit.get((s, m), last.get(s, 82.0))
                f5 = sp(s, m + 5)
                w.writerow([f"{sc['code']}_s{seed}", sc["code"], seed, split, m, s, g["direction"], round(g["start_m"] / 1000, 2),
                            a[5], sp(s, m), round(a[2] / a[4]), de(s, m), sp(g["upstream"], m), de(g["upstream"], m),
                            sp(g["downstream"], m), de(g["downstream"], m), joins[s], exits[s],
                            round(queue.get((s, m), 0)), last[s], sp(s, m + 1), f5, "" if f5 == "" else int(f5 < 40)])
                n += 1
            nrun += 1
    print(f"{out}: {n:,} rows from {nrun} runs, {os.path.getsize(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
