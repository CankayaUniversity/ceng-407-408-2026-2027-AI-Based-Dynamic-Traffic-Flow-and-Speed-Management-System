"""
COMPARISON — summary measures of several scenarios (or controllers) side by side, for one seed.

    ./run.sh compare 1.1 1.2 1.3 1.4 1.5 1.6 1.7 [--controller uncontrolled] [--seed 1]
    ./run.sh compare 1.7 --controllers uncontrolled rule          (controllers on the same scenario)

Output: figures/comparison/<name>.png and <name>.csv
For several seeds use src/analysis/multi_run.py.
"""
import argparse
import csv
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402
from plots import DEMAND_NAME, drivers_text  # noqa: E402

PANELS = [
    ("mean_travel_time_s", "Mean travel time (s)  ↓ better"),
    ("mean_speed_kmh", "Mean trip speed (km/h)  ↑ better"),
    ("throughput_veh_h", "Throughput (veh/h, both directions)  ↑ better"),
    ("speed_std_kmh", "Speed variation, std (km/h)  ↓ better"),
    ("congestion_events", "Congestion events (red: backward waves)  ↓ better"),
    ("ttc_events_per_100veh", "Near misses: TTC < 1.5 s / 100 veh  ↓ better"),
    ("collisions_moving", "Collisions while moving (>7 km/h)  ↓ better"),
    ("lane_changes_per_100veh_km", "Lane changes / 100 veh·km"),
    ("mean_insertion_delay_s", "Waiting to enter the road (s)  ↓ better"),
    ("mean_stops", "Stops per vehicle  ↓ better"),
    ("mean_time_loss_s", "Mean time loss (s)  ↓ better"),
    ("mean_queue_km", "Mean queue length (km, < 30 km/h)  ↓ better"),
]
DEMAND_COLOR = {"low": "#9ecae1", "medium": "#4292c6", "medium_high": "#2171b5", "high": "#08306b"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="+")
    ap.add_argument("--controller", default="uncontrolled")
    ap.add_argument("--controllers", nargs="+", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--compliance", type=float, default=None)
    a = ap.parse_args()
    ctrls = a.controllers or [a.controller]
    comp = a.compliance
    if comp is None:
        comp = common.read_json(os.path.join(common.SCENARIO_DIR, "defaults.json"))["control"]["compliance"]

    recs = []
    for s in a.scenarios:
        for c in ctrls:
            p = os.path.join(common.OUTPUT_DIR, s, common.run_dir_name(c, comp, a.seed), "run_summary.json")
            if not os.path.exists(p):
                print(f"  skipped (no run): {p}")
                continue
            d = json.load(open(p, encoding="utf-8"))
            sc = json.load(open(os.path.join(os.path.dirname(p), "manifest.json"), encoding="utf-8"))["scenario"]
            dem = sc["demand"]["east"] if isinstance(sc["demand"]["east"], str) else "medium"
            d["_label"] = f"{s}\n{DEMAND_NAME.get(dem, dem)} · {drivers_text(sc['drivers'])}" + (f"\n{c}" if len(ctrls) > 1 else "")
            d["_demand"] = dem
            recs.append(d)
    if not recs:
        raise SystemExit("No runs to compare.")

    name = "_".join(x.replace("/", "-") for x in a.scenarios) + \
        ("__" + "-".join(ctrls) if len(ctrls) > 1 else f"__{ctrls[0]}") + f"_s{a.seed}"
    out = os.path.join(common.FIGURE_DIR, "comparison")
    os.makedirs(out, exist_ok=True)
    fig, axes = plt.subplots(4, 3, figsize=(16, 14.5))
    x = range(len(recs))
    cols = [DEMAND_COLOR.get(d["_demand"], "#4292c6") for d in recs]
    for ax, (k, t) in zip(axes.flat, PANELS):
        v = [d.get(k) or 0 for d in recs]
        bars = ax.bar(x, v, color=cols, edgecolor="white")
        if k == "congestion_events":
            ax.bar(x, [d.get("backward_waves") or 0 for d in recs], color="#d7301f", width=0.45, label="backward wave")
            ax.legend(fontsize=7, loc="upper left")
        for b, vi in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{vi:.3g}", ha="center", va="bottom", fontsize=7)
        ax.set_title(t, loc="left", fontsize=9)
        ax.set_xticks(list(x))
        ax.set_xticklabels([d["_label"] for d in recs], fontsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(y=0.15)
    fig.legend(handles=[Patch(color=c, label=f"demand: {DEMAND_NAME[k]}") for k, c in DEMAND_COLOR.items()],
               loc="upper right", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(f"Scenario comparison — control: {', '.join(ctrls)} · seed {a.seed} (one seed only; see "
                 "figures/category1, category2 for 10 seeds)", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(out, f"{name}.png"), dpi=130)
    plt.close(fig)
    fields = []
    for d in recs:
        fields += [k for k in d if not k.startswith("_") and k not in fields]
    with open(os.path.join(out, f"{name}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(recs)
    print(f"  comparison: figures/comparison/{name}.png (+ .csv)")


if __name__ == "__main__":
    main()
