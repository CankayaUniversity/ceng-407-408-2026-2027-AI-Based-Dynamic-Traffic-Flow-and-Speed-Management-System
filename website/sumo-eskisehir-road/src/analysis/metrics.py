"""
MEASURES (SRS FR-20; Scenario Plan "Performance measures")

Computes from the raw SUMO output of one run (into the run folder):
    segment_metrics.csv   format of SRS Appendix A.1: run_id, sim_time_s, segment_id, yon, bas_km,
                          mean_speed_kmh, flow_veh_h, density_veh_km_lane, occupancy_pct, valid
    waves.csv          congestion / stop-and-go events found by waves.py
    run_summary.json/csv  summary measures (below)

Measurement window: [isinma, isinma + olcum] (without the warm-up). Trip measures use the vehicles that DEPART in
this window; flow measures use the vehicles that leave the road in this window.

Pure Python (no numpy): runs in the Python of Flatpak SUMO and in the system Python.
"""
import csv
import gzip
import json
import math
import os
import xml.etree.ElementTree as ET

try:
    from . import waves as dalga
except ImportError:
    import waves as dalga


def _ac(yol):
    return gzip.open(yol, "rb") if yol.endswith(".gz") else open(yol, "rb")


def _ort(x):
    return sum(x) / len(x) if x else None


def _std(x):
    if len(x) < 2:
        return None
    m = _ort(x)
    return math.sqrt(sum((a - m) ** 2 for a in x) / (len(x) - 1))


def _yuvarla(d, n=2):
    return {k: (round(v, n) if isinstance(v, float) else v) for k, v in d.items()}


