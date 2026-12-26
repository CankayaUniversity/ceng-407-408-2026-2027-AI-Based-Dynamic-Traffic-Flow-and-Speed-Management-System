"""
DETAILED FIGURES OF ONE CORRIDOR RUN (Categories 3, 4 and 5)
    python3 src/analysis/run_figures.py 3.3 3.5_open_vsl ...      -> figures/<scenario>/<run>_s1/2_*.png ... 8_*.png
(1_overview.png comes from category3.py / category4.py / category5.py)
Time window, road length and interchange names come from the run; from map version 2 on, delay is measured against the legal limit.
"""
import csv
import glob
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from category3 import (AQUA, BLUE, DIRN, GREY, INK, INK2, MARKS, ORANGE, OUT, ROOT, SPEED, VIOLET, YELLOW, head, plt,  # noqa: E402
                   rows)
from corridor_metrics import free_times  # noqa: E402

PROFILES = ("calm", "normal", "aggressive")
DC = {"east": BLUE, "west": ORANGE}


def vclass(t):
    return "_".join(p for p in t.split("_") if p not in PROFILES and p != "distracted")


def profile(t):
    return next((p for p in PROFILES if p in t.split("_")), "other")


class Run:
    def __init__(self, d):
        self.d = d
        sc = json.load(open(f"{d}/manifest.json", encoding="utf-8"))["scenario"]
        self.name = sc["name"]
        name = sc.get("corridor", "corridor")
        # with filtering the run uses the network that has the motorcycle strip
        flt = sc.get("filtering") or {}
        if flt.get("enabled") and os.path.exists(f"{ROOT}/sumo/network/{name}_moto.json"):
            name += "_moto"
        self.cor = json.load(open(f"{ROOT}/sumo/network/{name}.json", encoding="utf-8"))
        self.net = f"{ROOT}/sumo/network/{name}.net.xml"
        self.v2 = self.cor.get("map_version", 1) >= 2
        self.t0 = sc["time"]["warmup_s"]
        self.t1 = self.t0 + sc["time"]["measure_s"]
        self.m0, self.m1 = self.t0 // 60, self.t1 // 60
        self.length, self.marks, self.dirn = 8.9, MARKS, DIRN
        if self.v2:
            import category5
            self.length, self.marks, self.dirn = max(category5.LENGTH.values()), category5.MARKS, category5.DIRN
        self.bins = int(np.ceil(self.length * 2))
        self.km, self.strip = {}, set()
        for s in self.cor["segments"]:
            for e, a in zip(s["edges"], s["edge_start_m"]):
                self.km.setdefault(e, (s["direction"], a / 1000))

        self.strip = {l.get("id") for l in ET.parse(self.net).getroot().iter("lane") if float(l.get("width", 3.2)) < 1.5}

    def gz(self, f, tag):
        with gzip.open(f"{self.d}/{f}", "rb") as fh:
            for _, el in ET.iterparse(fh):
                if el.tag == tag:
                    yield el
                    el.clear()

    def pos(self, lane, pos):
        e = lane.rsplit("_", 1)[0]
        return (self.km[e][0], self.km[e][1] + float(pos) / 1000) if e in self.km else None


