"""
Talep (araç üretimi): senaryodaki araç karışımı (KATMAN 2) × sürücü karışımı (KATMAN 3) × talep seviyesi
-> SUMO rota dosyası (vType dağılımı + rotalar + akışlar).

Senaryoda talep[yon] şunlardan biri olabilir:
    "orta"                                   seviye adı (defaults.json'daki talep_seviyeleri_arac_saat)
    3600                                     araç/saat
    [{"bas": 0, "son": 1200, "talep": "dusuk"}, ...]   zamanla değişen talep (Kategori 5 için)
"""
from xml.sax.saxutils import quoteattr

import vehicles as arac
import drivers as surucu


def _seviye(senaryo, deger):
    if isinstance(deger, (int, float)):
        return float(deger)
    return float(senaryo["talep_seviyeleri_arac_saat"][deger])


def _dilimler(senaryo, yon):
    """[(bas_s, son_s, arac_saat), ...]"""
    sure = senaryo["sure"]
    son = sure["isinma_s"] + sure["olcum_s"]
    t = senaryo["talep"][yon]
    if isinstance(t, list):
        return [(d["bas"], d["son"], _seviye(senaryo, d["talep"])) for d in t]
    return [(0, son, _seviye(senaryo, t))]


def _param_xml(params):
    return "".join(f'<param key="{k}" value="{v}"/>' for k, v in params.items())


def tip_karisimi(senaryo):
    """[(vtype_id, olasilik, {öznitelikler}, {param}), ...]

    Sürücü profili alan türler (otomobil, motosiklet...): tür × profil × (dikkatli / dikkatsiz).
    Ağır vasıtalar: tür × (kurala uyan / deli); deli payı = delilik oranı (sürücü karışımındaki agresif payı)."""
    surucu_karisimi = senaryo["suruculer"]
    if isinstance(surucu_karisimi, str):
        surucu_karisimi = senaryo["surucu_karisimlari"][surucu_karisimi]
    deli = surucu.delilik_orani(surucu_karisimi)
    alt_serit = bool(senaryo.get("alt_serit", {}).get("acik"))
    dikkat = senaryo.get("dikkatsizlik", {}).get("acik", True)
    tipler = []
    for tur, p_tur in senaryo["araclar"].items():
        if p_tur <= 0:
            continue
        fiz = arac.fiziksel_ozellikler(tur, alt_serit)
        bilgi = arac.TURLER[tur]
        if bilgi["surucu_etkiler"]:
            for profil, p_profil in surucu_karisimi.items():
                if p_profil <= 0:
                    continue
                d = dict(fiz)
                d.update(surucu.davranis(profil, bilgi["accel"], bilgi["decel"],
                                         senaryo.get("takip_modeli", "Krauss")))
                pd = surucu.PROFILLER[profil]["dikkatsiz_pay"] if dikkat else 0.0
                tipler.append((f"{tur}_{profil}", p_tur * p_profil * (1 - pd), d, {}))
                if pd > 0:
                    tipler.append((f"{tur}_{profil}_dikkatsiz", p_tur * p_profil * pd, dict(d),
                                   dict(surucu.DIKKATSIZ_PARAM)))
        else:
            d = dict(fiz)
            d.update(bilgi.get("davranis", {}))
            d["color"] = bilgi["color"]
            alt = [(tur, 1.0, d)]
            if tur in arac.AGIR_TURLER and deli > 0:
                dd = dict(d)
                dd.update(arac.AGIR_DELI)
                alt = [(tur, 1 - deli, d), (f"{tur}_deli", deli, dd)]
            # ağır vasıta şoförlerinde de telefon: EGM denetimleri ~%7-15 -> %10 (VARSAYIM)
            pd = arac.AGIR_DIKKATSIZ_PAY if dikkat and tur in arac.AGIR_TURLER else 0.0
            for vid, p_alt, da in alt:
                if p_alt <= 0:
                    continue
                tipler.append((vid, p_tur * p_alt * (1 - pd), da, {}))
                if pd > 0:
                    tipler.append((f"{vid}_dikkatsiz", p_tur * p_alt * pd, dict(da), dict(surucu.DIKKATSIZ_PARAM)))
    return tipler


def yaz(dosya, senaryo, segmentler):
    rotalar = {}
    for s in segmentler:
        rotalar.setdefault(s["yon"], []).append(s["segment_id"])

    satirlar = ['<?xml version="1.0" encoding="UTF-8"?>',
                f'<!-- talep.py ile üretildi: senaryo {senaryo["kod"]} - {senaryo["ad"]} -->',
                "<routes>",
                '    <vTypeDistribution id="karisik">']
    for vid, p, d, prm in tip_karisimi(senaryo):
        attr = " ".join(f"{k}={quoteattr(str(v))}" for k, v in d.items())
        if prm:
            satirlar.append(f'        <vType id="{vid}" probability="{p:.5f}" {attr}>{_param_xml(prm)}</vType>')
        else:
            satirlar.append(f'        <vType id="{vid}" probability="{p:.5f}" {attr}/>')
    satirlar.append("    </vTypeDistribution>")
    for yon, edges in rotalar.items():
        satirlar.append(f'    <route id="{yon}" edges="{" ".join(edges)}"/>')

    akislar = []
    for yon in rotalar:
        for i, (bas, son, q) in enumerate(_dilimler(senaryo, yon)):
            if q > 0:
                akislar.append((bas, f"{yon}_{i}", yon, son, q))
    for bas, fid, yon, son, q in sorted(akislar):   # SUMO akışları başlangıca göre sıralı ister
        satirlar.append(f'    <flow id="{fid}" type="karisik" route="{yon}" begin="{bas}" end="{son}" '
                        f'vehsPerHour="{q:.0f}" departLane="best" departSpeed="max"/>')
    satirlar += ["</routes>", ""]
    with open(dosya, "w", encoding="utf-8") as f:
        f.write("\n".join(satirlar))
