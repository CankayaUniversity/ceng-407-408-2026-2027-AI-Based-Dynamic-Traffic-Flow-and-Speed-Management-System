"""
CATEGORY 4 FIGURES (ramps, weaving, lane drop)      python3 src/analysis/category4.py [figure ...]
-> figures/category4/*.png, summary.csv, paired.csv, sweep.csv and figures/<scenario>/<run>_s1/1_overview.png
Detailed figures of one run: run_figures.py.   Shared helpers: category3.py.
"""
import csv
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import category3 as W  # noqa: E402
from category3 import AQUA, BLUE, DIRN, GREY, INK, INK2, MARKS, ORANGE, ROOT, VIOLET, bars, head, np, plt, rows, runs, save  # noqa: E402

W.FIG = FIG = os.path.join(ROOT, "figures", "category4")
BASE = ["4.1", "4.2", "4.3", "4.4", "4.5", "4.6"]
TWIN = {"4.1": "4.1_none", "4.2": "4.2_none", "4.3": "4.3_open", "4.4": "4.4_none", "4.5": "4.5_open", "4.6": "4.6_none"}
TEXT = {"4.1": "light ramp\ncalm drivers", "4.2": "busy on-ramp\npeak, mixed", "4.3": "off-ramp queue\nreaches the road",
        "4.4": "weaving in 100 m\naggressive", "4.5": "three lanes\nbecome two", "4.6": "sudden wave\nfrom the ramp"}
# place studied: km of the ramp / weaving section / lane drop
SPOT = {"4.1": {"east": (4.81, 4.99), "west": (2.69, 2.87)}, "4.3": {"east": (6.12, 6.17), "west": (3.92, 3.97)},
        "4.4": {"east": (4.50, 4.60), "west": (2.52, 2.61)}, "4.5": {"east": (2.5, 3.0), "west": (5.0, 5.35)}}
SPOT["4.2"] = SPOT["4.6"] = SPOT["4.1"]
T95 = 2.262                                                              # t value, 10 seeds


def impact():
    panels = [("mean_delay_s", "Mean delay per vehicle (s)  ↓ better", "{:.0f}"),
              ("mean_jam_km", "Jammed road, mean over the hour (km, < 30 km/h)  ↓", "{:.1f}"),
              ("near_misses", "Near misses (TTC < 1.5 s, 10% of vehicles)  ↓", "{:.0f}"),
              ("collisions_moving", "Collisions while moving (> 7 km/h)  ↓", "{:.0f}")]
    fig, axes = plt.subplots(2, 2, figsize=(15, 8.6))
    for ax, (k, t, f) in zip(axes.flat, panels):
        g = []
        for i, b in enumerate(BASE):
            g += [(i - 0.2, runs(TWIN[b]), GREY), (i + 0.2, runs(b), BLUE)]
        bars(ax, g, k, f)
        ax.set_title(t)
        ax.set_xticks(range(6), [f"{b}\n{TEXT[b]}" for b in BASE], fontsize=8.5)
    axes[0, 0].bar(0, 0, color=GREY, label="twin: the same traffic without the studied thing")
    axes[0, 0].bar(0, 0, color=BLUE, label="scenario")
    axes[0, 0].legend(loc="upper left", fontsize=9)
    fig.tight_layout(h_pad=2.5)
    head(fig, "1 · What does one ramp, one weaving section or one lost lane cost?",
         "Bar = mean of 10 seeds, dot = one seed. Twins: 4.1, 4.2, 4.4 no ramp traffic; 4.3 off-ramp open; 4.5 three lanes; 4.6 no wave.", 1.035)
    save(fig, "1_impact.png")