def finish(fig, r, name, title, sub, y=1.02):
    out = os.path.join(ROOT, "figures", os.path.basename(os.path.dirname(r.d)), os.path.basename(r.d))
    os.makedirs(out, exist_ok=True)
    head(fig, title, sub, y)
    fig.savefig(os.path.join(out, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def minute_table(r):
    acc = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0, 0])
    for x in rows(f"{r.d}/segment_metrics.csv"):
        a, v = acc[x["segment_id"], int((float(x["sim_time_s"]) - 1) // 60)], float(x["vehicles"])
        if x["mean_speed_kmh"]:
            a[0] += v * float(x["mean_speed_kmh"])
            a[1] += v
        a[2] += float(x["flow_veh_h"]) / float(x["mean_lanes"])
        a[3] += float(x["density_veh_km_lane"])
        a[4] += 1
    return {k: (a[0] / a[1] if a[1] else np.nan, a[2] / a[4], a[3] / a[4]) for k, a in acc.items()}


def fundamental(r, T):
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    for d in ("east", "west"):
        p = np.array([v for (s, m), v in T.items() if s.startswith(d) and r.m0 <= m < r.m1 and v[0] == v[0]])
        axes[0].scatter(p[:, 2], p[:, 1], s=7, color=DC[d], alpha=0.45, lw=0, label=r.dirn[d])
        axes[1].scatter(p[:, 2], p[:, 0], s=7, color=DC[d], alpha=0.45, lw=0)
    for ax, y, t in ((axes[0], "flow (veh/h per lane)", "Flow against density"), (axes[1], "mean speed (km/h)", "Speed against density")):
        ax.set_xlabel("density (veh/km per lane)")
        ax.set_ylabel(y)
        ax.set_title(t)
        ax.set_xlim(0)
        ax.set_ylim(0)
    axes[0].legend(fontsize=8.5, markerscale=2.5, loc="lower right")
    fig.tight_layout(w_pad=3)
    finish(fig, r, "2_fundamental_diagram.png", "Fundamental diagram", "One dot = one 500 m segment during one minute. "
           "Flow rises with density up to the capacity; beyond it the road carries fewer vehicles the fuller it gets.")


def segment_speeds(r, T):
    segs = {d: sorted({s for s, _ in T if s.startswith(d)}) for d in ("east", "west")}
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    for ax, d in zip(axes, segs):
        M = np.array([[np.nanmean([T.get((s, m + i), (np.nan,))[0] for i in range(5)] or [np.nan]) for m in range(0, r.m1, 5)]
                      for s in segs[d]])
        im = ax.imshow(M, aspect="auto", origin="lower", cmap=SPEED, vmin=0, vmax=85)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if M[i, j] == M[i, j]:
                    ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=7.5, color="white" if M[i, j] < 38 else INK)
        ax.set_yticks(range(len(segs[d])), [s.split("_")[1] for s in segs[d]], fontsize=8)
        ax.set_xticks(range(M.shape[1]), [str(m) for m in range(0, r.m1, 5)], fontsize=8)
        ax.set_xlabel("minute of the simulation (5-minute steps)")
        ax.set_title(r.dirn[d])
        ax.tick_params(length=0)
    fig.tight_layout(w_pad=2)
    fig.colorbar(im, ax=axes, shrink=0.8, pad=0.01).set_label("mean speed (km/h)")
    finish(fig, r, "3_segment_speeds.png", "Speed of every control segment", f"S1 is the start of the direction. Warm-up: minutes 0–{r.m0}.")


def trips(r):
    out = []
    free = free_times(r.d, r.net) if r.v2 else {}
    for x in r.gz("tripinfo.xml.gz", "tripinfo"):
        loss = float(x.get("timeLoss"))
        if r.v2:
            tt, ln = free[x.get("id").rsplit(".", 1)[0]]
            loss = float(x.get("duration")) - tt * min(1.0, float(x.get("routeLength")) / ln)   # as in corridor_metrics
        out.append((x.get("id"), float(x.get("depart")), float(x.get("duration")), loss +
                    max(0.0, float(x.get("departDelay"))), float(x.get("routeLength")), x.get("vType"), float(x.get("arrival"))))
    return out


def travel_times(r, tr):
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6))
    for d in ("east", "west"):
        p = np.array([(t[1], t[2] / 60) for t in tr if t[0].startswith(f"{d}_main-end") and t[6] >= 0 and r.t0 <= t[1] < r.t1])
        if not len(p):
            continue
        axes[0].scatter(p[:, 0] / 60, p[:, 1], s=8, color=DC[d], alpha=0.35, lw=0)
        b = (p[:, 0] // 300).astype(int)
        axes[0].plot([5 * k + 2.5 for k in sorted(set(b))], [np.median(p[b == k, 1]) for k in sorted(set(b))], color=DC[d], lw=2.2,
                     label=f"{r.dirn[d]}, median")
        v = np.sort(p[:, 1])
        axes[1].plot(v, np.arange(1, len(v) + 1) / len(v) * 100, color=DC[d], lw=2,
                     label=f"{d}bound: median {np.median(v):.1f}, 95% below {np.percentile(v, 95):.1f} min")
    axes[0].set_xlabel("minute of departure")
    axes[0].set_ylabel("travel time (min)")
    axes[0].set_title("Drivers who cross the whole map")
    axes[0].set_ylim(0)
    axes[0].legend(fontsize=8.5)
    axes[1].set_xlabel("travel time (min)")
    axes[1].set_ylabel("% of drivers with this time or less")
    axes[1].set_title("Distribution")
    axes[1].set_xlim(0)
    axes[1].legend(fontsize=8.5, loc="lower right" if r.v2 else "upper left")
    fig.tight_layout(w_pad=3)
    finish(fig, r, "4_travel_times.png", "How long does the whole road take?", "One dot = one vehicle that entered at the start of the main "
           "road, left at its end and arrived before the simulation stopped.")


def classes(r, tr):
    use = [t for t in tr if r.t0 <= t[1] < r.t1]
    cl = [c for c, n in Counter(vclass(t[5]) for t in use).most_common() if n >= 10]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), gridspec_kw={"width_ratios": [1, 1, 0.8]})
    speed = [np.sum([t[4] for t in use if vclass(t[5]) == c]) / np.sum([t[2] for t in use if vclass(t[5]) == c]) * 3.6 for c in cl]
    delay = [np.mean([t[3] for t in use if vclass(t[5]) == c]) for c in cl]
    n = [sum(vclass(t[5]) == c for t in use) for c in cl]
    for ax, v, t in ((axes[0], speed, "Mean trip speed (km/h)"), (axes[1], delay, "Mean delay (s)")):
        ax.barh(range(len(cl)), v, color=BLUE, alpha=0.75, height=0.62)
        for i, a in enumerate(v):
            ax.text(a, i, f" {a:.0f}", va="center", fontsize=8.5)
        ax.set_yticks(range(len(cl)), [f"{c.replace('_', ' ')} (n={k:,})" for c, k in zip(cl, n)] if ax is axes[0] else [""] * len(cl))
        ax.invert_yaxis()
        ax.set_title(t)
    ps = [p for p in PROFILES if any(profile(t[5]) == p for t in use)]
    for i, p in enumerate(ps):
        v = [t[3] for t in use if profile(t[5]) == p]
        axes[2].bar(i, np.mean(v), color=BLUE, alpha=0.75, width=0.55)
        axes[2].text(i, np.mean(v), f"{np.mean(v):.0f}", ha="center", va="bottom", fontsize=9)
    axes[2].set_xticks(range(len(ps)), ps)
    axes[2].set_title("Mean delay by driver type (s)")
    fig.tight_layout(w_pad=2)
    finish(fig, r, "5_vehicle_classes.png", "Vehicle classes and driver types", "Main road and side roads together. Delay = time lost against " +
           ("the legal speed limit" if r.v2 else "the driver's own free speed") + " + waiting before the map.")


