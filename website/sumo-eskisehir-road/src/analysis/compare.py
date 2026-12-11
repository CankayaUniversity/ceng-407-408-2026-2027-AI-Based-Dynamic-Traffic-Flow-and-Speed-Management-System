"""
KARŞILAŞTIRMA — birden çok senaryonun (veya kontrolcünün) özet ölçütlerini yan yana çizer.

    ./run.sh karsilastir 1.1 1.2 1.3 1.4 1.5 1.6 1.7 [--kontrol uncontrolled] [--seed 1]
    ./run.sh karsilastir 1.7 --kontroller uncontrolled kural        (aynı senaryoda kontrolcüler)

Çıktı: figures/comparison/<ad>.png ve <ad>.csv
"""
import argparse
import csv
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common as ortak  # noqa: E402
from plots import TALEP_EN, TUR_EN, senaryo_adi_en  # noqa: E402

PANELLER = [
    ("ort_seyahat_suresi_s", "Mean travel time (s)", "lower is better"),
    ("ort_hiz_kmh", "Mean trip speed (km/h)", "higher is better"),
    ("throughput_arac_saat", "Throughput (veh/h, both directions)", "higher is better"),
    ("hiz_std_kmh", "Speed std, space-time (km/h)", "lower is better"),
    ("segment_ici_hiz_dalgalanmasi_kmh", "Within-segment speed fluctuation (km/h)", "lower is better"),
    ("sikisiklik_olayi", "Congestion events / backward waves", "lower is better"),
    ("ttc_olayi_100_arac", "TTC < 1.5 s events / 100 veh", "lower is better"),
    ("serit_degistirme_100_arac_km", "Lane changes / 100 veh·km", "info"),
    ("ort_kalkis_gecikmesi_s", "Insertion delay (s)", "lower is better"),
    ("ort_durma_sayisi", "Stops per vehicle", "lower is better"),
    ("ort_zaman_kaybi_s", "Mean time loss (s)", "lower is better"),
    ("ort_kuyruk_km", "Mean queue length (km, speed < 30)", "lower is better"),
]
RENK = {"dusuk": "#9ecae1", "orta": "#4292c6", "orta_yuksek": "#2171b5", "yuksek": "#08306b"}


def kosu_adi(kontrol, seed, uyum):
    ek = f"_u{uyum:.2f}" if kontrol != "uncontrolled" and uyum is not None and uyum < 1 else ""
    return f"{kontrol}{ek}_s{seed}"


DELILIK_PANELLER = [
    ("delilik_orani", "Chaos ratio (INPUT: share of aggressive drivers)"),
    ("delilik_hiz_tolerans_asim_payi", "Share driving above limit + 10% (fine threshold)"),
    ("delilik_kisa_takip_payi", "Share of headways < 1 s"),
    ("delilik_sol_serit_payi", "Share in the left lane (even split = 0.33)"),
    ("delilik_sol_seritte_agir_payi", "Heavy vehicles in the left lane (share)"),
    ("delilik_sagdan_sollama_payi", "Passing on the right (share of lane changes)"),
]
TUR_RENK = {"otomobil": "#4292c6", "motosiklet": "#fd8d3c", "otobus": "#41ab5d", "kamyon": "#737373",
            "tir": "#807dba"}


