"""
CHAOS SWEEP — writes the scenario files: scenarios/sweep/c<chaos×100>_<demand>.json

Question: does traffic (congestion, waves, accidents) come from chaos, or does it also form when everybody follows the rules?
Design: same road and same sudden-braking event as 1.7 (main road only); only the chaos ratio and the demand change.
    chaos d:   aggressive share d; the rest (1-d) is split as in the mix (calm 3 : normal 5).
               d = 0.2 is exactly the mix "karma" of 1.4/1.7.
    demand:    orta_yuksek (as in 1.7), yuksek (as in 1.5/1.6)

    python3 src/make_sweep.py            # write the files
    ./run.sh coklu sweep/c000_high ... --seedler "1 2 3"
"""
import json
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELILIK = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
TALEP = ["orta_yuksek", "yuksek"]


def uret():
    ani_fren = json.load(open(os.path.join(KOK, "scenarios", "1.7.json"), encoding="utf-8"))["olaylar"]
    hedef = os.path.join(KOK, "scenarios", "sweep")
    os.makedirs(hedef, exist_ok=True)
    adlar = []
    for talep in TALEP:
        for d in DELILIK:
            ad = f"c{round(d * 100):03d}_{ {'orta_yuksek': 'medium_high', 'yuksek': 'high'}[talep]}"
            sakin, normal = (1 - d) * 3 / 8, (1 - d) * 5 / 8
            karisim = {k: round(v, 4) for k, v in (("sakin", sakin), ("normal", normal), ("agresif", d)) if v > 0}
            sen = {"kod": f"sweep/{ad}", "ad": f"Chaos sweep: chaos ratio {d:.1f}, demand "
                                                  f"{ {'orta_yuksek': 'medium-high', 'yuksek': 'high'}[talep]}, sudden braking",
                   "kategori": "deney", "test_amaci": "Effect of the chaos ratio on traffic (sweep)",
                   "talep": {"dogu": talep, "bati": talep}, "suruculer": karisim, "olaylar": ani_fren}
            with open(os.path.join(hedef, f"{ad}.json"), "w", encoding="utf-8") as f:
                json.dump(sen, f, ensure_ascii=False, indent=2)
            adlar.append(f"sweep/{ad}")
    return adlar


if __name__ == "__main__":
    print(" ".join(uret()))
