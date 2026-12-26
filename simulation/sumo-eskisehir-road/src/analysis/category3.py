"""
CATEGORY 3 FIGURES (junctions and side roads)      python3 src/analysis/category3.py
-> figures/category3/*.png, summary.csv, day_profile.csv, sweep.csv and figures/<scenario>/<run>_s1/*.png
"""
import csv
import glob
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT, FIG = os.environ.get("SIM_OUTPUTS", os.path.join(ROOT, "outputs")), os.path.join(ROOT, "figures", "category3")
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
                                                           "#008a17", "#6a4ce2", "#ec4647")
GREY, INK, INK2 = "#b9b9b5", "#191919", "#666666"
plt.rcParams.update({"savefig.dpi": 140, "font.size": 9.5, "axes.titlesize": 10.5, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#999999", "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.grid": False, "legend.frameon": False})
SPEED = matplotlib.colormaps["Reds_r"]
DIRN = {"east": "Eastbound (Ümitköy → Söğütözü)", "west": "Westbound (Söğütözü → Ümitköy)"}
BASE = ["3.1", "3.2", "3.3", "3.4", "3.5", "3.6"]
TWIN = {"3.1": "3.1_main", "3.2": "3.2_main", "3.3": "3.3_main", "3.4": "3.4_main", "3.5": "3.5_open", "3.6": "3.2"}
TEXT = {"3.1": "light traffic\ncalm drivers", "3.2": "normal traffic\nmixed", "3.3": "heavy side\ninflow, mixed",
        "3.4": "peak traffic\naggressive", "3.5": "peak, two exit\nroads jam", "3.6": "normal + sudden\nside-road wave"}
COR = json.load(open(os.path.join(ROOT, "sumo", "network", "corridor.json")))
MARKS = {"east": [(0.5, "Ümitköy"), (1.95, "Beytepe–\nHacettepe"), (3.9, "Collector"), (4.75, "Bilkent"), (6.35, "ODTÜ"),
                  (8.0, "Söğütözü")],
         "west": [(0.7, "Söğütözü"), (2.6, "ODTÜ"), (4.25, "Bilkent"), (5.35, "Collector"), (6.95, "Beytepe–\nHacettepe"),
                  (8.55, "Ümitköy")]}


def rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def runs(code):
    out = []
    for d in sorted(glob.glob(os.path.join(OUT, code, "*_s*"))):
        p = os.path.join(d, "run_summary.json")
        if os.path.exists(p):
            s = json.load(open(p))
            s["dir"], s["seed"] = d, int(d.rsplit("_s", 1)[1])
            s["speed_both"] = (s["speed_east_kmh"] * s["vkt_east"] + s["speed_west_kmh"] * s["vkt_west"]) / \
                              max(1, s["vkt_east"] + s["vkt_west"])
            s["mean_jam_km"] = s["mean_jam_km_east"] + s["mean_jam_km_west"]
            out.append(s)
    return out


def save(fig, name):
    os.makedirs(os.path.dirname(os.path.join(FIG, name)), exist_ok=True)
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  ", name)


def head(fig, title, sub, y=1.0):
    fig.suptitle(title, x=0.01, y=y, ha="left", va="bottom", fontsize=14, fontweight="bold")
    fig.text(0.01, y - 0.004, sub, ha="left", va="top", fontsize=9.5, color=INK2)


def bars(ax, groups, key, fmt="{:.0f}", scale=1):
    """groups: [(x, runs, colour)]; bar = mean, dots = seeds, label above the highest dot."""
    top = 0
    for x, rr, c in groups:
        v = [r[key] * scale for r in rr if r.get(key) is not None]
        if not v:
            continue
        ax.bar(x, np.mean(v), width=0.36, color=c, alpha=0.75, lw=0)
        ax.scatter(x + np.linspace(-0.11, 0.11, len(v)), v, s=9, color=c, edgecolors="white", lw=0.4, zorder=3)
        ax.text(x, max(v + [np.mean(v)]), " " + fmt.format(np.mean(v)), ha="center", va="bottom", fontsize=8.5)
        top = max(top, max(v))
    ax.set_ylim(0, top * 1.16 + 1e-6)


# ------------------------------------------------------------------ 0 map
def map_figure():
    t = ET.parse(os.path.join(ROOT, "sumo", "network", "corridor.net.xml")).getroot()
    shape = {}
    for e in t.findall("edge"):
        if not e.get("function"):
            shape[e.get("id")] = np.array([[float(v) for v in p.split(",")[:2]]
                                           for p in e.findall("lane")[-1].get("shape").split()])
    fig, ax = plt.subplots(figsize=(15, 4.6))
    main = {e for s in COR["main_edges"].values() for e in s}
    ins = {e for r in COR["ramps"] if r["kind"] == "in" for e in r["path"]}
    for e, p in shape.items():
        c, w, z = (INK, 2.4, 3) if e in main else (BLUE, 1.6, 2) if e in ins else (ORANGE, 1.6, 1)
        ax.plot(p[:, 0] / 1000, p[:, 1] / 1000, color=c, lw=w, zorder=z, solid_capstyle="round")
    for km, n in MARKS["east"]:
        s = next(s for s in COR["segments"] if s["direction"] == "east" and s["end_m"] >= km * 1000)
        k = int(np.argmin([abs(a - km * 1000) for a in s["edge_start_m"]]))
        x, y = shape[s["edges"][k]][0] / 1000
        ax.annotate(n.replace("\n", ""), (x, y), (x, y + 0.75), ha="center", fontsize=10.5, fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color=GREY))
    for c, l in ((INK, "main road (both directions)"), (BLUE, "roads that join"), (ORANGE, "exits")):
        ax.plot([], [], color=c, lw=2.5, label=l)
    ax.legend(loc="lower right", ncol=3)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    x0, y0 = ax.get_xlim()[0] + 0.1, ax.get_ylim()[0] + 0.05
    ax.plot([x0, x0 + 1], [y0, y0], color=INK, lw=2)
    ax.text(x0 + 0.5, y0 + 0.05, "1 km", ha="center", fontsize=9)
    n_in = sum(r["kind"] == "in" for r in COR["ramps"])
    head(fig, "The Category 3 road: real junctions and side roads",
         f"{n_in} joining roads and {len(COR['ramps']) - n_in} exits with the geometry and lane counts of OpenStreetMap; "
         "every joining road keeps the real road behind it, so its queue is visible.", 0.97)
    save(fig, "0_map.png")


# ------------------------------------------------------------------ 1 impact
def impact():
    panels = [("mean_delay_s", "Mean delay per vehicle (s)  ↓ better", "{:.0f}", 1),
              ("speed_both", "Mean speed on the main road (km/h)  ↑ better", "{:.0f}", 1),
              ("mean_jam_km", "Jammed road, mean over the hour (km, < 30 km/h)  ↓", "{:.1f}", 1),
              ("collisions_moving", "Collisions while moving (> 7 km/h)  ↓", "{:.0f}", 1)]
    fig, axes = plt.subplots(2, 2, figsize=(15, 8.6))
    for ax, (k, t, f, sc) in zip(axes.flat, panels):
        g = []
        for i, b in enumerate(BASE):
            g += [(i - 0.2, runs(TWIN[b]), GREY), (i + 0.2, runs(b), BLUE)]
        bars(ax, g, k, f, sc)
        ax.set_title(t)
        ax.set_xticks(range(len(BASE)), [f"{b}\n{TEXT[b]}" for b in BASE], fontsize=8.5)
    axes[0, 0].bar(0, 0, color=GREY, label="twin: the same traffic without the studied disturbance")
    axes[0, 0].bar(0, 0, color=BLUE, label="scenario")
    axes[0, 0].legend(loc="upper left", fontsize=9)
    fig.tight_layout(h_pad=2.5)
    head(fig, "1 · What do the side roads cost the main road?",
         "Bar = mean of 10 seeds, dot = one seed. Twin of 3.1–3.4: no side-road traffic. Twin of 3.5: exits stay open. "
         "Twin of 3.6: no sudden wave.", 1.035)
    save(fig, "1_impact.png")


# ------------------------------------------------------------------ 2 time-space
def speed_grid(code, d, cell=0.1, dt=60, t_max=4500, only_seed=None):
    nt, nc = t_max // dt, int(9.0 / cell)
    num, den = np.zeros((nt, nc)), np.zeros((nt, nc))
    for r in runs(code):
        if only_seed and r["seed"] != only_seed:
            continue
        for x in rows(os.path.join(r["dir"], "cell_metrics.csv")):
            if x["direction"] != d:
                continue
            i, j = int(float(x["sim_time_s"]) // dt), int(round(float(x["start_km"]) / cell))
            if i < nt and j < nc:
                n = int(x["vehicles"])
                num[i, j] += n * float(x["mean_speed_kmh"])
                den[i, j] += n
    return np.where(den > 0, num / np.maximum(den, 1), np.nan)


def ts_axes(ax, g, d, dt=60, x0=0.0, xs=60.0, labels=True):
    im = ax.pcolormesh(np.arange(g.shape[0] + 1) * dt / xs + x0, np.arange(g.shape[1] + 1) * 0.1, g.T, cmap=SPEED,
                       vmin=0, vmax=85, rasterized=True)
    for km, n in MARKS[d]:
        ax.axhline(km, color=INK, lw=0.6, ls=(0, (2, 3)))
        if labels:
            ax.text(1.005, km, n.replace("\n", ""), transform=ax.get_yaxis_transform(), fontsize=8, va="center")
    ax.set_ylim(0, 8.9)
    return im


def time_space(codes, name, title, sub, marks=()):
    fig, axes = plt.subplots(len(codes), 2, figsize=(15, 2.55 * len(codes)), sharex=True, squeeze=False)
    for i, (c, lab) in enumerate(codes):
        for j, d in enumerate(("east", "west")):
            ax = axes[i, j]
            im = ts_axes(ax, speed_grid(c, d), d)
            ax.set_title(f"{lab} — {DIRN[d]}", fontsize=9.5)
            ax.set_xlim(5, 75)
            for m in marks:
                ax.axvline(m, color=BLUE, lw=1.2)
            if j == 0:
                ax.set_ylabel("km travelled")
            if i == len(codes) - 1:
                ax.set_xlabel("minute of the simulation")
    fig.tight_layout(h_pad=1.2, w_pad=4)
    cb = fig.colorbar(im, ax=axes, shrink=0.5 if len(codes) > 2 else 0.8, pad=0.1, aspect=30)
    cb.set_label("mean speed (km/h); dark red = standing")
    head(fig, title, sub, 1.02)
    save(fig, name)


# ------------------------------------------------------------------ 3 where
def where():
    codes = BASE[:3] + ["3.4", "3.5_open", "3.5", "3.6"]
    lab = {"3.5_open": "3.5_open  peak hour, open exits"}
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 4.6))
    for ax, d in zip(axes, ("east", "west")):
        M = []
        for c in codes:
            acc = defaultdict(list)
            for r in runs(c):
                for x in rows(os.path.join(r["dir"], "segment_metrics.csv")):
                    if x["direction"] == d and float(x["sim_time_s"]) > 900 and x["mean_speed_kmh"]:
                        acc[x["segment_id"]].append(float(x["mean_speed_kmh"]) < 40)
            M.append([100 * np.mean(acc[k]) for k in sorted(acc)])
        M = np.array(M)
        im = ax.imshow(M, aspect="auto", cmap="Reds", vmin=0, vmax=100)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if M[i, j] >= 5:
                    ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=8,
                            color="white" if M[i, j] > 55 else INK)
        ax.set_yticks(range(len(codes)), [lab.get(c, f"{c}  " + TEXT.get(c, "").replace("\n", " ")) for c in codes],
                      fontsize=8.5)
        ax.set_xticks(range(M.shape[1]), [f"S{j + 1}" for j in range(M.shape[1])], fontsize=8)
        ax.set_title(DIRN[d], pad=34)
        for km, n in MARKS[d]:
            ax.text(km / 0.5 - 0.5, -0.62, n, ha="center", va="bottom", fontsize=8, color=INK2)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    axes[1].set_yticklabels([])
    fig.tight_layout()
    fig.colorbar(im, ax=axes, shrink=0.8, pad=0.01).set_label("% of time jammed (< 40 km/h)")
    head(fig, "3 · Where does it jam? Share of time each 500 m segment is jammed",
         "One column = one control segment (S1 is the start of the direction). Numbers below 5% are left out. "
         "Mean of 10 seeds.", 1.06)
    save(fig, "3_where.png")


