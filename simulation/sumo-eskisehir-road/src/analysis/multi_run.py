"""
ÇOK SEED / DELİLİK TARAMASI ANALİZİ (sistem Python'u: matplotlib + numpy)

    python3 src/analysis/multi_run.py senaryo 1.1 1.2 1.3 1.4 1.5 1.6 1.7     -> figures/multi_seed/
    python3 src/analysis/multi_run.py tarama                                 -> figures/chaos_sweep/

Bir "grup" = aynı senaryonun bütün seed'leri. Üretilenler:
    1_seed_distribution.png      her ölçütün seed'lere göre dağılımı (nokta = seed, çubuk = ortalama, en kötü seed etiketli)
    2_where_it_builds_up.png   yol boyunca sıkışık (<50) ve yavaş (<65 km/sa) hücre süresi; çarpışma ve dalga başları
    3_how_it_builds_up.png    sıkışıklıkların tetikleyicisi (ani fren / çarpışma / kendiliğinden), türü, süre–derinlik
    4_risk_matrix.png       kim kimi tehlikeye atıyor: sürücü sınıfı × sürücü sınıfı TTC ve DRAC olayları,
                             çarpışmalar, telefonla dikkati dağınık sürücülerin farkı
    5_chaos_effect.png     (tarama) delilik oranı -> trafik ve güvenlik ölçütleri, iki talep düzeyi
    6_measured_chaos.png    (tarama) girdi delilik oranı -> yolda ölçülen davranış payları
    worst_seeds.csv      her grubun en çok çarpışma / sıkışıklık / kuyruk üreten seed'i
    summary.csv                 grup ortalamaları, std, min, max
"""
import argparse
import csv
import glob
import gzip
import json
import os
import sys
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(BURASI))
sys.path.insert(0, BURASI)
import common as ortak  # noqa: E402
from plots import sinif, SINIF_RENK, HIZ_RENK, YON_ADI, DALGA_EN  # noqa: E402

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 130, "font.size": 9, "axes.titlesize": 9.5,
                     "axes.spines.top": False, "axes.spines.right": False})

OLCUTLER = [
    ("sikisiklik_olayi", "Congestion events (<50 km/h, ≥30 s)"),
    ("dalga_sayisi", "Backward stop-and-go waves"),
    ("carpisma", "Collisions (SUMO)"),
    ("acil_fren_100", "Emergency braking / 100 veh"),
    ("ttc_olayi_100_arac", "TTC < 1.5 s / 100 veh"),
    ("en_uzun_kuyruk_km", "Longest queue (km, <30 km/h)"),
    ("hiz_std_kmh", "Speed std (km/h)"),
    ("ort_hiz_kmh", "Mean trip speed (km/h)"),
    ("ort_zaman_kaybi_s", "Mean time loss (s/veh)"),
    ("serit_degistirme_100_arac_km", "Lane changes / 100 veh·km"),
    ("ort_kalkis_gecikmesi_s", "Insertion delay (s)"),
    ("throughput_arac_saat", "Throughput (veh/h, both directions)"),
]


# ------------------------------------------------------------------ veri
def kosulari_yukle(kod):
    """Bir senaryonun bütün kontrolsüz seed koşuları: [(seed, özet, klasör)]"""
    sonuc = []
    for d in sorted(glob.glob(os.path.join(ortak.CIKTI_DIZIN, kod, "uncontrolled_s*"))):
        yol = os.path.join(d, "run_summary.json")
        if os.path.exists(yol):
            o = json.load(open(yol, encoding="utf-8"))
            o["acil_fren_100"] = (o.get("acil_fren") or 0) / max(1, o["arac_sayisi"]) * 100
            sonuc.append((int(d.rsplit("_s", 1)[1]), o, d))
    return sorted(sonuc)


def _segment_km(d):
    km = {}
    for h in json.load(open(os.path.join(d, "cells.json"), encoding="utf-8")):
        km[h["segment_id"]] = min(km.get(h["segment_id"], 1e9), h["km_bas"])
    return km


