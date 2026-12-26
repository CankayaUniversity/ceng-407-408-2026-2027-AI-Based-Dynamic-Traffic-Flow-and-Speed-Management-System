"""
MULTI-SEED ANALYSIS (system Python: matplotlib + numpy)

    python3 src/analysis/multi_run.py category1 [1.1 1.2 ...]   -> figures/category1/
    python3 src/analysis/multi_run.py category2                  -> figures/category2/
    python3 src/analysis/multi_run.py sweep                  -> figures/chaos_sweep/

A "group" = all seeds of one scenario.

category1 / sweep:
    1_seed_distribution.png   every measure over seeds (dot = seed, bar = mean, label = worst seed)
    2_where_it_builds_up.png  along the road: time spent congested (<50) / slow (<65 km/h); collisions, wave starts
    3_how_it_builds_up.png    trigger of each congestion event, its type, duration–depth, wave speed
    4_risk_matrix.png         who endangers whom: driver class × driver class TTC / DRAC events, collisions,
                              phone-distracted vs attentive drivers
    5_chaos_effect.png, 6_measured_chaos.png  (sweep) chaos ratio -> traffic, safety and measured behaviour
category2 (accidents; every crash compared with its no-accident twin of the same seed):
    1_crash_impact.png        the main measures per scenario and blocked lane
    2_queue_over_time.png     queue length over time, aligned at the crash, per blocked lane
    3_which_lane.png          does it matter which lane is blocked? (heat maps)
    4_rubbernecking.png       the opposite carriageway: speed at the scene and the extra delay there
    5_merging.png             where each driver class leaves the blocked lane
    6_safety.png              conflicts and collisions near the crash
    summary.csv / worst_seeds.csv
"""
import argparse
import csv
import glob
import gzip
import json
import warnings
import os
import sys
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import common  # noqa: E402
from plots import driver_class, DRIVER_COLOR, DIRECTION_NAME, WAVE_NAME, DEMAND_NAME, drivers_text  # noqa: E402

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "font.size": 9, "axes.titlesize": 9.5,
                     "axes.spines.top": False, "axes.spines.right": False})

MEASURES = [
    ("congestion_events", "Congestion events (<50 km/h, ≥30 s)  ↓ better"),
    ("backward_waves", "Backward stop-and-go waves  ↓ better"),
    ("collisions_moving", "Collisions while moving (>7 km/h)  ↓ better"),
    ("emergency_braking_per_100veh", "Emergency braking / 100 veh  ↓ better"),
    ("ttc_events_per_100veh", "Near misses: TTC < 1.5 s / 100 veh  ↓ better"),
    ("max_queue_km", "Longest queue (km, <30 km/h)  ↓ better"),
    ("speed_std_kmh", "Speed variation, std (km/h)  ↓ better"),
    ("mean_speed_kmh", "Mean trip speed (km/h)  ↑ better"),
    ("mean_time_loss_s", "Mean time loss (s/veh)  ↓ better"),
    ("lane_changes_per_100veh_km", "Lane changes / 100 veh·km"),
    ("mean_insertion_delay_s", "Waiting to enter the road (s)  ↓ better"),
    ("throughput_veh_h", "Throughput (veh/h, both directions)  ↑ better"),
]


# ------------------------------------------------------------------ data
def load_runs(code):
    """All uncontrolled seed runs of a scenario: [(seed, summary, folder)]"""
    out = []
    for d in sorted(glob.glob(os.path.join(common.OUTPUT_DIR, code, "uncontrolled_s*"))):
        p = os.path.join(d, "run_summary.json")
        if os.path.exists(p):
            out.append((int(d.rsplit("_s", 1)[1]), json.load(open(p, encoding="utf-8")), d))
    return sorted(out)


def manifest(d):
    return json.load(open(os.path.join(d, "manifest.json"), encoding="utf-8"))["scenario"]


def group_label(code, d):
    sc = manifest(d)
    dem = sc["demand"]["east"]
    dem = DEMAND_NAME.get(dem, dem) if isinstance(dem, str) else "custom"
    return f"{code}\n{dem} · {drivers_text(sc['drivers'])}"


def _seg_km(d):
    km = {}
    for c in json.load(open(os.path.join(d, "cells.json"), encoding="utf-8")):
        km[c["segment_id"]] = min(km.get(c["segment_id"], 1e9), c["start_km"])
    return km


def collisions(d, seg_km):
    p = os.path.join(d, "collisions.xml")
    out = []
    if os.path.exists(p):
        for _, el in ET.iterparse(p, events=("end",)):
            if el.tag == "collision":
                seg = el.get("lane").rsplit("_", 1)[0]
                if seg in seg_km:
                    out.append({"t": float(el.get("time")), "direction": seg.split("_")[0],
                                "km": seg_km[seg] + float(el.get("pos")) / 1000,
                                "collider": el.get("colliderType"), "victim": el.get("victimType"),
                                "pair": (el.get("collider"), el.get("victim")),
                                "moving": max(float(el.get("colliderSpeed", 0)), float(el.get("victimSpeed", 0))) > 2})
            el.clear()
    return out