# ------------------------------------------------------------------ segment measurements
def segment_metrikleri(edgedata, segmentler, run_id, cikti_csv):
    bilgi = {s["segment_id"]: s for s in segmentler}
    satirlar = []
    for _, el in ET.iterparse(edgedata, events=("end",)):
        if el.tag != "interval":
            continue
        t0, t1 = float(el.get("begin")), float(el.get("end"))
        for e in el.findall("edge"):
            sid = e.get("id")
            if sid not in bilgi:
                continue
            s = bilgi[sid]
            ornek = float(e.get("sampledSeconds", 0))
            hiz = float(e.get("speed")) * 3.6 if e.get("speed") is not None and ornek > 0 else None
            cikan = int(e.get("left", 0)) + int(e.get("arrived", 0))
            satirlar.append({
                "run_id": run_id, "sim_time_s": t1, "segment_id": sid, "yon": s["yon"],
                "bas_km": round(s["bas_m"] / 1000, 3),
                "mean_speed_kmh": None if hiz is None else round(hiz, 2),
                "flow_veh_h": round(cikan / (t1 - t0) * 3600, 1),
                "density_veh_km_lane": round(float(e.get("laneDensity", 0)), 2),
                "occupancy_pct": round(float(e.get("occupancy", 0)), 2),
                "valid": True,
            })
        el.clear()
    with open(cikti_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        w.writerows(satirlar)
    return satirlar


def hucre_metrikleri(e2_dosyasi, hucreler, periyot, cikti_csv):
    """Cell speeds from the E2 area detectors (~100 m on every lane). Lanes are weighted by the sampled
    vehicle-seconds; standing vehicles are included (in a jam the speed falls to 0, it does not look empty)."""
    bilgi = {h["hucre_id"]: h for h in hucreler}
    top = {}
    for _, el in ET.iterparse(_ac(e2_dosyasi), events=("end",)):
        if el.tag != "interval":
            continue
        hid = el.get("id").rsplit("_", 1)[0]
        ss = float(el.get("sampledSeconds", 0))
        v = float(el.get("meanSpeed", -1))
        a = top.setdefault((float(el.get("end")), hid), [0.0, 0.0])
        if ss > 0 and v >= 0:
            a[0] += ss
            a[1] += v * ss
        el.clear()
    satirlar = []
    for (t, hid), (ss, vss) in sorted(top.items()):
        h = bilgi[hid]
        satirlar.append({"sim_time_s": t, "hucre_id": hid, "segment_id": h["segment_id"], "yon": h["yon"],
                         "km_bas": h["km_bas"],
                         "mean_speed_kmh": round(vss / ss * 3.6, 2) if ss > 0 else None,
                         "density_veh_km_lane": round(ss / (periyot * h["uzunluk_m"] / 1000 * h["serit"]), 2)})
    with open(cikti_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        w.writerows(satirlar)
    return satirlar


def oku_hucre_metrikleri(yol):
    satirlar = []
    with open(yol, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["sim_time_s"] = float(r["sim_time_s"])
            r["km_bas"] = float(r["km_bas"])
            r["mean_speed_kmh"] = float(r["mean_speed_kmh"]) if r["mean_speed_kmh"] not in ("", "None") else None
            r["density_veh_km_lane"] = float(r["density_veh_km_lane"])
            satirlar.append(r)
    return satirlar


def _izgara(satirlar, birimler, anahtar, t_bas, t_son):
    sira = {b[anahtar]: j for j, b in enumerate(birimler)}
    zaman = sorted({r["sim_time_s"] for r in satirlar
                    if (t_bas is None or r["sim_time_s"] > t_bas) and (t_son is None or r["sim_time_s"] <= t_son)})
    zi = {t: i for i, t in enumerate(zaman)}
    g = [[None] * len(birimler) for _ in zaman]
    for r in satirlar:
        if r[anahtar] in sira and r["sim_time_s"] in zi:
            g[zi[r["sim_time_s"]]][sira[r[anahtar]]] = r["mean_speed_kmh"]
    return g, zaman


def izgara(satirlar, segmentler, yon, t_bas=None, t_son=None):
    """Time–space speed grid of the segments. Returns: (izgara[t][seg], zamanlar, baslangic_km, idler)"""
    segs = sorted((s for s in segmentler if s["yon"] == yon), key=lambda s: s["sira"])
    g, zaman = _izgara(satirlar, segs, "segment_id", t_bas, t_son)
    return g, zaman, [s["bas_m"] / 1000 for s in segs], [s["segment_id"] for s in segs]


def izgara_hucre(satirlar, hucreler, yon, t_bas=None, t_son=None):
    """Time–space speed grid of the cells (ordered in driving direction)."""
    hs = sorted((h for h in hucreler if h["yon"] == yon), key=lambda h: h["km_bas"])
    g, zaman = _izgara(satirlar, hs, "hucre_id", t_bas, t_son)
    return g, zaman, [h["km_bas"] for h in hs], [h["hucre_id"] for h in hs]


# ------------------------------------------------------------------ summary
def ozet(kosu_dizini, senaryo, segmentler, run_id, satirlar=None):
    sure = senaryo["sure"]
    t_bas, t_son = sure["isinma_s"], sure["isinma_s"] + sure["olcum_s"]
    olc = senaryo["olcum"]
    yasal = senaryo["ag"]["yasal_limit_kmh"]
    yonler = sorted({s["yon"] for s in segmentler})
    if satirlar is None:
        satirlar = oku_segment_metrikleri(os.path.join(kosu_dizini, "segment_metrics.csv"))

    # --- trips (tripinfo)
    yol = {y: [] for y in yonler}
    bitmeyen = 0
    cikis_sayisi = {y: 0 for y in yonler}
    for _, el in ET.iterparse(os.path.join(kosu_dizini, "tripinfo.xml"), events=("end",)):
        if el.tag != "tripinfo":
            continue
        y = el.get("id").split("_")[0]
        dep, arr = float(el.get("depart")), float(el.get("arrival"))
        if el.get("vaporized") or arr < 0:
            if t_bas <= dep <= t_son:
                bitmeyen += 1
        else:
            if t_bas < arr <= t_son:
                cikis_sayisi[y] += 1
            if t_bas <= dep <= t_son:
                yol[y].append({"sure": float(el.get("duration")), "uzunluk": float(el.get("routeLength")),
                               "kayip": float(el.get("timeLoss")), "durma": int(el.get("waitingCount")),
                               "bekleme": float(el.get("waitingTime")),
                               "kalkis_gecikmesi": float(el.get("departDelay")),
                               "tur": el.get("vType", "").split("_")[0]})
        el.clear()
    tum = [a for y in yonler for a in yol[y]]

    d = {"run_id": run_id, "senaryo": senaryo["kod"], "senaryo_adi": senaryo["ad"],
         "kontrol": senaryo["_kosu"]["kontrol"], "seed": senaryo["_kosu"]["seed"],
         "uyum_orani": senaryo["_kosu"]["uyum"], "arac_sayisi": len(tum), "bitmeyen_yolculuk": bitmeyen}
    d["toplam_seyahat_suresi_saat"] = sum(a["sure"] for a in tum) / 3600
    d["ort_seyahat_suresi_s"] = _ort([a["sure"] for a in tum])
    d["ort_hiz_kmh"] = _ort([a["uzunluk"] / a["sure"] * 3.6 for a in tum if a["sure"] > 0])
    d["ort_zaman_kaybi_s"] = _ort([a["kayip"] for a in tum])
    d["ort_durma_sayisi"] = _ort([a["durma"] for a in tum])
    d["duran_arac_orani"] = _ort([1.0 if a["durma"] > 0 else 0.0 for a in tum])
    d["ort_kalkis_gecikmesi_s"] = _ort([a["kalkis_gecikmesi"] for a in tum])
    for y in yonler:
        d[f"{y}_ort_seyahat_suresi_s"] = _ort([a["sure"] for a in yol[y]])
        d[f"{y}_throughput_arac_saat"] = cikis_sayisi[y] / (sure["olcum_s"] / 3600)
    d["throughput_arac_saat"] = sum(cikis_sayisi.values()) / (sure["olcum_s"] / 3600)
    for tur in sorted({a["tur"] for a in tum}):     # per vehicle type (car, motorcycle, bus, truck, semi-trailer)
        ta = [a for a in tum if a["tur"] == tur]
        d[f"tur_{tur}_arac_sayisi"] = len(ta)
        d[f"tur_{tur}_ort_hiz_kmh"] = _ort([a["uzunluk"] / a["sure"] * 3.6 for a in ta if a["sure"] > 0])
        d[f"tur_{tur}_ort_zaman_kaybi_s"] = _ort([a["kayip"] for a in ta])

    # --- speed variance, queue, waves (segment measurements)
    pencere = [r for r in satirlar if t_bas < r["sim_time_s"] <= t_son and r["mean_speed_kmh"] is not None]
    hizlar = [r["mean_speed_kmh"] for r in pencere]
    d["hiz_std_kmh"] = _std(hizlar)
    zamansal = []
    for s in segmentler:
        seri = [r["mean_speed_kmh"] for r in pencere if r["segment_id"] == s["segment_id"]]
        if len(seri) > 2:
            zamansal.append(_std(seri))
    d["segment_ici_hiz_dalgalanmasi_kmh"] = _ort(zamansal)
    # Queue and waves from the finer cell measurement (if there is one), otherwise from the segments
    hucre_csv = os.path.join(kosu_dizini, "cell_metrics.csv")
    hucreler_json = os.path.join(kosu_dizini, "cells.json")
    if os.path.exists(hucre_csv) and os.path.exists(hucreler_json):
        with open(hucreler_json, encoding="utf-8") as f:
            hucreler = json.load(f)
        hsat = oku_hucre_metrikleri(hucre_csv)
        uzunluk = {h["hucre_id"]: h["uzunluk_m"] / 1000 for h in hucreler}
        kaynak, anahtar = hsat, "hucre_id"
        izgara_al = lambda y: izgara_hucre(hsat, hucreler, y, t_bas, t_son)  # noqa: E731
        d["dalga_cozunurlugu"] = f"{senaryo['olcum'].get('hucre_m', 100)} m cell"
    else:
        uzunluk = {s["segment_id"]: s["uzunluk_m"] / 1000 for s in segmentler}
        kaynak, anahtar = satirlar, "segment_id"
        izgara_al = lambda y: izgara(satirlar, segmentler, y, t_bas, t_son)  # noqa: E731
        d["dalga_cozunurlugu"] = "segment"
    kuyruk_km = {}
    adimlar = set()
    for r in kaynak:
        if t_bas < r["sim_time_s"] <= t_son and r["mean_speed_kmh"] is not None:
            adimlar.add(r["sim_time_s"])
            if r["mean_speed_kmh"] < 30:
                kuyruk_km[r["sim_time_s"]] = kuyruk_km.get(r["sim_time_s"], 0) + uzunluk[r[anahtar]]
    d["ort_kuyruk_km"] = sum(kuyruk_km.values()) / (len(adimlar) or 1)
    d["en_uzun_kuyruk_km"] = max(kuyruk_km.values(), default=0.0)

    tum_olaylar = []
    for y in yonler:
        g, zaman, km, _ = izgara_al(y)
        for o in dalga.olaylari_bul(g, zaman, km, olc["dalga_hiz_esigi_kmh"], olc["dalga_min_sure_s"], yasal):
            o["yon"] = y
            tum_olaylar.append(o)
    with open(os.path.join(kosu_dizini, "waves.csv"), "w", newline="", encoding="utf-8") as f:
        alanlar = ["yon", "baslangic_s", "bitis_s", "sure_s", "tur", "ilk_segment", "son_segment", "bas_km",
                   "son_km", "segment_sayisi", "en_dusuk_hiz_kmh", "genlik_kmh", "geri_yayilim_hizi_kmh"]
        w = csv.DictWriter(f, fieldnames=alanlar)
        w.writeheader()
        w.writerows(tum_olaylar)
    d["sikisiklik_olayi"] = len(tum_olaylar)
    d["dalga_sayisi"] = sum(1 for o in tum_olaylar if o["tur"] == "geri_yayilan")
    d["ort_dalga_genligi_kmh"] = _ort([o["genlik_kmh"] for o in tum_olaylar])

    # --- safety (SSM: TTC; SUMO statistics)
    ssm = os.path.join(kosu_dizini, "ssm.xml.gz")
    ttc = 0
    if os.path.exists(ssm):
        for _, el in ET.iterparse(_ac(ssm), events=("end",)):
            # type 111 = an overlap that SSM takes for a "collision". With the sublane model, vehicles that share a lane
            # side by side (motorcycle + car) are counted like this without looking at the lateral position; real collisions
            # come from SUMO's own counter (d["carpisma"]). That is why 111 does not enter the TTC count.
            if el.tag == "minTTC" and el.get("value") not in (None, "NA") and el.get("type") != "111":
                if float(el.get("value")) < olc["ttc_esigi_s"]:
                    ttc += 1
            if el.tag == "conflict":
                el.clear()
    donanimli = max(1.0, olc["ssm_orani"] * (len(tum) + bitmeyen))
    d["ttc_olayi_100_arac"] = ttc / donanimli * 100
    ist = os.path.join(kosu_dizini, "statistics.xml")
    if os.path.exists(ist):
        k = ET.parse(ist).getroot()
        g = k.find("safety")
        d["carpisma"] = int(g.get("collisions", 0)) if g is not None else None
        d["acil_fren"] = int(g.get("emergencyBraking", 0)) if g is not None else None
        tp = k.find("teleports")
        d["teleport"] = int(tp.get("total", 0)) if tp is not None else None

    # --- lane changes
    lc = os.path.join(kosu_dizini, "lanechanges.xml.gz")
    if os.path.exists(lc):
        n = 0
        for _, el in ET.iterparse(_ac(lc), events=("end",)):
            if el.tag == "change" and el.get("reason") != "sublane":   # sideways shifts inside a lane do not count
                if t_bas <= float(el.get("time")) <= t_son:
                    n += 1
                el.clear()
        arac_km = sum(a["uzunluk"] for a in tum) / 1000
        d["serit_degistirme_100_arac_km"] = n / arac_km * 100 if arac_km else None

    d.update(delilik_metrikleri(kosu_dizini, senaryo, t_bas, t_son))

    d = _yuvarla(d, 3)
    with open(os.path.join(kosu_dizini, "run_summary.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(os.path.join(kosu_dizini, "run_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(d.keys()))
        w.writeheader()
        w.writerow(d)
    return d


AGIR_ONEK = ("otobus", "kamyon", "tir")


def delilik_metrikleri(kosu_dizini, senaryo, t_bas, t_son):
    """MEASURED counterparts of the chaos ratio (measurement window, vehicle samples every 10 s: fcd.xml.gz).
        delilik_orani                     input: share of aggressive drivers in the driver mix
        delilik_hiz_tolerans_asim_payi    share of vehicle samples faster than the legal limit + 10% (KTK Art. 51)
        delilik_kisa_takip_payi           share following the vehicle ahead with a time gap below 1 s
                                          (samples with speed > 18 km/h and a leader within 150 m)
        delilik_sol_serit_payi            share of vehicle samples in the leftmost lane (even spread over 3 lanes = 0.33)
        delilik_sol_seritte_agir_payi     share of heavy vehicle (bus/truck/semi-trailer) samples in the leftmost lane
        delilik_sagdan_sollama_payi       share of lane changes that go to the RIGHT to gain speed
    """
    k = senaryo["suruculer"]
    if isinstance(k, str):
        k = senaryo["surucu_karisimlari"][k]
    d = {"delilik_orani": float(k.get("agresif", 0.0))}
    yasal = senaryo["ag"]["yasal_limit_kmh"] / 3.6
    sol = senaryo["ag"]["serit"] - 1
    fcd = os.path.join(kosu_dizini, "fcd.xml.gz")
    if os.path.exists(fcd):
        n = hizli = takip_n = kisa = soldaki = agir = agir_sol = 0
        t = -1.0
        for olay, el in ET.iterparse(_ac(fcd), events=("start", "end")):
            if olay == "start":
                if el.tag == "timestep":
                    t = float(el.get("time"))
                continue
            if el.tag == "vehicle":
                if t_bas <= t <= t_son:
                    v = float(el.get("speed"))
                    ln = int(el.get("lane").rsplit("_", 1)[1])
                    n += 1
                    hizli += v > 1.1 * yasal
                    soldaki += ln == sol
                    if el.get("type").startswith(AGIR_ONEK):
                        agir += 1
                        agir_sol += ln == sol
                    g = el.get("leaderGap")
                    if v > 5 and g not in (None, "", "None") and float(g) >= 0:
                        takip_n += 1
                        kisa += float(g) / v < 1.0
                el.clear()
            elif el.tag == "timestep":
                el.clear()
        d["delilik_hiz_tolerans_asim_payi"] = hizli / n if n else None
        d["delilik_kisa_takip_payi"] = kisa / takip_n if takip_n else None
        d["delilik_sol_serit_payi"] = soldaki / n if n else None
        d["delilik_sol_seritte_agir_payi"] = agir_sol / agir if agir else None
    lc = os.path.join(kosu_dizini, "lanechanges.xml.gz")
    if os.path.exists(lc):
        toplam = sag = 0
        for _, el in ET.iterparse(_ac(lc), events=("end",)):
            if el.tag == "change" and t_bas <= float(el.get("time")) <= t_son and el.get("reason") != "sublane":
                toplam += 1
                sag += el.get("dir") == "-1" and "speedGain" in (el.get("reason") or "")
            el.clear()
        d["delilik_sagdan_sollama_payi"] = sag / toplam if toplam else None
    return d


def oku_segment_metrikleri(yol):
    satirlar = []
    with open(yol, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["sim_time_s"] = float(r["sim_time_s"])
            r["bas_km"] = float(r["bas_km"])
            r["mean_speed_kmh"] = float(r["mean_speed_kmh"]) if r["mean_speed_kmh"] not in ("", "None") else None
            for k in ("flow_veh_h", "density_veh_km_lane", "occupancy_pct"):
                r[k] = float(r[k])
            satirlar.append(r)
    return satirlar