def profiles():
    fig, axes = plt.subplots(6, 2, figsize=(15, 14), sharex=True, sharey=True)
    for i, b in enumerate(BASE):
        for j, d in enumerate(("east", "west")):
            ax = axes[i, j]
            ax.axvspan(*SPOT[b][d], color="#f6d9c8", lw=0)
            for c, col, l in ((TWIN[b], GREY, "twin"), (b, BLUE, "scenario")):
                per = []
                for r in runs(c):
                    vk, vh = np.zeros(90), np.zeros(90)
                    for x in rows(f"{r['dir']}/cell_metrics.csv"):
                        if x["direction"] == d and 900 <= float(x["sim_time_s"]) < 4500:
                            k = int(round(float(x["start_km"]) * 10))
                            if k < 90:
                                vh[k] += int(x["vehicles"])
                                vk[k] += int(x["vehicles"]) * float(x["mean_speed_kmh"])
                    per.append(np.where(vh > 0, vk / np.maximum(vh, 1), np.nan))
                per, x = np.array(per)[:, :88], np.arange(88) / 10 + 0.05
                ax.fill_between(x, per.min(0), per.max(0), color=col, alpha=0.2, lw=0)
                ax.plot(x, per.mean(0), color=col, lw=2, label=l)
            ax.set_title(f"{b} {TEXT[b].replace(chr(10), ' ')} — {DIRN[d]}", fontsize=9.5)
            ax.set_ylim(0, 105)
            ax.set_xlim(0, 8.9)
            if j == 0:
                ax.set_ylabel("km/h")
    axes[0, 0].legend(loc="lower left", ncol=2, fontsize=9)
    for ax in axes[-1]:
        ax.set_xlabel("km travelled")
    fig.tight_layout(h_pad=1.2)
    head(fig, "3 · Where is the speed lost? Mean speed along the road",
         "Orange band = the ramp, weaving section or lane drop that is studied. Line = mean of 10 seeds, band = lowest to highest seed.", 1.02)
    save(fig, "3_speed_profile.png")


def sweep():
    qs, rs = (3600, 4200, 4800, 5400), (600, 900, 1200, 1500)
    out = []
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.2))
    for ax, (k, t, vmax) in zip(axes, (("mean_delay_s", "Mean delay per vehicle (s)", 160), ("speed_west_kmh", "Speed westbound (km/h)", 85),
                                       ("near_misses", "Near misses in 45 min (10% of vehicles)", 900))):
        M = np.array([[np.mean([r[k] for r in runs(f"sweep4/q{q}_r{a}")]) for q in qs] for a in rs])
        low = k.startswith("speed")
        ax.imshow(M, origin="lower", aspect="auto", cmap="Reds_r" if low else "Reds", vmin=0, vmax=vmax)
        for i, a in enumerate(rs):
            for j, q in enumerate(qs):
                out.append({"main_veh_h": q, "ramp_veh_h": a, "measure": k, "mean": round(M[i, j], 2), "seeds": 3})
                dark = M[i, j] < 0.42 * vmax if low else M[i, j] > 0.55 * vmax
                ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", color="white" if dark else INK)
        ax.set_xticks(range(4), [f"{q:,}" for q in qs])
        ax.set_yticks(range(4), [f"{a:,}" for a in rs])
        ax.set_xlabel("main road (veh/h per direction)")
        ax.set_title(t)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    axes[0].set_ylabel("one on-ramp (veh/h)")
    fig.tight_layout(w_pad=2)
    head(fig, "4 · How much can one on-ramp add before the road slows down?",
         "One ramp per direction (Bilkent eastbound, ODTÜ westbound), all other side roads empty, 45 minutes, mean of 3 seeds.", 1.06)
    save(fig, "4_ramp_limit.png")
    with open(f"{FIG}/sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


def over_time():
    fig, axes = plt.subplots(2, 2, figsize=(15, 7.6), sharex=True)
    jobs = [("4.3", "east", "4.3 eastbound: ODTÜ off-ramp blocked", (25, 45), ("_open", "", "_vsl")),
            ("4.3", "west", "4.3 westbound: Bilkent off-ramp blocked", (25, 45), ("_open", "", "_vsl")),
            ("4.6", "east", "4.6 eastbound: wave from Bilkent", (25, 35), ("_none", "", "_vsl", "_pred")),
            ("4.6", "west", "4.6 westbound: wave from ODTÜ", (25, 35), ("_none", "", "_vsl", "_pred"))]
    sty = {"_open": (GREY, "twin"), "_none": (GREY, "twin"), "": (BLUE, "no control"), "_vsl": (ORANGE, "speed control"),
           "_pred": (VIOLET, "predictive control")}
    for ax, (b, d, t, (a, z), var) in zip(axes.flat, jobs):
        ax.axvspan(a, z, color="#f1f1ee", lw=0)
        ax.text((a + z) / 2, 0.97, "disturbance", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.5, color=INK2)
        for s in var:
            per = []
            for r in runs(b + s):
                j = np.zeros(75)
                for x in rows(f"{r['dir']}/cell_metrics.csv"):
                    m = int(float(x["sim_time_s"]) // 60)
                    if x["direction"] == d and float(x["mean_speed_kmh"]) < 30 and m < 75:
                        j[m] += 0.1 / 6
                per.append(j)
            per = np.array(per)
            c, l = sty[s]
            if s in ("", "_open", "_none"):
                ax.fill_between(range(75), per.min(0), per.max(0), color=c, alpha=0.18, lw=0)
            ax.plot(range(75), per.mean(0), color=c, lw=2, label=l)
        ax.set_xlim(10, 74)
        ax.set_ylim(0)
        ax.set_title(t)
        ax.set_ylabel("jammed road (km)")
        ax.legend(loc="upper left", fontsize=8.5)
    for ax in axes[1]:
        ax.set_xlabel("minute of the simulation")
    fig.tight_layout()
    head(fig, "5 · How long does one disturbance last?",
         "Length of road slower than 30 km/h. Line = mean of 10 seeds; band (twin and no control) = lowest to highest seed.", 1.02)
    save(fig, "5_over_time.png")


SOL = ["4.2", "4.3", "4.4", "4.5", "4.6"]


def solutions():
    panels = [("mean_delay_s", "Mean delay per vehicle (s)  ↓", "{:.0f}"), ("mean_jam_km", "Jammed road (km)  ↓", "{:.1f}"),
              ("near_misses", "Near misses (10% of vehicles)  ↓", "{:.0f}"), ("collisions_moving", "Collisions while moving  ↓", "{:.0f}")]
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 8.4))
    for ax, (k, t, f) in zip(axes.flat, panels):
        g = []
        for i, b in enumerate(SOL):
            var = (("", GREY), ("_vsl", BLUE)) + ((("_pred", ORANGE),) if b == "4.6" else ())
            g += [(i * 1.35 + 0.4 * j, runs(b + s), c) for j, (s, c) in enumerate(var)]
        bars(ax, g, k, f)
        ax.set_title(t)
        ax.set_xticks([i * 1.35 + (0.4 if b == "4.6" else 0.2) for i, b in enumerate(SOL)],
                      [f"{b}\n{TEXT[b]}" for b in SOL], fontsize=8.5)
    for l, c in (("no control", GREY), ("segment speed control", BLUE), ("predictive speed control (4.6 only)", ORANGE)):
        axes[0, 0].bar(0, 0, color=c, label=l)
    fig.tight_layout(h_pad=2)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper right", ncol=3, bbox_to_anchor=(0.99, 1.075))
    head(fig, "6 · Does segment speed control help at ramps and lane drops?",
         "The same traffic with and without control. Bar = mean of 10 seeds, dot = one seed.", 1.045)
    save(fig, "6_solutions.png")