def sudden_brakings(d, seg_km):
    out = []
    with open(os.path.join(d, "events.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["event_type"] == "sudden_braking" and r["segment_id"] in seg_km:
                out.append({"t": float(r["sim_time_s"]), "direction": r["segment_id"].split("_")[0],
                            "km": seg_km[r["segment_id"]] + 0.25})
    return out


def waves(d):
    p = os.path.join(d, "waves.csv")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def trigger(o, brakes, cols):
    """Cause of a congestion event: a collision or sudden braking at most 60 s before its start and between 0.5 km
    before and 1 km after it; otherwise spontaneous (density, lane changes, heavy vehicles)."""
    t, ka, kb, y = float(o["start_s"]), float(o["start_km"]) - 0.5, float(o["end_km"]) + 1.0, o["direction"]
    for c in cols:
        if c["direction"] == y and t - 90 <= c["t"] <= t + 10 and ka <= c["km"] <= kb:
            return "collision"
    for f in brakes:
        if f["direction"] == y and t - 60 <= f["t"] <= t + 10 and ka <= f["km"] <= kb:
            return "sudden braking"
    return "spontaneous"


def slow_profile(d, t0, t1, thresholds):
    """Minutes per hour each 0.1 km cell spent below each threshold. Returns {direction: {km: [min, ...]}}"""
    out = {"east": {}, "west": {}}
    with open(os.path.join(d, "cell_metrics.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = float(r["sim_time_s"])
            v = r["mean_speed_kmh"]
            if t0 < t <= t1 and v not in ("", "None"):
                v = float(v)
                k = round(float(r["start_km"]), 1)
                for i, e in enumerate(thresholds):
                    if v < e:
                        a = out[r["direction"]].setdefault(k, [0.0] * len(thresholds))
                        a[i] += 10 / 60
    return out


def fmt(v):
    """Readable number: 1580 instead of 1.58e+03."""
    if v is None or v != v:
        return ""
    a = abs(v)
    return f"{v:.0f}" if a >= 100 else f"{v:.1f}" if a >= 10 else f"{v:.2f}" if a >= 0.1 else f"{v:.2g}"


def _label_axis(ax, groups):
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[0] for g in groups], fontsize=7)


# ------------------------------------------------------------------ Category 1 / sweep figures
def seed_distribution(groups, out, extra):
    fig, axes = plt.subplots(4, 3, figsize=(17, 15))
    for ax, (k, name) in zip(axes.flat, MEASURES):
        for i, (label, runs, col) in enumerate(groups):
            v = np.array([o.get(k) or 0 for _, o, _ in runs], dtype=float)
            if not len(v):
                continue
            ax.bar(i, v.mean(), color=col, alpha=0.35, width=0.7)
            ax.errorbar(i, v.mean(), yerr=v.std(ddof=1) if len(v) > 1 else 0, color="k", capsize=3, lw=0.8)
            jit = np.linspace(-0.22, 0.22, len(v))
            ax.scatter(i + jit, v, s=11, color=col, edgecolors="k", lw=0.3, zorder=3)
            j = int(np.argmax(v))
            if v[j] > 0 and k not in ("mean_speed_kmh", "throughput_veh_h"):
                ax.annotate(f"s{runs[j][0]}", (i + jit[j], v[j]), fontsize=6, xytext=(2, 2), textcoords="offset points")
            ax.text(i, v.mean(), fmt(v.mean()), ha="center", va="bottom",
                    fontsize=6.5, color="0.2")
        _label_axis(ax, groups)
        ax.set_title(name, loc="left")
        ax.margins(y=0.15)
    n = sorted({len(g[1]) for g in groups})
    fig.suptitle(f"Each measure over {'/'.join(map(str, n))} seeds{extra}\n"
                 "How to read: dot = one seed (one random day), bar = mean, black line = ±1 std, sN = the worst seed. "
                 "Arrows in the titles say which direction is better.", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(out, "1_seed_distribution.png"))
    plt.close(fig)


def where_it_builds_up(groups, out, extra, tm):
    t0, t1 = tm["warmup_s"], tm["warmup_s"] + tm["measure_s"]
    th = (50, 65)
    fig, axes = plt.subplots(3, 2, figsize=(16, 4 + 0.55 * len(groups) * 2 + 3.5),
                             gridspec_kw={"height_ratios": [len(groups), len(groups), 4]})
    km = np.round(np.arange(0, 9.6, 0.1), 1)
    for c, y in enumerate(common.DIRECTIONS):
        M = np.zeros((2, len(groups), len(km)))
        cx, cy, wx, wy = [], [], [], []
        for gi, (label, runs, col) in enumerate(groups):
            for _, o, d in runs:
                for k, a in slow_profile(d, t0, t1, th)[y].items():
                    j = int(round(k * 10))
                    if j < len(km):
                        M[0, gi, j] += a[0] / len(runs)
                        M[1, gi, j] += a[1] / len(runs)
                sk = _seg_km(d)
                for x in collisions(d, sk):
                    if x["direction"] == y and x["moving"]:
                        cx.append(x["km"])
                        cy.append(gi)
                for w in waves(d):
                    if w["direction"] == y:
                        wx.append(float(w["start_km"]))
                        wy.append(gi)
        for r, (name, cmap) in enumerate((("congested (<50 km/h)", "Reds"), ("slow (<65 km/h)", "Oranges"))):
            ax = axes[r, c]
            im = ax.pcolormesh(np.append(km, km[-1] + 0.1), np.arange(len(groups) + 1) - 0.5, M[r], cmap=cmap,
                               shading="flat", vmin=0)
            ax.set_yticks(range(len(groups)))
            ax.set_yticklabels([g[0].replace("\n", " ") for g in groups], fontsize=7)
            ax.invert_yaxis()
            ax.set_title(f"{DIRECTION_NAME[y]} — {name}: minutes per hour, mean over seeds (100 m cells)", loc="left")
            fig.colorbar(im, ax=ax, pad=0.01).set_label("minutes")
            ax.axvspan(0, 0.3, facecolor="none", edgecolor="#555", hatch="///", lw=0)
            if r == 0:
                ax.scatter(cx, cy, marker="X", s=45, c="#00e5ff", edgecolors="k", lw=0.5, zorder=4,
                           label="collision while moving")
                ax.scatter(wx, np.array(wy) + 0.25, marker="|", s=40, c="k", lw=0.8, zorder=4,
                           label="start of a congestion event")
                ax.legend(fontsize=7, loc="lower right")
        ax = axes[2, c]
        for gi, (label, runs, col) in enumerate(groups):
            ax.plot(km, M[1, gi], color=col, lw=1.3, label=label.replace("\n", " "))
        ax.axvspan(0, 0.3, color="0.85", lw=0)
        ax.set_title(f"{DIRECTION_NAME[y]} — slow (<65 km/h) minutes per hour along the road "
                     "(grey: entry zone at the map boundary)", loc="left")
        ax.set_xlabel("position (km, direction of travel)")
        ax.legend(fontsize=7, ncol=4)
    fig.suptitle("Where along the road does traffic build up?" + extra +
                 "\nHow to read: one row per scenario; darker = longer slow/congested there. Hatched = map entry "
                 "(vehicles are inserted into dense traffic, partly artificial).", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(out, "2_where_it_builds_up.png"))
    plt.close(fig)


TRIGGER_COLOR = {"sudden braking": "#4a4a4a", "collision": "#00bcd4", "spontaneous": "#e6550d"}
KIND_COLOR = {"backward_wave": "#d7301f", "growing_queue": "#fd8d3c", "stationary": "#9ecae1"}


def how_it_builds_up(groups, out, extra):
    fig, axes = plt.subplots(2, 2, figsize=(15, 9))
    a1, a2, a3, a4 = axes.flat
    allev = []
    for gi, (label, runs, col) in enumerate(groups):
        trig = {k: 0 for k in TRIGGER_COLOR}
        kind = {k: 0 for k in KIND_COLOR}
        for _, o, d in runs:
            sk = _seg_km(d)
            br, cp = sudden_brakings(d, sk), collisions(d, sk)
            for w in waves(d):
                tr = trigger(w, br, cp)
                trig[tr] += 1 / len(runs)
                kind[w["kind"]] = kind.get(w["kind"], 0) + 1 / len(runs)
                allev.append((gi, float(w["duration_s"]), float(w["min_speed_kmh"]), w["backward_speed_kmh"], tr))
        bottom = 0
        for k, c in TRIGGER_COLOR.items():
            a1.bar(gi, trig[k], bottom=bottom, color=c, label=k if gi == 0 else None)
            bottom += trig[k]
        a1.text(gi, bottom, f"{bottom:.1f}", ha="center", va="bottom", fontsize=7)
        bottom = 0
        for k, c in KIND_COLOR.items():
            a2.bar(gi, kind.get(k, 0), bottom=bottom, color=c, label=WAVE_NAME.get(k, k) if gi == 0 else None)
            bottom += kind.get(k, 0)
    for ax, t in ((a1, "What triggered the congestion? (mean events per seed)"),
                  (a2, "What kind of congestion? (backward wave = stop-and-go)")):
        _label_axis(ax, groups)
        ax.set_title(t, loc="left")
        ax.legend(fontsize=7)
    if allev:
        for gi, (label, _, col) in enumerate(groups):
            x = [s for g, s, _, _, _ in allev if g == gi]
            yv = [v for g, _, v, _, _ in allev if g == gi]
            if x:
                a3.scatter(x, yv, s=14, color=col, edgecolors="k", lw=0.3, label=label.split("\n")[0], alpha=0.8)
        a3.set_xscale("log")
        a3.set_xlabel("event duration (s, log scale)")
        a3.set_ylabel("lowest speed in the event (km/h)")
        a3.set_title("Each congestion event: how long (→) and how deep (↓)?", loc="left")
        a3.legend(fontsize=7, ncol=2)
        hz = [float(h) for _, _, _, h, _ in allev if h not in ("", None, "None")]
        if hz:
            a4.hist(hz, bins=20, color="#d7301f", alpha=0.8)
            a4.axvline(np.median(hz), color="k", ls="--", lw=0.8, label=f"median {np.median(hz):.0f} km/h")
            a4.axvspan(15, 20, color="0.85", lw=0, zorder=0, label="literature 15–20 km/h")
            a4.legend(fontsize=7)
        a4.set_xlabel("speed at which the wave travels upstream (km/h)")
        a4.set_title("How fast do stop-and-go waves travel backwards?", loc="left")
    fig.suptitle("How does traffic build up?" + extra, x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(os.path.join(out, "3_how_it_builds_up.png"))
    plt.close(fig)


RISK_CLASSES = ["calm", "normal", "aggressive", "motorcycle", "heavy", "heavy-reckless"]


def risk_matrix(groups, out, extra, ssm_share, ttc_th):
    ttc = np.zeros((len(RISK_CLASSES), len(RISK_CLASSES)))
    drac = np.zeros_like(ttc)
    col = np.zeros_like(ttc)
    vehicles = {c: 0 for c in RISK_CLASSES}
    attn = {}           # (class, distracted?) -> [vehicles, ttc events, drac events]
    for _, runs, _ in groups:
        for _, o, d in runs:
            vt = {}
            for _, el in ET.iterparse(os.path.join(d, "tripinfo.xml"), events=("end",)):
                if el.tag == "tripinfo":
                    vt[el.get("id")] = el.get("vType")
                    c = driver_class(el.get("vType"))
                    vehicles[c] = vehicles.get(c, 0) + 1
                    attn.setdefault((c, "distracted" in el.get("vType")), [0, 0, 0])[0] += 1
                el.clear()
            p = os.path.join(d, "ssm.xml.gz")
            if os.path.exists(p):
                for _, el in ET.iterparse(gzip.open(p), events=("end",)):
                    if el.tag != "conflict":
                        continue
                    e, f = vt.get(el.get("ego")), vt.get(el.get("foe"))
                    if e and f:
                        ci, cj = RISK_CLASSES.index(driver_class(e)), RISK_CLASSES.index(driver_class(f))
                        mm = el.find("minTTC")
                        if mm is not None and mm.get("value") not in (None, "NA") and mm.get("type") != "111" \
                                and float(mm.get("value")) < ttc_th:
                            ttc[ci, cj] += 1
                            attn.setdefault((driver_class(e), "distracted" in e), [0, 0, 0])[1] += 1
                        mm = el.find("maxDRAC")
                        if mm is not None and mm.get("value") not in (None, "NA") and mm.get("type") != "111" \
                                and float(mm.get("value")) > 3.0:
                            drac[ci, cj] += 1
                            attn.setdefault((driver_class(e), "distracted" in e), [0, 0, 0])[2] += 1
                    el.clear()
            seen = set()
            for x in collisions(d, _seg_km(d)):
                if x["pair"] in seen:
                    continue
                seen.add(x["pair"])
                col[RISK_CLASSES.index(driver_class(x["collider"])), RISK_CLASSES.index(driver_class(x["victim"]))] += 1
    norm = np.array([max(1, vehicles[c] * ssm_share) for c in RISK_CLASSES])[:, None] / 100
    fig, axes = plt.subplots(2, 2, figsize=(15, 11.5))
    for ax, M, name, cmap in ((axes[0, 0], ttc / norm, f"Near misses: TTC < {ttc_th} s events / 100 veh", "Reds"),
                              (axes[0, 1], drac / norm, "Hard braking needed: DRAC > 3 m/s² events / 100 veh", "Purples"),
                              (axes[1, 0], col, "Collisions (unique vehicle pairs, all runs)", "Blues")):
        im = ax.imshow(M, cmap=cmap)
        for i in range(len(RISK_CLASSES)):
            for j in range(len(RISK_CLASSES)):
                if M[i, j] > 0:
                    ax.text(j, i, f"{M[i, j]:.2g}", ha="center", va="center", fontsize=8,
                            color="white" if M[i, j] > M.max() * 0.6 else "black")
        ax.set_xticks(range(len(RISK_CLASSES)))
        ax.set_xticklabels(RISK_CLASSES, rotation=30, fontsize=8)
        ax.set_yticks(range(len(RISK_CLASSES)))
        ax.set_yticklabels(RISK_CLASSES, fontsize=8)
        ax.set_xlabel("other vehicle (leader / vehicle hit)")
        ax.set_ylabel("driver at risk / colliding driver")
        ax.set_title(name, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.8)
    ax = axes[1, 1]
    names = [c for c in RISK_CLASSES if (c, True) in attn and (c, False) in attn]
    x = np.arange(len(names))
    for i, (flag, name, c) in enumerate(((False, "attentive", "#74a9cf"), (True, "distracted by phone", "#e6550d"))):
        v = [attn[(k, flag)][1] / max(1, attn[(k, flag)][0] * ssm_share) * 100 for k in names]
        ax.bar(x + (i - 0.5) * 0.38, v, width=0.38, color=c, label=name)
        for xi, vi in zip(x, v):
            ax.text(xi + (i - 0.5) * 0.38, vi, f"{vi:.1f}", ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=8)
    ax.set_title(f"Effect of phone distraction: TTC < {ttc_th} s events / 100 veh", loc="left")
    ax.legend(fontsize=8)
    fig.suptitle(f"Who endangers whom? — {sum(len(g[1]) for g in groups)} runs, {sum(vehicles.values())} vehicles; "
                 f"SSM on {ssm_share * 100:.0f}% of vehicles (rows normalised by vehicles of that class){extra}\n"
                 "How to read: row = the driver in danger, column = the vehicle in front of it. Darker = more often.",
                 x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(os.path.join(out, "4_risk_matrix.png"))
    plt.close(fig)


def write_tables(groups, out, measures):
    with open(os.path.join(out, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "n_seeds", "measure", "mean", "std", "min", "max", "max_seed"])
        for label, runs, _ in groups:
            for k in measures:
                v = np.array([o.get(k) if o.get(k) is not None else np.nan for _, o, _ in runs], dtype=float)
                if len(v) and not np.all(np.isnan(v)):
                    j = int(np.nanargmax(v))
                    w.writerow([label.replace("\n", " "), int(np.sum(~np.isnan(v))), k, round(np.nanmean(v), 3),
                                round(np.nanstd(v, ddof=1), 3) if np.sum(~np.isnan(v)) > 1 else 0,
                                round(np.nanmin(v), 3), round(np.nanmax(v), 3), runs[j][0]])
    with open(os.path.join(out, "worst_seeds.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "most_collisions_seed", "collisions_moving", "most_congestion_seed", "congestion_events",
                    "longest_queue_seed", "max_queue_km"])
        for label, runs, _ in groups:
            if not runs:
                continue
            c = max(runs, key=lambda x: (x[1].get("collisions_moving") or 0, x[1].get("congestion_events") or 0))
            s = max(runs, key=lambda x: (x[1].get("congestion_events") or 0, x[1].get("max_queue_km") or 0))
            q = max(runs, key=lambda x: x[1].get("max_queue_km") or 0)
            w.writerow([label.replace("\n", " "), c[0], c[1].get("collisions_moving"), s[0], s[1].get("congestion_events"),
                        q[0], q[1].get("max_queue_km")])


SWEEP_MEASURES = [k for k in MEASURES if k[0] != "throughput_veh_h"] + [
    ("chaos_above_tolerance_share", "Measured: share above limit + 10%"),
    ("chaos_short_headway_share", "Measured: share of headways < 1 s"),
    ("chaos_right_pass_share", "Measured: passing on the right (share)"),
    ("chaos_heavy_left_lane_share", "Measured: heavy vehicles in left lane (share)"),
]
DEMAND_COLOR = {"medium_high": "#2171b5", "high": "#cb181d"}


def sweep_curves(data, out):
    """data: {demand: [(chaos, runs)]}"""
    for fname, meas, head in (("5_chaos_effect.png", SWEEP_MEASURES[:11], "Traffic and safety as the chaos ratio rises"),
                              ("6_measured_chaos.png", SWEEP_MEASURES[11:] + [SWEEP_MEASURES[9], SWEEP_MEASURES[6]],
                               "Input chaos ratio → behaviour measured on the road")):
        n = len(meas)
        nc = 4 if n > 6 else 3
        nr = (n + nc - 1) // nc
        fig, axes = plt.subplots(nr, nc, figsize=(4.3 * nc, 3.3 * nr + 0.8), squeeze=False)
        for ax, (k, name) in zip(axes.flat, meas):
            for dem, lst in data.items():
                x = [c for c, _ in lst]
                v = [np.array([o.get(k) or 0 for _, o, _ in rs], dtype=float) for _, rs in lst]
                ax.errorbar(x, [a.mean() if len(a) else np.nan for a in v],
                            yerr=[a.std(ddof=1) if len(a) > 1 else 0 for a in v], color=DEMAND_COLOR[dem], marker="o",
                            ms=4, capsize=3, lw=1.4, label=f"demand {dem.replace('_', '-')}")
                for xi, a in zip(x, v):
                    ax.scatter([xi] * len(a), a, s=7, color=DEMAND_COLOR[dem], alpha=0.35, lw=0)
            ax.set_title(name, loc="left")
            ax.set_xlabel("chaos ratio (share of aggressive drivers)")
            ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        for ax in list(axes.flat)[n:]:
            ax.axis("off")
        axes.flat[0].legend(fontsize=7)
        fig.suptitle(f"{head} — same main road and sudden braking as 1.7; dot = seed, line = mean ± std",
                     x=0.01, ha="left", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        fig.savefig(os.path.join(out, fname))
        plt.close(fig)


# ------------------------------------------------------------------ Category 2 (accidents)
LANE_COLOR = {"R": "#1b9e77", "M": "#d95f02", "L": "#7570b3", "RM": "#e7298a", "ML": "#66a61e", "none": "#999999"}
LANE_LABEL = {"R": "right lane blocked", "M": "middle lane blocked", "L": "left lane blocked",
              "RM": "right + middle blocked", "ML": "middle + left blocked", "none": "no accident (twin)"}
BASES = ["2.1", "2.2", "2.3", "2.4", "2.5", "2.6"]
TWIN = {"2.1": "2.1_none", "2.2": "2.2_none", "2.3": "2.3_none", "2.4": "2.4_none", "2.5": "2.4_none",
        "2.6": "2.6_none"}
BASE_TEXT = {"2.1": "low demand · calm", "2.2": "medium · calm", "2.3": "medium · aggressive",
             "2.4": "high · mixed", "2.5": "high · mixed,\n2 lanes", "2.6": "medium-high · mixed,\nstaged clearance"}


def category2_load():
    """{base: {variant: [(seed, summary, dir)]}} and twins {code: {seed: summary}}."""
    data = {}
    for p in sorted(glob.glob(os.path.join(common.OUTPUT_DIR, "2.*_*"))):
        code = os.path.basename(p)
        base, var = code.split("_", 1)
        runs = load_runs(code)
        if runs:
            data.setdefault(base, {})[var] = runs
    twins = {c: {s: o for s, o, _ in load_runs(c)} for c in set(TWIN.values())}
    return data, twins


def _extra_delay(o, base, twins, seed, key):
    tw = twins.get(TWIN[base], {}).get(seed)
    if tw is None or o.get(key) is None or tw.get(key) is None:
        return None
    return o[key] - tw[key]


def category2_impact(data, twins, out):
    panels = [
        ("acc_max_queue_km", "Longest queue behind the crash (km)  ↓ better", None),
        ("_extra_delay_acc", "Extra delay in the crash direction vs. same day without crash (veh·h)  ↓", None),
        ("acc_queue_dissipation_min", "Queue gone after clearance (min) — ✗ = still there at the end  ↓", None),
        ("acc_discharge_veh_h", "Flow passing the crash while blocked (veh/h)  ↑", None),
        ("acc_opposite_speed_drop_kmh", "Rubbernecking: speed drop on the OPPOSITE side (km/h)  ↓", None),
        ("_extra_delay_opp", "Extra delay on the opposite side vs. no crash (veh·h)  ↓", None),
        ("acc_late_merge_share", "Late merges: share leaving the blocked lane in the last 50 m  ↓", 100),
        ("acc_near_ttc_events", "Near misses near the crash (TTC<1.5 s, SSM on 20% of vehicles)  ↓", None),
    ]
    fig, axes = plt.subplots(4, 2, figsize=(17, 17))
    for ax, (k, name, scale) in zip(axes.flat, panels):
        x0 = 0
        ticks, tlabels = [], []
        for base in BASES:
            if base not in data:
                continue
            vars_ = [v for v in ("R", "M", "L", "RM", "ML") if v in data[base]]
            for i, var in enumerate(vars_):
                vals = []
                for s, o, _ in data[base][var]:
                    if k == "_extra_delay_acc":
                        v = _extra_delay(o, base, twins, s, "east_total_time_loss_h")
                    elif k == "_extra_delay_opp":
                        v = _extra_delay(o, base, twins, s, "west_total_time_loss_h")
                    else:
                        v = o.get(k)
                    if v is not None:
                        vals.append(v * (scale or 1))
                xi = x0 + i
                if vals:
                    ax.bar(xi, np.mean(vals), color=LANE_COLOR[var], alpha=0.45, width=0.8)
                    ax.scatter(xi + np.linspace(-0.25, 0.25, len(vals)), vals, s=9, color=LANE_COLOR[var],
                               edgecolors="k", lw=0.3, zorder=3)
                    ax.text(xi, np.mean(vals), fmt(np.mean(vals)), ha="center", va="bottom", fontsize=6.5)
                if k == "acc_queue_dissipation_min":
                    nrec = sum(1 for _, o, _ in data[base][var] if o.get("acc_queue_dissipation_min") is None
                               and (o.get("acc_max_upstream_slow_km") or 0) > 0.2)
                    if nrec:
                        ax.text(xi, 0, f"{nrec}✗", ha="center", va="bottom", fontsize=7, color="#a50f15")
            ticks.append(x0 + (len(vars_) - 1) / 2)
            tlabels.append(f"{base}\n{BASE_TEXT[base]}")
            ax.axvline(x0 + len(vars_) - 0.5 + 0.5, color="0.85", lw=0.8)
            x0 += len(vars_) + 1
        ax.set_xticks(ticks)
        ax.set_xticklabels(tlabels, fontsize=7.5)
        ax.set_title(name, loc="left")
        ax.margins(y=0.15)
    handles = [Patch(color=LANE_COLOR[v], label=LANE_LABEL[v]) for v in ("R", "M", "L", "RM", "ML")]
    fig.legend(handles=handles, loc="upper left", ncol=5, fontsize=9, frameon=False, bbox_to_anchor=(0.005, 0.948))
    fig.suptitle("Category 2 — How much does a crash cost? Eastbound crash 5.25 km after Ümitköy, 35 min "
                 "(2.5: 45 min; 2.6: staged clearance)\n"
                 "How to read: one colour per blocked lane; dot = one seed, bar = mean of all seeds. 'Extra delay' "
                 "subtracts the same seed without a crash,\nso it is the crash's own cost. ✗ = queue still there when "
                 "the simulation ended.", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.925))
    fig.savefig(os.path.join(out, "1_crash_impact.png"))
    plt.close(fig)


def _timeline(d):
    p = os.path.join(d, "accident_timeline.csv")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows


def _aligned(runs, field, t_rel):
    """Mean/min/max of a timeline field over seeds, aligned at the crash time."""
    M = []
    for s, o, d in runs:
        tl = _timeline(d)
        if not tl or not o.get("acc_start_s"):
            continue
        tb = o["acc_start_s"]
        m = {round((float(r["sim_time_s"]) - tb) / 10) * 10: (float(r[field]) if r[field] not in ("", "None") else np.nan)
             for r in tl}
        M.append([m.get(t, np.nan) for t in t_rel])
    if not M:
        return None
    M = np.array(M)
    return np.nanmean(M, axis=0), np.nanmin(M, axis=0), np.nanmax(M, axis=0), len(M)


def category2_queues(data, out):
    t_rel = np.arange(-600, 6001, 10)
    fig, axes = plt.subplots(2, 3, figsize=(18, 9), sharex=True)
    for ax, base in zip(axes.flat, BASES):
        if base not in data:
            ax.axis("off")
            continue
        clear = None
        for var in ("R", "M", "L", "RM", "ML"):
            if var not in data[base]:
                continue
            a = _aligned(data[base][var], "upstream_slow_km", t_rel)
            if a is None:
                continue
            mean, lo, hi, n = a
            ax.fill_between(t_rel / 60, lo, hi, color=LANE_COLOR[var], alpha=0.15, lw=0)
            ax.plot(t_rel / 60, mean, color=LANE_COLOR[var], lw=1.8, label=f"{LANE_LABEL[var]} (n={n})")
            o = data[base][var][0][1]
            if o.get("acc_clear_s") and o.get("acc_start_s"):
                clear = (o["acc_clear_s"] - o["acc_start_s"]) / 60
        ax.axvspan(0, clear or 35, color="#fee0d2", lw=0, zorder=0)
        ax.text((clear or 35) / 2, ax.get_ylim()[1] * 0.97, "crash on the road", ha="center", va="top", fontsize=8)
        ax.set_title(f"{base} — {BASE_TEXT[base].replace(chr(10), ' ')}", loc="left")
        ax.set_ylabel("slow road before the crash (km, <30 km/h)")
        ax.axvline(70, color="0.4", ls="--", lw=0.8)
        ax.legend(fontsize=7.5, loc="upper right")
    for ax in axes[-1]:
        ax.set_xlabel("minutes after the crash")
    fig.suptitle("Category 2 — How does the queue grow and dissolve?\nHow to read: line = mean of all seeds, band = "
                 "lowest–highest seed; x = 0 = the lane is blocked; new traffic stops 70 min after it (dashed).\n"
                 "Queue = all road slower than 30 km/h before the crash; after clearance the queue leaves the crash "
                 "as a block and dissolves from its front.",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(os.path.join(out, "2_queue_over_time.png"))
    plt.close(fig)


def category2_which_lane(data, twins, out):
    measures = [("acc_max_queue_km", "longest queue (km)", 1),
                ("_extra_delay_acc", "extra delay, crash direction (veh·h)", 1),
                ("acc_late_merge_share", "late merges (%)", 100),
                ("acc_near_ttc_events", "near misses near the crash", 1)]
    bases = [b for b in ["2.1", "2.2", "2.3", "2.4"] if b in data]
    lanes = ["R", "M", "L"]
    fig, axes = plt.subplots(1, 4, figsize=(18, 4.6))
    for ax, (k, name, sc) in zip(axes, measures):
        M = np.full((len(bases), 3), np.nan)
        for i, b in enumerate(bases):
            for j, ln in enumerate(lanes):
                if ln not in data[b]:
                    continue
                vals = []
                for s, o, _ in data[b][ln]:
                    v = _extra_delay(o, b, twins, s, "east_total_time_loss_h") if k == "_extra_delay_acc" else o.get(k)
                    if v is not None:
                        vals.append(v * sc)
                if vals:
                    M[i, j] = np.mean(vals)
        # colour = value relative to the mean of its row (the scenario), so the lane effect is visible in every
        # scenario although the scenarios differ by orders of magnitude; the text shows the real value
        R = M / np.nanmean(M, axis=1, keepdims=True) * 100
        R[~np.isfinite(R)] = np.nan
        im = ax.imshow(R, cmap="RdBu_r", vmin=0, vmax=200, aspect="auto")
        for i in range(len(bases)):
            for j in range(3):
                if not np.isnan(M[i, j]):
                    ax.text(j, i, fmt(M[i, j]), ha="center", va="center", fontsize=9,
                            color="white" if abs((R[i, j] if R[i, j] == R[i, j] else 100) - 100) > 60 else "black")
        ax.set_xticks(range(3))
        ax.set_xticklabels(["right", "middle", "left"])
        ax.set_xlabel("blocked lane")
        ax.set_yticks(range(len(bases)))
        ax.set_yticklabels([f"{b} {BASE_TEXT[b]}" for b in bases], fontsize=8)
        ax.set_title(name, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.8).set_label("% of the scenario's mean")
    fig.suptitle("Category 2 — Does it matter WHICH lane is blocked? (one-lane crashes, mean over seeds)\n"
                 "How to read: number = real value; colour compares the three lanes WITHIN a scenario (red = worse than "
                 "that scenario's average, blue = better).\nHeavy vehicles keep right and aggressive drivers keep left, "
                 "so the same crash hits different drivers.",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    fig.savefig(os.path.join(out, "3_which_lane.png"))
    plt.close(fig)


def category2_rubbernecking(data, twins, out):
    t_rel = np.arange(-600, 6001, 10)
    fig, axes = plt.subplots(1, 3, figsize=(18, 4.8), gridspec_kw={"width_ratios": [1.5, 1, 1]})
    ax = axes[0]
    cmap = plt.get_cmap("viridis")
    for i, base in enumerate(BASES):
        runs = [r for k, v in data.get(base, {}).items() if k != "none" for r in v]
        a = _aligned(runs, "opposite_scene_speed_kmh", t_rel)
        if a is None:
            continue
        mean = np.convolve(np.nan_to_num(a[0], nan=np.nanmean(a[0])), np.ones(6) / 6, mode="same")
        ax.plot(t_rel / 60, mean, color=cmap(i / 5), lw=1.6, label=f"{base} {BASE_TEXT[base].replace(chr(10), ' ')}")
    ax.axvspan(0, 35, color="#fee0d2", lw=0, zorder=0)
    ax.set_xlabel("minutes after the crash")
    ax.set_ylabel("speed at the scene, opposite side (km/h)")
    ax.set_ylim(0, 100)
    ax.set_xlim(-10, 72)
    ax.axvline(70, color="0.4", ls="--", lw=0.8)
    ax.set_title("Opposite carriageway at the crash location (no lane blocked there), 1 min mean", loc="left")
    ax.legend(fontsize=7, loc="lower left")
    ax = axes[1]
    x = np.arange(len(BASES))
    same, opp, film = [], [], []
    for base in BASES:
        runs = [r for k, v in data.get(base, {}).items() if k != "none" for r in v]
        same.append(np.mean([o.get("acc_rubberneckers_same", 0) for _, o, _ in runs]) if runs else 0)
        opp.append(np.mean([o.get("acc_rubberneckers_opposite", 0) for _, o, _ in runs]) if runs else 0)
        film.append(np.mean([o.get("acc_rubberneckers_filming", 0) for _, o, _ in runs]) if runs else 0)
    ax.bar(x - 0.2, same, width=0.4, color="#fd8d3c", label="crash direction")
    ax.bar(x + 0.2, opp, width=0.4, color="#54278f", label="opposite direction")
    ax.scatter(x, film, marker="*", s=60, color="k", zorder=3, label="of them filming (phone)")
    ax.set_xticks(x)
    ax.set_xticklabels(BASES)
    ax.set_title("How many drivers slowed down to look? (mean per run)", loc="left")
    ax.legend(fontsize=7)
    ax = axes[2]
    vals = []
    for base in BASES:
        v = [_extra_delay(o, base, twins, s, "west_total_time_loss_h") for k, vv in data.get(base, {}).items()
             if k != "none" for s, o, _ in vv]
        vals.append([a for a in v if a is not None])
    ax.boxplot(vals, tick_labels=BASES, showfliers=False)
    for i, v in enumerate(vals):
        ax.scatter(np.full(len(v), i + 1) + np.random.uniform(-0.15, 0.15, len(v)), v, s=7, color="#54278f", alpha=0.6)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_title("Extra delay caused on the OPPOSITE side\n(veh·h, vs. same seed without crash)", loc="left")
    fig.suptitle("Category 2 — Rubbernecking: drivers slow down to look, also on the other carriageway "
                 "(calm 15%, normal 30%, aggressive 50% of drivers look; phone users film)\nLeft: dashed line = new traffic stops.", x=0.01, ha="left",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(os.path.join(out, "4_rubbernecking.png"))
    plt.close(fig)


def category2_merging(data, out):
    order = ["calm", "normal", "aggressive", "motorcycle", "heavy", "heavy-reckless"]
    dist = {c: [] for c in order}
    late = {}
    for base, vv in data.items():
        for var, runs in vv.items():
            if var == "none":
                continue
            for _, o, d in runs:
                p = os.path.join(d, "accident_merges.csv")
                if not os.path.exists(p):
                    continue
                with open(p, encoding="utf-8") as f:
                    for r in csv.DictReader(f):
                        c = r["driver_class"]
                        if c in dist:
                            dist[c].append(float(r["dist_m"]))
                            a = late.setdefault((base, c), [0, 0])
                            a[0] += 1
                            a[1] += float(r["dist_m"]) < 50
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 5), gridspec_kw={"width_ratios": [1, 1.3]})
    have = [c for c in order if dist[c]]
    parts = a1.violinplot([dist[c] for c in have], showmedians=True, widths=0.8)
    for b, c in zip(parts["bodies"], have):
        b.set_facecolor(DRIVER_COLOR[c])
        b.set_alpha(0.6)
    a1.set_xticks(range(1, len(have) + 1))
    a1.set_xticklabels([f"{c}\n(n={len(dist[c])})" for c in have], fontsize=8)
    a1.axhspan(-25, 50, color="#fee0d2", lw=0, zorder=0)
    a1.text(0.6, 25, "last 50 m = diving in", fontsize=8, va="center")
    a1.set_ylabel("distance before the crash when leaving the blocked lane (m)")
    a1.set_title("Where does each driver class leave the blocked lane? (all runs; line = median)", loc="left")
    bases = [b for b in BASES if any((b, c) in late for c in order)]
    w = 0.8 / max(1, len(have))
    for i, c in enumerate(have):
        v = [late[(b, c)][1] / late[(b, c)][0] * 100 if late.get((b, c), [0])[0] else 0 for b in bases]
        a2.bar(np.arange(len(bases)) - 0.4 + w * (i + 0.5), v, width=w, color=DRIVER_COLOR[c], label=c)
    a2.set_xticks(range(len(bases)))
    a2.set_xticklabels([f"{b}\n{BASE_TEXT[b]}" for b in bases], fontsize=8)
    a2.set_ylabel("late merges (% of that class's merges)")
    a2.set_title("Share of 'diving in' in the last 50 m, by scenario and driver class", loc="left")
    a2.legend(fontsize=7, ncol=3)
    fig.suptitle("Category 2 — Where do drivers leave the blocked lane? Model: calm drivers notice the crash ~300 m "
                 "before it, normal ~150 m, aggressive ~40 m.\nIn light traffic this shows; in a standing queue every "
                 "class has to crawl to the front and merge there (zipper), so late merges dominate.",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(os.path.join(out, "5_merging.png"))
    plt.close(fig)


def category2_safety(data, twins, out):
    fig, axes = plt.subplots(1, 3, figsize=(18, 4.8))
    keys = [("acc_near_ttc_events", "Near misses within 1 km before the crash (TTC<1.5 s)"),
            ("acc_near_collisions", "Collision records near the crash (mostly slow rear-end touches)"),
            ("collisions_moving", "Collisions while moving (>7 km/h), whole road")]
    for ax, (k, name) in zip(axes, keys):
        x0, ticks, labels = 0, [], []
        for base in BASES:
            vars_ = [v for v in ("R", "M", "L", "RM", "ML") if v in data.get(base, {})]
            for i, var in enumerate(vars_):
                vals = [o.get(k) or 0 for _, o, _ in data[base][var]]
                ax.bar(x0 + i, np.mean(vals), color=LANE_COLOR[var], alpha=0.6)
                ax.scatter(x0 + i + np.linspace(-0.2, 0.2, len(vals)), vals, s=6, color="k", zorder=3)
            if k == "collisions_moving" and TWIN.get(base) in twins:
                tw = [o.get(k) or 0 for o in twins[TWIN[base]].values()]
                if tw:
                    ax.hlines(np.mean(tw), x0 - 0.4, x0 + len(vars_) - 0.6, color="k", ls="--", lw=1)
            ticks.append(x0 + (len(vars_) - 1) / 2)
            labels.append(base)
            x0 += len(vars_) + 1
        ax.set_xticks(ticks)
        ax.set_xticklabels(labels)
        ax.set_title(name, loc="left")
    axes[2].text(0.01, 0.97, "dashed = same scenario without crash", transform=axes[2].transAxes, fontsize=8, va="top")
    fig.legend(handles=[Patch(color=LANE_COLOR[v], label=LANE_LABEL[v]) for v in ("R", "M", "L", "RM", "ML")],
               loc="upper right", ncol=5, fontsize=8, frameon=False)
    fig.suptitle("Category 2 — Safety around the crash (mean of 10 seeds, dot = seed)", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(os.path.join(out, "6_safety.png"))
    plt.close(fig)


def category2_tables(data, twins, out):
    keys = ["acc_max_queue_km", "acc_mean_queue_km", "acc_queue_growth_kmh", "acc_recovery_time_min",
            "acc_queue_dissipation_min", "acc_max_upstream_slow_km", "acc_discharge_veh_h", "acc_flow_before_veh_h", "acc_discharge_drop_share",
            "acc_opposite_speed_drop_kmh", "acc_opposite_max_queue_km", "acc_rubberneckers_same",
            "acc_rubberneckers_opposite", "acc_rubberneckers_filming", "acc_merges", "acc_late_merge_share",
            "acc_median_merge_dist_m", "acc_near_ttc_events", "acc_near_collisions", "collisions_moving",
            "mean_time_loss_s", "east_total_time_loss_h", "west_total_time_loss_h", "teleports"]
    with open(os.path.join(out, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "n_seeds", "measure", "mean", "std", "min", "max", "n_not_recovered"])
        for base in BASES:
            for var, runs in sorted(data.get(base, {}).items()):
                rows = {k: [o.get(k) for _, o, _ in runs] for k in keys}
                rows["extra_delay_crash_dir_vehh"] = [_extra_delay(o, base, twins, s, "east_total_time_loss_h")
                                                      for s, o, _ in runs] if var != "none" else []
                rows["extra_delay_opposite_vehh"] = [_extra_delay(o, base, twins, s, "west_total_time_loss_h")
                                                     for s, o, _ in runs] if var != "none" else []
                nrec = sum(1 for _, o, _ in runs if o.get("acc_blocked") and not o.get("acc_recovered"))
                for k, vals in rows.items():
                    v = np.array([x for x in vals if x is not None], dtype=float)
                    if len(v):
                        w.writerow([f"{base}_{var}", len(v), k, round(v.mean(), 3),
                                    round(v.std(ddof=1), 3) if len(v) > 1 else 0, round(v.min(), 3), round(v.max(), 3),
                                    nrec])


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["category1", "category2", "sweep"])
    ap.add_argument("scenarios", nargs="*")
    a = ap.parse_args()
    defaults = common.read_json(os.path.join(common.SCENARIO_DIR, "defaults.json"))
    meas, tm = defaults["measurement"], defaults["time"]
    colors = plt.get_cmap("tab10").colors
    if a.mode == "category2":
        out = os.path.join(common.FIGURE_DIR, "category2")
        os.makedirs(out, exist_ok=True)
        data, twins = category2_load()
        if not data:
            raise SystemExit("No Category 2 runs found.")
        for fn in (category2_impact, category2_which_lane, category2_rubbernecking, category2_safety, category2_tables):
            fn(data, twins, out)
        category2_queues(data, out)
        category2_merging(data, out)
        print(f"  Category 2 analysis: {os.path.relpath(out, common.ROOT)}/ ({len(os.listdir(out))} files)")
        return
    if a.mode == "category1":
        out = os.path.join(common.FIGURE_DIR, "category1")
        groups = []
        for i, s in enumerate(a.scenarios or ["1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7"]):
            rs = load_runs(s)
            if rs:
                groups.append((group_label(s, rs[0][2]), rs, colors[i % 10]))
        extra = " — Category 1: main road, normal traffic (v2 vehicle mix)"
    else:
        out = os.path.join(common.FIGURE_DIR, "chaos_sweep")
        data, groups = {}, []
        for dem in DEMAND_COLOR:
            for p in sorted(glob.glob(os.path.join(common.OUTPUT_DIR, "sweep", f"c???_{dem}"))):
                c = int(os.path.basename(p)[1:4]) / 100
                rs = load_runs(f"sweep/{os.path.basename(p)}")
                if rs:
                    data.setdefault(dem, []).append((c, rs))
                    short = "MH" if dem == "medium_high" else "H"
                    groups.append((f"{short} c{c:.1f}", rs, plt.get_cmap("Reds" if short == "H" else "Blues")(0.3 + 0.7 * c)))
        extra = " — chaos sweep (MH = medium-high, H = high demand; c = chaos ratio; with sudden braking)"
    if not groups:
        raise SystemExit("No runs found.")
    os.makedirs(out, exist_ok=True)
    seed_distribution(groups, out, extra)
    where_it_builds_up(groups, out, extra, tm)
    how_it_builds_up(groups, out, extra)
    risk_matrix(groups, out, extra, meas["ssm_share"], meas["ttc_threshold_s"])
    write_tables(groups, out, [k for k, _ in MEASURES] + [k for k, _ in SWEEP_MEASURES[11:]])
    if a.mode == "sweep":
        sweep_curves(data, out)
    print(f"  multi-seed analysis: {os.path.relpath(out, common.ROOT)}/ ({len(os.listdir(out))} files)")


if __name__ == "__main__":
    main()