def lanes_and_trajectories(r):
    """One pass over the 10 s vehicle samples."""
    acc, tra = defaultdict(lambda: [0, 0.0]), defaultdict(list)
    with gzip.open(f"{r.d}/fcd.xml.gz", "rb") as fh:
        t = 0.0
        for ev, el in ET.iterparse(fh, events=("start", "end")):
            if ev == "start" and el.tag == "timestep":
                t = float(el.get("time"))
            elif ev == "end" and el.tag == "vehicle":
                p = r.pos(el.get("lane"), el.get("pos")) if r.t0 <= t < r.t1 else None
                if p:
                    v = float(el.get("speed")) * 3.6
                    q = 9 if el.get("lane") in r.strip else int(el.get("lane").rsplit("_", 1)[1])
                    a = acc[p[0], q, int(p[1] * 2)]
                    a[0] += 1
                    a[1] += v
                    tra[p[0], el.get("id")].append((t / 60, p[1], v))
                el.clear()
            elif ev == "end" and el.tag == "timestep":
                el.clear()
    fig, axes = plt.subplots(2, 2, figsize=(15, 7), sharex=True)
    for j, d in enumerate(("east", "west")):
        L = sorted({k[1] for k in acc if k[0] == d})
        seg = sorted({k[2] for k in acc if k[0] == d})
        for q in L:
            c = (BLUE, ORANGE, AQUA, YELLOW)[q] if q < 4 else VIOLET if q == 9 else GREY
            n = np.array([acc[d, q, s][0] if (d, q, s) in acc else 0 for s in seg], float)
            tot = np.array([sum(acc[d, k, s][0] for k in L if (d, k, s) in acc) for s in seg], float)
            v = [acc[d, q, s][1] / acc[d, q, s][0] if (d, q, s) in acc and acc[d, q, s][0] >= 20 else np.nan for s in seg]
            x = np.array(seg) / 2 + 0.25
            lab = "motorcycle strip" if q == 9 else f"lane {q + 1}" + (" (right)" if q == 0 else "")
            axes[0, j].plot(x, 100 * n / tot, color=c, lw=2, label=lab)
            axes[1, j].plot(x, v, color=c, lw=2)
        axes[0, j].set_title(r.dirn[d])
        axes[0, j].set_ylabel("% of vehicles")
        axes[0, j].set_ylim(0)
        axes[0, j].legend(fontsize=8, ncol=len(L), loc="lower left", bbox_to_anchor=(0, -0.2), columnspacing=1, handlelength=1.4)
        axes[1, j].set_ylabel("mean speed (km/h)")
        axes[1, j].set_ylim(0)
        axes[1, j].set_xlabel("km travelled")
    fig.tight_layout(w_pad=3)
    finish(fig, r, "6_lane_use.png", "Who drives in which lane?", f"Share of vehicles and speed per lane along the road, minutes {r.m0}–{r.m1}. Lanes are counted "
           "from the right" + ("" if r.v2 else "; the number of lanes changes along the road") +
           (". The strip is the 1 m gap used by filtering motorcycles." if "_moto" in r.net else "."))
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.6))
    for ax, d in zip(axes, ("east", "west")):
        vs = sorted((k for k in tra if k[0] == d), key=lambda k: tra[k][0][0])[::6]
        p = np.concatenate([np.array(tra[k]) for k in vs])
        sc = ax.scatter(p[:, 0], p[:, 1], c=p[:, 2], s=1.1, cmap=SPEED, vmin=0, vmax=100, rasterized=True, lw=0)
        for km, n in r.marks[d]:
            ax.axhline(km, color=INK, lw=0.5, ls=(0, (2, 3)))
            ax.text(1.005, km, n.replace("\n", ""), transform=ax.get_yaxis_transform(), fontsize=8, va="center")
        ax.set_xlim(r.m0, r.m1)
        ax.set_ylim(0, r.length)
        ax.set_xlabel("minute of the simulation")
        ax.set_ylabel("km travelled")
        ax.set_title(r.dirn[d])
    fig.tight_layout(w_pad=4)
    fig.colorbar(sc, ax=axes, shrink=0.75, pad=0.1).set_label("speed (km/h)")
    finish(fig, r, "8_trajectories.png", "Every sixth vehicle on its way", "One dot = one vehicle every 10 seconds. Steep = fast, flat and dark = standing.")


