"""
CATEGORY 5 FIGURES (demand that changes over time)      python src/analysis/category5.py [figure ...]
-> figures/category5/*.png, summary.csv, paired.csv, sweep.csv, timing.csv and figures/<scenario>/<run>_s1/1_overview.png
The run folders are read from outputs/ or from the folder in the environment variable SIM_OUTPUTS.
First category on map version 2 (corridor_v2), so its numbers are not comparable with Categories 3-4.
"""
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "control")]
import corridor_demand as cd  # noqa: E402
import category3 as W  # noqa: E402
from category3 import AQUA, BLUE, GREY, INK, INK2, ORANGE, ROOT, SPEED, VIOLET, bars, head, np, plt, runs, save  # noqa: E402

W.FIG = FIG = os.path.join(ROOT, "figures", "category5")
COR = json.load(open(os.path.join(ROOT, "sumo", "network", "corridor_v2.json"), encoding="utf-8"))
LENGTH = {d: max(s["end_m"] for s in COR["segments"] if s["direction"] == d) / 1000 for d in ("east", "west")}
DIRN = {"east": "Eastbound (Ümitköy → Konya Yolu)", "west": "Westbound (Konya Yolu → Ümitköy)"}
BASE = ["5.1", "5.2", "5.3", "5.4", "5.5"]
TWIN = {"5.1": "5.1_even", "5.2": "5.2_even", "5.3": "5.3_even", "5.4": "5.4_steady", "5.5": "5.5_even"}
TEXT = {"5.1": "morning:\ntraffic grows", "5.2": "evening:\ntraffic falls", "5.3": "vehicles arrive\nin platoons",
        "5.4": "cut off 10 min,\nthen returns", "5.5": "one direction full,\nthe other quiet"}
CTL = (("", "no control", GREY), ("_vsl", "segment speed control", BLUE), ("_pred", "predictive control", ORANGE))
WARM, NC = 15, int(max(LENGTH.values()) * 10) + 1
T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365, 9: 2.306, 10: 2.262}


def marks(d):
    out = {}
    for r in COR["ramps"]:
        if r["direction"] == d:
            out.setdefault(r["area"], []).append(r["km"])
    return sorted((float(np.mean(v)), k) for k, v in out.items())


MARKS = {d: marks(d) for d in DIRN}
SEGS = {d: [s for s in COR["segments"] if s["direction"] == d] for d in DIRN}


def minutes(code):
    t = json.load(open(os.path.join(ROOT, "scenarios", code + ".json"), encoding="utf-8"))["time"]
    return (t["warmup_s"] + t["measure_s"]) // 60