def paired():
    """Difference per seed with 95% interval -> paired.csv and a forest plot."""
    keys = [("mean_delay_s", "delay"), ("collisions_moving", "moving collisions"), ("near_misses", "near misses")]
    comp = [(b, b + "_vsl") for b in SOL] + [("4.6", "4.6_pred")]
    tab = []
    for a, b in [(TWIN[x], x) for x in BASE] + comp + [("4.4_mixed", "4.4"), ("4.6_vsl", "4.6_pred")]:
        A, B = ({r["seed"]: r for r in runs(c)} for c in (a, b))
        for k in [k for k, _ in keys] + ["mean_jam_km", "ramp_delay_s", "speed_east_kmh", "speed_west_kmh"]:
            d = [B[s][k] - A[s][k] for s in sorted(A) if s in B]
            m, h, base = np.mean(d), T95 * np.std(d, ddof=1) / len(d) ** 0.5, np.mean([r[k] for r in A.values()])
            tab.append({"from": a, "to": b, "measure": k, "from_mean": round(base, 3), "diff": round(m, 3), "low": round(m - h, 3),
                        "high": round(m + h, 3), "percent": round(100 * m / base, 1) if base else ""})
    with open(f"{FIG}/paired.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 3.9), sharey=True)
    for ax, (k, t) in zip(axes, keys):
        ax.axvline(0, color=INK2, lw=1)
        for i, (a, b) in enumerate(comp):
            r = next(x for x in tab if (x["from"], x["to"], x["measure"]) == (a, b, k))
            s = 100 / r["from_mean"]
            sure = r["low"] > 0 or r["high"] < 0
            ax.plot([r["low"] * s, r["high"] * s], [i, i], color=BLUE if sure else GREY, lw=2.5)
            ax.scatter(r["diff"] * s, i, s=55, color=BLUE if sure else GREY, zorder=3, edgecolor="white")
            ax.text(r["diff"] * s, i - 0.2, f"{r['diff'] * s:+.0f}%", ha="center", va="bottom", fontsize=9)
        ax.set_title(f"Change in {t} (%)")
        ax.set_xlabel("← better      worse →")
    axes[0].set_yticks(range(len(comp)), [f"{a}  {TEXT[a].replace(chr(10), ' ')}" + (", predictive" if "pred" in b else "") for a, b in comp])
    axes[0].set_ylim(len(comp) - 0.5, -0.7)
    fig.tight_layout(w_pad=2)
    head(fig, "6b · How sure are these effects?", "Difference between the same seeds with and without control; line = 95% interval. "
         "Blue: the interval does not touch zero. Grey: could be chance.", 1.06)
    save(fig, "6b_certainty.png")


def weaving():
    fig, axes = plt.subplots(1, 4, figsize=(15.5, 4.2))
    var = [("4.4_none", "no joining\nor leaving", GREY), ("4.4", "aggressive", BLUE), ("4.4_mixed", "mixed\ndrivers", ORANGE)]
    for ax, (k, t, f) in zip(axes, (("mean_delay_s", "Mean delay (s)", "{:.0f}"), ("ramp_delay_s", "Delay on the joining road (s)", "{:.0f}"),
                                    ("near_misses", "Near misses", "{:.0f}"), ("missed_turns", "Missed exits", "{:.0f}"))):
        bars(ax, [(i * 0.6, runs(c), col) for i, (c, _, col) in enumerate(var)], k, f)
        ax.set_xticks([0, 0.6, 1.2], [l for _, l, _ in var])
        ax.set_title(t)
    fig.tight_layout(w_pad=2)
    head(fig, "7 · Weaving: joining and leaving vehicles cross within 100 m", "4.4: the cloverleaf loops at Bilkent (eastbound) and ODTÜ (westbound). "
         "\"No joining or leaving\" has aggressive drivers too. Bar = mean of 10 seeds.", 1.06)
    save(fig, "7_weaving.png")


def motorcycles():
    codes = ["4.2", "4.3", "4.4_mixed", "4.5", "4.6"]
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    for j, (k, c, l) in enumerate((("queue_speed_car_kmh", GREY, "cars"), ("queue_speed_moto_kmh", BLUE, "motorcycles and couriers"))):
        bars(ax, [(i + (j - 0.5) * 0.4, runs(b), c) for i, b in enumerate(codes)], k)
        ax.bar(0, 0, color=c, label=l)
    ax.set_ylim(0, 40)
    ax.set_xticks(range(len(codes)), codes)
    ax.set_ylabel("speed inside the queue (km/h)")
    ax.legend(ncol=2, loc="upper right")
    head(fig, "8 · Motorcycles filter past the queue", "Places and minutes where traffic is slower than 20 km/h and both kinds are present. "
         "Bar = mean, dot = one seed.", 1.0)
    save(fig, "8_motorcycles.png")


def tables():
    codes = sorted({*BASE, *TWIN.values(), *(b + "_vsl" for b in SOL), "4.6_pred", "4.4_mixed"})
    with open(f"{FIG}/summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "measure", "mean", "std", "min", "max", "seeds"])
        for c in codes:
            rr = runs(c)
            for k in sorted({k for r in rr for k in r if isinstance(r[k], (int, float)) and k != "seed"}):
                v = [r[k] for r in rr if r.get(k) is not None]
                w.writerow([c, k, round(np.mean(v), 3), round(np.std(v, ddof=1), 3) if len(v) > 1 else "", min(v), max(v), len(v)])


JOBS = {"impact": impact, "profiles": profiles, "sweep": sweep, "over_time": over_time, "solutions": solutions, "paired": paired,
        "weaving": weaving, "motorcycles": motorcycles, "tables": tables}
ALL = sorted({*BASE, *TWIN.values(), *(b + "_vsl" for b in SOL), "4.6_pred", "4.4_mixed"})


def job(n):
    if n == "ts":
        W.time_space([(b, f"{b} " + TEXT[b].replace("\n", " ")) for b in BASE], "2_time_space.png",
                     "2 · How does the jam spread? Speed along the road over time", "Mean of 10 seeds. A wedge that leans to the right and down is a queue "
                     "growing backwards.")
    elif n == "ts_sol":
        W.time_space([("4.5", "4.5, no control"), ("4.5_vsl", "4.5, segment speed control"), ("4.2", "4.2, no control"),
                      ("4.2_vsl", "4.2, segment speed control")], "6c_solutions_time_space.png", "6c · What speed control changes on the road",
                     "Mean of 10 seeds. The slow zone before the jam is wanted: drivers are slowed early.")
    elif n.startswith("run:"):
        c = n[4:]
        W.per_run(c, "")
    else:
        JOBS[n]()


if __name__ == "__main__":
    os.makedirs(FIG, exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(job, sys.argv[1:] or ["profiles", "ts", "ts_sol", *JOBS.keys() - {"profiles"}, *("run:" + c for c in ALL)]))