def events_along(r):
    """Lane changes, near misses and collisions per 500 m."""
    shape = {}
    for e in ET.parse(r.net).getroot().findall("edge"):
        if e.get("id") in r.km:
            q = np.array([[float(v) for v in p.split(",")[:2]] for p in e.findall("lane")[0].get("shape").split()])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
            u = np.arange(0, s[-1], 5.0)
            d, k = r.km[e.get("id")]
            shape[e.get("id")] = (d, np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1]), k + u / 1000])
    P = np.concatenate([v for _, v in shape.values()])
    D = np.concatenate([[d] * len(v) for d, v in shape.values()])
    H = {k: {d: np.zeros(r.bins) for d in DC} for k in ("need", "speed", "rule", "near", "coll")}

    def add(k, d, km):
        H[k][d][min(r.bins - 1, max(0, int(km * 2)))] += 1

    for x in r.gz("lanechanges.xml.gz", "change"):
        p = r.pos(x.get("from"), x.get("pos")) if r.t0 <= float(x.get("time")) < r.t1 else None
        if p:
            w = x.get("reason") or ""
            add("need" if "strategic" in w else "speed" if "speedGain" in w else "rule", *p)
    for x in r.gz("ssm.xml.gz", "conflict"):
        m = x.find("minTTC")
        if m is None or m.get("value") in (None, "NA") or float(m.get("value")) >= 1.5 or not r.t0 <= float(m.get("time")) < r.t1:
            continue
        xy = np.array([float(v) for v in m.get("position").split(",")[:2]])
        q = np.hypot(*(P[:, :2] - xy).T)
        i = int(q.argmin())
        if q[i] < 25:
            add("near", D[i], P[i, 2])
    for x in ET.parse(f"{r.d}/collisions.xml").getroot().iter("collision"):
        p = r.pos(x.get("lane"), x.get("pos"))
        if p and r.t0 <= float(x.get("time")) < r.t1 and max(float(x.get("colliderSpeed")), float(x.get("victimSpeed"))) > 7 / 3.6:
            add("coll", *p)
    fig, axes = plt.subplots(3, 2, figsize=(15, 8.4), sharex=True, sharey="row")
    x = np.arange(r.bins) / 2 + 0.25
    for j, d in enumerate(DC):
        b = np.zeros(r.bins)
        for k, c, l in (("need", BLUE, "must change (exit, merge, lane ends)"), ("speed", ORANGE, "to drive faster"),
                        ("rule", GREY, "keep right, make room")):
            axes[0, j].bar(x, H[k][d], bottom=b, width=0.44, color=c, label=l, edgecolor="white", lw=0.6)
            b += H[k][d]
        axes[1, j].bar(x, H["near"][d], width=0.44, color=BLUE, alpha=0.75)
        axes[2, j].bar(x, H["coll"][d], width=0.44, color=BLUE, alpha=0.75)
        axes[0, j].set_title(r.dirn[d], pad=30)
        for i, (km, n) in enumerate(r.marks[d]):         # map version 2 has close neighbours: two rows of names
            axes[0, j].text(km, 1.01 + (0.09 * (i % 2) if r.v2 else 0), n, transform=axes[0, j].get_xaxis_transform(), ha="center", va="bottom", fontsize=8, color=INK2)
        axes[2, j].set_xlabel("km travelled")
    axes[0, 0].set_ylabel("lane changes")
    axes[1, 0].set_ylabel("near misses")
    axes[2, 0].set_ylabel("moving collisions")
    if r.v2:
        axes[0, 0].set_ylim(0, axes[0, 0].get_ylim()[1] * 1.3)
    axes[0, 0].legend(fontsize=8.5, **({"ncol": 3, "loc": "upper left"} if r.v2 else {}))
    axes[2, 0].set_ylim(0, max(4, axes[2, 0].get_ylim()[1]))
    fig.tight_layout(w_pad=3)
    finish(fig, r, "7_lane_changes_and_safety.png", "Where do drivers change lanes, and where is it dangerous?",
           f"Per 500 m of the main road, minutes {r.m0}–{r.m1}. Near miss = time to collision below 1.5 s, measured on 10% of vehicles.")


def one(d):
    r = Run(d)
    T = minute_table(r)
    fundamental(r, T)
    segment_speeds(r, T)
    tr = trips(r)
    travel_times(r, tr)
    classes(r, tr)
    lanes_and_trajectories(r)
    events_along(r)
    return d


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", message="Mean of empty slice")
    todo = [d for c in sys.argv[1:] for d in glob.glob(os.path.join(OUT, c, "*_s1"))]
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 6))) as ex:
        for d in ex.map(one, todo):
            print("  ", os.path.relpath(d, OUT))