def series(r):
    """Per run and minute, kept in <run>/week5_series.npz: n, nv = vehicles and vehicles x speed per 100 m cell;
    jam = km slower than 30 km/h; limit = shown limit per segment; flow = vehicles/h entering the first segment."""
    path = os.path.join(r["dir"], "week5_series.npz")
    if os.path.exists(path) and os.path.getmtime(path) > os.path.getmtime(os.path.join(r["dir"], "run_summary.json")):
        return dict(np.load(path))
    nt = minutes(r["scenario"])
    c = pd.read_csv(os.path.join(r["dir"], "cell_metrics.csv"))
    out = {}
    m, k = (c["sim_time_s"] // 60).astype(int).clip(upper=nt - 1), (c["start_km"] * 10).round().astype(int).clip(upper=NC - 1)
    lim = pd.read_csv(os.path.join(r["dir"], "control_log.csv"))
    for d in DIRN:
        i = c["direction"] == d
        n, nv = np.zeros((nt, NC)), np.zeros((nt, NC))
        np.add.at(n, (m[i], k[i]), c["vehicles"][i])
        np.add.at(nv, (m[i], k[i]), c["vehicles"][i] * c["mean_speed_kmh"][i])
        jam = np.zeros(nt)
        j = i & (c["mean_speed_kmh"] < 30)
        np.add.at(jam, m[j], 0.1 / 6)
        L = np.full((nt, len(SEGS[d])), 82.0)
        for q, s in enumerate(SEGS[d]):
            x = lim[lim["segment_id"] == s["segment_id"]]
            for t, v in zip(x["sim_time_s"], x["safe_limit_kmh"]):
                L[int(t // 60):, q] = v
        out |= {f"n_{d}": n, f"nv_{d}": nv, f"jam_{d}": jam, f"limit_{d}": L}
    np.savez_compressed(path, **out)
    return out


def grid(code, d, seed=None):
    a = [series(r) for r in runs(code) if seed in (None, r["seed"])]
    n, nv = sum(x[f"n_{d}"] for x in a), sum(x[f"nv_{d}"] for x in a)
    return np.where(n > 0, nv / np.maximum(n, 1), np.nan)


def over(code, key):
    """seeds x minutes"""
    out = []
    for r in runs(code):
        x = series(r)
        if key.startswith("speed_"):
            d = key[6:]
            out.append(x[f"nv_{d}"].sum(1) / np.maximum(x[f"n_{d}"].sum(1), 1))
        else:
            out.append(x[key])
    return np.array(out)


def scen(code):
    return json.load(open(os.path.join(ROOT, "scenarios", code + ".json"), encoding="utf-8"))


def planned(code, d, step=15):
    """Planned vehicles per hour entering at the start of the main road, every `step` seconds."""
    s = scen(code)
    dc, q = s["demand_curve"], s["demand_levels_veh_h"][s["demand"][d]]
    t = np.arange(0, minutes(code) * 60, step)
    k = [cd.curve_mean(dc[d], a, a + step) * (cd.pulse_mean(dc["pulse"], a, a + step, d) if "pulse" in dc else 1) for a in t]
    return t / 60, q * np.array(k)


def clean(ax):
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)


# ------------------------------------------------------------------ 0 the new road
def road():
    mp = json.load(open(os.path.join(ROOT, "sumo", "network", "source", "corridor_v2_map.json"), encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(15.5, 4.4))
    for r in mp["roads"]:
        p = np.array(r["points"]) / 1000
        c = GREY if not r["link"] else BLUE if r["end"]["type"] == "main" else ORANGE
        ax.plot(p[:, 0], p[:, 1], color=c, lw=0.8 + 0.9 * max(r["lanes"]), zorder=2 if r["link"] else 1, solid_capstyle="round")
    for d, m in mp["main"].items():
        p, q = np.array(m["median_edge"]) / 1000, np.array(m["right"])
        p = p + q / np.linalg.norm(q, axis=1)[:, None] * 0.0064
        ax.plot(p[:, 0], p[:, 1], color=INK, lw=2.6, zorder=3)
    base = {d: (np.array(m["u"]), np.array(m["median_edge"]) / 1000) for d, m in mp["main"].items()}
    for i, (km, n) in enumerate(MARKS["east"]):
        u, p = base["east"]
        x, y = np.interp(km * 1000, u, p[:, 0]), np.interp(km * 1000, u, p[:, 1])
        ax.annotate(n, (x, y), (x, y + 0.62), ha="center", fontsize=10.5, fontweight="bold", arrowprops=dict(arrowstyle="-", color=GREY))
    for c, l in ((INK, "main road, 4 lanes per direction"), (BLUE, "ramps that join"), (ORANGE, "exits"), (GREY, "side roads")):
        ax.plot([], [], color=c, lw=2.5, label=l)
    ax.legend(loc="lower right", ncol=4)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    clean(ax)
    x0, y0 = ax.get_xlim()[0] + 0.1, ax.get_ylim()[0] + 0.05
    ax.plot([x0, x0 + 1], [y0, y0], color=INK, lw=2)
    ax.text(x0 + 0.5, y0 + 0.04, "1 km", ha="center", fontsize=9)
    n_in = len({r["main_edge"] for r in COR["ramps"] if r["kind"] == "in"})
    n_out = len({r["main_edge"] for r in COR["ramps"] if r["kind"] == "out"})
    head(fig, "The road used from Category 5 on: map version 2",
         f"{LENGTH['east']:.1f} km, both directions start and end at the same cross-section. 7 interchanges, {n_in} places to join, {n_out} exits. "
         "Drawn from OpenStreetMap and simplified.", 0.97)
    save(fig, "0_road.png")


# ------------------------------------------------------------------ 1 demand
def demand():
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.7), sharey=True)
    for ax, b in zip(axes, BASE):
        t, q = planned(b, "east", 15)
        t2, q2 = planned(TWIN[b], "east", 60)
        ax.axvspan(0, WARM, color="#f1f1ee", lw=0)
        ax.plot(t2, q2 / 1000, color=GREY, lw=2, label="twin" + (" (both directions)" if b == "5.5" else ""))
        ax.plot(t, q / 1000, color=BLUE, lw=1.1 if b == "5.3" else 2, label="eastbound" if b == "5.5" else "scenario")
        if b == "5.5":
            t, q = planned(b, "west", 60)
            ax.plot(t, q / 1000, color=ORANGE, lw=2, label="westbound")
        ax.set_title(f"{b} " + TEXT[b].replace("\n", " "), fontsize=9.5)
        ax.set_xlabel("minute")
        ax.set_xlim(0, minutes(b))
        ax.legend(fontsize=8, loc="upper left", ncol=1 if b == "5.5" else 2)
    axes[2].set_xlim(15, 35)
    axes[2].set_xlabel("minute (20 of 75 shown)")
    axes[0].set_ylim(0, 11)
    axes[0].set_ylabel("vehicles entering the main road\n(thousand per hour and direction)")
    fig.tight_layout()
    head(fig, "1 · The traffic of the five scenarios", "Grey = twin with the same number of vehicles but without the change that is studied. Shaded = warm-up, not measured. "
         "The ramps follow the same curve, except in 5.3 and 5.4.", 1.07)
    save(fig, "1_demand.png")


# ------------------------------------------------------------------ 2 impact
def impact():
    panels = [("mean_delay_s", "Mean delay per vehicle (s)  ↓ better", "{:.0f}"),
              ("mean_jam_km", "Jammed road, mean over the run (km, < 30 km/h)  ↓", "{:.1f}"),
              ("near_misses", "Near misses (TTC < 1.5 s, 10% of vehicles)  ↓", "{:.0f}"),
              ("collisions_moving", "Collisions while moving (> 7 km/h)  ↓", "{:.0f}")]
    fig, axes = plt.subplots(2, 2, figsize=(15, 8.6))
    for ax, (k, t, f) in zip(axes.flat, panels):
        g = []
        for i, b in enumerate(BASE):
            g += [(i - 0.2, runs(TWIN[b]), GREY), (i + 0.2, runs(b), BLUE)]
        bars(ax, g, k, f)
        ax.set_title(t)
        ax.set_xticks(range(5), [f"{b}\n{TEXT[b]}" for b in BASE], fontsize=8.5)
    axes[0, 0].bar(0, 0, color=GREY, label="twin: the same number of vehicles, evenly spread")
    axes[0, 0].bar(0, 0, color=BLUE, label="scenario")
    axes[0, 0].legend(loc="upper right", fontsize=9)
    fig.tight_layout(h_pad=2.5)
    head(fig, "2 · What does it cost that traffic changes over time?",
         "The same number of vehicles, once with the change and once without it. Bar = mean of 10 seeds, dot = one seed. No speed control.", 1.035)
    save(fig, "2_impact.png")


# ------------------------------------------------------------------ 3 time-space
def ts_axes(ax, g, d, cmap=SPEED, lo=0, hi=85, dy=0.1, y=None):
    y = np.arange(g.shape[1] + 1) * dy if y is None else y
    im = ax.pcolormesh(np.arange(g.shape[0] + 1), y, g.T, cmap=cmap, vmin=lo, vmax=hi, rasterized=True)
    for km, n in MARKS[d]:
        ax.axhline(km, color=INK, lw=0.6, ls=(0, (2, 3)))
        ax.text(1.005, km, n, transform=ax.get_yaxis_transform(), fontsize=7.5, va="center")
    ax.set_ylim(0, LENGTH[d])
    return im


def time_space(codes, name, title, sub, seed=None):
    fig, axes = plt.subplots(len(codes), 2, figsize=(15.5, 2.6 * len(codes)), squeeze=False)
    for i, (c, lab) in enumerate(codes):
        for j, d in enumerate(DIRN):
            ax = axes[i, j]
            im = ts_axes(ax, grid(c, d, seed), d)
            ax.set_title(f"{lab} — {DIRN[d]}", fontsize=9.5)
            ax.set_xlim(5, minutes(c))
            if j == 0:
                ax.set_ylabel("km travelled")
            if i == len(codes) - 1:
                ax.set_xlabel("minute of the simulation")
    fig.tight_layout(h_pad=1.2, w_pad=5)
    fig.colorbar(im, ax=axes, shrink=0.4, pad=0.11, aspect=30).set_label("mean speed (km/h); dark red = standing")
    head(fig, title, sub, 1.01)
    save(fig, name)


# ------------------------------------------------------------------ 4 over time
def over_time():
    fig, axes = plt.subplots(5, 2, figsize=(15.5, 15))
    for i, b in enumerate(BASE):
        for j, d in enumerate(DIRN):
            ax, nt = axes[i, j], minutes(b)
            for c, l, col in ((TWIN[b], "twin", AQUA), *((b + s, l, col) for s, l, col in CTL)):
                y = over(c, f"jam_{d}")
                if not len(y):
                    continue
                if c == b:
                    ax.fill_between(range(nt), y.min(0), y.max(0), color=col, alpha=0.25, lw=0)
                ax.plot(range(nt), y.mean(0), color=col, lw=2, ls="--" if l == "twin" else "-", label=l)
            ax.set_ylim(0, max(0.5, ax.get_ylim()[1]))
            ax2 = ax.twinx()
            t, q = planned(b, d, 120)
            ax2.plot(t, q / 1000, color=INK2, lw=1, ls=":")
            ax2.set_ylim(0, 11)
            ax2.set_ylabel("entering (1,000 veh/h, dotted)", fontsize=8)
            ax2.spines["right"].set_visible(True)
            ax.set_xlim(WARM, nt)
            ax.set_title(f"{b} " + TEXT[b].replace("\n", " ") + f" — {DIRN[d]}", fontsize=9.5)
            ax.set_ylabel("jammed road (km)")
    axes[0, 0].legend(loc="upper left", fontsize=8.5)
    for ax in axes[-1]:
        ax.set_xlabel("minute of the simulation")
    fig.tight_layout(h_pad=1.4)
    head(fig, "4 · When does the jam start, and how long does it stay?",
         "Length of road slower than 30 km/h. Line = mean of 10 seeds; grey band = lowest to highest seed without control.", 1.01)
    save(fig, "4_over_time.png")


# ------------------------------------------------------------------ 5 limits
def limits():
    fig, axes = plt.subplots(3, 2, figsize=(15.5, 8.4), sharex=False)
    for ax, (c, d, t) in zip(axes.flat, [("5.1_vsl", "east", "5.1 morning, segment speed control"), ("5.1_pred", "east", "5.1 morning, predictive"),
                                         ("5.2_vsl", "east", "5.2 evening, segment speed control"), ("5.2_pred", "east", "5.2 evening, predictive"),
                                         ("5.5_vsl", "east", "5.5 full direction, segment speed control"),
                                         ("5.5_vsl", "west", "5.5 quiet direction, segment speed control")]):
        g = over(c, f"limit_{d}").mean(0)
        y = [s["start_m"] / 1000 for s in SEGS[d]] + [LENGTH[d]]
        im = ts_axes(ax, g, d, cmap="Blues_r", lo=45, hi=82, y=y)
        ax.set_title(f"{t} — {'eastbound' if d == 'east' else 'westbound'}", fontsize=9.5)
        ax.set_xlim(WARM, minutes(c))
        ax.set_ylabel("km travelled")
    for ax in axes[-1]:
        ax.set_xlabel("minute of the simulation")
    fig.tight_layout(h_pad=1.2, w_pad=5)
    fig.colorbar(im, ax=axes, shrink=0.5, pad=0.11, aspect=30).set_label("speed limit shown (km/h), mean of 10 seeds")
    head(fig, "5 · Where and when does the control lower the limit?", "White = the legal limit of 82 km/h. Dark = a lower limit in most seeds.", 1.02)
    save(fig, "5_limits.png")


# ------------------------------------------------------------------ 6 solutions + certainty
def solutions():
    panels = [("mean_delay_s", "Mean delay per vehicle (s)  ↓", "{:.0f}"), ("mean_jam_km", "Jammed road (km)  ↓", "{:.1f}"),
              ("near_misses", "Near misses (10% of vehicles)  ↓", "{:.0f}"), ("collisions_moving", "Collisions while moving  ↓", "{:.0f}")]
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 8.4))
    for ax, (k, t, f) in zip(axes.flat, panels):
        bars(ax, [(i * 1.5 + 0.4 * j, runs(b + s), c) for i, b in enumerate(BASE) for j, (s, _, c) in enumerate(CTL)], k, f)
        ax.set_title(t)
        ax.set_xticks([i * 1.5 + 0.4 for i in range(5)], [f"{b}\n{TEXT[b]}" for b in BASE], fontsize=8.5)
    for _, l, c in CTL:
        axes[0, 0].bar(0, 0, color=c, label=l)
    fig.tight_layout(h_pad=2)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper right", ncol=3, bbox_to_anchor=(0.99, 1.075))
    head(fig, "6 · Does speed control help when traffic changes?", "The same traffic with and without control. Bar = mean of 10 seeds, dot = one seed.", 1.045)
    save(fig, "6_solutions.png")