def carpismalar(d, seg_km):
    yol = os.path.join(d, "collisions.xml")
    out = []
    if os.path.exists(yol):
        for _, el in ET.iterparse(yol, events=("end",)):
            if el.tag == "collision":
                seg = el.get("lane").rsplit("_", 1)[0]
                if seg in seg_km:
                    out.append({"t": float(el.get("time")), "yon": seg.split("_")[0],
                                "km": seg_km[seg] + float(el.get("pos")) / 1000,
                                "carpan": el.get("colliderType"), "carpilan": el.get("victimType")})
            el.clear()
    return out


def ani_frenler(d, seg_km):
    out = []
    with open(os.path.join(d, "events.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["event_type"] == "ani_fren" and r["segment_id"] in seg_km:
                out.append({"t": float(r["sim_time_s"]), "yon": r["segment_id"].split("_")[0],
                            "km": seg_km[r["segment_id"]] + 0.25})
    return out


def dalgalar(d):
    yol = os.path.join(d, "waves.csv")
    if not os.path.exists(yol):
        return []
    with open(yol, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tetikleyici(o, frenler, carp):
    """Sıkışıklık olayının sebebi: başlangıcından en çok 60 sn önce ve olayın 0.5 km önü ile 1 km ilerisi
    arasında çarpışma ya da ani fren varsa o; yoksa kendiliğinden (yoğunluk, şerit değiştirme, ağır vasıta)."""
    t, ka, kb, y = float(o["baslangic_s"]), float(o["bas_km"]) - 0.5, float(o["son_km"]) + 1.0, o["yon"]
    for c in carp:
        if c["yon"] == y and t - 90 <= c["t"] <= t + 10 and ka <= c["km"] <= kb:
            return "collision"
    for f in frenler:
        if f["yon"] == y and t - 60 <= f["t"] <= t + 10 and ka <= f["km"] <= kb:
            return "sudden braking"
    return "spontaneous"


def yavas_profil(d, t0, t1, esik):
    """Yol boyunca (0.1 km) hücre hızı eşik altındaki toplam süre (dakika / saat). Dönüş {yon: {km: dk}}"""
    out = {"dogu": {}, "bati": {}}
    with open(os.path.join(d, "cell_metrics.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = float(r["sim_time_s"])
            v = r["mean_speed_kmh"]
            if t0 < t <= t1 and v not in ("", "None"):
                v = float(v)
                k = round(float(r["km_bas"]), 1)
                for i, e in enumerate(esik):
                    if v < e:
                        a = out[r["yon"]].setdefault(k, [0.0] * len(esik))
                        a[i] += 10 / 60
    return out


# ------------------------------------------------------------------ grafikler
def seed_dagilimi(gruplar, hedef, baslik_ek):
    fig, eksenler = plt.subplots(4, 3, figsize=(16, 14))
    for ax, (k, ad) in zip(eksenler.flat, OLCUTLER):
        for i, (etiket, kosular, renk) in enumerate(gruplar):
            v = np.array([o.get(k) or 0 for _, o, _ in kosular], dtype=float)
            if not len(v):
                continue
            ax.bar(i, v.mean(), color=renk, alpha=0.35, width=0.7)
            ax.errorbar(i, v.mean(), yerr=v.std(ddof=1) if len(v) > 1 else 0, color="k", capsize=3, lw=0.8)
            jit = np.linspace(-0.22, 0.22, len(v))
            ax.scatter(i + jit, v, s=11, color=renk, edgecolors="k", lw=0.3, zorder=3)
            j = int(np.argmax(v))
            if v[j] > 0 and k != "ort_hiz_kmh" and k != "throughput_arac_saat":
                ax.annotate(f"s{kosular[j][0]}", (i + jit[j], v[j]), fontsize=6, xytext=(2, 2),
                            textcoords="offset points")
        ax.set_xticks(range(len(gruplar)))
        ax.set_xticklabels([g[0] for g in gruplar], fontsize=7.5)
        ax.set_title(ad, loc="left")
        ax.margins(y=0.12)
    n = sorted({len(g[1]) for g in gruplar})
    fig.suptitle(f"Distribution over seeds — dot: one seed, bar: mean, line: ±1 std, label: worst seed "
                 f"({'/'.join(map(str, n))} seed){baslik_ek}", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(os.path.join(hedef, "1_seed_distribution.png"))
    plt.close(fig)


def nerede_birikiyor(gruplar, hedef, baslik_ek, sure):
    t0, t1 = sure["isinma_s"], sure["isinma_s"] + sure["olcum_s"]
    esik = (50, 65)
    fig, eksenler = plt.subplots(3, 2, figsize=(16, 4 + 0.55 * len(gruplar) * 2 + 3.5),
                                 gridspec_kw={"height_ratios": [len(gruplar), len(gruplar), 4]})
    km = np.round(np.arange(0, 9.6, 0.1), 1)
    for c, yon in enumerate(("dogu", "bati")):
        M = np.zeros((2, len(gruplar), len(km)))
        carp_x, carp_y, dalga_x, dalga_y = [], [], [], []
        for gi, (etiket, kosular, renk) in enumerate(gruplar):
            for _, o, d in kosular:
                p = yavas_profil(d, t0, t1, esik)[yon]
                for k, a in p.items():
                    j = int(round(k * 10))
                    if j < len(km):
                        M[0, gi, j] += a[0] / len(kosular)
                        M[1, gi, j] += a[1] / len(kosular)
                sk = _segment_km(d)
                for x in carpismalar(d, sk):
                    if x["yon"] == yon:
                        carp_x.append(x["km"])
                        carp_y.append(gi)
                for w in dalgalar(d):
                    if w["yon"] == yon:
                        dalga_x.append(float(w["bas_km"]))
                        dalga_y.append(gi)
        for r, (ad, vmax_renk) in enumerate((("congested (<50 km/h)", "Reds"), ("slow (<65 km/h)", "Oranges"))):
            ax = eksenler[r, c]
            im = ax.pcolormesh(np.append(km, km[-1] + 0.1), np.arange(len(gruplar) + 1) - 0.5, M[r],
                               cmap=vmax_renk, shading="flat", vmin=0)
            ax.set_yticks(range(len(gruplar)))
            ax.set_yticklabels([g[0] for g in gruplar], fontsize=7.5)
            ax.invert_yaxis()
            ax.set_title(f"{YON_ADI[yon]} — {ad}: mean cell-minutes per seed (100 m cells)", loc="left")
            fig.colorbar(im, ax=ax, pad=0.01).set_label("minutes")
            ax.axvspan(0, 0.3, facecolor="none", edgecolor="#555", hatch="///", lw=0)
            ax.text(0.32, -0.45, "← entry point (map boundary: vehicles are inserted into dense\n    traffic here, so part of this build-up is artificial)",
                    fontsize=6.5, va="top", color="#333")
            if r == 0:
                ax.scatter(carp_x, carp_y, marker="X", s=45, c="#00e5ff", edgecolors="k", lw=0.5, zorder=4,
                           label="collision")
                ax.scatter(dalga_x, np.array(dalga_y) + 0.25, marker="|", s=40, c="k", lw=0.8, zorder=4,
                           label="start of congestion")
                ax.legend(fontsize=7, loc="lower right")
        ax = eksenler[2, c]
        for gi, (etiket, kosular, renk) in enumerate(gruplar):
            ax.plot(km, M[1, gi], color=renk, lw=1.3, label=etiket)
        ax.axvspan(0, 0.3, color="0.85", lw=0)
        ax.set_title(f"{YON_ADI[yon]} — slow (<65 km/h) cell-minutes along the road (grey: entry zone)", loc="left")
        ax.set_xlabel("position (km, direction of travel)")
        ax.legend(fontsize=7, ncol=4)
    fig.suptitle("Where does traffic build up along the road?" + baslik_ek, x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(os.path.join(hedef, "2_where_it_builds_up.png"))
    plt.close(fig)


TET_RENK = {"sudden braking": "#4a4a4a", "collision": "#00bcd4", "spontaneous": "#e6550d"}
TUR_RENK = {"geri_yayilan": "#d7301f", "buyuyen_kuyruk": "#fd8d3c", "sabit": "#9ecae1"}


def nasil_birikiyor(gruplar, hedef, baslik_ek):
    fig, eksenler = plt.subplots(2, 2, figsize=(15, 9))
    a1, a2, a3, a4 = eksenler.flat
    tum = []
    for gi, (etiket, kosular, renk) in enumerate(gruplar):
        tet = {k: 0 for k in TET_RENK}
        tur = {k: 0 for k in TUR_RENK}
        for _, o, d in kosular:
            sk = _segment_km(d)
            fr, cp = ani_frenler(d, sk), carpismalar(d, sk)
            for w in dalgalar(d):
                t = tetikleyici(w, fr, cp)
                tet[t] += 1 / len(kosular)
                tur[w["tur"]] = tur.get(w["tur"], 0) + 1 / len(kosular)
                tum.append((gi, float(w["sure_s"]), float(w["en_dusuk_hiz_kmh"]), w["geri_yayilim_hizi_kmh"], t))
        alt = 0
        for k, r in TET_RENK.items():
            a1.bar(gi, tet[k], bottom=alt, color=r, label=k if gi == 0 else None)
            alt += tet[k]
        a1.text(gi, alt, f"{alt:.1f}", ha="center", va="bottom", fontsize=7)
        alt = 0
        for k, r in TUR_RENK.items():
            a2.bar(gi, tur.get(k, 0), bottom=alt, color=r, label=DALGA_EN.get(k, k) if gi == 0 else None)
            alt += tur.get(k, 0)
    for ax, t in ((a1, "What triggered the congestion? (mean events per seed)"),
                  (a2, "Type of congestion (backward wave = stop-and-go)")):
        ax.set_xticks(range(len(gruplar)))
        ax.set_xticklabels([g[0] for g in gruplar], fontsize=7.5)
        ax.set_title(t, loc="left")
        ax.legend(fontsize=7)
    if tum:
        for gi, (etiket, _, renk) in enumerate(gruplar):
            x = [s for g, s, _, _, _ in tum if g == gi]
            y = [v for g, _, v, _, _ in tum if g == gi]
            if x:
                a3.scatter(x, y, s=14, color=renk, edgecolors="k", lw=0.3, label=etiket, alpha=0.8)
        a3.set_xscale("log")
        a3.set_xlabel("event duration (s, log scale)")
        a3.set_ylabel("minimum speed in event (km/h)")
        a3.set_title("Each congestion event: how long and how deep?", loc="left")
        a3.legend(fontsize=7, ncol=2)
        hz = [float(h) for _, _, _, h, _ in tum if h not in ("", None, "None")]
        if hz:
            a4.hist(hz, bins=20, color="#d7301f", alpha=0.8)
            a4.axvline(np.median(hz), color="k", ls="--", lw=0.8, label=f"median {np.median(hz):.0f} km/h")
            a4.legend(fontsize=7)
        a4.set_xlabel("backward propagation speed of the wave (km/h)")
        a4.set_title("How fast do stop-and-go waves travel upstream? (literature: 15–20 km/h)", loc="left")
    fig.suptitle("How does traffic build up?" + baslik_ek, x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(os.path.join(hedef, "3_how_it_builds_up.png"))
    plt.close(fig)


RISK_SINIF = ["calm", "normal", "aggressive", "motorcycle", "heavy", "heavy-reckless"]


def risk_matrisi(gruplar, hedef, baslik_ek, ssm_orani, ttc_esigi):
    ttc = np.zeros((len(RISK_SINIF), len(RISK_SINIF)))
    drac = np.zeros_like(ttc)
    carp = np.zeros_like(ttc)
    arac = {c: 0 for c in RISK_SINIF}
    dikkat = {}           # (profil, dikkatsiz?) -> [araç, ttc olayı, drac olayı]
    for _, kosular, _ in gruplar:
        for _, o, d in kosular:
            tip = {}
            for _, el in ET.iterparse(os.path.join(d, "tripinfo.xml"), events=("end",)):
                if el.tag == "tripinfo":
                    tip[el.get("id")] = el.get("vType")
                    c = sinif(el.get("vType"))
                    arac[c] = arac.get(c, 0) + 1
                    k = (c, "dikkatsiz" in el.get("vType"))
                    dikkat.setdefault(k, [0, 0, 0])[0] += 1
                el.clear()
            yol = os.path.join(d, "ssm.xml.gz")
            if os.path.exists(yol):
                for _, el in ET.iterparse(gzip.open(yol), events=("end",)):
                    if el.tag != "conflict":
                        continue
                    e, f = tip.get(el.get("ego")), tip.get(el.get("foe"))
                    if e and f:
                        ci, cj = RISK_SINIF.index(sinif(e)), RISK_SINIF.index(sinif(f))
                        m = el.find("minTTC")
                        if m is not None and m.get("value") not in (None, "NA") and m.get("type") != "111" \
                                and float(m.get("value")) < ttc_esigi:
                            ttc[ci, cj] += 1
                            dikkat.setdefault((sinif(e), "dikkatsiz" in e), [0, 0, 0])[1] += 1
                        m = el.find("maxDRAC")
                        if m is not None and m.get("value") not in (None, "NA") and m.get("type") != "111" \
                                and float(m.get("value")) > 3.0:
                            drac[ci, cj] += 1
                            dikkat.setdefault((sinif(e), "dikkatsiz" in e), [0, 0, 0])[2] += 1
                    el.clear()
            sk = _segment_km(d)
            for x in carpismalar(d, sk):
                carp[RISK_SINIF.index(sinif(x["carpan"])), RISK_SINIF.index(sinif(x["carpilan"]))] += 1
    norm = np.array([max(1, arac[c] * ssm_orani) for c in RISK_SINIF])[:, None] / 100
    fig, eksenler = plt.subplots(2, 2, figsize=(15, 11.5))
    for ax, M, ad, cmap in ((eksenler[0, 0], ttc / norm, f"TTC < {ttc_esigi} s events / 100 veh", "Reds"),
                            (eksenler[0, 1], drac / norm, "DRAC > 3 m/s² (hard braking needed) events / 100 veh", "Purples"),
                            (eksenler[1, 0], carp, "Collisions (total, all runs)", "Blues")):
        im = ax.imshow(M, cmap=cmap)
        for i in range(len(RISK_SINIF)):
            for j in range(len(RISK_SINIF)):
                if M[i, j] > 0:
                    ax.text(j, i, f"{M[i, j]:.2g}", ha="center", va="center", fontsize=8,
                            color="white" if M[i, j] > M.max() * 0.6 else "black")
        ax.set_xticks(range(len(RISK_SINIF)))
        ax.set_xticklabels(RISK_SINIF, rotation=30, fontsize=8)
        ax.set_yticks(range(len(RISK_SINIF)))
        ax.set_yticklabels(RISK_SINIF, fontsize=8)
        ax.set_xlabel("other vehicle (leader / vehicle hit)")
        ax.set_ylabel("driver at risk / colliding driver")
        ax.set_title(ad, loc="left")
        fig.colorbar(im, ax=ax, shrink=0.8)
    ax = eksenler[1, 1]
    sinif_ad = [c for c in RISK_SINIF if (c, True) in dikkat and (c, False) in dikkat]
    x = np.arange(len(sinif_ad))
    for i, (bayrak, ad, r) in enumerate(((False, "attentive", "#74a9cf"), (True, "distracted by phone", "#e6550d"))):
        v = [dikkat[(c, bayrak)][1] / max(1, dikkat[(c, bayrak)][0] * ssm_orani) * 100 for c in sinif_ad]
        ax.bar(x + (i - 0.5) * 0.38, v, width=0.38, color=r, label=ad)
        for xi, vi in zip(x, v):
            ax.text(xi + (i - 0.5) * 0.38, vi, f"{vi:.1f}", ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(sinif_ad, fontsize=8)
    ax.set_title(f"Effect of distraction: TTC < {ttc_esigi} s events / 100 veh", loc="left")
    ax.legend(fontsize=8)
    toplam = sum(arac.values())
    fig.suptitle(f"Who endangers whom? — {sum(len(g[1]) for g in gruplar)} runs, {toplam} vehicles; SSM on "
                 f"{ssm_orani * 100:.0f}% of vehicles (normalised by row){baslik_ek}\n"
                 "NOTE: SSM ignores lateral position; a motorcycle riding between lanes may be counted as following the car "
                 "beside it,\nso motorcycle TTC/DRAC values may be overestimated. The collision matrix is SUMO's actual "
                 "collision record.", x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(os.path.join(hedef, "4_risk_matrix.png"))
    plt.close(fig)


def ozet_yaz(gruplar, hedef):
    with open(os.path.join(hedef, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "n_seeds", "metric", "mean", "std", "min", "max", "max_seed"])
        for etiket, kosular, _ in gruplar:
            for k, _ in OLCUTLER:
                v = np.array([o.get(k) or 0 for _, o, _ in kosular], dtype=float)
                if len(v):
                    w.writerow([etiket, len(v), k, round(v.mean(), 3), round(v.std(ddof=1), 3) if len(v) > 1 else 0,
                                round(v.min(), 3), round(v.max(), 3), kosular[int(np.argmax(v))][0]])
    with open(os.path.join(hedef, "worst_seeds.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "most_collisions_seed", "collisions", "most_congestion_seed", "congestion_events",
                    "longest_queue_seed", "longest_queue_km"])
        for etiket, kosular, _ in gruplar:
            if not kosular:
                continue
            c = max(kosular, key=lambda x: (x[1].get("carpisma") or 0, x[1].get("sikisiklik_olayi") or 0))
            s = max(kosular, key=lambda x: (x[1].get("sikisiklik_olayi") or 0, x[1].get("en_uzun_kuyruk_km") or 0))
            q = max(kosular, key=lambda x: x[1].get("en_uzun_kuyruk_km") or 0)
            w.writerow([etiket, c[0], c[1].get("carpisma"), s[0], s[1].get("sikisiklik_olayi"), q[0],
                        q[1].get("en_uzun_kuyruk_km")])


# ------------------------------------------------------------------ delilik taraması
TARAMA_OLCUT = [k for k in OLCUTLER if k[0] not in ("throughput_arac_saat",)] + [
    ("delilik_hiz_tolerans_asim_payi", "Measured: share above limit + 10%"),
    ("delilik_kisa_takip_payi", "Measured: share of headways < 1 s"),
    ("delilik_sagdan_sollama_payi", "Measured: passing on the right (share)"),
    ("delilik_sol_seritte_agir_payi", "Measured: heavy vehicles in left lane (share)"),
]
TALEP_RENK = {"orta_yuksek": "#2171b5", "yuksek": "#cb181d"}
TALEP_DOSYA = {"orta_yuksek": "medium_high", "yuksek": "high"}


def tarama_egrileri(veri, hedef):
    """veri: {talep: [(delilik, kosular)]}"""
    for dosya, olcutler, baslik in (
            ("5_chaos_effect.png", TARAMA_OLCUT[:11], "Traffic and safety as the chaos ratio rises"),
            ("6_measured_chaos.png", TARAMA_OLCUT[11:] + [TARAMA_OLCUT[9], TARAMA_OLCUT[6]],
             "Input chaos ratio → behaviour measured on the road")):
        n = len(olcutler)
        sut = 4 if n > 6 else 3
        sat = (n + sut - 1) // sut
        fig, eksenler = plt.subplots(sat, sut, figsize=(4.3 * sut, 3.3 * sat + 0.8), squeeze=False)
        for ax, (k, ad) in zip(eksenler.flat, olcutler):
            for talep, liste in veri.items():
                x = [d for d, _ in liste]
                v = [np.array([o.get(k) or 0 for _, o, _ in ks], dtype=float) for _, ks in liste]
                ort = [a.mean() if len(a) else np.nan for a in v]
                sd = [a.std(ddof=1) if len(a) > 1 else 0 for a in v]
                ax.errorbar(x, ort, yerr=sd, color=TALEP_RENK[talep], marker="o", ms=4, capsize=3, lw=1.4,
                            label=f"demand {talep.replace('_yuksek', '-high').replace('yuksek', 'high').replace('orta', 'medium')}")
                for xi, a in zip(x, v):
                    ax.scatter([xi] * len(a), a, s=7, color=TALEP_RENK[talep], alpha=0.35, lw=0)
            ax.set_title(ad, loc="left")
            ax.set_xlabel("chaos ratio (share of aggressive drivers)")
            ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        for ax in list(eksenler.flat)[n:]:
            ax.axis("off")
        eksenler.flat[0].legend(fontsize=7)
        fig.suptitle(f"{baslik} — same main road and sudden braking as 1.7; dot = seed, line = mean ± std",
                     x=0.01, ha="left", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        fig.savefig(os.path.join(hedef, dosya))
        plt.close(fig)


# ------------------------------------------------------------------ ana
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mod", choices=["senaryo", "tarama"])
    ap.add_argument("senaryolar", nargs="*")
    a = ap.parse_args()
    vars_ = json.load(open(os.path.join(ortak.SENARYO_DIZIN, "defaults.json"), encoding="utf-8"))
    olc, sure = vars_["olcum"], vars_["sure"]
    renkler = plt.get_cmap("tab10").colors
    if a.mod == "senaryo":
        hedef = os.path.join(ortak.GRAFIK_DIZIN, "multi_seed")
        gruplar = []
        for i, s in enumerate(a.senaryolar):
            ks = kosulari_yukle(s)
            if ks:
                gruplar.append((s, ks, renkler[i % 10]))
        ek = ""
    else:
        hedef = os.path.join(ortak.GRAFIK_DIZIN, "chaos_sweep")
        veri = {}
        gruplar = []
        for talep in TALEP_RENK:
            for i, yol in enumerate(sorted(glob.glob(os.path.join(ortak.CIKTI_DIZIN, "sweep", f"c???_{TALEP_DOSYA[talep]}")))):
                d = int(os.path.basename(yol)[1:4]) / 100
                ks = kosulari_yukle(f"sweep/{os.path.basename(yol)}")
                if ks:
                    veri.setdefault(talep, []).append((d, ks))
                    kisa = "MH" if talep == "orta_yuksek" else "H"
                    gruplar.append((f"{kisa} c{d:.1f}", ks, plt.get_cmap("Reds" if kisa == "H" else "Blues")(0.3 + 0.7 * d)))
        ek = " — chaos sweep (MH = medium-high, H = high demand; c = chaos ratio; with sudden braking)"
    if not gruplar:
        raise SystemExit("Koşu bulunamadı.")
    os.makedirs(hedef, exist_ok=True)
    seed_dagilimi(gruplar, hedef, ek)
    nerede_birikiyor(gruplar, hedef, ek, sure)
    nasil_birikiyor(gruplar, hedef, ek)
    risk_matrisi(gruplar, hedef, ek, olc["ssm_orani"], olc["ttc_esigi_s"])
    ozet_yaz(gruplar, hedef)
    if a.mod == "tarama":
        tarama_egrileri(veri, hedef)
    print(f"  çok seed analizi: {os.path.relpath(hedef, ortak.KOK)}/ ({len(os.listdir(hedef))} dosya)")


if __name__ == "__main__":
    main()
