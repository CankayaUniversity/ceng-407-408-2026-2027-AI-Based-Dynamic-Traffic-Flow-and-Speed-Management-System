"""
FIGURES — result figures of one run (system Python: matplotlib + numpy).

    ./run.sh plots 2.4_M [--controller uncontrolled] [--seed 1]

Files: figures/<scenario>/<run name>/
    1_time_space.png        Time–space speed diagram (100 m cells). Stop-and-go waves are red bands that slope
                            BACK towards the start of the road. Sudden braking / crash / clearance are marked.
    2_fundamental_diagram.png  Flow–density and speed–density (segment measurements, one point per 10 s).
    3_segment_speeds.png    Speed of every segment over time (per direction).
    4_travel_times.png      Travel time distribution and mean travel time by departure time.
    5_speed_limits.png      (controlled runs) applied speed limits over time.
    6_vehicle_classes.png   Lane use, speed and time headway per vehicle class (fcd.xml.gz).
    7_lane_time_space.png   One time–space diagram per lane (right / middle / left).
    8_lane_changes.png      Where lane changes happen (by reason) and how often per driver class.
    9_sudden_braking_effect.png  (runs with sudden braking) event-aligned mean: how far back and how long the
                            speed drop behind a braking vehicle spreads.
    10_trajectories.png     (runs with --trajectories) vehicle trajectories around the largest congestion or the
                            crash: by speed (top) and by driver class (bottom).
    11_accident.png         (accident runs) the crash in four panels: queue in space and time, queue length and
                            speeds before / during / after, the rubbernecking effect on the opposite carriageway,
                            where drivers left the blocked lane.
    summary.txt             readable run_summary.json.
"""
import argparse
import csv
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import common  # noqa: E402

DIRECTION_NAME = common.DIRECTION_NAME
DEMAND_NAME = {"low": "low", "medium": "medium", "medium_high": "medium-high", "high": "high"}
CLASS_NAME = {"car": "car", "van": "van", "taxi": "taxi", "shuttle": "shuttle", "dolmus": "dolmuş", "moto": "motorcycle",
              "courier": "courier", "bus": "bus", "artbus": "artic. bus", "truck": "truck", "semi": "semi-trailer"}
CLASS_COLOR = {"car": "#4292c6", "van": "#9ecae1", "taxi": "#f2c80f", "shuttle": "#bcbd22", "dolmus": "#17becf",
               "moto": "#fd8d3c", "courier": "#d62728", "bus": "#41ab5d", "artbus": "#006d2c", "truck": "#737373",
               "semi": "#807dba"}
WAVE_NAME = {"backward_wave": "backward wave", "growing_queue": "growing queue", "stationary": "stationary"}
LANE_NAME = {0: "right lane", 1: "middle lane", 2: "left lane"}
# red (standstill) -> yellow -> green (free flow): the usual traffic-map colours
SPEED_CMAP = LinearSegmentedColormap.from_list("speed", ["#7f0000", "#d7301f", "#fc8d59", "#fee08b",
                                                         "#d9ef8b", "#66bd63", "#1a9850"])
DRIVER_COLOR = {"calm": "#9e9e9e", "normal": "#3182bd", "aggressive": "#e31a1c", "motorcycle": "#fd8d3c",
                "heavy": "#6a51a3", "heavy-reckless": "#c51b8a"}
PHASE_COLOR = {"before": "#e5f5e0", "blocked": "#fee0d2", "partly open": "#fdd0a2", "after": "#deebf7"}
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "font.size": 9, "axes.titlesize": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _f(x):
    return float(x) if x not in ("", "None", None) else np.nan


def driver_class(vtype):
    p = (vtype or "").split("_")
    if p[0] in ("moto", "courier"):
        return "motorcycle"
    if p[0] in ("bus", "artbus", "truck", "semi"):
        return "heavy-reckless" if "reckless" in p else "heavy"
    return p[1] if len(p) > 1 and p[1] in ("calm", "normal", "aggressive") else "normal"


def drivers_text(d):
    if isinstance(d, str):
        return d
    return ", ".join(f"{k} {v * 100:.0f}%" for k, v in d.items())


def short_label(sc):
    """Two-line label used on x axes, e.g. '2.4 M' / 'high · mixed'."""
    dem = sc["demand"]["east"]
    dem = DEMAND_NAME.get(dem, str(dem)) if isinstance(dem, str) else "custom"
    return f"{sc['code']}\n{dem} · {drivers_text(sc['drivers'])}"


def run_paths(scenario, controller, seed, compliance):
    name = common.run_dir_name(controller, compliance, seed)
    return os.path.join(common.OUTPUT_DIR, scenario, name), os.path.join(common.FIGURE_DIR, scenario, name), name


def title(m):
    sc = m["scenario"]
    run = sc["_run"]
    unc = run["controller"] == "uncontrolled"
    ctrl = "uncontrolled (fixed limit)" if unc else f"{run['controller']}, compliance {run['compliance'] * 100:.0f}%"
    dem = sc["demand"]
    dem = DEMAND_NAME.get(dem["east"], dem["east"]) if isinstance(dem["east"], str) and dem["east"] == dem["west"] else str(dem)
    return (f"Scenario {sc['code']} — {sc['name']}\n"
            f"control: {ctrl} · seed {run['seed']} · demand: {dem} · drivers: {drivers_text(sc['drivers'])}")


def seg_start_km(rdir):
    km = {}
    for c in json.load(open(os.path.join(rdir, "cells.json"), encoding="utf-8")):
        km[c["segment_id"]] = min(km.get(c["segment_id"], 1e9), c["start_km"])
    return km


def collisions(rdir, seg_km):
    path = os.path.join(rdir, "collisions.xml")
    out = []
    if os.path.exists(path):
        for _, el in ET.iterparse(path, events=("end",)):
            if el.tag == "collision":
                seg = el.get("lane").rsplit("_", 1)[0]
                if seg in seg_km:
                    out.append({"t": float(el.get("time")), "direction": seg.split("_")[0],
                                "km": seg_km[seg] + float(el.get("pos")) / 1000,
                                "collider": el.get("colliderType"), "victim": el.get("victimType"),
                                "moving": max(float(el.get("colliderSpeed", 0)), float(el.get("victimSpeed", 0))) > 2})
            el.clear()
    return out


def sudden_brakings(rdir, seg_km):
    path = os.path.join(rdir, "events.csv")
    if not os.path.exists(path):
        return []
    return [{"t": float(r["sim_time_s"]), "direction": r["segment_id"].split("_")[0],
             "km": seg_km[r["segment_id"]] + 0.25}
            for r in read_csv(path) if r["event_type"] == "sudden_braking" and r["segment_id"] in seg_km]


