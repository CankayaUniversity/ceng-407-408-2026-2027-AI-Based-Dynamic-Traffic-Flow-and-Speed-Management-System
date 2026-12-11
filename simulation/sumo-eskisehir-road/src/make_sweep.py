"""
DELİLİK TARAMASI — senaryo dosyalarını üretir: scenarios/sweep/d<delilik×100>_<talep>.json

Soru: Trafik (sıkışıklık, dalga, kaza) delilikten mi doğuyor, yoksa kurallı sürüşte de oluşuyor mu?
Tasarım: 1.7 ile aynı yol ve aynı ani fren olayı (sadece ana yol); yalnızca delilik oranı ve talep değişir.
    delilik d: agresif payı d; geri kalan (1-d) karmadaki oranla (sakin 3 : normal 5) paylaşılır.
               d = 0.2 tam olarak 1.4/1.7'deki "karma" karışımıdır.
    talep:     orta_yuksek (1.7 ile aynı), yuksek (1.5/1.6 ile aynı)

    python3 src/make_sweep.py            # dosyaları yaz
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
            sen = {"kod": f"sweep/{ad}", "ad": f"Delilik {d:.1f}, talep {talep}, ani fren",
                   "kategori": "deney", "test_amaci": "Delilik oranının trafiğe etkisi (tarama)",
                   "talep": {"dogu": talep, "bati": talep}, "suruculer": karisim, "olaylar": ani_fren}
            with open(os.path.join(hedef, f"{ad}.json"), "w", encoding="utf-8") as f:
                json.dump(sen, f, ensure_ascii=False, indent=2)
            adlar.append(f"sweep/{ad}")
    return adlar


if __name__ == "__main__":
    print(" ".join(uret()))