def lost_time(r):
    """Hours lost on the main road against 82 km/h: in queues (100 m cells slower than 30 km/h) and in slow but moving traffic."""
    c = pd.read_csv(os.path.join(r["dir"], "cell_metrics.csv"))
    c = c[c["sim_time_s"] >= WARM * 60]
    h = c["vehicles"] * 10 / 3600 * (1 - c["mean_speed_kmh"].clip(upper=82) / 82)
    q = c["mean_speed_kmh"] < 30
    return h[q].sum(), h[~q].sum()


def losses():
    fig, ax = plt.subplots(figsize=(12.5, 4.6))
    tab = []
    for i, b in enumerate(BASE):
        for j, (s, l, col) in enumerate(CTL):
            v = np.array([lost_time(r) for r in runs(b + s)])
            q, m = v.mean(0)
            x = i * 1.5 + 0.4 * j
            ax.bar(x, q, width=0.36, color=INK2, lw=0)
            ax.bar(x, m, bottom=q, width=0.36, color=col, lw=0)
            ax.text(x, q + m, f"{q + m:.0f}", ha="center", va="bottom", fontsize=8.5)
            tab.append({"scenario": b, "control": s[1:] or "none", "in_queues_vehh": round(q, 1), "moving_slowly_vehh": round(m, 1), "seeds": len(v)})
    ax.bar(0, 0, color=INK2, label="standing or creeping in a queue (< 30 km/h)")
    for _, l, c in CTL:
        ax.bar(0, 0, color=c, label=f"moving, but slower than 82 km/h: {l}")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.35)
    ax.set_xticks([i * 1.5 + 0.4 for i in range(5)], [f"{b}\n{TEXT[b]}" for b in BASE], fontsize=8.5)
    ax.set_ylabel("vehicle hours lost on the main road")
    head(fig, "6d · Where is the time lost?", "Both directions together, mean of 10 seeds.", 1.0)
    save(fig, "6d_lost_time.png")
    pd.DataFrame(tab).to_csv(f"{FIG}/lost_time.csv", index=False)