def accident_of(m):
    acc = [e for e in m["scenario"].get("events", []) if e["type"] == "accident"]
    return acc[0] if acc else None


def accident_times(rdir):
    ev = read_csv(os.path.join(rdir, "events.csv")) if os.path.exists(os.path.join(rdir, "events.csv")) else []
    g = lambda k: [float(e["sim_time_s"]) for e in ev if e["event_type"] == k]  # noqa: E731
    blocked, reopened, cleared = g("lane_blocked"), g("lane_reopened"), g("accident_cleared")
    planned = [e for e in ev if e["event_type"] == "accident_planned"]
    opp = float(planned[0]["description"].rsplit("opposite km", 1)[1]) if planned else None
    return {"block": min(blocked) if blocked else None, "reopen": sorted(set(reopened)),
            "clear": max(cleared) if cleared else None, "opp_km": opp}


def mark_accident(ax, m, rdir, direction, in_minutes=True):
    acc = accident_of(m)
    if not acc:
        return
    at = accident_times(rdir)
    if at["block"] is None:
        return
    k = 60 if in_minutes else 1
    km = acc["km"] if direction == acc["direction"] else at["opp_km"]
    if km is None:
        return
    t_end = (at["clear"] or at["block"] + 1800) / k
    style = dict(color="#08306b", lw=1.6) if direction == acc["direction"] else dict(color="#08306b", lw=1.2, ls=":")
    ax.plot([at["block"] / k, t_end], [km, km], **style, zorder=6)
    ax.scatter([at["block"] / k], [km], marker="X", s=80, c="#08306b", edgecolors="white", zorder=7)
    ax.text(at["block"] / k, km + 0.12, " crash" if direction == acc["direction"] else " crash seen across the median",
            fontsize=7.5, color="#08306b", va="bottom", zorder=7,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none", alpha=0.7))


# ------------------------------------------------------------------ 1) time–space
def time_space(rdir, m, out):
    sc = m["scenario"]
    cells = json.load(open(os.path.join(rdir, "cells.json"), encoding="utf-8"))
    rows = read_csv(os.path.join(rdir, "cell_metrics.csv"))
    waves = read_csv(os.path.join(rdir, "waves.csv"))
    warmup = sc["time"]["warmup_s"]
    t_end = warmup + sc["time"]["measure_s"]
    dirs = [y for y in common.DIRECTIONS if any(c["direction"] == y for c in cells)]
    seg_km = seg_start_km(rdir)
    brakes = sudden_brakings(rdir, seg_km)

    fig, axes = plt.subplots(len(dirs), 1, figsize=(12, 4.2 * len(dirs)), squeeze=False)
    times = sorted({float(r["sim_time_s"]) for r in rows})
    ti = {t: i for i, t in enumerate(times)}
    for ax, y in zip(axes[:, 0], dirs):
        cs = sorted((c for c in cells if c["direction"] == y), key=lambda c: c["start_km"])
        idx = {c["cell_id"]: j for j, c in enumerate(cs)}
        g = np.full((len(cs), len(times)), np.nan)
        for r in rows:
            if r["cell_id"] in idx:
                g[idx[r["cell_id"]], ti[float(r["sim_time_s"])]] = _f(r["mean_speed_kmh"])
        km = [c["start_km"] for c in cs] + [cs[-1]["start_km"] + cs[-1]["length_m"] / 1000]
        tt = [(times[0] - (times[1] - times[0])) / 60] + [t / 60 for t in times]
        im = ax.pcolormesh(tt, km, np.ma.masked_invalid(g), cmap=SPEED_CMAP, vmin=0, vmax=90, shading="flat",
                           rasterized=True)
        ax.axvspan(tt[0], warmup / 60, color="white", alpha=0.55, lw=0)
        for x, txt in ((warmup / 60, " measurement starts"), (t_end / 60, " demand ends")):
            ax.axvline(x, color="0.3", lw=0.8, ls="--")
            ax.text(x, km[0] + 0.1, txt, va="bottom", fontsize=8, color="0.25",
                    bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none", alpha=0.8))
        b = [(f["t"] / 60, f["km"]) for f in brakes if f["direction"] == y]
        if b:
            ax.scatter(*zip(*b), marker="v", s=22, facecolor="black", edgecolor="white", lw=0.5, zorder=5,
                       label=f"sudden braking ({len(b)})")
            ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
        mark_accident(ax, m, rdir, y)
        n_w = sum(1 for w in waves if w["direction"] == y and w["kind"] == "backward_wave")
        n_e = sum(1 for w in waves if w["direction"] == y)
        ax.set_title(f"{DIRECTION_NAME[y]} — congestion events: {n_e}, backward waves: {n_w}", loc="left")
        ax.set_ylabel("position along the road (km)\n↑ direction of travel")
        ax.set_xlim(tt[0], tt[-1])
    axes[-1, 0].set_xlabel("simulation time (min)")
    fig.colorbar(im, ax=axes[:, 0], shrink=0.8, pad=0.01).set_label("mean speed (km/h)")
    fig.suptitle(title(m) + "\nHow to read: each pixel = 100 m × 10 s; red = slow. A queue behind a blockage grows "
                 "DOWNWARDS (upstream) from the crash line.", x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(out, "1_time_space.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 2) fundamental diagram
def fundamental(rdir, m, out):
    sc = m["scenario"]
    t0, t1 = sc["time"]["warmup_s"], sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    rows = [r for r in read_csv(os.path.join(rdir, "segment_metrics.csv")) if t0 < float(r["sim_time_s"]) <= t1]
    k = np.array([_f(r["density_veh_km_lane"]) for r in rows])
    q = np.array([_f(r["flow_veh_h"]) for r in rows]) / sc["network"]["lanes"]
    v = np.array([_f(r["mean_speed_kmh"]) for r in rows])
    ok = ~np.isnan(v)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    s1 = a1.scatter(k[ok], q[ok], c=v[ok], cmap=SPEED_CMAP, vmin=0, vmax=90, s=5, alpha=0.5, lw=0)
    a1.set_xlabel("density (veh/km/lane)")
    a1.set_ylabel("flow (veh/h/lane)")
    a1.set_title("Flow – density (each point: 1 segment × 10 s)", loc="left")
    a2.scatter(k[ok], v[ok], c=v[ok], cmap=SPEED_CMAP, vmin=0, vmax=90, s=5, alpha=0.5, lw=0)
    a2.set_xlabel("density (veh/km/lane)")
    a2.set_ylabel("speed (km/h)")
    a2.set_title("Speed – density", loc="left")
    lim = sc["network"]["legal_limit_kmh"]
    a2.axhline(lim, color="0.4", lw=0.8, ls="--")
    a2.text(a2.get_xlim()[1], lim, "legal limit ", ha="right", va="bottom", fontsize=8)
    fig.colorbar(s1, ax=[a1, a2], shrink=0.85, pad=0.01).set_label("speed (km/h)")
    fig.suptitle(title(m) + "\nHow to read: the left branch (green) is free flow, the right branch (red) congestion; "
                 "the top of the curve is the capacity.", x=0.01, ha="left", fontsize=10, y=1.12)
    fig.savefig(os.path.join(out, "2_fundamental_diagram.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 3) segment speeds
def segment_speeds(rdir, m, out):
    sc = m["scenario"]
    warmup = sc["time"]["warmup_s"]
    rows = read_csv(os.path.join(rdir, "segment_metrics.csv"))
    dirs = [y for y in common.DIRECTIONS if any(r["direction"] == y for r in rows)]
    fig, axes = plt.subplots(len(dirs), 1, figsize=(12, 3.3 * len(dirs)), squeeze=False, sharex=True)
    for ax, y in zip(axes[:, 0], dirs):
        segs = sorted({r["segment_id"] for r in rows if r["direction"] == y})
        col = plt.cm.viridis(np.linspace(0, 0.95, len(segs)))
        for c, s in zip(col, segs):
            rr = [r for r in rows if r["segment_id"] == s]
            t = np.array([float(r["sim_time_s"]) for r in rr]) / 60
            v = np.array([_f(r["mean_speed_kmh"]) for r in rr])
            if np.all(np.isnan(v)):
                continue
            if len(v) > 6:          # 1-minute moving average: 10 s values are noisy
                v = np.convolve(np.nan_to_num(v, nan=np.nanmean(v)), np.ones(6) / 6, mode="same")
            ax.plot(t, v, color=c, lw=0.8, alpha=0.85)
        ax.axvline(warmup / 60, color="0.3", lw=0.8, ls="--")
        acc = accident_of(m)
        if acc:
            at = accident_times(rdir)
            if at["block"]:
                ax.axvspan(at["block"] / 60, (at["clear"] or at["block"]) / 60, color=PHASE_COLOR["blocked"], lw=0,
                           zorder=0, label="crash on the road")
                ax.legend(fontsize=7, loc="lower left")
        ax.set_ylim(0, 100)
        ax.set_ylabel("segment speed (km/h)")
        ax.set_title(f"{DIRECTION_NAME[y]} — one line per 500 m segment (dark = start of road, light = end), "
                     "1 min average", loc="left")
    axes[-1, 0].set_xlabel("simulation time (min)")
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(out, "3_segment_speeds.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 4) travel times
def travel_times(rdir, m, out):
    sc = m["scenario"]
    t0, t1 = sc["time"]["warmup_s"], sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    data = {}
    for _, el in ET.iterparse(os.path.join(rdir, "tripinfo.xml"), events=("end",)):
        if el.tag == "tripinfo" and float(el.get("arrival")) > 0:
            data.setdefault(el.get("id").split("_")[0], []).append((float(el.get("depart")),
                                                                    float(el.get("duration")) / 60))
        el.clear()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.8))
    for y, col in (("east", "#2b6cb0"), ("west", "#c05621")):
        if y not in data:
            continue
        d = np.array(data[y])
        w = d[(d[:, 0] >= t0) & (d[:, 0] <= t1)]
        a1.hist(w[:, 1], bins=40, alpha=0.55, color=col, label=f"{DIRECTION_NAME[y]} (mean {w[:, 1].mean():.1f} min)")
        bins = np.arange(0, d[:, 0].max() + 60, 60)
        mid, mean = [], []
        for a, b in zip(bins, bins[1:]):
            s = d[(d[:, 0] >= a) & (d[:, 0] < b), 1]
            if len(s):
                mid.append((a + b) / 120)
                mean.append(s.mean())
        a2.plot(mid, mean, color=col, lw=1.4, label=DIRECTION_NAME[y])
    a1.set_xlabel("travel time (min)")
    a1.set_ylabel("vehicles")
    a1.set_title("Travel time distribution (measurement window)", loc="left")
    a1.legend(fontsize=8)
    a2.axvspan(0, t0 / 60, color="0.9", lw=0)
    acc = accident_of(m)
    if acc:
        at = accident_times(rdir)
        if at["block"]:
            a2.axvspan(at["block"] / 60, (at["clear"] or at["block"]) / 60, color=PHASE_COLOR["blocked"], lw=0, zorder=0)
            a2.text(at["block"] / 60, a2.get_ylim()[1] * 0.02, " crash", fontsize=8, va="bottom")
    a2.set_xlabel("departure time (min)")
    a2.set_ylabel("mean travel time (min)")
    a2.set_title("Travel time by departure time (1 min bins)", loc="left")
    a2.set_ylim(bottom=0)
    a2.legend(fontsize=8)
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10, y=1.1)
    fig.savefig(os.path.join(out, "4_travel_times.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 5) limits
def limits(rdir, m, out):
    rows = read_csv(os.path.join(rdir, "control_log.csv"))
    if not rows or all(r["status"] == "no_control" for r in rows):
        return
    start = seg_start_km(rdir)
    dirs = [y for y in common.DIRECTIONS if any(r["segment_id"].startswith(y) for r in rows)]
    fig, axes = plt.subplots(len(dirs), 1, figsize=(12, 3.6 * len(dirs)), squeeze=False)
    for ax, y in zip(axes[:, 0], dirs):
        segs = sorted({r["segment_id"] for r in rows if r["segment_id"].startswith(y)}, key=start.get)
        times = sorted({float(r["sim_time_s"]) for r in rows})
        g = np.full((len(segs), len(times)), np.nan)
        si, ti = {s: i for i, s in enumerate(segs)}, {t: i for i, t in enumerate(times)}
        for r in rows:
            if r["segment_id"] in si:
                g[si[r["segment_id"]], ti[float(r["sim_time_s"])]] = float(r["safe_limit_kmh"])
        km = [start[s] for s in segs] + [start[segs[-1]] + 0.5]
        per = times[1] - times[0] if len(times) > 1 else 60
        tt = [t / 60 for t in times] + [(times[-1] + per) / 60]
        im = ax.pcolormesh(tt, km, g, cmap=SPEED_CMAP, vmin=0, vmax=90, shading="flat")
        ax.set_ylabel("position (km)")
        ax.set_title(f"{DIRECTION_NAME[y]} — applied speed limits (after the safety filter)", loc="left")
    axes[-1, 0].set_xlabel("simulation time (min)")
    fig.colorbar(im, ax=axes[:, 0], shrink=0.8, pad=0.01).set_label("limit (km/h)")
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(out, "5_speed_limits.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 6) vehicle classes / lane use
def vehicle_classes(rdir, m, out):
    path = os.path.join(rdir, "fcd.xml.gz")
    if not os.path.exists(path):
        return
    sc = m["scenario"]
    t0, t1 = sc["time"]["warmup_s"], sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    nl = sc["network"]["lanes"]
    lanes = {c: np.zeros(nl) for c in CLASS_NAME}
    speed = {c: [] for c in CLASS_NAME}
    headway = {c: [] for c in CLASS_NAME}
    t = -1
    for ev, el in ET.iterparse(gzip.open(path), events=("start", "end")):
        if ev == "start":
            if el.tag == "timestep":
                t = float(el.get("time"))
            continue
        if el.tag == "vehicle":
            c = el.get("type").split("_")[0].split("@")[0]
            if t0 <= t <= t1 and c in lanes:
                v = float(el.get("speed"))
                lanes[c][int(el.get("lane").rsplit("_", 1)[1])] += 1
                speed[c].append(v * 3.6)
                g = el.get("leaderGap")
                if v > 5 and g not in (None, "", "None") and float(g) >= 0:
                    headway[c].append(min(float(g) / v, 6.0))
        el.clear()
    have = [c for c in CLASS_NAME if lanes[c].sum() > 0]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(17, 4.4), gridspec_kw={"width_ratios": [1.3, 1.3, 1]})
    bottom = np.zeros(len(have))
    names = [LANE_NAME.get(i, f"lane {i}") for i in range(nl)]
    shades = ["#c6dbef", "#6baed6", "#08519c"] if nl == 3 else [None] * nl
    labels = [CLASS_NAME[c] for c in have]
    for i in range(nl):
        share = np.array([lanes[c][i] / lanes[c].sum() for c in have])
        a1.bar(labels, share, bottom=bottom, color=shades[i], label=names[i], edgecolor="white")
        for j, (p, b) in enumerate(zip(share, bottom)):
            if p > 0.08:
                a1.text(j, b + p / 2, f"{p * 100:.0f}%", ha="center", va="center", fontsize=7,
                        color="white" if i == nl - 1 else "black")
        bottom += share
    a1.set_title("Lane use by vehicle class (heavy vehicles should keep right)", loc="left")
    a1.set_ylabel("share of samples")
    a1.tick_params(axis="x", rotation=35, labelsize=8)
    a1.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1, 1.16), ncol=3, frameon=False)
    a2.boxplot([speed[c] for c in have], tick_labels=labels, showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#eef3f8"))
    lim = sc["network"]["legal_limit_kmh"]
    a2.axhline(lim, color="#2b6cb0", lw=1, ls="--", label=f"legal limit {lim}")
    a2.axhline(lim * 1.1, color="#d7301f", lw=1, ls="--", label=f"limit + 10% ({lim * 1.1:.0f}, fine threshold)")
    a2.set_title("Speed distribution (km/h; box = middle 50%)", loc="left")
    a2.tick_params(axis="x", rotation=35, labelsize=8)
    a2.legend(fontsize=7, loc="lower left")
    bins = np.linspace(0, 6, 31)
    for c in have:
        if headway[c] and c in ("car", "van", "taxi", "moto", "courier", "truck", "bus"):
            a3.hist(headway[c], bins=bins, density=True, histtype="step", lw=1.5, color=CLASS_COLOR[c],
                    label=CLASS_NAME[c])
    a3.axvline(1.0, color="#d7301f", lw=1, ls="--", label="1 s")
    a3.set_title("Time headway to the leader (s, clipped at 6)", loc="left")
    a3.set_xlabel("time headway (s)")
    a3.legend(fontsize=7)
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10, y=1.1)
    fig.savefig(os.path.join(out, "6_vehicle_classes.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 7) per-lane time–space
def lane_time_space(rdir, m, out):
    path = os.path.join(rdir, "cell.xml.gz")
    if not os.path.exists(path):
        return
    sc = m["scenario"]
    t0, t1 = sc["time"]["warmup_s"], sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    cells = json.load(open(os.path.join(rdir, "cells.json"), encoding="utf-8"))
    ck = {c["cell_id"]: c for c in cells}
    nl = sc["network"]["lanes"]
    data = {}
    for _, el in ET.iterparse(gzip.open(path), events=("end",)):
        if el.tag == "interval":
            cid, ln = el.get("id").rsplit("_", 1)
            t = float(el.get("end"))
            v = float(el.get("meanSpeed", -1))
            if t0 < t <= t1 and float(el.get("sampledSeconds", 0)) > 0 and v >= 0:
                data[(ck[cid]["direction"], int(ln), cid, t)] = v * 3.6
        el.clear()
    times = sorted({k[3] for k in data})
    if not times:
        return
    ti = {t: i for i, t in enumerate(times)}
    seg_km = seg_start_km(rdir)
    brakes = sudden_brakings(rdir, seg_km)
    col = collisions(rdir, seg_km)
    fig, axes = plt.subplots(nl, 2, figsize=(15, 2.9 * nl), sharex=True, squeeze=False)
    for c, y in enumerate(common.DIRECTIONS):
        cs = sorted((x for x in cells if x["direction"] == y), key=lambda x: x["start_km"])
        ci = {x["cell_id"]: j for j, x in enumerate(cs)}
        km = [x["start_km"] for x in cs] + [cs[-1]["start_km"] + cs[-1]["length_m"] / 1000]
        tt = [t0 / 60] + [t / 60 for t in times]
        for ln in range(nl):
            ax = axes[nl - 1 - ln, c]          # left lane on top
            g = np.full((len(cs), len(times)), np.nan)
            for (yy, l, cid, t), v in data.items():
                if yy == y and l == ln:
                    g[ci[cid], ti[t]] = v
            im = ax.pcolormesh(tt, km, g, cmap=SPEED_CMAP, vmin=0, vmax=100, shading="flat", rasterized=True)
            ax.scatter([f["t"] / 60 for f in brakes if f["direction"] == y],
                       [f["km"] for f in brakes if f["direction"] == y], marker="v", s=10, c="k", lw=0)
            mv = [x for x in col if x["direction"] == y and x["moving"]]
            ax.scatter([x["t"] / 60 for x in mv], [x["km"] for x in mv], marker="X", s=40, c="#00e5ff",
                       edgecolors="k", lw=0.5)
            mark_accident(ax, m, rdir, y)
            ax.set_title(f"{DIRECTION_NAME[y]} — {LANE_NAME.get(ln, f'lane {ln}')}", loc="left", fontsize=9)
            if c == 0:
                ax.set_ylabel("position (km)")
    for ax in axes[-1]:
        ax.set_xlabel("simulation time (min)")
    fig.colorbar(im, ax=axes, shrink=0.6, pad=0.01).set_label("lane speed (km/h)")
    fig.suptitle(title(m) + "\nper-lane time–space speed · ▼ sudden braking · ✕ collision while moving",
                 x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(out, "7_lane_time_space.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 8) lane changes
LC_COLOR = {"left, for speed (overtaking)": "#3182bd", "right, for speed (passing on the right)": "#e31a1c",
            "right, keep-right rule": "#74c476", "strategic (e.g. leaving a blocked lane)": "#fdae6b",
            "other (cooperative)": "#bdbdbd"}


def _lc_reason(el):
    r, d = el.get("reason") or "", el.get("dir")
    if "speedGain" in r:
        return "left, for speed (overtaking)" if d == "1" else "right, for speed (passing on the right)"
    if "keepRight" in r:
        return "right, keep-right rule"
    if "strategic" in r:
        return "strategic (e.g. leaving a blocked lane)"
    return "other (cooperative)"


def lane_changes(rdir, m, out):
    path = os.path.join(rdir, "lanechanges.xml.gz")
    if not os.path.exists(path):
        return
    sc = m["scenario"]
    t0, t1 = sc["time"]["warmup_s"], sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    seg_km = seg_start_km(rdir)
    bin_km = 0.25
    count, by_class = {}, {}
    for _, el in ET.iterparse(gzip.open(path), events=("end",)):
        if el.tag == "change" and el.get("reason") != "sublane" and t0 <= float(el.get("time")) <= t1:
            seg = el.get("from").rsplit("_", 1)[0]
            if seg in seg_km:
                y = seg.split("_")[0]
                b = int((seg_km[seg] + float(el.get("pos")) / 1000) / bin_km)
                n = _lc_reason(el)
                count[(y, b, n)] = count.get((y, b, n), 0) + 1
                k = (driver_class(el.get("type")), n)
                by_class[k] = by_class.get(k, 0) + 1
        el.clear()
    veh_km = {}
    for _, el in ET.iterparse(os.path.join(rdir, "tripinfo.xml"), events=("end",)):
        if el.tag == "tripinfo" and t0 <= float(el.get("depart")) <= t1:
            c = driver_class(el.get("vType"))
            veh_km[c] = veh_km.get(c, 0) + float(el.get("routeLength")) / 1000
        el.clear()
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.2), gridspec_kw={"width_ratios": [1.3, 1.3, 1]})
    hours = sc["time"]["measure_s"] / 3600
    acc = accident_of(m)
    for ax, y in zip(axes[:2], common.DIRECTIONS):
        bmax = max([b for (yy, b, _) in count if yy == y], default=0) + 1
        x = np.arange(bmax) * bin_km
        bottom = np.zeros(bmax)
        for n, col in LC_COLOR.items():
            v = np.array([count.get((y, b, n), 0) for b in range(bmax)]) / hours
            ax.bar(x, v, width=bin_km, bottom=bottom, align="edge", color=col, label=n, lw=0)
            bottom += v
        if acc and acc["direction"] == y:
            ax.axvline(acc["km"], color="#08306b", lw=1.2, ls="--")
            ax.text(acc["km"], ax.get_ylim()[1], " crash", fontsize=8, va="top", color="#08306b")
        ax.set_title(f"{DIRECTION_NAME[y]}\nlane changes per hour ({bin_km * 1000:.0f} m bins)", loc="left", fontsize=9)
        ax.set_xlabel("position (km, direction of travel)")
        ax.legend(fontsize=7, loc="upper left")
    ax = axes[2]
    classes = [c for c in DRIVER_COLOR if veh_km.get(c, 0) > 0]
    bottom = np.zeros(len(classes))
    for n, col in LC_COLOR.items():
        v = np.array([by_class.get((c, n), 0) / veh_km[c] * 100 for c in classes])
        ax.bar(classes, v, bottom=bottom, color=col, lw=0)
        bottom += v
    for i, a in enumerate(bottom):
        ax.text(i, a, f"{a:.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_title("Lane changes per 100 veh·km\nby driver class", loc="left", fontsize=9)
    ax.tick_params(axis="x", labelsize=8, rotation=20)
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10, y=1.08)
    fig.savefig(os.path.join(out, "8_lane_changes.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 9) sudden braking effect (event-aligned)
def braking_effect(rdir, m, out):
    seg_km = seg_start_km(rdir)
    brakes = sudden_brakings(rdir, seg_km)
    if not brakes:
        return
    table = {}
    for r in read_csv(os.path.join(rdir, "cell_metrics.csv")):
        v = _f(r["mean_speed_kmh"])
        table[(r["direction"], round(float(r["start_km"]), 1), float(r["sim_time_s"]))] = 90.0 if np.isnan(v) else v
    dkm = np.round(np.arange(-3.0, 0.81, 0.1), 1)       # position relative to the event (negative = behind)
    dt = np.arange(-30, 301, 10)
    tot = np.zeros((len(dkm), len(dt)))
    cnt = np.zeros_like(tot)
    for f in brakes:
        t_ref = 10 * round(f["t"] / 10)
        k0 = round(f["km"] - 0.25, 1)
        for i, a in enumerate(dkm):
            for j, b in enumerate(dt):
                v = table.get((f["direction"], round(k0 + a, 1), t_ref + b))
                if v is not None:
                    tot[i, j] += v
                    cnt[i, j] += 1
    mean = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.4), gridspec_kw={"width_ratios": [1.4, 1]})
    im = a1.pcolormesh(np.append(dt, dt[-1] + 10) / 60, np.append(dkm, dkm[-1] + 0.1), mean, cmap=SPEED_CMAP,
                       vmin=40, vmax=90, shading="flat")
    a1.axhline(0, color="k", lw=0.6, ls=":")
    a1.axvline(0, color="k", lw=0.6, ls=":")
    a1.set_xlabel("time after sudden braking (min)")
    a1.set_ylabel("position relative to braking point (km)\n↓ upstream vehicles")
    a1.set_title(f"Average of {len(brakes)} sudden-braking events: cell speed (3-lane mean)", loc="left", fontsize=9)
    fig.colorbar(im, ax=a1, pad=0.01).set_label("km/h")
    ref = np.nanmean(mean[:, dt < 0], axis=1)
    low = np.nanmin(mean[:, dt >= 0], axis=1)
    a2.plot(dkm, ref - low, color="#d7301f", lw=1.6)
    a2.axhline(5, color="0.6", lw=0.8, ls="--", label="5 km/h")
    a2.axvline(0, color="k", lw=0.6, ls=":")
    a2.set_xlabel("position relative to braking point (km; negative = upstream)")
    a2.set_ylabel("mean maximum speed drop (km/h)")
    a2.set_title("How far back does a braking event slow traffic?", loc="left", fontsize=9)
    a2.legend(fontsize=7)
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10, y=1.08)
    fig.savefig(os.path.join(out, "9_sudden_braking_effect.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 10) trajectories
def trajectories(rdir, m, out):
    from matplotlib.collections import LineCollection
    path = os.path.join(rdir, "trajectories.csv.gz")
    if not os.path.exists(path):
        return
    seg_km = seg_start_km(rdir)
    waves = read_csv(os.path.join(rdir, "waves.csv")) if os.path.exists(os.path.join(rdir, "waves.csv")) else []
    col = collisions(rdir, seg_km)
    sc = m["scenario"]
    t0 = sc["time"]["warmup_s"]
    acc = accident_of(m)
    at = accident_times(rdir) if acc else None
    if acc and at["block"]:
        y, ta, tb = acc["direction"], at["block"] - 60, at["block"] + 540
        ka, kb = acc["km"] - 2.0, acc["km"] + 0.4
        why = "around the crash (first 10 minutes)"
    elif waves:
        o = max(waves, key=lambda r: float(r["duration_s"]) * float(r["amplitude_kmh"]) * float(r["n_units"]))
        y, ta, tb = o["direction"], float(o["start_s"]) - 90, float(o["end_s"]) + 240
        ka, kb = float(o["start_km"]) - 2.5, float(o["end_km"]) + 0.8
        why = (f"largest congestion: {WAVE_NAME.get(o['kind'], o['kind'])}, {float(o['duration_s']):.0f} s, "
               f"min {o['min_speed_kmh']} km/h")
    elif col:
        c = col[0]
        y, ta, tb, ka, kb = c["direction"], c["t"] - 120, c["t"] + 180, c["km"] - 2, c["km"] + 0.5
        why = "around the first collision"
    else:
        y, ta, tb, ka, kb = "east", t0 + 600, t0 + 900, 3.0, 6.0
        why = "no congestion: sample window"
    tb = min(tb, ta + 720)
    tracks = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["direction"] != y:
                continue
            t = float(r["t"])
            if ta <= t <= tb:
                k = float(r["km"])
                if ka <= k <= kb:
                    tracks.setdefault(r["vehicle"], [r["vtype"], []])[1].append((t, k, float(r["speed_kmh"])))
    if not tracks:
        return
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(14, 9), sharex=True)
    xs, ys, cs = [], [], []
    for _, pts in tracks.values():
        for t, k, v in pts:
            xs.append(t / 60)
            ys.append(k)
            cs.append(v)
    s = a1.scatter(xs, ys, c=cs, s=1.2, cmap=SPEED_CMAP, vmin=0, vmax=100, lw=0, rasterized=True)
    fig.colorbar(s, ax=a1, pad=0.01).set_label("speed (km/h)")
    a1.set_title(f"{DIRECTION_NAME[y]} — vehicle trajectories coloured by speed (all lanes) · {why}", loc="left",
                 fontsize=9)
    for c in DRIVER_COLOR:
        pieces = [np.array([(t / 60, k) for t, k, _ in pts]) for vt, pts in tracks.values()
                  if driver_class(vt) == c and len(pts) > 1]
        if pieces:
            a2.add_collection(LineCollection(pieces, colors=DRIVER_COLOR[c], lw=0.7 if c in ("calm", "normal") else 1.1,
                                             alpha=0.85, label=c))
    a2.autoscale()
    a2.legend(fontsize=7, loc="upper left", ncol=6)
    a2.set_title("Same trajectories by driver class (red = aggressive driver, pink = reckless heavy vehicle). "
                 "A flat line = a standing vehicle.", loc="left", fontsize=9)
    for ax in (a1, a2):
        for f in sudden_brakings(rdir, seg_km):
            if f["direction"] == y and ta <= f["t"] <= tb and ka <= f["km"] <= kb:
                ax.scatter(f["t"] / 60, f["km"], marker="v", s=60, c="k", zorder=5)
        for c in col:
            if c["direction"] == y and ta <= c["t"] <= tb and ka <= c["km"] <= kb and c["moving"]:
                ax.scatter(c["t"] / 60, c["km"], marker="X", s=90, c="#00e5ff", edgecolors="k", zorder=6)
        mark_accident(ax, m, rdir, y)
        ax.set_ylabel("position (km)")
        ax.set_ylim(ka, kb)
    a2.set_xlabel("simulation time (min) · ▼ sudden braking · ✕ collision while moving")
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(out, "10_trajectories.png"), bbox_inches="tight", dpi=140)
    plt.close(fig)


# ------------------------------------------------------------------ 11) accident
def accident(rdir, m, out):
    acc = accident_of(m)
    tl_path = os.path.join(rdir, "accident_timeline.csv")
    if not acc or not os.path.exists(tl_path):
        return
    at = accident_times(rdir)
    if at["block"] is None:
        return
    d = json.load(open(os.path.join(rdir, "run_summary.json"), encoding="utf-8"))
    tl = read_csv(tl_path)
    t = np.array([float(r["sim_time_s"]) for r in tl]) / 60
    q = np.array([_f(r["queue_km"]) for r in tl])
    qs = np.array([_f(r.get("upstream_slow_km", r["queue_km"])) for r in tl])
    up = np.array([_f(r["upstream_speed_kmh"]) for r in tl])
    opp = np.array([_f(r["opposite_scene_speed_kmh"]) for r in tl])
    tb, tc_ = at["block"] / 60, (at["clear"] or at["block"]) / 60
    reopen = [r / 60 for r in at["reopen"] if r / 60 < tc_ - 0.1]
    blocked = ", ".join(LANE_NAME[ln] for ln in acc["lanes"])

    fig = plt.figure(figsize=(16, 10))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1], hspace=0.38, wspace=0.18)

    # A: zoomed time-space of the accident direction
    ax = fig.add_subplot(gs[0, 0])
    cells = json.load(open(os.path.join(rdir, "cells.json"), encoding="utf-8"))
    rows = [r for r in read_csv(os.path.join(rdir, "cell_metrics.csv")) if r["direction"] == acc["direction"]]
    cs = sorted((c for c in cells if c["direction"] == acc["direction"]), key=lambda c: c["start_km"])
    idx = {c["cell_id"]: j for j, c in enumerate(cs)}
    times = sorted({float(r["sim_time_s"]) for r in rows})
    ti = {x: i for i, x in enumerate(times)}
    g = np.full((len(cs), len(times)), np.nan)
    for r in rows:
        g[idx[r["cell_id"]], ti[float(r["sim_time_s"])]] = _f(r["mean_speed_kmh"])
    km = [c["start_km"] for c in cs] + [cs[-1]["start_km"] + cs[-1]["length_m"] / 1000]
    tt = [(times[0] - 10) / 60] + [x / 60 for x in times]
    im = ax.pcolormesh(tt, km, np.ma.masked_invalid(g), cmap=SPEED_CMAP, vmin=0, vmax=90, shading="flat",
                       rasterized=True)
    mark_accident(ax, m, rdir, acc["direction"])
    ax.set_xlim(tb - 8, min(tt[-1], tc_ + 45))
    lo = max(0, acc["km"] - max(5, (np.nanmax(qs) if len(qs) else 0) + 1.5))
    ax.set_ylim(lo, acc["km"] + 1.5)
    up_km = json.load(open(os.path.join(rdir, "manifest.json"), encoding="utf-8"))["scenario"]["network"].get(
        "east_upstream_km")
    if up_km and acc["direction"] == "east":
        k_um = acc["km"] - 5.25           # Ümitköy = start of the original map, 5.25 km before the crash
        ax.axhline(k_um, color="k", lw=0.8, ls=":")
        ax.text(ax.get_xlim()[0], k_um, " Ümitköy (start of the original map)", fontsize=7.5, va="bottom")
    ax.set_xlabel("simulation time (min)")
    ax.set_ylabel("position (km) ↑ direction of travel")
    ax.set_title(f"A · {DIRECTION_NAME[acc['direction']]}: the queue behind the crash ({blocked} blocked)\n"
                 "red area below the dark line = vehicles stuck behind the crash", loc="left", fontsize=9.5)
    fig.colorbar(im, ax=ax, pad=0.01).set_label("speed (km/h)")

    # B: queue length + upstream speed with phases
    ax = fig.add_subplot(gs[0, 1])
    t_lo = tb - 10
    ax.axvspan(t_lo, tb, color=PHASE_COLOR["before"], lw=0)
    if reopen:
        ax.axvspan(tb, reopen[0], color=PHASE_COLOR["blocked"], lw=0)
        ax.axvspan(reopen[0], tc_, color=PHASE_COLOR["partly open"], lw=0)
    else:
        ax.axvspan(tb, tc_, color=PHASE_COLOR["blocked"], lw=0)
    ax.axvspan(tc_, t[-1], color=PHASE_COLOR["after"], lw=0)
    ax.plot(t, qs, color="#fc9272", lw=4, alpha=0.7, label="all slow road before the crash (km, < 30 km/h)")
    ax.plot(t, q, color="#a50f15", lw=1.6, label="queue attached to the crash (km)")
    ax.set_ylabel("queue length (km)", color="#a50f15")
    ax.set_xlim(t_lo, t[-1])
    ax2 = ax.twinx()
    ax2.plot(t, up, color="#2171b5", lw=1.2, alpha=0.9, label="mean speed over the 3 km before the crash")
    if d.get("acc_baseline_speed_kmh"):
        ax2.axhline(0.9 * d["acc_baseline_speed_kmh"], color="#2171b5", lw=0.8, ls="--")
        ax2.text(t[-1], 0.9 * d["acc_baseline_speed_kmh"], "90% of normal ", ha="right", va="bottom", fontsize=7,
                 color="#2171b5")
    ax2.set_ylabel("speed (km/h)", color="#2171b5")
    ax2.set_ylim(0, 100)
    ax2.spines["right"].set_visible(True)
    yl = ax.get_ylim()[1] or 1
    for x0, x1, name in [(t_lo, tb, "before"), (tb, reopen[0] if reopen else tc_, "blocked")] + \
            ([(reopen[0], tc_, "partly open")] if reopen else []) + [(tc_, t[-1], "after clearance")]:
        ax.text((x0 + x1) / 2, yl * 0.98, name, ha="center", va="top", fontsize=8, color="0.25")
    rec = d.get("acc_recovery_time_min")
    if rec is not None:
        ax.annotate(f"recovered after {rec:.0f} min", xy=(tc_ + rec, 0), xytext=(tc_ + rec, yl * 0.55),
                    arrowprops=dict(arrowstyle="->", color="k"), fontsize=8, ha="center")
    else:
        ax.text(tc_ + 1, yl * 0.55, "not recovered\nby the end of demand", fontsize=8)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7.5, loc="upper right", bbox_to_anchor=(1, 0.9))
    ax.set_xlabel("simulation time (min)")
    ax.set_title(f"B · Queue and speed: max queue {d.get('acc_max_queue_km', 0):.1f} km, gone "
                 f"{d.get('acc_queue_dissipation_min') or 0:.0f} min after clearance, "
                 f"discharge {d.get('acc_discharge_veh_h') or 0:.0f} veh/h past the crash "
                 f"(before: {d.get('acc_flow_before_veh_h') or 0:.0f})", loc="left", fontsize=9.5)

    # C: rubbernecking on the opposite carriageway
    ax = fig.add_subplot(gs[1, 0])
    ok = ~np.isnan(opp)
    sm = np.convolve(np.nan_to_num(opp, nan=np.nanmean(opp)), np.ones(6) / 6, mode="same")
    ax.plot(t[ok], opp[ok], color="0.75", lw=0.6, label="10 s value")
    ax.plot(t, sm, color="#54278f", lw=1.6, label="1 min average")
    ax.axvspan(tb, tc_, color=PHASE_COLOR["blocked"], lw=0, zorder=0)
    if d.get("acc_opposite_speed_before_kmh"):
        ax.axhline(d["acc_opposite_speed_before_kmh"], color="k", lw=0.8, ls="--", label="before the crash")
    ax.set_xlim(t_lo, t[-1])
    ax.set_ylim(0, 100)
    ax.set_xlabel("simulation time (min)")
    ax.set_ylabel("speed at the scene (km/h)")
    other = "west" if acc["direction"] == "east" else "east"
    ax.set_title(f"C · Rubbernecking: {DIRECTION_NAME[other]} at the same place — NO lane blocked here\n"
                 f"speed drop {d.get('acc_opposite_speed_drop_kmh') or 0:.1f} km/h · "
                 f"{d.get('acc_rubberneckers_opposite', 0)} drivers looked here, "
                 f"{d.get('acc_rubberneckers_same', 0)} in the crash direction "
                 f"({d.get('acc_rubberneckers_filming', 0)} filming)", loc="left", fontsize=9.5)
    ax.legend(fontsize=7.5, loc="lower left")

    # D: where drivers left the blocked lane, by driver class
    ax = fig.add_subplot(gs[1, 1])
    mp = os.path.join(rdir, "accident_merges.csv")
    merges = read_csv(mp) if os.path.exists(mp) else []
    bins = np.arange(-25, 476, 25)
    order = ["calm", "normal", "aggressive", "motorcycle", "heavy", "heavy-reckless"]
    bottom = np.zeros(len(bins) - 1)
    for c in order:
        dd = [float(x["dist_m"]) for x in merges if x["driver_class"] == c]
        if not dd:
            continue
        h, _ = np.histogram(dd, bins=bins)
        med = np.median(dd)
        ax.bar(bins[:-1], h, width=25, bottom=bottom, align="edge", color=DRIVER_COLOR[c], lw=0,
               label=f"{c} (n={len(dd)}, median {med:.0f} m)")
        bottom += h
    ax.axvspan(-25, 50, color="#fee0d2", alpha=0.6, lw=0, zorder=0)
    ax.text(12, ax.get_ylim()[1] * 0.95, "last 50 m:\n'diving in'", fontsize=8, ha="center", va="top")
    ax.invert_xaxis()
    ax.set_xlabel("distance before the crash when leaving the blocked lane (m) → approaching the crash")
    ax.set_ylabel("lane changes")
    ax.set_title(f"D · Merging: late merges (last 50 m) = {(d.get('acc_late_merge_share') or 0) * 100:.0f}% of "
                 f"{d.get('acc_merges', 0)} · conflicts near the crash (TTC<1.5 s): {d.get('acc_near_ttc_events', '–')}",
                 loc="left", fontsize=9.5)
    ax.legend(fontsize=7, loc="upper left")
    fig.suptitle(title(m), x=0.01, ha="left", fontsize=11, y=0.995)
    fig.savefig(os.path.join(out, "11_accident.png"), bbox_inches="tight")
    plt.close(fig)


LABEL = {
    "vehicles": "vehicles departing in measurement window", "unfinished_trips": "trips unfinished at end",
    "total_travel_time_h": "total travel time (veh·h)", "mean_travel_time_s": "mean travel time (s)",
    "mean_speed_kmh": "mean trip speed (km/h)", "mean_time_loss_s": "mean time loss (s)",
    "total_time_loss_h": "total time loss (veh·h)",
    "mean_stops": "stops per vehicle", "share_vehicles_stopped": "share of vehicles that stopped",
    "mean_insertion_delay_s": "insertion delay (s)", "throughput_veh_h": "throughput (veh/h, both dirs)",
    "speed_std_kmh": "speed std (space-time, km/h)",
    "within_segment_speed_fluctuation_kmh": "within-segment speed fluctuation",
    "mean_queue_km": "mean queue (<30 km/h, km)", "max_queue_km": "longest queue (km)",
    "congestion_events": "congestion events (<50 km/h, >=30 s)", "backward_waves": "backward stop-and-go waves",
    "mean_wave_amplitude_kmh": "mean wave amplitude (km/h)", "ttc_events_per_100veh": "TTC<1.5 s events / 100 veh",
    "collisions": "collisions (SUMO records)", "collisions_moving": "collisions while moving (> 7 km/h)",
    "emergency_braking": "emergency braking", "teleports": "teleports (stuck vehicles)",
    "lane_changes_per_100veh_km": "lane changes / 100 veh·km",
    "chaos_ratio": "chaos ratio (input, aggressive share)",
    "chaos_above_tolerance_share": "share above limit + 10%",
    "chaos_short_headway_share": "share of headways < 1 s",
    "chaos_left_lane_share": "left-lane share",
    "chaos_heavy_left_lane_share": "heavy vehicles in left lane (share)",
    "chaos_right_pass_share": "passing on the right (share of lane changes)",
}


def write_summary(rdir, out):
    d = json.load(open(os.path.join(rdir, "run_summary.json"), encoding="utf-8"))
    with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(f"{d['run_id']} — {d['scenario_name']}\n\n")
        for k, v in d.items():
            if k in ("run_id", "scenario_name"):
                continue
            f.write(f"  {LABEL.get(k, k):48s} {v}\n")
    return d


def draw(rdir, out):
    os.makedirs(out, exist_ok=True)
    m = json.load(open(os.path.join(rdir, "manifest.json"), encoding="utf-8"))
    for fn in (time_space, fundamental, segment_speeds, travel_times, limits, vehicle_classes, lane_time_space,
               lane_changes, braking_effect, trajectories, accident):
        try:
            fn(rdir, m, out)
        except Exception as e:          # one broken figure must not stop the others
            print(f"  figure {fn.__name__} failed: {e!r}")
    write_summary(rdir, out)
    print(f"  figures: {os.path.relpath(out, common.ROOT)}/ ({len(os.listdir(out))} files)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario")
    ap.add_argument("--controller", default="uncontrolled")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--compliance", type=float, default=None)
    ap.add_argument("--gui", action="store_true")             # accept the same arguments as run.sh sim
    ap.add_argument("--measure-s", type=int, default=None)
    ap.add_argument("--trajectories", action="store_true")
    a = ap.parse_args()
    comp = a.compliance
    if comp is None and a.controller != "uncontrolled":
        comp = json.load(open(os.path.join(common.SCENARIO_DIR, "defaults.json")))["control"]["compliance"]
    rdir, out, _ = run_paths(a.scenario, a.controller, a.seed, comp)
    if not os.path.exists(os.path.join(rdir, "run_summary.json")):
        raise SystemExit(f"Run not found or unfinished: {rdir}")
    draw(rdir, out)


if __name__ == "__main__":
    main()