def delilik_grafigi(kayitlar, hedef, ad, kontroller, seed):
    """Delilik oranı (girdi) ve ölçülen karşılıkları + araç türüne göre hız/zaman kaybı."""
    if not any(d.get("delilik_hiz_tolerans_asim_payi") is not None for d in kayitlar):
        return
    fig, eksenler = plt.subplots(3, 3, figsize=(15.6, 10.5))
    x = list(range(len(kayitlar)))
    etiket = [d["_etiket"] for d in kayitlar]
    renkler = ["#d7301f" if (d.get("delilik_orani") or 0) >= 0.99 else
               "#fc8d59" if (d.get("delilik_orani") or 0) > 0 else "#9ecae1" for d in kayitlar]
    for ax, (anahtar, baslik) in zip(eksenler.flat, DELILIK_PANELLER):
        deger = [d.get(anahtar) or 0 for d in kayitlar]
        cubuk = ax.bar(x, deger, color=renkler, edgecolor="white")
        for c, v in zip(cubuk, deger):
            ax.text(c.get_x() + c.get_width() / 2, c.get_height(), f"{v:.2f}", ha="center", va="bottom", fontsize=7)
        ax.set_title(baslik, loc="left", fontsize=9)
        ax.set_xticks(x)
        ax.set_xticklabels(etiket, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(y=0.15)
    turler = [t for t in TUR_RENK if any(f"tur_{t}_ort_hiz_kmh" in d for d in kayitlar)]
    for ax, (alan, baslik) in zip(list(eksenler.flat)[6:8], [("ort_hiz_kmh", "Mean speed by vehicle class (km/h)"),
                                                              ("ort_zaman_kaybi_s", "Mean time loss by vehicle class (s)")]):
        w = 0.8 / max(1, len(turler))
        for i, t in enumerate(turler):
            ax.bar([xi - 0.4 + w * (i + 0.5) for xi in x], [d.get(f"tur_{t}_{alan}") or 0 for d in kayitlar],
                   width=w, color=TUR_RENK[t], label=TUR_EN.get(t, t))
        ax.set_title(baslik, loc="left", fontsize=9)
        ax.set_xticks(x)
        ax.set_xticklabels(etiket, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(fontsize=7, ncol=5, loc="lower left" if alan == "ort_hiz_kmh" else "upper left")
        if alan == "ort_hiz_kmh":
            ax.set_ylim(40, None)
    ax = list(eksenler.flat)[8]
    ax.bar(x, [d.get("carpisma") or 0 for d in kayitlar], color=renkler, edgecolor="white", label="collisions")
    ax.plot(x, [d.get("ttc_olayi_100_arac") or 0 for d in kayitlar], "ko-", ms=4, label="TTC<1.5 / 100 veh")
    ax.set_title("Safety: SUMO collisions (bars), TTC<1.5 / 100 veh (line)", loc="left", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(etiket, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=7)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color="#9ecae1", label="chaos 0 (calm)"), Patch(color="#fc8d59", label="mixed (0.2)"),
                        Patch(color="#d7301f", label="chaos 1 (aggressive)")],
               loc="upper right", ncol=3, fontsize=8, frameon=False)
    fig.suptitle(f"Chaos ratio and measured Turkish driver behaviours — control: "
                 f"{', '.join(kontroller)} · seed {seed}", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(hedef, f"{ad}__chaos.png"), dpi=130)
    plt.close(fig)
    print(f"  chaos: figures/comparison/{ad}__chaos.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("senaryolar", nargs="+")
    ap.add_argument("--kontrol", default="uncontrolled")
    ap.add_argument("--kontroller", nargs="+", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--uyum", type=float, default=None)
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--olcum-s", type=int, default=None)
    a = ap.parse_args()
    kontroller = a.kontroller or [a.kontrol]
    uyum = a.uyum
    if uyum is None:
        uyum = json.load(open(os.path.join(ortak.SENARYO_DIZIN, "defaults.json")))["kontrol"]["uyum_orani"]

    kayitlar = []
    for s in a.senaryolar:
        for k in kontroller:
            yol = os.path.join(ortak.CIKTI_DIZIN, s, kosu_adi(k, a.seed, uyum), "run_summary.json")
            if not os.path.exists(yol):
                print(f"  atlandı (koşu yok): {yol}")
                continue
            d = json.load(open(yol, encoding="utf-8"))
            m = json.load(open(os.path.join(os.path.dirname(yol), "manifest.json"), encoding="utf-8"))["senaryo"]
            d["_etiket"] = s + (f"\n{k}" if len(kontroller) > 1 else "")
            d["_ad"] = m["ad"]
            d["_talep"] = m["talep"]["dogu"] if isinstance(m["talep"]["dogu"], str) else "orta"
            d["_surucu"] = m["suruculer"] if isinstance(m["suruculer"], str) else "özel"
            kayitlar.append(d)
    if not kayitlar:
        raise SystemExit("Karşılaştırılacak koşu bulunamadı.")

    ad = "_".join(a.senaryolar) + ("__" + "-".join(kontroller) if len(kontroller) > 1 else f"__{kontroller[0]}") \
        + f"_s{a.seed}"
    hedef = os.path.join(ortak.GRAFIK_DIZIN, "comparison")
    os.makedirs(hedef, exist_ok=True)

    sutun = 3
    satir = (len(PANELLER) + sutun - 1) // sutun
    fig, eksenler = plt.subplots(satir, sutun, figsize=(5.2 * sutun, 3.3 * satir + 0.6))
    x = range(len(kayitlar))
    renkler = [RENK.get(d["_talep"], "#4292c6") for d in kayitlar]
    for ax, (anahtar, baslik, yon) in zip(eksenler.flat, PANELLER):
        deger = [d.get(anahtar) or 0 for d in kayitlar]
        cubuk = ax.bar(x, deger, color=renkler, edgecolor="white")
        if anahtar == "sikisiklik_olayi":
            ax.bar(x, [d.get("dalga_sayisi") or 0 for d in kayitlar], color="#d7301f", width=0.45,
                   label="backward wave")
            ax.legend(fontsize=7, loc="upper left")
        for c, v in zip(cubuk, deger):
            ax.text(c.get_x() + c.get_width() / 2, c.get_height(), f"{v:.3g}", ha="center", va="bottom", fontsize=7)
        ax.set_title(f"{baslik}  ({yon})", loc="left", fontsize=9)
        ax.set_xticks(list(x))
        ax.set_xticklabels([d["_etiket"] for d in kayitlar], fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(y=0.15)
    for ax in list(eksenler.flat)[len(PANELLER):]:
        ax.axis("off")
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=c, label=f"demand: {TALEP_EN.get(t, t)}") for t, c in RENK.items()],
               loc="upper right", ncol=4, fontsize=8, frameon=False)
    adlar = []
    for d in kayitlar:
        en = senaryo_adi_en({"kod": d["senaryo"], "ad": d["_ad"]})
        if f"{d['senaryo']} {en}" not in adlar:
            adlar.append(f"{d['senaryo']} {en}")
    satirlar = ["   ·   ".join(adlar[i:i + 4]) for i in range(0, len(adlar), 4)]
    fig.suptitle(f"Scenario comparison — control: {', '.join(kontroller)} · seed {a.seed}\n"
                 + "\n".join(satirlar), x=0.01, ha="left", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(os.path.join(hedef, f"{ad}.png"), dpi=130)
    plt.close(fig)

    delilik_grafigi(kayitlar, hedef, ad, kontroller, a.seed)

    alanlar = []
    for d in kayitlar:                       # türler koşudan koşuya değişebilir: bütün alanların birleşimi
        alanlar += [k for k in d if not k.startswith("_") and k not in alanlar]
    with open(os.path.join(hedef, f"{ad}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        w.writeheader()
        w.writerows(kayitlar)
    print(f"  comparison: figures/comparison/{ad}.png (+ .csv)")


if __name__ == "__main__":
    main()