def why(code="5.2", d="east", t0=WARM, t1=WARM + 45):
    """Mean over the first 45 min of 5.2 (evening peak): speed and limit along the road; vehicles leaving the road over time."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 4.8), gridspec_kw={"width_ratios": [1.5, 1]})
    tab = {}
    for suffix, l, col in CTL[:2]:
        prof, lim, out = [], [], []
        for r in runs(code + suffix):
            g = pd.read_csv(os.path.join(r["dir"], "segment_metrics.csv"), usecols=["sim_time_s", "direction", "start_km", "mean_speed_kmh", "flow_veh_h"])
            g = g[g["direction"] == d]
            w = g[(g["sim_time_s"] > t0 * 60) & (g["sim_time_s"] <= t1 * 60)]
            prof.append(w.groupby("start_km")["mean_speed_kmh"].mean())
            last = g[g["start_km"] == g["start_km"].max()]
            out.append(last.groupby((last["sim_time_s"] - 1) // 300)["flow_veh_h"].mean())
            if suffix:
                c = pd.read_csv(os.path.join(r["dir"], "control_log.csv"), usecols=["sim_time_s", "segment_id", "safe_limit_kmh"])
                c = c[c["segment_id"].str.startswith(d) & (c["sim_time_s"] > t0 * 60) & (c["sim_time_s"] <= t1 * 60)]
                lim.append(c.groupby("segment_id")["safe_limit_kmh"].mean().values)
        prof, out = pd.concat(prof, axis=1).mean(axis=1), pd.concat(out, axis=1).mean(axis=1)
        axes[0].plot(prof.index + 0.25, prof.values, color=col, lw=2.2, marker="o", ms=4, label=f"driven speed, {l}")
        axes[1].plot(out.index * 5 + 5, out.values, color=col, lw=2.2, label=l)
        if lim:
            axes[0].step(list(prof.index) + [LENGTH[d]], list(np.mean(lim, 0)) + [np.mean(lim, 0)[-1]], where="post", color=col, lw=1.5, ls="--",
                         label="limit shown by the control")
        tab[l] = {"slow_segments_below_55": int((prof < 55).sum()), "mean_speed_kmh": round(prof.mean(), 1),
                  "outflow_veh_h": round(out[(out.index * 5 >= t0) & (out.index * 5 < t1)].mean())}
    axes[0].axhline(55, color=INK2, lw=0.8, ls=":", label="below 55 km/h the rule shows 60 upstream")
    axes[0].set(xlabel="km travelled", ylabel="km/h", ylim=(30, 100), title=f"{code}, peak ({t0}–{t1} min): speed along the road")
    axes[0].legend(fontsize=8.5, loc="upper center", ncol=2)
    axes[1].set(xlabel="minute of the simulation", ylabel="vehicles per hour", title="Vehicles leaving the road at its end", xlim=(WARM, minutes(code)))
    axes[1].set_ylim(0)
    axes[1].legend(fontsize=9)
    for ax in axes:
        clean(ax)
    fig.tight_layout(w_pad=3)
    head(fig, "6e · Why does the control cost time?", "Every merge has a short slow stretch. The rule takes it for a jam and slows the free road before it.", 1.06)
    save(fig, "6e_why.png")
    pd.DataFrame(tab).T.to_csv(f"{FIG}/why.csv")


COMP = [(b, b + s) for b in BASE for s in ("_vsl", "_pred")]


def paired():
    keys = [("mean_delay_s", "delay"), ("near_misses", "near misses"), ("collisions_moving", "moving collisions")]
    tab = []
    for a, b in [(TWIN[x], x) for x in BASE] + COMP + [(b + "_vsl", b + "_pred") for b in BASE]:
        A, B = ({r["seed"]: r for r in runs(c)} for c in (a, b))
        for k in [k for k, _ in keys] + ["mean_jam_km", "ramp_delay_s", "speed_east_kmh", "speed_west_kmh", "needless_limit_segmin",
                                         "limit_changes", "limit_reversals"]:
            d = [B[s][k] - A[s][k] for s in sorted(A) if s in B]
            m, h, base = np.mean(d), T95[len(d)] * np.std(d, ddof=1) / len(d) ** 0.5, np.mean([r[k] for r in A.values()])
            tab.append({"from": a, "to": b, "measure": k, "from_mean": round(base, 3), "diff": round(m, 3), "low": round(m - h, 3),
                        "high": round(m + h, 3), "percent": round(100 * m / base, 1) if base else "", "seeds": len(d)})
    with open(f"{FIG}/paired.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.4), sharey=True)
    for ax, (k, t) in zip(axes, keys):
        ax.axvline(0, color=INK2, lw=1)
        for i, (a, b) in enumerate(COMP):
            r = next(x for x in tab if (x["from"], x["to"], x["measure"]) == (a, b, k))
            s = 100 / (r["from_mean"] or 1)
            sure = r["low"] > 0 or r["high"] < 0
            ax.plot([r["low"] * s, r["high"] * s], [i, i], color=BLUE if sure else GREY, lw=2.5)
            ax.scatter(r["diff"] * s, i, s=55, color=BLUE if sure else GREY, zorder=3, edgecolor="white")
            ax.text(r["diff"] * s, i - 0.2, f"{r['diff'] * s:+.0f}%", ha="center", va="bottom", fontsize=9)
        ax.set_title(f"Change in {t} (%)")
        ax.set_xlabel("← better      worse →")
    axes[0].set_yticks(range(len(COMP)), [f"{a}  {TEXT[a].replace(chr(10), ' ')}, " + ("predictive" if "pred" in b else "segment control") for a, b in COMP])
    axes[0].set_ylim(len(COMP) - 0.5, -0.8)
    fig.tight_layout(w_pad=2)
    head(fig, "6b · How sure are these effects?", "Difference between the same seeds with and without control; line = 95% interval. "
         "Blue: the interval does not touch zero. Grey: could be chance.", 1.05)
    save(fig, "6b_certainty.png")


# ------------------------------------------------------------------ 7 timing: early, needless, steady
def jam_window(jam, warm=WARM, km=0.3, stay=3):
    """First and last minute with at least `km` of jammed road for `stay` minutes in a row; (None, None) without one."""
    on = jam >= km
    hit = [m for m in range(warm, len(on) - stay + 1) if on[m:m + stay].all()]
    return (hit[0], hit[-1] + stay) if hit else (None, None)


def timing():
    tab = []
    for b in BASE:
        for s in ("", "_vsl", "_pred"):
            for r in runs(b + s):
                x = series(r)
                for d in DIRN:
                    a, z = jam_window(x[f"jam_{d}"])
                    low = np.flatnonzero((x[f"limit_{d}"] < 82).any(1))
                    low = low[low >= WARM]
                    tab.append({"scenario": b, "control": s[1:] or "none", "seed": r["seed"], "direction": d, "jam_start_min": a, "jam_end_min": z,
                                "first_limit_min": int(low[0]) if len(low) else None, "last_limit_min": int(low[-1]) + 1 if len(low) else None,
                                "jam_km_min": round(float(x[f"jam_{d}"][WARM:].sum()), 2),
                                "limit_segmin": int((x[f"limit_{d}"][WARM:] < 82).sum())})
    t = pd.DataFrame(tab)
    t.to_csv(f"{FIG}/timing.csv", index=False)
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6))
    for ax, (k, title, f) in zip(axes, (("needless_limit_segmin", "Lowered limit although the road is free\n(segment-minutes)  ↓", "{:.0f}"),
                                        ("limit_changes", "Limit changes per run  ↓ steadier", "{:.0f}"),
                                        ("limit_reversals", "Changes of mind within 5 minutes  ↓", "{:.0f}"))):
        bars(ax, [(i + 0.4 * (j - 0.5), runs(b + s), c) for i, b in enumerate(BASE) for j, (s, _, c) in enumerate(CTL[1:])], k, f)
        ax.set_title(title)
        ax.set_xticks(range(5), [f"{b}\n{TEXT[b]}" for b in BASE], fontsize=7.6)
    for _, l, c in CTL[1:]:
        axes[0].bar(0, 0, color=c, label=l)
    axes[0].legend(fontsize=8.5, loc="upper right")
    fig.tight_layout(w_pad=2)
    head(fig, "7 · Is the control only there when it is needed, and is it steady?",
         "Free road = at least 70 km/h in the segment and in the next two. Both directions, bar = mean of 10 seeds.", 1.06)
    save(fig, "7_timing.png")


# ------------------------------------------------------------------ 8 platoons
def platoons():
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 7.4), sharex="col")
    for i, (c, l) in enumerate(((TWIN["5.3"], "evenly arriving vehicles"), ("5.3", "platoons"))):
        r = next(r for r in runs(c) if r["seed"] == 1)
        x = pd.read_csv(os.path.join(r["dir"], "segment_metrics.csv"))
        ax = axes[i, 0]
        for q, col in ((1, INK2), (7, BLUE), (15, ORANGE)):
            s = SEGS["east"][q - 1]
            y = x[x["segment_id"] == s["segment_id"]]
            y = y[(y["sim_time_s"] > 1500) & (y["sim_time_s"] <= 2700)]
            ax.plot(y["sim_time_s"] / 60, y["flow_veh_h"].rolling(3, center=True).mean() / 1000, color=col, lw=1.6,
                    label=f"km {s['start_m'] / 1000:.0f}–{s['end_m'] / 1000:.1f}")
        ax.set_title(f"{l}: flow at three places (seed 1, eastbound)", fontsize=9.5)
        ax.set_ylabel("1,000 vehicles per hour")
        ax.set_ylim(0, 11)
        ax.legend(ncol=3, fontsize=8.5, loc="upper right")
        axes[i, 1].set_title(f"{l}: spread of the flow along the road", fontsize=9.5)
        for d, col in (("east", BLUE), ("west", ORANGE)):
            per = []
            for r in runs(c):
                x = pd.read_csv(os.path.join(r["dir"], "segment_metrics.csv"), usecols=["sim_time_s", "segment_id", "direction", "flow_veh_h"])
                x = x[(x["direction"] == d) & (x["sim_time_s"] > 900)]
                p = x.pivot(index="sim_time_s", columns="segment_id", values="flow_veh_h").rolling(3).mean()
                per.append((p.std() / p.mean() * 100).to_numpy())
            per = np.array(per)
            km = [s["start_m"] / 1000 + 0.25 for s in SEGS[d]]
            axes[i, 1].fill_between(km, per.min(0), per.max(0), color=col, alpha=0.2, lw=0)
            axes[i, 1].plot(km, per.mean(0), color=col, lw=2, label="eastbound" if d == "east" else "westbound")
        axes[i, 1].set_ylim(0, 90)
        axes[i, 1].set_ylabel("spread of the 30 s flow (% of the mean)")
        axes[i, 1].legend(fontsize=8.5)
    axes[1, 0].set_xlabel("minute of the simulation")
    axes[1, 1].set_xlabel("km travelled")
    fig.tight_layout()
    head(fig, "8 · What happens to a platoon on its way?", "Vehicles enter in groups (one minute dense, one minute thin); the mean flow is the same in both rows. "
         "Right: mean of 10 seeds, band = lowest to highest.", 1.02)
    save(fig, "8_platoons.png")


# ------------------------------------------------------------------ 9 sweep
def sweep():
    qs, ms, out = (5100, 5500, 5900, 6300), (15, 30, 60), []
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 3.7))
    for ax, (k, t, vmax, f) in zip(axes, (("delay_peak_s", "Mean delay, vehicles that start in the last 25 min (s)", 200, "{:.0f}"),
                                          ("jam_km", "Jammed road in the last 25 min (km, both directions)", 4, "{:.1f}"),
                                          ("near_h", "Near misses per hour (10% of vehicles)", 1500, "{:.0f}"))):
        M = np.full((3, 4), np.nan)
        for i, m in enumerate(ms):
            for j, q in enumerate(qs):
                v = []
                for r in runs(f"sweep5/p{q}_r{m}"):
                    nt = minutes(r["scenario"])
                    if k == "delay_peak_s":
                        x = pd.read_csv(os.path.join(r["dir"], "trip_timeline.csv"))
                        x = x[x["minute"] >= nt - 25]
                        v.append((x["trips"] * x["mean_delay_s"]).sum() / x["trips"].sum())
                    elif k == "jam_km":
                        s = series(r)
                        v.append(sum(s[f"jam_{d}"][nt - 25:].mean() for d in DIRN))
                    else:
                        v.append(r["near_misses"] / (nt - WARM) * 60)
                if v:
                    M[i, j] = np.mean(v)
                    out.append({"peak_veh_h": q, "rise_min": m, "measure": k, "mean": round(M[i, j], 2), "min": round(min(v), 2),
                                "max": round(max(v), 2), "seeds": len(v)})
        ax.imshow(M, origin="lower", aspect="auto", cmap="Reds", vmin=0, vmax=vmax)
        for i in range(3):
            for j in range(4):
                if M[i, j] == M[i, j]:
                    ax.text(j, i, f.format(M[i, j]), ha="center", va="center", color="white" if M[i, j] > 0.55 * vmax else INK)
        ax.set_xticks(range(4), [f"{q:,}" for q in qs])
        ax.set_yticks(range(3), [f"{m} min" for m in ms])
        ax.set_xlabel("peak on the main road (veh/h per direction)")
        ax.set_title(t, fontsize=9.5)
        clean(ax)
    axes[0].set_ylabel("rise from 2,100 within")
    fig.tight_layout(w_pad=2)
    head(fig, "9 · How high and how fast may the morning traffic rise?", "From 2,100 veh/h to the peak, which then lasts 25 minutes. No control, mean of 3 seeds.", 1.08)
    save(fig, "9_sweep.png")
    with open(f"{FIG}/sweep.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


ALL = [*BASE, *TWIN.values(), *(b + s for b in BASE for s in ("_vsl", "_pred"))]


def tables():
    with open(f"{FIG}/summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "measure", "mean", "std", "min", "max", "seeds"])
        for c in sorted(ALL):
            rr = runs(c)
            for k in sorted({k for r in rr for k in r if isinstance(r[k], (int, float)) and k != "seed"}):
                v = [r[k] for r in rr if r.get(k) is not None]
                w.writerow([c, k, round(np.mean(v), 3), round(np.std(v, ddof=1), 3) if len(v) > 1 else "", min(v), max(v), len(v)])


# ------------------------------------------------------------------ one run
def per_run(code):
    r = next((x for x in runs(code) if x["seed"] == 1), None)
    if not r:
        return
    out = os.path.join(ROOT, "figures", code, os.path.basename(r["dir"]))
    os.makedirs(out, exist_ok=True)
    nt, tl = minutes(code), pd.read_csv(os.path.join(r["dir"], "ramp_timeline.csv"))
    fig, axes = plt.subplots(3, 2, figsize=(15.5, 10.5))
    for j, d in enumerate(DIRN):
        im = ts_axes(axes[0, j], grid(code, d, 1), d)
        axes[0, j].set_title(DIRN[d])
        axes[0, j].set_ylabel("km travelled")
        ax = axes[1, j]
        x = pd.read_csv(os.path.join(r["dir"], "segment_metrics.csv"))
        x = x[x["segment_id"] == f"{d}_S01"].groupby(x["sim_time_s"].sub(1).floordiv(60))["flow_veh_h"].mean()
        ax.plot(x.index, x / 1000, color=BLUE, lw=1.8, label="vehicles entering (first 500 m)")
        t, q = planned(code, d, 60)
        ax.plot(t, q / 1000, color=INK2, lw=1, ls=":", label="planned")
        ax.set_ylim(0, 10)
        ax.set_ylabel("1,000 vehicles per hour")
        ax.legend(fontsize=8.5, loc="lower left")
        ax.set_title("Traffic entering the main road")
        ax = axes[2, j]
        g = tl[tl["direction"] == d].groupby("ramp")
        top = g["queue_m"].max().sort_values(ascending=False).index[:4]
        for k, c in zip(top, (BLUE, ORANGE, AQUA, VIOLET)):
            y = g.get_group(k)
            ax.plot(y["sim_time_s"] / 60, y["queue_m"], color=c, lw=1.8, label=f"{y['area'].iloc[0]} km {y['km'].iloc[0]:.1f}")
        ax.set_ylim(0, max(50, tl[tl["ramp"].isin(top)]["queue_m"].max() * 1.1))
        ax.legend(fontsize=8.5)
        ax.set_ylabel("queue on the ramp (m)")
        ax.set_xlabel("minute of the simulation")
        ax.set_title("The four longest side-road queues")
        for i in range(3):
            axes[i, j].set_xlim(0, nt)
    fig.tight_layout(w_pad=5)
    fig.colorbar(im, ax=axes, shrink=0.4, pad=0.08).set_label("mean speed (km/h)")
    head(fig, f"{code} · {scen(code)['name']} (seed 1)",
         f"delay {r['mean_delay_s']:.0f} s/veh · speed east {r['speed_east_kmh']:.0f}, west {r['speed_west_kmh']:.0f} km/h · "
         f"longest jam east {r['max_jam_km_east']:.1f}, west {r['max_jam_km_west']:.1f} km", 1.02)
    fig.savefig(os.path.join(out, "1_overview.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


JOBS = {"road": road, "demand": demand, "impact": impact, "over_time": over_time, "limits": limits, "solutions": solutions, "paired": paired,
        "timing": timing, "platoons": platoons, "sweep": sweep, "losses": losses, "why": why, "tables": tables}


def job(n):
    if n == "ts":
        time_space([(b, f"{b} " + TEXT[b].replace("\n", " ")) for b in BASE], "3_time_space.png", "3 · Where and when does it jam?",
                   "Speed along the road over time, no control, mean of 10 seeds. A wedge that leans to the right and down is a queue growing backwards.")
    elif n == "ts_sol":
        time_space([(b + s, f"{b}, {l}") for b in ("5.1", "5.5") for s, l, _ in CTL], "6c_solutions_time_space.png",
                   "6c · What speed control changes on the road", "Mean of 10 seeds.")
    elif n.startswith("cache:"):
        for r in runs(n[6:]):
            series(r)
    elif n.startswith("run:"):
        per_run(n[4:])
    else:
        JOBS[n]()


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    sweeps = [f"sweep5/p{q}_r{m}" for q in (5100, 5500, 5900, 6300) for m in (15, 30, 60)]
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 6))) as ex:
        list(ex.map(job, ["cache:" + c for c in ALL + sweeps]))
        list(ex.map(job, sys.argv[1:] or ["ts", "ts_sol", *JOBS, *("run:" + c for c in ALL)]))
