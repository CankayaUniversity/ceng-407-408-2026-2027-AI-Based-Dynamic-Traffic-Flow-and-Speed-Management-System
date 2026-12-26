"""
FIGURES — result figures of one run (system Python: matplotlib + numpy).

    ./run.sh grafik 1.3 [--kontrol uncontrolled] [--seed 1] [--uyum 0.75]

Files: figures/<scenario>/<run name>/
    1_time_space.png        Time–space speed diagram (100 m cells). Stop-and-go waves appear as red bands that slope
                            backwards (towards the start of the road).
                            Sudden braking / control events are marked on it.
    2_fundamental_diagram.png  Flow–density and speed–density (segment measurements, every dot 10 s).
    3_segment_speeds.png    Segment speeds over time (both directions) + speed std.
    4_travel_times.png      Distribution of the travel time and mean travel time by departure time.
    5_limits.png            (controlled runs) segment speed limits over time.
    6_vehicle_classes.png   Lane use, speed distribution and time gap per vehicle type (fcd.xml.gz).
    7_lane_time_space.png   Time–space speed diagram of every lane (right / middle / left): in which lane does the
                            slowdown start, is the right lane slow because of heavy vehicles.
    8_lane_changes.png      Lane changes along the road (by reason) and their frequency per driver class.
    9_sudden_braking_effect.png  (runs with sudden braking) mean aligned to the event: how far back and for how long
                            the speed drop behind the braking spreads.
    10_trajectories.png     (if run with --yorunge) vehicle trajectories around the largest congestion:
                            coloured by speed (top) and by driver class (bottom); sudden braking and collisions marked.
    summary.txt             readable version of run_summary.json.
"""
import argparse
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(BURASI))
import common as ortak  # noqa: E402

YON_ADI = {"dogu": "Eastbound (Ümitköy → Söğütözü)", "bati": "Westbound (Söğütözü → Ümitköy)"}
# Displayed names in English (the internal keys stay Turkish)
SENARYO_EN = {"1.1": "Calm, rule-following drivers", "1.2": "Aggressive drivers, frequent lane changes",
              "1.3": "Normal daily traffic", "1.4": "Normal traffic, mixed drivers",
              "1.5": "Heavy main-road traffic", "1.6": "Heavy traffic, aggressive drivers",
              "1.7": "Sudden braking and traffic waves"}
TALEP_EN = {"dusuk": "low", "orta": "medium", "orta_yuksek": "medium-high", "yuksek": "high"}
SURUCU_EN = {"sakin": "calm", "normal": "normal", "agresif": "aggressive", "karma": "mixed",
             "temkinli": "cautious"}
TUR_EN = {"otomobil": "car", "motosiklet": "motorcycle", "otobus": "bus", "kamyon": "truck", "tir": "semi-trailer"}
DALGA_EN = {"geri_yayilan": "backward wave", "buyuyen_kuyruk": "growing queue", "sabit": "stationary"}


def senaryo_adi_en(k):
    """English name of the scenario (names of sweep scenarios are derived from their code)."""
    kod = k["kod"]
    if kod in SENARYO_EN:
        return SENARYO_EN[kod]
    if kod.startswith(("sweep/", "deney/")):
        ad = kod.rsplit("/", 1)[1]
        return (f"Chaos sweep: chaos ratio {int(ad[1:4]) / 100:.1f}, demand {ad[5:].replace('_', '-')}, "
                "sudden braking")
    return k.get("ad", kod)


def surucu_en(sur):
    if isinstance(sur, str):
        return SURUCU_EN.get(sur, sur)
    return ", ".join(f"{SURUCU_EN.get(p, p)} {v * 100:.0f}%" for p, v in sur.items())
# red (standing) -> yellow -> green (free flow): the usual colours of traffic maps
HIZ_RENK = LinearSegmentedColormap.from_list("hiz", ["#7f0000", "#d7301f", "#fc8d59", "#fee08b",
                                                     "#d9ef8b", "#66bd63", "#1a9850"])
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "font.size": 9, "axes.titlesize": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