# ------------------------------------------------------------------ 4 ramps
def ramps():
    codes = ["3.1", "3.2", "3.3", "3.4", "3.5_open", "3.5", "3.6"]
    ids = [(r["id"], r["direction"], r["km"], r["area"], r["lanes"]) for r in COR["ramps"] if r["kind"] == "in"]
    have = {x["ramp"] for x in rows(os.path.join(runs("3.2")[0]["dir"], "ramp_metrics.csv"))}
    ids = sorted([x for x in ids if x[0] in have], key=lambda x: (x[1], x[2]))
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 7.6), sharey=True)
    for ax, (k, t, f, vmax, cmap) in zip(axes, [
            ("served_share", "Demand that got onto the road (%)  ↑", "{:.0f}", 100, "Blues"),
            ("mean_ramp_delay_s", "Mean delay before joining (s)  ↓", "{:.0f}", 120, "Reds"),
            ("max_queue_m", "Longest queue on the ramp (m)  ↓", "{:.0f}", 600, "Reds")]):
        M = np.full((len(ids), len(codes)), np.nan)
        for j, c in enumerate(codes):
            acc = defaultdict(list)
            for r in runs(c):
                for x in rows(os.path.join(r["dir"], "ramp_metrics.csv")):
                    if x[k]:
                        acc[x["ramp"]].append(float(x[k]) * (100 if k == "served_share" else 1))
            for i, x in enumerate(ids):
                if acc[x[0]]:
                    M[i, j] = np.mean(acc[x[0]])
        ax.imshow(M, aspect="auto", cmap=cmap, vmin=50 if k == "served_share" else 0, vmax=vmax)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if M[i, j] == M[i, j]:
                    dark = M[i, j] > 0.6 * vmax if cmap == "Reds" else M[i, j] > 78
                    ax.text(j, i, f.format(M[i, j]), ha="center", va="center", fontsize=7.8,
                            color="white" if dark else INK)
        ax.set_title(t)
        ax.set_xticks(range(len(codes)), [c.replace("_", "\n") for c in codes])
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    axes[0].set_yticks(range(len(ids)), [f"{'E' if d == 'east' else 'W'} km {km:.1f}  {a}, {n} lane{'s' if n > 1 else ''}"
                                         for _, d, km, a, n in ids], fontsize=8.5)
    fig.tight_layout()
    head(fig, "4 · Do the side roads empty? Every joining road, every scenario",
         "No give-way line: drivers use an acceleration lane, take the first usable gap and zip in at its end. Queues form only when the main road itself is full. "
         "E = eastbound, W = westbound. Mean of 10 seeds.", 1.02)
    save(fig, "4_ramps.png")


# ------------------------------------------------------------------ 5 when
def when():
    qs, ss = [2400, 3000, 3600, 4200, 4800, 5400], ["low", "medium", "high", "very_high"]
    out = []
    fig = plt.figure(figsize=(15.5, 13))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1.15, 0.85], hspace=0.42)
    for p, (k, t, cmap, vmax, f) in enumerate([("mean_delay_s", "Mean delay per vehicle (s)", "Reds", 300, "{:.0f}"),
                                               ("jam", "Share of road and time jammed (< 40 km/h), %", "Reds", 50, "{:.0f}")]):
        M = np.full((len(ss), len(qs)), np.nan)
        for i, s in enumerate(ss):
            for j, q in enumerate(qs):
                rr = runs(f"sweep3/q{q}_{s}")
                if rr:
                    v = [r["mean_delay_s"] if k == "mean_delay_s" else 50 * (r["jam_share_east"] + r["jam_share_west"])
                         for r in rr]
                    M[i, j] = np.mean(v)
                    out.append({"main_veh_h": q, "side_roads": s, "measure": k, "mean": round(M[i, j], 2), "seeds": len(v)})
        ax = fig.add_subplot(gs[0, p])
        ax.imshow(M, aspect="auto", cmap=cmap, vmin=0, vmax=vmax, origin="lower")
        for i in range(len(ss)):
            for j in range(len(qs)):
                if M[i, j] == M[i, j]:
                    ax.text(j, i, f.format(M[i, j]), ha="center", va="center", color="white" if M[i, j] > .55 * vmax else INK)
        ax.set_xticks(range(len(qs)), [f"{q:,}" for q in qs])
        ax.set_yticks(range(len(ss)), [s.replace("_", " ") for s in ss])
        ax.set_xlabel("main-road volume entering (veh/h per direction)")
        ax.set_ylabel("side-road volume")
        ax.set_title(t)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    if out:
        with open(os.path.join(FIG, "sweep.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
    ax = fig.add_subplot(gs[1, :])
    rr = runs("3.7_day")
    tab = []
    if rr:
        for d, c in (("east", BLUE), ("west", ORANGE)):
            per = []
            for r in rr:
                vh, vk = defaultdict(float), defaultdict(float)
                for x in rows(os.path.join(r["dir"], "segment_metrics.csv")):
                    if x["direction"] == d and x["mean_speed_kmh"]:
                        b = int(float(x["sim_time_s"]) - 1) // 900
                        n = float(x["vehicles"])
                        vh[b] += n
                        vk[b] += n * float(x["mean_speed_kmh"])
                per.append([vk[b] / vh[b] if vh[b] else np.nan for b in range(64)])
            per = np.array(per)
            h = 6 + np.arange(64) / 4 + 0.125
            ax.fill_between(h, per.min(0), per.max(0), color=c, alpha=0.18, lw=0)
            ax.plot(h, per.mean(0), color=c, lw=2, label=DIRN[d])
            tab += [{"direction": d, "hour": round(a, 3), "mean_speed_kmh": round(b, 1)} for a, b in zip(h, per.mean(0))]
        with open(os.path.join(FIG, "day_profile.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(tab[0]))
            w.writeheader()
            w.writerows(tab)
        ax.set_xlim(6, 22)
        ax.set_ylim(0, 90)
        ax.set_xticks(range(6, 23, 1), [f"{h:02d}:00" for h in range(6, 23)], fontsize=8.5)
        ax.axhline(40, color=GREY, lw=1)
        ax.text(6.05, 41, "jam threshold 40 km/h", ha="left", fontsize=8.5, color=INK2)
        ax.legend(loc="lower center", ncol=2)
        ax.set_ylabel("mean speed of the direction (km/h)")
        ax.set_title(f"A working day: mean speed every 15 minutes ({len(rr)} seeds, band = lowest to highest)")
        ax = fig.add_subplot(gs[2, :])
        per = []
        for r in rr:
            n, path = np.zeros(64), os.path.join(r["dir"], "ssm.xml.gz")
            if os.path.exists(path):
                with gzip.open(path, "rb") as fh:
                    for _, el in ET.iterparse(fh):
                        if el.tag == "conflict":
                            m = el.find("minTTC")
                            if m is not None and m.get("value") not in (None, "NA") and float(m.get("value")) < 1.5:
                                b = int((float(m.get("time")) - 900) // 900)
                                if 0 <= b < 64:
                                    n[b] += 1
                            el.clear()
                per.append(n)
        if per:
            per = np.array(per)
            ax.bar(h, per.mean(0), width=0.22, color=BLUE, alpha=0.75, lw=0)
            ax.vlines(h, per.min(0), per.max(0), color=INK2, lw=1)
            with open(os.path.join(FIG, "day_near_misses.csv"), "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["hour", "near_misses_mean", "min", "max", "seeds"])
                w.writerows([[round(a, 3), round(b, 1), int(c), int(d), len(per)]
                             for a, b, c, d in zip(h, per.mean(0), per.min(0), per.max(0))])
        ax.set_xlim(6, 22)
        ax.set_xticks(range(6, 23, 1), [f"{x:02d}:00" for x in range(6, 23)], fontsize=8.5)
        ax.set_ylabel("near misses per 15 min")
        ax.set_title("The same day: near misses in both directions (TTC < 1.5 s, measured on 10% of vehicles; line = lowest to highest seed)")
    head(fig, "5 · When does it jam?",
         "Top: 45 minutes of every combination of main-road and side-road volume (3 seeds). Below: a whole day; its hourly "
         "shape is an assumption built on published peak hours and scaled to ABB's daily count.", 0.93)
    save(fig, "5_when.png")


# ------------------------------------------------------------------ 6 disturbances over time
def over_time():
    fig, axes = plt.subplots(2, 2, figsize=(15, 7.6), sharex=True)
    jobs = [("3.5", "3.5_open", "east", "3.5 eastbound: exit road at ODTÜ jams", (25, 45)),
            ("3.5", "3.5_open", "west", "3.5 westbound: exit road at Bilkent jams", (25, 45)),
            ("3.6", "3.2", "east", "3.6 eastbound: wave from Bilkent (+1,200 veh/h for 10 min)", (25, 35)),
            ("3.6", "3.2", "west", "3.6 westbound: wave from ODTÜ (+1,200 veh/h for 10 min)", (25, 35))]
    for ax, (c, tw, d, t, (a, b)) in zip(axes.flat, jobs):
        ax.axvspan(a, b, color="#f1f1ee", lw=0)
        ax.text((a + b) / 2, 0.97, "disturbance", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.5,
                color=INK2)
        for code, col, lab in ((tw, GREY, "twin without it"), (c, BLUE, "scenario")):
            per = []
            for r in runs(code):
                j = np.zeros(75)
                for x in rows(os.path.join(r["dir"], "cell_metrics.csv")):
                    if x["direction"] == d and float(x["mean_speed_kmh"]) < 30:
                        m = int(float(x["sim_time_s"]) // 60)
                        if m < 75:
                            j[m] += 0.1 / 6
                per.append(j)
            if per:
                per = np.array(per)
                ax.fill_between(range(75), per.min(0), per.max(0), color=col, alpha=0.2, lw=0)
                ax.plot(range(75), per.mean(0), color=col, lw=2, label=lab)
        ax.set_xlim(10, 74)
        ax.set_ylim(0)
        ax.set_title(t)
        ax.set_ylabel("jammed road (km)")
    axes[0, 0].legend(loc="upper left")
    for ax in axes[1]:
        ax.set_xlabel("minute of the simulation")
    fig.tight_layout()
    head(fig, "6 · How long does one disturbance last?",
         "Length of road slower than 30 km/h. Line = mean of 10 seeds, band = lowest to highest seed.", 1.02)
    save(fig, "6_over_time.png")


# ------------------------------------------------------------------ 7 solutions
def solutions():
    var = [("", "today", GREY), ("_vsl", "segment speed control", BLUE)]
    panels = [("mean_delay_s", "Mean delay per vehicle (s)  ↓", "{:.0f}"), ("mean_jam_km", "Jammed road (km)  ↓", "{:.1f}"),
              ("ramp_delay_s", "Delay on the side roads (s)  ↓", "{:.0f}"),
              ("near_misses", "Near misses (TTC < 1.5 s, 10% of vehicles)  ↓", "{:.0f}"),
              ("collisions_moving", "Collisions while moving  ↓", "{:.0f}"), ("speed_both", "Main-road speed (km/h)  ↑", "{:.0f}")]
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 8))
    for ax, (k, t, f) in zip(axes.flat, panels):
        g = []
        for i, b in enumerate(("3.3", "3.5_open")):
            g += [(i * 2.2 + 0.45 * j, runs(b + s), c) for j, (s, _, c) in enumerate(var)]
        bars(ax, g, k, f)
        ax.set_title(t)
        ax.set_xticks([0.22, 2.42], ["3.3 heavy side inflow", "peak hour (3.5_open)"])
    for s, l, c in var:
        axes[0, 0].bar(0, 0, color=c, label=l)
    fig.tight_layout(h_pad=2)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper right", ncol=4, bbox_to_anchor=(0.99, 1.075))
    head(fig, "7 · Does segment speed control help? The same traffic with and without it",
         "Segment speed control: rule-based limits per 500 m segment, every 60 s, inside the SRS safety limits. "
         "Bar = mean of 10 seeds.", 1.045)
    save(fig, "7_solutions.png")


# ------------------------------------------------------------------ 8 phantom
def phantom():
    d = os.path.join(OUT, "phantom")
    get = lambda v: np.array([[float(x["min_speed_kmh"]) for x in rows(p)] for p in sorted(glob.glob(f"{d}/{v}_s*.csv"))])
    fig = plt.figure(figsize=(15.5, 9))
    gs = fig.add_gridspec(2, 3, hspace=0.42, wspace=0.34)
    low = gs[1, :].subgridspec(1, 2, width_ratios=[2, 1], wspace=0.28)
    for i, (v, t) in enumerate((("close", "25 m gaps: standstill"),
                                ("distance", "52 m gaps (2 s): it fades"),
                                ("vsl", "25 m + speed control"))):
        ax = fig.add_subplot(gs[0, i])
        by = defaultdict(list)
        for x in rows(f"{d}/trajectories_{v}.csv"):
            by[int(x["car"])].append((float(x["t"]), float(x["x_m"]) / 1000, float(x["speed_kmh"])))
        for c in range(0, 120, 2):
            p = np.array(by[c])
            sc = ax.scatter(p[:, 0], p[:, 1], c=p[:, 2], s=1.0, cmap=SPEED, vmin=0, vmax=105, rasterized=True)
        ax.set_xlim(0, 240)
        ax.set_xlabel("time (s); brake at 20 s")
        ax.set_title(t)
        if i == 0:
            ax.set_ylabel("position (km)")
    cb = fig.colorbar(sc, ax=fig.axes[:3], pad=0.01, shrink=0.85)
    cb.set_label("speed (km/h)")
    ax = fig.add_subplot(low[0])
    for v, l, c in (("nobrake", "nobody brakes (control)", GREY), ("close", "25 m gaps", RED), ("distance", "52 m gaps", BLUE),
                    ("av10", "25 m, 10% automated cars", YELLOW), ("av30", "25 m, 30% automated cars", AQUA),
                    ("vsl", "25 m + segment speed control", VIOLET)):
        g = get(v)
        ax.plot(range(1, 121), g.mean(0), color=c, lw=2, label=l)
    ax.set_ylim(0, 95)
    ax.set_xlim(1, 120)
    ax.set_xlabel("car number, counted from the car that braked")
    ax.set_ylabel("lowest speed reached (km/h)")
    ax.set_title("How hard does each car have to brake? (mean of 10 seeds)")
    ax.legend(fontsize=8.5, ncol=2, loc="lower left")
    ax = fig.add_subplot(low[1])
    vs = [("close", "25 m gaps"), ("av05", "5% automated"), ("av10", "10% automated"), ("av20", "20% automated"),
          ("av30", "30% automated"), ("vsl", "speed control"), ("distance", "52 m gaps")]
    for i, (v, l) in enumerate(vs):
        n = (get(v) < 5).sum(1)
        ax.barh(i, n.mean(), color=RED if v == "close" else BLUE, alpha=0.75, height=0.6)
        ax.scatter(n, i + np.linspace(-0.18, 0.18, len(n)), s=9, color=INK2, lw=0, zorder=3)
        ax.text(n.max() + 0.7, i, f"{n.mean():.1f}", va="center", fontsize=9)
    ax.set_yticks(range(len(vs)), [l for _, l in vs])
    ax.invert_yaxis()
    ax.set_title("Cars forced to a standstill (of 120)")
    head(fig, "8 · Phantom jam: one gentle brake, 90 → 80 km/h, no crash, no junction",
         "120 cars in one lane. The first car slows down by 10 km/h for 3 seconds and drives on.", 0.95)
    save(fig, "8_phantom_jam.png")


# ------------------------------------------------------------------ per run + tables
def per_run(code, ctl="uncontrolled"):
    r = next((x for x in runs(code) if x["seed"] == 1), None)
    if not r:
        return
    out = os.path.join(ROOT, "figures", code, os.path.basename(r["dir"]))
    os.makedirs(out, exist_ok=True)
    sc = json.load(open(os.path.join(r["dir"], "manifest.json")))["scenario"]
    fig, axes = plt.subplots(2, 2, figsize=(15, 8))
    for j, d in enumerate(("east", "west")):
        im = ts_axes(axes[0, j], speed_grid(code, d, only_seed=1), d)
        axes[0, j].set_xlim(0, 75)
        axes[0, j].set_title(DIRN[d])
        axes[0, j].set_ylabel("km travelled")
        ax = axes[1, j]
        q = defaultdict(lambda: np.zeros(75))
        for x in rows(os.path.join(r["dir"], "ramp_timeline.csv")):
            if x["direction"] == d and int(x["sim_time_s"]) < 4500:
                q[f"{x['area']} km {float(x['km']):.1f}"][int(x["sim_time_s"]) // 60] = float(x["queue_m"])
        top = sorted(q, key=lambda k: -q[k].max())[:4]
        for k, c in zip(top, (BLUE, ORANGE, AQUA, YELLOW)):
            ax.plot(range(75), q[k], color=c, lw=1.8, label=k)
        ax.set_xlim(0, 75)
        ax.set_ylim(0, max(50, max(q[k].max() for k in top) * 1.1))
        ax.legend(fontsize=8.5)
        ax.set_ylabel("queue on the ramp (m)")
        ax.set_xlabel("minute of the simulation")
        ax.set_title("The four longest side-road queues")
    fig.tight_layout(w_pad=5)
    fig.colorbar(im, ax=axes, shrink=0.6, pad=0.06).set_label("mean speed (km/h)")
    head(fig, f"{code} · {sc['name']} (seed 1)",
         f"delay {r['mean_delay_s']:.0f} s/veh · speed east {r['speed_east_kmh']:.0f}, west {r['speed_west_kmh']:.0f} km/h · "
         f"longest jam east {r['max_jam_km_east']:.1f}, west {r['max_jam_km_west']:.1f} km", 1.02)
    fig.savefig(os.path.join(out, "1_overview.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def tables():
    codes = BASE + sorted({*TWIN.values()} - {"3.2"}) + ["3.3_vsl", "3.5_open_vsl"]
    with open(os.path.join(FIG, "summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "measure", "mean", "std", "min", "max", "seeds"])
        for c in codes:
            rr = runs(c)
            for k in (sorted(k for k in rr[0] if isinstance(rr[0][k], (int, float)) and k != "seed") if rr else []):
                v = [r[k] for r in rr if r.get(k) is not None]
                if v:
                    w.writerow([c, k, round(np.mean(v), 3), round(np.std(v, ddof=1), 3) if len(v) > 1 else "", min(v), max(v),
                                len(v)])


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    jobs = {"map": map_figure, "impact": impact, "where": where, "ramps": ramps, "when": when, "over_time": over_time,
            "solutions": solutions, "phantom": phantom, "tables": tables,
            "ts": lambda: time_space([(b, f"{b} " + TEXT[b].replace("\n", " ")) for b in BASE], "2_time_space.png",
                                     "2 · How does the jam spread? Speed along the road over time",
                                     "Mean of 10 seeds. A red wedge that leans to the right and down is a queue growing "
                                     "backwards from a junction."),
            "ts_sol": lambda: time_space([("3.5_open", "today"), ("3.5_open_vsl", "segment speed control")],
                                         "7b_solutions_time_space.png", "7b · The peak hour with and without segment speed control",
                                         "Mean of 10 seeds."),
            "runs": lambda: [per_run(c) for c in BASE + ["3.5_open", "3.1_main", "3.2_main", "3.3_main", "3.4_main"]
                             + ["3.3_vsl", "3.5_open_vsl"]]}
    for n in sys.argv[1:] or jobs:
        jobs[n]()