def csv_oku(yol):
    with open(yol, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _f(x):
    return float(x) if x not in ("", "None", None) else np.nan


def kosu_bul(senaryo, kontrol, seed, uyum):
    ek = f"_u{uyum:.2f}" if kontrol != "uncontrolled" and uyum is not None and uyum < 1 else ""
    ad = f"{kontrol}{ek}_s{seed}"
    return os.path.join(ortak.CIKTI_DIZIN, senaryo, ad), os.path.join(ortak.GRAFIK_DIZIN, senaryo, ad), ad


def baslik(m, ozet):
    k = m["senaryo"]
    kos = k["_kosu"]
    kontrolsuz = kos["kontrol"] in ("uncontrolled", "kontrolsuz")      # old runs are stored under the Turkish name
    uyum = f", compliance {kos['uyum'] * 100:.0f}%" if not kontrolsuz else ""
    kontrol = "uncontrolled (fixed limit)" if kontrolsuz else kos["kontrol"]
    talep = k["talep"]
    talep = (TALEP_EN.get(talep["dogu"], talep["dogu"]) if isinstance(talep["dogu"], str) and talep["dogu"] == talep["bati"]
             else str(talep))
    return (f"Scenario {k['kod']} — {senaryo_adi_en(k)}\n"
            f"control: {kontrol}{uyum} · seed {kos['seed']} · demand: {talep} · drivers: {surucu_en(k['suruculer'])}")


# ------------------------------------------------------------------ 1) time–space
def zaman_uzay(kosu, m, hedef):
    sen = m["senaryo"]
    hucreler = json.load(open(os.path.join(kosu, "cells.json"), encoding="utf-8"))
    satir = csv_oku(os.path.join(kosu, "cell_metrics.csv"))
    olaylar = csv_oku(os.path.join(kosu, "events.csv"))
    dalgalar = csv_oku(os.path.join(kosu, "waves.csv"))
    isinma = sen["sure"]["isinma_s"]
    t_son = isinma + sen["sure"]["olcum_s"]
    yonler = [y for y in ("dogu", "bati") if any(h["yon"] == y for h in hucreler)]
    seg_km = {}
    for h in hucreler:
        seg_km.setdefault(h["segment_id"], h["km_bas"])

    fig, eksenler = plt.subplots(len(yonler), 1, figsize=(12, 4.2 * len(yonler)), squeeze=False)
    for ax, yon in zip(eksenler[:, 0], yonler):
        hs = sorted((h for h in hucreler if h["yon"] == yon), key=lambda h: h["km_bas"])
        idx = {h["hucre_id"]: j for j, h in enumerate(hs)}
        zaman = sorted({float(r["sim_time_s"]) for r in satir})
        zi = {t: i for i, t in enumerate(zaman)}
        g = np.full((len(hs), len(zaman)), np.nan)
        for r in satir:
            if r["hucre_id"] in idx:
                g[idx[r["hucre_id"]], zi[float(r["sim_time_s"])]] = _f(r["mean_speed_kmh"])
        km = [h["km_bas"] for h in hs] + [hs[-1]["km_bas"] + hs[-1]["uzunluk_m"] / 1000]
        tt = [(zaman[0] - (zaman[1] - zaman[0])) / 60] + [t / 60 for t in zaman]
        im = ax.pcolormesh(tt, km, np.ma.masked_invalid(g), cmap=HIZ_RENK, vmin=0, vmax=90, shading="flat")
        ax.axvspan(tt[0], isinma / 60, color="white", alpha=0.55, lw=0)
        ax.axvline(isinma / 60, color="0.3", lw=0.8, ls="--")
        ax.axvline(t_son / 60, color="0.3", lw=0.8, ls="--")
        for x, yazi in ((isinma / 60, " measurement starts"), (t_son / 60, " demand ends")):
            ax.text(x, km[0] + 0.1, yazi, va="bottom", fontsize=8, color="0.25",
                    bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none", alpha=0.8))
        frenler = [(float(o["sim_time_s"]) / 60, seg_km.get(o["segment_id"], 0) + 0.25)
                   for o in olaylar if o["event_type"] == "ani_fren" and o["segment_id"].startswith(yon)]
        if frenler:
            ax.scatter(*zip(*frenler), marker="v", s=22, facecolor="black", edgecolor="white", lw=0.5,
                       zorder=5, label=f"sudden braking ({len(frenler)})")
        n_dalga = sum(1 for d in dalgalar if d["yon"] == yon and d["tur"] == "geri_yayilan")
        n_olay = sum(1 for d in dalgalar if d["yon"] == yon)
        ax.set_title(f"{YON_ADI[yon]} — congestion events: {n_olay}, backward waves: {n_dalga}", loc="left")
        ax.set_ylabel("position along the road (km)\n↑ direction of travel")
        ax.set_xlim(tt[0], tt[-1])
        if frenler:
            ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    eksenler[-1, 0].set_xlabel("simulation time (min)")
    cb = fig.colorbar(im, ax=eksenler[:, 0], shrink=0.8, pad=0.01)
    cb.set_label("mean speed (km/h)")
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(hedef, "1_time_space.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 2) fundamental diagram
def temel_diyagram(kosu, m, hedef):
    sen = m["senaryo"]
    t0, t1 = sen["sure"]["isinma_s"], sen["sure"]["isinma_s"] + sen["sure"]["olcum_s"]
    satir = [r for r in csv_oku(os.path.join(kosu, "segment_metrics.csv")) if t0 < float(r["sim_time_s"]) <= t1]
    k = np.array([_f(r["density_veh_km_lane"]) for r in satir])
    q = np.array([_f(r["flow_veh_h"]) for r in satir]) / sen["ag"]["serit"]
    v = np.array([_f(r["mean_speed_kmh"]) for r in satir])
    ok = ~np.isnan(v)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    s1 = a1.scatter(k[ok], q[ok], c=v[ok], cmap=HIZ_RENK, vmin=0, vmax=90, s=5, alpha=0.5, lw=0)
    a1.set_xlabel("density (veh/km/lane)")
    a1.set_ylabel("flow (veh/h/lane)")
    a1.set_title("Flow – density (each point: 1 segment × 10 s)", loc="left")
    a2.scatter(k[ok], v[ok], c=v[ok], cmap=HIZ_RENK, vmin=0, vmax=90, s=5, alpha=0.5, lw=0)
    a2.set_xlabel("density (veh/km/lane)")
    a2.set_ylabel("speed (km/h)")
    a2.set_title("Speed – density", loc="left")
    a2.axhline(sen["ag"]["yasal_limit_kmh"], color="0.4", lw=0.8, ls="--")
    a2.text(a2.get_xlim()[1], sen["ag"]["yasal_limit_kmh"], "legal limit ", ha="right", va="bottom", fontsize=8)
    fig.colorbar(s1, ax=[a1, a2], shrink=0.85, pad=0.01).set_label("speed (km/h)")
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10, y=1.08)
    fig.savefig(os.path.join(hedef, "2_fundamental_diagram.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 3) segment speeds
def segment_hizlari(kosu, m, hedef):
    sen = m["senaryo"]
    isinma = sen["sure"]["isinma_s"]
    satir = csv_oku(os.path.join(kosu, "segment_metrics.csv"))
    yonler = [y for y in ("dogu", "bati") if any(r["yon"] == y for r in satir)]
    fig, eksenler = plt.subplots(len(yonler), 1, figsize=(12, 3.3 * len(yonler)), squeeze=False, sharex=True)
    for ax, yon in zip(eksenler[:, 0], yonler):
        segs = sorted({r["segment_id"] for r in satir if r["yon"] == yon})
        renk = plt.cm.viridis(np.linspace(0, 0.95, len(segs)))
        for c, s in zip(renk, segs):
            rr = [r for r in satir if r["segment_id"] == s]
            t = np.array([float(r["sim_time_s"]) for r in rr]) / 60
            v = np.array([_f(r["mean_speed_kmh"]) for r in rr])
            # 1-minute moving average: the 10 s measurements are very noisy
            if np.all(np.isnan(v)):
                continue
            if len(v) > 6:
                v = np.convolve(np.nan_to_num(v, nan=np.nanmean(v)), np.ones(6) / 6, mode="same")
            ax.plot(t, v, color=c, lw=0.8, alpha=0.85)
        ax.axvline(isinma / 60, color="0.3", lw=0.8, ls="--")
        ax.set_ylim(0, 100)
        ax.set_ylabel("segment speed (km/h)")
        ax.set_title(f"{YON_ADI[yon]} — each line is one 500 m segment (dark = start of road, light = end), "
                     "1 min average", loc="left")
    eksenler[-1, 0].set_xlabel("simulation time (min)")
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(hedef, "3_segment_speeds.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 4) trips
def yolculuk(kosu, m, hedef):
    sen = m["senaryo"]
    t0, t1 = sen["sure"]["isinma_s"], sen["sure"]["isinma_s"] + sen["sure"]["olcum_s"]
    veri = {}
    for _, el in ET.iterparse(os.path.join(kosu, "tripinfo.xml"), events=("end",)):
        if el.tag == "tripinfo" and float(el.get("arrival")) > 0:
            dep = float(el.get("depart"))
            veri.setdefault(el.get("id").split("_")[0], []).append((dep, float(el.get("duration")) / 60))
        el.clear()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.8))
    for yon, renk in (("dogu", "#2b6cb0"), ("bati", "#c05621")):
        if yon not in veri:
            continue
        d = np.array(veri[yon])
        pen = d[(d[:, 0] >= t0) & (d[:, 0] <= t1)]
        a1.hist(pen[:, 1], bins=40, alpha=0.55, color=renk, label=f"{YON_ADI[yon]} (mean {pen[:, 1].mean():.1f} min)")
        kutular = np.arange(0, d[:, 0].max() + 60, 60)
        orta, ort = [], []
        for a, b in zip(kutular, kutular[1:]):
            s = d[(d[:, 0] >= a) & (d[:, 0] < b), 1]
            if len(s):
                orta.append((a + b) / 120)
                ort.append(s.mean())
        a2.plot(orta, ort, color=renk, lw=1.4, label=YON_ADI[yon])
    a1.set_xlabel("travel time (min)")
    a1.set_ylabel("vehicles")
    a1.set_title("Travel time distribution (measurement window)", loc="left")
    a1.legend(fontsize=8)
    a2.axvspan(0, t0 / 60, color="0.9", lw=0)
    a2.set_xlabel("departure time (min)")
    a2.set_ylabel("mean travel time (min)")
    a2.set_title("Travel time by departure time (1 min bins)", loc="left")
    a2.set_ylim(bottom=0)
    a2.legend(fontsize=8)
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10, y=1.1)
    fig.savefig(os.path.join(hedef, "4_travel_times.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 5) limits
def limitler(kosu, m, hedef):
    satir = csv_oku(os.path.join(kosu, "control_log.csv"))
    if not satir or all(r["status"] == "kontrol_yok" for r in satir):
        return
    segler = json.load(open(os.path.join(kosu, "cells.json"), encoding="utf-8"))
    sira = {}
    for h in segler:
        sira.setdefault(h["segment_id"], h["km_bas"])
    yonler = [y for y in ("dogu", "bati") if any(r["segment_id"].startswith(y) for r in satir)]
    fig, eksenler = plt.subplots(len(yonler), 1, figsize=(12, 3.6 * len(yonler)), squeeze=False)
    for ax, yon in zip(eksenler[:, 0], yonler):
        segs = sorted({r["segment_id"] for r in satir if r["segment_id"].startswith(yon)}, key=sira.get)
        zaman = sorted({float(r["sim_time_s"]) for r in satir})
        g = np.full((len(segs), len(zaman)), np.nan)
        si, zi = {s: i for i, s in enumerate(segs)}, {t: i for i, t in enumerate(zaman)}
        for r in satir:
            if r["segment_id"] in si:
                g[si[r["segment_id"]], zi[float(r["sim_time_s"])]] = float(r["safe_limit_kmh"])
        km = [sira[s] for s in segs] + [sira[segs[-1]] + 0.5]
        per = zaman[1] - zaman[0] if len(zaman) > 1 else 60
        tt = [t / 60 for t in zaman] + [(zaman[-1] + per) / 60]
        im = ax.pcolormesh(tt, km, g, cmap=HIZ_RENK, vmin=0, vmax=90, shading="flat")
        ax.set_ylabel("position (km)")
        ax.set_title(f"{YON_ADI[yon]} — applied speed limits (after safety filter)", loc="left")
    eksenler[-1, 0].set_xlabel("simulation time (min)")
    fig.colorbar(im, ax=eksenler[:, 0], shrink=0.8, pad=0.01).set_label("limit (km/h)")
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(hedef, "5_speed_limits.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 6) vehicle types / lane use
TURLER = [("otomobil", "#4292c6"), ("motosiklet", "#fd8d3c"), ("otobus", "#41ab5d"), ("kamyon", "#737373"),
          ("tir", "#807dba")]


def arac_turleri(kosu, m, hedef):
    import gzip
    yol = os.path.join(kosu, "fcd.xml.gz")
    if not os.path.exists(yol):
        return
    sen = m["senaryo"]
    t0, t1 = sen["sure"]["isinma_s"], sen["sure"]["isinma_s"] + sen["sure"]["olcum_s"]
    nserit = sen["ag"]["serit"]
    serit = {t: np.zeros(nserit) for t, _ in TURLER}
    hiz = {t: [] for t, _ in TURLER}
    aralik = {t: [] for t, _ in TURLER}
    t = -1
    for olay, el in ET.iterparse(gzip.open(yol), events=("start", "end")):
        if olay == "start":
            if el.tag == "timestep":
                t = float(el.get("time"))
            continue
        if el.tag == "vehicle":
            tur = el.get("type").split("_")[0]
            if t0 <= t <= t1 and tur in serit:
                v = float(el.get("speed"))
                serit[tur][int(el.get("lane").rsplit("_", 1)[1])] += 1
                hiz[tur].append(v * 3.6)
                g = el.get("leaderGap")
                if v > 5 and g not in (None, "", "None") and float(g) >= 0:
                    aralik[tur].append(min(float(g) / v, 6.0))
        el.clear()
    var = [(t, r) for t, r in TURLER if serit[t].sum() > 0]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(15, 4.2))
    alt = np.zeros(len(var))
    adlar = ["right lane", "middle lane", "left lane"] if nserit == 3 else [f"lane {i}" for i in range(nserit)]
    tonlar = ["#c6dbef", "#6baed6", "#08519c"] if nserit == 3 else None
    for i in range(nserit):
        pay = np.array([serit[t][i] / serit[t].sum() for t, _ in var])
        a1.bar([TUR_EN.get(t, t) for t, _ in var], pay, bottom=alt, color=tonlar[i] if tonlar else None, label=adlar[i],
               edgecolor="white")
        for j, (p, b) in enumerate(zip(pay, alt)):
            if p > 0.06:
                a1.text(j, b + p / 2, f"{p * 100:.0f}%", ha="center", va="center", fontsize=7,
                        color="white" if i == nserit - 1 else "black")
        alt += pay
    a1.set_title("Lane use by vehicle class", loc="left")
    a1.set_ylabel("share of samples")
    a1.legend(fontsize=7, loc="upper right", bbox_to_anchor=(1, 1.16), ncol=3, frameon=False)
    a2.boxplot([hiz[t] for t, _ in var], tick_labels=[TUR_EN.get(t, t) for t, _ in var], showfliers=False, patch_artist=True,
               boxprops=dict(facecolor="#eef3f8"))
    lim = sen["ag"]["yasal_limit_kmh"]
    a2.axhline(lim, color="#2b6cb0", lw=1, ls="--", label=f"legal limit {lim}")
    a2.axhline(lim * 1.1, color="#d7301f", lw=1, ls="--", label=f"limit + 10% ({lim * 1.1:.0f}, fine threshold)")
    a2.set_title("Speed distribution (km/h)", loc="left")
    a2.legend(fontsize=7, loc="lower left")
    kutu = np.linspace(0, 6, 31)
    for t, r in var:
        if aralik[t]:
            a3.hist(aralik[t], bins=kutu, density=True, histtype="step", lw=1.5, color=r, label=TUR_EN.get(t, t))
    a3.axvline(1.0, color="#d7301f", lw=1, ls="--", label="1 s")
    a3.set_title("Time headway to the leader (s, clipped at 6)", loc="left")
    a3.set_xlabel("time headway (s)")
    a3.legend(fontsize=7)
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10, y=1.1)
    fig.savefig(os.path.join(hedef, "6_vehicle_classes.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ shared: driver class
SINIF_RENK = {"calm": "#9e9e9e", "normal": "#3182bd", "aggressive": "#e31a1c", "motorcycle": "#fd8d3c",
              "heavy": "#6a51a3", "heavy-reckless": "#c51b8a"}
PROFIL_EN = {"sakin": "calm", "normal": "normal", "agresif": "aggressive", "temkinli": "normal"}


def sinif(tip):
    """Driver class from the vType name: otomobil_agresif_dikkatsiz -> aggressive; motosiklet_* -> motorcycle;
    kamyon / tir / otobus -> heavy, *_deli -> reckless heavy."""
    p = tip.split("_")
    if p[0] == "motosiklet":
        return "motorcycle"
    if p[0] in ("otobus", "kamyon", "tir"):
        return "heavy-reckless" if "deli" in p else "heavy"
    return PROFIL_EN.get(p[1], "normal") if len(p) > 1 else "normal"


def _segment_km(kosu):
    """segment_id -> start km (from the cell table)."""
    km = {}
    for h in json.load(open(os.path.join(kosu, "cells.json"), encoding="utf-8")):
        km[h["segment_id"]] = min(km.get(h["segment_id"], 1e9), h["km_bas"])
    return km


def _carpismalar(kosu, seg_km):
    yol = os.path.join(kosu, "collisions.xml")
    sonuc = []
    if os.path.exists(yol):
        for _, el in ET.iterparse(yol, events=("end",)):
            if el.tag == "collision":
                seg = el.get("lane").rsplit("_", 1)[0]
                if seg in seg_km:
                    sonuc.append({"t": float(el.get("time")), "yon": seg.split("_")[0],
                                  "km": seg_km[seg] + float(el.get("pos")) / 1000,
                                  "carpan": el.get("colliderType"), "carpilan": el.get("victimType")})
            el.clear()
    return sonuc


def _ani_frenler(kosu, seg_km):
    yol = os.path.join(kosu, "events.csv")
    if not os.path.exists(yol):
        return []
    return [{"t": float(r["sim_time_s"]), "yon": r["segment_id"].split("_")[0],
             "km": seg_km[r["segment_id"]] + 0.25}
            for r in csv_oku(yol) if r["event_type"] == "ani_fren" and r["segment_id"] in seg_km]


# ------------------------------------------------------------------ 7) time–space per lane
def serit_zaman_uzay(kosu, m, hedef):
    import gzip
    yol = os.path.join(kosu, "cell.xml.gz")
    if not os.path.exists(yol):
        return
    sen = m["senaryo"]
    t0, t1 = sen["sure"]["isinma_s"], sen["sure"]["isinma_s"] + sen["sure"]["olcum_s"]
    hucreler = json.load(open(os.path.join(kosu, "cells.json"), encoding="utf-8"))
    hk = {h["hucre_id"]: h for h in hucreler}
    nserit = sen["ag"]["serit"]
    veri = {}
    for _, el in ET.iterparse(gzip.open(yol), events=("end",)):
        if el.tag == "interval":
            hid, ln = el.get("id").rsplit("_", 1)
            t = float(el.get("end"))
            v = float(el.get("meanSpeed", -1))
            if t0 < t <= t1 and float(el.get("sampledSeconds", 0)) > 0 and v >= 0:
                veri[(hk[hid]["yon"], int(ln), hid, t)] = v * 3.6
        el.clear()
    zaman = sorted({k[3] for k in veri})
    if not zaman:
        return
    zi = {t: i for i, t in enumerate(zaman)}
    seg_km = _segment_km(kosu)
    frenler = _ani_frenler(kosu, seg_km)
    carp = _carpismalar(kosu, seg_km)
    fig, eksenler = plt.subplots(nserit, 2, figsize=(15, 2.9 * nserit), sharex=True, squeeze=False)
    adlar = {0: "right lane", nserit - 1: "left lane"}
    for c, yon in enumerate(("dogu", "bati")):
        hs = sorted((h for h in hucreler if h["yon"] == yon), key=lambda h: h["km_bas"])
        hi = {h["hucre_id"]: j for j, h in enumerate(hs)}
        km = [h["km_bas"] for h in hs] + [hs[-1]["km_bas"] + hs[-1]["uzunluk_m"] / 1000]
        tt = [t0 / 60] + [t / 60 for t in zaman]
        for ln in range(nserit):
            ax = eksenler[nserit - 1 - ln, c]          # left lane on top
            g = np.full((len(hs), len(zaman)), np.nan)
            for (y, l, hid, t), v in veri.items():
                if y == yon and l == ln:
                    g[hi[hid], zi[t]] = v
            im = ax.pcolormesh(tt, km, g, cmap=HIZ_RENK, vmin=0, vmax=100, shading="flat", rasterized=True)
            ax.scatter([f["t"] / 60 for f in frenler if f["yon"] == yon],
                       [f["km"] for f in frenler if f["yon"] == yon], marker="v", s=10, c="k", lw=0)
            ax.scatter([x["t"] / 60 for x in carp if x["yon"] == yon], [x["km"] for x in carp if x["yon"] == yon],
                       marker="X", s=40, c="#00e5ff", edgecolors="k", lw=0.5)
            ax.set_title(f"{YON_ADI[yon]} — {adlar.get(ln, 'middle lane')}", loc="left", fontsize=9)
            if c == 0:
                ax.set_ylabel("position (km)")
    for ax in eksenler[-1]:
        ax.set_xlabel("simulation time (min)")
    fig.colorbar(im, ax=eksenler, shrink=0.6, pad=0.01).set_label("lane speed (km/h)")
    fig.suptitle(baslik(m, None) + "\nper-lane time–space speed · ▼ sudden braking · ✕ collision", x=0.01, ha="left",
                 fontsize=10)
    fig.savefig(os.path.join(hedef, "7_lane_time_space.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 8) lane-change map
LC_RENK = {"left, for speed (overtaking)": "#3182bd", "right, for speed (passing on the right)": "#e31a1c",
           "right, keep-right rule": "#74c476", "other (strategic / cooperative)": "#bdbdbd"}


def _lc_neden(el):
    r, d = el.get("reason") or "", el.get("dir")
    if "speedGain" in r:
        return "left, for speed (overtaking)" if d == "1" else "right, for speed (passing on the right)"
    if "keepRight" in r:
        return "right, keep-right rule"
    return "other (strategic / cooperative)"


def serit_degistirme(kosu, m, hedef):
    import gzip
    yol = os.path.join(kosu, "lanechanges.xml.gz")
    if not os.path.exists(yol):
        return
    sen = m["senaryo"]
    t0, t1 = sen["sure"]["isinma_s"], sen["sure"]["isinma_s"] + sen["sure"]["olcum_s"]
    seg_km = _segment_km(kosu)
    kutu = 0.25
    sayim = {}
    sinif_sayim = {}
    for _, el in ET.iterparse(gzip.open(yol), events=("end",)):
        if el.tag == "change" and el.get("reason") != "sublane" and t0 <= float(el.get("time")) <= t1:
            seg = el.get("from").rsplit("_", 1)[0]
            if seg in seg_km:
                yon = seg.split("_")[0]
                b = int((seg_km[seg] + float(el.get("pos")) / 1000) / kutu)
                n = _lc_neden(el)
                sayim[(yon, b, n)] = sayim.get((yon, b, n), 0) + 1
                k = (sinif(el.get("type")), n)
                sinif_sayim[k] = sinif_sayim.get(k, 0) + 1
        el.clear()
    arac_km = {}
    for _, el in ET.iterparse(os.path.join(kosu, "tripinfo.xml"), events=("end",)):
        if el.tag == "tripinfo" and t0 <= float(el.get("depart")) <= t1:
            c = sinif(el.get("vType"))
            arac_km[c] = arac_km.get(c, 0) + float(el.get("routeLength")) / 1000
        el.clear()
    fig, eksenler = plt.subplots(1, 3, figsize=(16, 4.2), gridspec_kw={"width_ratios": [1.3, 1.3, 1]})
    saat = sen["sure"]["olcum_s"] / 3600
    for ax, yon in zip(eksenler[:2], ("dogu", "bati")):
        bmax = max([b for (y, b, _) in sayim if y == yon], default=0) + 1
        x = np.arange(bmax) * kutu
        alt = np.zeros(bmax)
        for n, r in LC_RENK.items():
            v = np.array([sayim.get((yon, b, n), 0) for b in range(bmax)]) / saat
            ax.bar(x, v, width=kutu, bottom=alt, align="edge", color=r, label=n, lw=0)
            alt += v
        ax.set_title(f"{YON_ADI[yon]}\nlane changes per hour ({kutu * 1000:.0f} m bins)", loc="left",
                     fontsize=9)
        ax.set_xlabel("position (km, direction of travel)")
        ax.legend(fontsize=7, loc="upper right")
    ax = eksenler[2]
    siniflar = [c for c in SINIF_RENK if arac_km.get(c, 0) > 0]
    alt = np.zeros(len(siniflar))
    for n, r in LC_RENK.items():
        v = np.array([sinif_sayim.get((c, n), 0) / arac_km[c] * 100 for c in siniflar])
        ax.bar(siniflar, v, bottom=alt, color=r, lw=0)
        alt += v
    for i, a in enumerate(alt):
        ax.text(i, a, f"{a:.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_title("Lane changes per 100 veh·km\nby driver class", loc="left", fontsize=9)
    ax.tick_params(axis="x", labelsize=8)
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10, y=1.08)
    fig.savefig(os.path.join(hedef, "8_lane_changes.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 9) effect of sudden braking (mean aligned to the event)
def ani_fren_etkisi(kosu, m, hedef):
    seg_km = _segment_km(kosu)
    frenler = _ani_frenler(kosu, seg_km)
    if not frenler:
        return
    hucre = csv_oku(os.path.join(kosu, "cell_metrics.csv"))
    tablo = {}
    for r in hucre:
        v = _f(r["mean_speed_kmh"])
        tablo[(r["yon"], round(float(r["km_bas"]), 1), float(r["sim_time_s"]))] = 90.0 if np.isnan(v) else v
    dkm = np.round(np.arange(-3.0, 0.81, 0.1), 1)       # position relative to the event (minus = behind)
    dt = np.arange(-30, 301, 10)
    top = np.zeros((len(dkm), len(dt)))
    say = np.zeros_like(top)
    taban = []
    for f in frenler:
        t_ref = 10 * round(f["t"] / 10)
        k0 = round(f["km"] - 0.25, 1)                    # start of the segment (cell grid 0.1 km)
        for i, a in enumerate(dkm):
            once = tablo.get((f["yon"], round(k0 + a, 1), t_ref - 30))
            for j, b in enumerate(dt):
                v = tablo.get((f["yon"], round(k0 + a, 1), t_ref + b))
                if v is not None:
                    top[i, j] += v
                    say[i, j] += 1
            if once is not None:
                taban.append(once)
    ort = np.where(say > 0, top / np.maximum(say, 1), np.nan)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.4), gridspec_kw={"width_ratios": [1.4, 1]})
    im = a1.pcolormesh(np.append(dt, dt[-1] + 10) / 60, np.append(dkm, dkm[-1] + 0.1), ort, cmap=HIZ_RENK,
                       vmin=40, vmax=90, shading="flat")
    a1.axhline(0, color="k", lw=0.6, ls=":")
    a1.axvline(0, color="k", lw=0.6, ls=":")
    a1.set_xlabel("time after sudden braking (min)")
    a1.set_ylabel("position relative to braking point (km)\n↓ upstream vehicles")
    a1.set_title(f"Average of {len(frenler)} sudden-braking events: cell speed (3-lane mean)", loc="left", fontsize=9)
    fig.colorbar(im, ax=a1, pad=0.01).set_label("km/h")
    ref = np.nanmean(ort[:, dt < 0], axis=1)
    en_dusuk = np.nanmin(ort[:, dt >= 0], axis=1)
    a2.plot(dkm, ref - en_dusuk, color="#d7301f", lw=1.6)
    a2.axhline(5, color="0.6", lw=0.8, ls="--", label="5 km/h")
    a2.axvline(0, color="k", lw=0.6, ls=":")
    a2.set_xlabel("position relative to braking point (km; negative = upstream)")
    a2.set_ylabel("mean maximum speed drop (km/h)")
    a2.set_title("Upstream decay of the braking effect", loc="left", fontsize=9)
    a2.legend(fontsize=7)
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10, y=1.08)
    fig.savefig(os.path.join(hedef, "9_sudden_braking_effect.png"), bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ 10) trajectory diagram
def yorunge(kosu, m, hedef):
    import gzip
    from matplotlib.collections import LineCollection
    yol = os.path.join(kosu, "trajectories.csv.gz")
    if not os.path.exists(yol):
        return
    seg_km = _segment_km(kosu)
    dalgalar = csv_oku(os.path.join(kosu, "waves.csv")) if os.path.exists(os.path.join(kosu, "waves.csv")) else []
    carp = _carpismalar(kosu, seg_km)
    sen = m["senaryo"]
    t0 = sen["sure"]["isinma_s"]
    if dalgalar:
        o = max(dalgalar, key=lambda r: float(r["sure_s"]) * float(r["genlik_kmh"]) * float(r["segment_sayisi"]))
        yon, ta, tb = o["yon"], float(o["baslangic_s"]) - 90, float(o["bitis_s"]) + 240
        ka, kb = float(o["bas_km"]) - 2.5, float(o["son_km"]) + 0.8
        neden = (f"largest congestion: {DALGA_EN.get(o['tur'], o['tur'])}, {float(o['sure_s']):.0f} s, "
                 f"min {o['en_dusuk_hiz_kmh']} km/h")
    elif carp:
        c = carp[0]
        yon, ta, tb, ka, kb = c["yon"], c["t"] - 120, c["t"] + 180, c["km"] - 2, c["km"] + 0.5
        neden = "around the first collision"
    else:
        yon, ta, tb, ka, kb = "dogu", t0 + 600, t0 + 900, 3.0, 6.0
        neden = "no congestion: sample window"
    tb = min(tb, ta + 720)
    izler = {}
    with gzip.open(yol, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["yon"] != yon:
                continue
            t = float(r["t"])
            if ta <= t <= tb:
                k = float(r["km"])
                if ka <= k <= kb:
                    izler.setdefault(r["arac"], [r["tip"], []])[1].append((t, k, float(r["hiz_kmh"])))
    if not izler:
        return
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(14, 9), sharex=True)
    xs, ys, cs = [], [], []
    for tip, nk in izler.values():
        for t, k, v in nk:
            xs.append(t / 60)
            ys.append(k)
            cs.append(v)
    sc = a1.scatter(xs, ys, c=cs, s=1.2, cmap=HIZ_RENK, vmin=0, vmax=100, lw=0, rasterized=True)
    fig.colorbar(sc, ax=a1, pad=0.01).set_label("speed (km/h)")
    a1.set_title(f"{YON_ADI[yon]} — vehicle trajectories coloured by speed (all lanes) · {neden}", loc="left",
                 fontsize=9)
    for c in SINIF_RENK:
        parcalar = [np.array([(t / 60, k) for t, k, _ in nk]) for tip, nk in izler.values()
                    if sinif(tip) == c and len(nk) > 1]
        if parcalar:
            a2.add_collection(LineCollection(parcalar, colors=SINIF_RENK[c], lw=0.7 if c in ("sakin", "normal") else 1.1,
                                             alpha=0.85, label=c))
    a2.autoscale()
    a2.legend(fontsize=7, loc="upper left", ncol=6)
    a2.set_title("Same trajectories by driver class (red = aggressive car driver, pink = reckless heavy vehicle)", loc="left",
                 fontsize=9)
    for ax in (a1, a2):
        for f in _ani_frenler(kosu, seg_km):
            if f["yon"] == yon and ta <= f["t"] <= tb and ka <= f["km"] <= kb:
                ax.scatter(f["t"] / 60, f["km"], marker="v", s=60, c="k", zorder=5)
        for c in carp:
            if c["yon"] == yon and ta <= c["t"] <= tb and ka <= c["km"] <= kb:
                ax.scatter(c["t"] / 60, c["km"], marker="X", s=90, c="#00e5ff", edgecolors="k", zorder=6)
        ax.set_ylabel("position (km)")
        ax.set_ylim(ka, kb)
    a2.set_xlabel("simulation time (min) · ▼ sudden braking · ✕ collision")
    fig.suptitle(baslik(m, None), x=0.01, ha="left", fontsize=10)
    fig.savefig(os.path.join(hedef, "10_trajectories.png"), bbox_inches="tight", dpi=140)
    plt.close(fig)


ACIKLAMA = {
    "arac_sayisi": "vehicles departing in measurement window", "bitmeyen_yolculuk": "trips unfinished at end",
    "toplam_seyahat_suresi_saat": "total travel time (veh·h)", "ort_seyahat_suresi_s": "mean travel time (s)",
    "ort_hiz_kmh": "mean trip speed (km/h)", "ort_zaman_kaybi_s": "mean time loss (s)",
    "ort_durma_sayisi": "stops per vehicle", "duran_arac_orani": "share of vehicles that stopped",
    "ort_kalkis_gecikmesi_s": "insertion delay (s)", "throughput_arac_saat": "throughput (veh/h, both dirs)",
    "hiz_std_kmh": "speed std (space-time, km/h)", "segment_ici_hiz_dalgalanmasi_kmh": "within-segment speed fluctuation",
    "ort_kuyruk_km": "mean queue (<30 km/h, km)", "en_uzun_kuyruk_km": "longest queue (km)",
    "sikisiklik_olayi": "congestion events (<50 km/h, >=30 s)", "dalga_sayisi": "backward stop-and-go waves",
    "ort_dalga_genligi_kmh": "mean wave amplitude (km/h)", "ttc_olayi_100_arac": "TTC<1.5 s events / 100 veh",
    "carpisma": "collisions", "acil_fren": "emergency braking", "teleport": "teleports (stuck vehicles)",
    "serit_degistirme_100_arac_km": "lane changes / 100 veh·km",
    "delilik_orani": "chaos ratio (input, aggressive share)",
    "delilik_hiz_tolerans_asim_payi": "share above limit + 10%",
    "delilik_kisa_takip_payi": "share of headways < 1 s",
    "delilik_sol_serit_payi": "left-lane share",
    "delilik_sol_seritte_agir_payi": "heavy vehicles in left lane (share)",
    "delilik_sagdan_sollama_payi": "passing on the right (share of lane changes)",
}


def ozet_yaz(kosu, hedef):
    d = json.load(open(os.path.join(kosu, "run_summary.json"), encoding="utf-8"))
    with open(os.path.join(hedef, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(f"{d['run_id']} — {senaryo_adi_en({'kod': d['senaryo'], 'ad': d['senaryo_adi']})}\n\n")
        for k, v in d.items():
            if k in ACIKLAMA:
                f.write(f"  {ACIKLAMA[k]:42s} {v}\n")
            elif k.startswith("tur_"):
                p = k.split("_")
                rest = "_".join(p[2:]).replace("arac_sayisi", "vehicles").replace("ort_hiz_kmh", "mean speed (km/h)") \
                    .replace("ort_zaman_kaybi_s", "mean time loss (s)")
                f.write(f"  {TUR_EN.get(p[1], p[1]) + ': ' + rest:42s} {v}\n")
    return d


def ciz(kosu, hedef):
    os.makedirs(hedef, exist_ok=True)
    m = json.load(open(os.path.join(kosu, "manifest.json"), encoding="utf-8"))
    for fn in (zaman_uzay, temel_diyagram, segment_hizlari, yolculuk, limitler, arac_turleri, serit_zaman_uzay,
               serit_degistirme, ani_fren_etkisi, yorunge):
        fn(kosu, m, hedef)
    ozet_yaz(kosu, hedef)
    print(f"  grafikler: {os.path.relpath(hedef, ortak.KOK)}/ ({len(os.listdir(hedef))} dosya)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("senaryo")
    ap.add_argument("--kontrol", default="uncontrolled")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--uyum", type=float, default=None)
    ap.add_argument("--gui", action="store_true")       # so that it accepts the same arguments as run.sh sim
    ap.add_argument("--olcum-s", type=int, default=None)
    a = ap.parse_args()
    uyum = a.uyum
    if uyum is None and a.kontrol != "uncontrolled":
        uyum = json.load(open(os.path.join(ortak.SENARYO_DIZIN, "defaults.json")))["kontrol"]["uyum_orani"]
    kosu, hedef, _ = kosu_bul(a.senaryo, a.kontrol, a.seed, uyum)
    if not os.path.exists(os.path.join(kosu, "run_summary.json")):
        raise SystemExit(f"Run not found or not finished: {kosu}")
    ciz(kosu, hedef)


if __name__ == "__main__":
    main()
