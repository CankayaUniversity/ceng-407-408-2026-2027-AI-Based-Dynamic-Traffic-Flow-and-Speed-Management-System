"""
SIMULATION — puts the 5 layers together and runs a scenario (SUMO + TraCI).

    ./run.sh sim 1.3                          # no control, seed 1
    ./run.sh sim 1.7 --kontrol kural --uyum 0.75 --seed 2
    ./run.sh sim 1.1 --gui                    # watch it in sumo-gui

Flow:
    scenarios/defaults.json + scenarios/<code>.json  -> settings
    LAYER 1   sumo/network/<network>.net.xml (built with src/build_network.py if missing)
    LAYER 2+3 demand.py -> demand.rou.xml in the run folder (vehicle type × driver profile × demand)
    loop: every step   LAYER 4 events, driver compliance
          every 10 s   measurement (segment speed/vehicles), FR-10 warning about a speed drop to the neighbour
          every period LAYER 5 controller -> safety filter -> apply the limits -> control_log.csv
    at the end analysis/metrics.py -> segment_metrics.csv, waves.csv, run_summary.json

Run folder: outputs/<scenario>/<control>[_u<compliance>]_s<seed>/
"""
import argparse
import copy
import csv
import os
import random
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "control"))
import common as ortak  # noqa: E402

ortak.sumo_yolu_ekle()
import traci  # noqa: E402
from traci import constants as tc  # noqa: E402

import demand as talep  # noqa: E402
import events as olay  # noqa: E402
import controllers as kontrolcu  # noqa: E402
from safety_filter import GuvenlikFiltresi  # noqa: E402
from compliance import Uyum  # noqa: E402
from analysis import metrics as metrikler  # noqa: E402


def derin_birlestir(taban, ust):
    sonuc = copy.deepcopy(taban)
    for k, v in ust.items():
        if isinstance(v, dict) and isinstance(sonuc.get(k), dict):
            sonuc[k] = derin_birlestir(sonuc[k], v)
        else:
            sonuc[k] = copy.deepcopy(v)
    return sonuc


def senaryo_yukle(kod):
    yol = os.path.join(ortak.SENARYO_DIZIN, f"{kod}.json")
    if not os.path.exists(yol):
        raise SystemExit(f"Scenario not found: {yol}")
    return derin_birlestir(ortak.json_oku(os.path.join(ortak.SENARYO_DIZIN, "defaults.json")), ortak.json_oku(yol))


def kosu_dizini(kod, kontrol, uyum, seed):
    ek = f"_u{uyum:.2f}" if kontrol != "uncontrolled" and uyum < 1 else ""
    return os.path.join(ortak.CIKTI_DIZIN, kod, f"{kontrol}{ek}_s{seed}")


def agi_hazirla(senaryo):
    a = senaryo["ag"]
    ad = ortak.ag_adi(senaryo)
    net = os.path.join(ortak.SUMO_DIZIN, "network", f"{ad}.net.xml")
    if not os.path.exists(net):
        print(f"Network missing, building it: {ad}")
        subprocess.run([sys.executable, os.path.join(ortak.KOD, "ag_hazirla.py"), "--serit", str(a["serit"]),
                        "--segment", str(a["segment_m"]), "--limit", str(a["yasal_limit_kmh"])], check=True)
    return net, ortak.json_oku(os.path.join(ortak.SUMO_DIZIN, "network", f"{ad}.segments.json"))["segmentler"]


def olcum_dosyasi_yaz(dosya, net, segmentler, olc):
    """Two measurement layers:
      - segment (edgeData): mean of every segment over olcum_araligi_s -> segment_metrics.csv (SRS Appendix A.1)
      - cell (E2 area detectors): pieces of hucre_m on every lane -> cell_metrics.csv
        The controller does NOT see this; it is only for evaluation/figures (the 500 m mean hides short waves).
    Returns: cell table."""
    import sumolib
    agobj = sumolib.net.readNet(net)
    hucreler, satirlar = [], []
    for s in segmentler:
        e = agobj.getEdge(s["segment_id"])
        L = e.getLength()                       # a little shorter than the drawn length because of the junction
        n = max(1, round(L / olc["hucre_m"]))
        dl, olcek = L / n, s["uzunluk_m"] / L
        for k in range(n):
            hid = f"{s['segment_id']}_h{k}"
            hucreler.append({"hucre_id": hid, "segment_id": s["segment_id"], "yon": s["yon"],
                             "km_bas": round((s["bas_m"] + k * dl * olcek) / 1000, 4),
                             "uzunluk_m": round(dl, 2), "serit": e.getLaneNumber()})
            for ln in range(e.getLaneNumber()):
                satirlar.append(f'    <laneAreaDetector id="{hid}_{ln}" lane="{s["segment_id"]}_{ln}" '
                                f'pos="{k * dl:.2f}" endPos="{min(L, (k + 1) * dl) - 0.01:.2f}" '
                                f'period="{olc["olcum_araligi_s"]}" file="cell.xml.gz"/>')
    with open(dosya, "w", encoding="utf-8") as f:
        f.write("<additional>\n")
        f.write(f'    <edgeData id="segment" period="{olc["olcum_araligi_s"]}" file="edgedata.xml" '
                f'excludeEmpty="false"/>\n')
        f.write("\n".join(satirlar) + "\n</additional>\n")
    return hucreler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("senaryo", help="scenario code, e.g. 1.3")
    ap.add_argument("--kontrol", default="uncontrolled", choices=list(kontrolcu.KONTROLCULER))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--uyum", type=float, default=None, help="share of drivers who follow the speed advice (0-1)")
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--olcum-s", type=int, default=None, help="shorten the measurement (for quick tests)")
    ap.add_argument("--yorunge", action="store_true",
                    help="record the position of every vehicle once per second in the measurement window (trajectories.csv.gz, trajectory figure)")
    args = ap.parse_args()

    sen = senaryo_yukle(args.senaryo)
    if args.olcum_s:
        sen["sure"]["olcum_s"] = args.olcum_s
    uyum_orani = args.uyum if args.uyum is not None else sen["kontrol"]["uyum_orani"]
    if args.kontrol == "uncontrolled":
        uyum_orani = 1.0                        # compliance has no meaning without control (Scenario Plan)
    sen["_kosu"] = {"kontrol": args.kontrol, "seed": args.seed, "uyum": uyum_orani, "gui": args.gui}
    run_id = f"{sen['kod']}_{args.kontrol}" + (f"_u{uyum_orani:.2f}" if uyum_orani < 1 else "") + f"_s{args.seed}"
    dizin = kosu_dizini(sen["kod"], args.kontrol, uyum_orani, args.seed)
    os.makedirs(dizin, exist_ok=True)

    net, segmentler = agi_hazirla(sen)
    seg_idleri = [s["segment_id"] for s in segmentler]
    yasal = {s["segment_id"]: s["yasal_limit_kmh"] for s in segmentler}
    uzunluk = {s["segment_id"]: s["uzunluk_m"] for s in segmentler}
    serit = {s["segment_id"]: s["serit"] for s in segmentler}
    asagi = {s["segment_id"]: s["asagi_akis"] for s in segmentler}

    rou = os.path.join(dizin, "demand.rou.xml")
    talep.yaz(rou, sen, segmentler)
    olc = sen["olcum"]
    hucreler = olcum_dosyasi_yaz(os.path.join(dizin, "measurement.add.xml"), net, segmentler, olc)
    ortak.json_yaz(os.path.join(dizin, "cells.json"), hucreler)

    sure = sen["sure"]
    isinma, talep_son = sure["isinma_s"], sure["isinma_s"] + sure["olcum_s"]
    bitis = talep_son + sure["bosalma_s"]
    komut = ["sumo-gui" if args.gui else "sumo", "-n", net, "-r", rou,
             "-a", os.path.join(dizin, "measurement.add.xml"),
             "--begin", "0", "--end", str(bitis), "--step-length", str(sure["adim_s"]),
             "--seed", str(args.seed),
             "--time-to-teleport", "300",
             "--tripinfo-output", os.path.join(dizin, "tripinfo.xml"),
             "--tripinfo-output.write-unfinished", "true",
             "--statistic-output", os.path.join(dizin, "statistics.xml"),
             "--lanechange-output", os.path.join(dizin, "lanechanges.xml.gz"),
             "--collision.action", "warn", "--collision.check-junctions", "true",
             "--collision-output", os.path.join(dizin, "collisions.xml"),
             "--device.ssm.probability", str(olc["ssm_orani"]),
             "--device.ssm.measures", "TTC DRAC",
             "--device.ssm.thresholds", f"{olc['ttc_esigi_s']} 3.0",
             "--device.ssm.range", "50",
             "--device.ssm.file", os.path.join(dizin, "ssm.xml.gz"),
             "--no-step-log", "true", "--no-warnings", "true"]
    if sen.get("alt_serit", {}).get("acik"):
        komut += ["--lateral-resolution", str(sen["alt_serit"]["cozunurluk_m"])]
    # for measuring chaos: speed / lane / leader of all vehicles every 10 s (metrics.py)
    komut += ["--fcd-output", os.path.join(dizin, "fcd.xml.gz"), "--device.fcd.period", str(olc["olcum_araligi_s"]),
              "--fcd-output.max-leader-distance", "150",
              "--fcd-output.attributes", "speed,lane,type,leaderGap,leaderSpeed"]
    if args.gui:
        komut += ["--start", "--delay", "20", "-g", os.path.join(ortak.SUMO_DIZIN, "gui_settings.xml")]

    print(f"Senaryo {sen['kod']}: {sen['ad']}  |  kontrol={args.kontrol}  uyum={uyum_orani:.2f}  seed={args.seed}")
    print(f"  demand: {sen['talep']}  drivers: {sen['suruculer']}  events: {[o['tip'] for o in sen['olaylar']]}")
    print(f"  vehicles: {sen['araclar']}  sublane: {sen.get('alt_serit', {}).get('acik')}")
    print(f"  network: {os.path.basename(net)} ({len(segmentler)} segments)  output: {os.path.relpath(dizin, ortak.KOK)}")
    ortak.json_yaz(os.path.join(dizin, "manifest.json"), {"run_id": run_id, "senaryo": sen, "komut": komut})

    rng = random.Random(args.seed)
    traci.start(komut)
    t_duvar = time.time()

    f_ev = open(os.path.join(dizin, "events.csv"), "w", newline="", encoding="utf-8")
    w_ev = csv.writer(f_ev)
    w_ev.writerow(["run_id", "sim_time_s", "segment_id", "event_type", "arac", "aciklama"])

    def olay_kaydet(t, seg, tip, arac_id, aciklama):
        w_ev.writerow([run_id, t, seg, tip, arac_id, aciklama])

    olaylar = olay.OlayYoneticisi(sen["olaylar"], segmentler, random.Random(args.seed + 1000), olay_kaydet)
    k = kontrolcu.olustur(args.kontrol, segmentler, sen["kontrol"])
    filtre = GuvenlikFiltresi(segmentler, sen["kontrol"])
    uyum = Uyum(uyum_orani, random.Random(args.seed + 2000), yasal)
    limitler = dict(yasal)

    f_ctl = open(os.path.join(dizin, "control_log.csv"), "w", newline="", encoding="utf-8")
    w_ctl = csv.writer(f_ctl)
    w_ctl.writerow(["run_id", "sim_time_s", "segment_id", "controller", "measured_speed_kmh",
                    "raw_limit_kmh", "safe_limit_kmh", "status"])

    for s in seg_idleri:
        traci.edge.subscribe(s, [tc.LAST_STEP_MEAN_SPEED, tc.LAST_STEP_VEHICLE_NUMBER])
    # trajectories (optional): subscribe to every departing vehicle, write position/speed/lane once per second
    yorunge = None
    if args.yorunge:
        import gzip
        seg_bilgi = {s["segment_id"]: s for s in segmentler}
        f_yor = gzip.open(os.path.join(dizin, "trajectories.csv.gz"), "wt", newline="", encoding="utf-8")
        yorunge = csv.writer(f_yor)
        yorunge.writerow(["t", "arac", "tip", "yon", "km", "hiz_kmh", "serit"])
        arac_tip = {}
        yor_adim = round(1.0 / sure["adim_s"])
        yor_degisken = [tc.VAR_ROAD_ID, tc.VAR_LANEPOSITION, tc.VAR_SPEED, tc.VAR_LANE_INDEX]
    olcum_adim = round(olc["olcum_araligi_s"] / sure["adim_s"])
    kontrol_adim = round(sen["kontrol"]["periyot_s"] / sure["adim_s"])
    ornek = {s: [] for s in seg_idleri}          # (speed, vehicles) samples within the period
    dusus_aktif = set()
    degisiklik = 0
    adim = 0
    t = 0.0
    try:
        while t < bitis and (t < talep_son or traci.simulation.getMinExpectedNumber() > 0):
            traci.simulationStep()
            adim += 1
            t = traci.simulation.getTime()
            olaylar.adim(t, t >= isinma)
            uyum.adim(limitler)
            if yorunge is not None:
                for v in traci.simulation.getDepartedIDList():
                    traci.vehicle.subscribe(v, yor_degisken)
                    arac_tip[v] = traci.vehicle.getTypeID(v)
                if adim % yor_adim == 0 and isinma <= t <= talep_son:
                    for v, r in traci.vehicle.getAllSubscriptionResults().items():
                        sb = seg_bilgi.get(r[tc.VAR_ROAD_ID])
                        if sb is None:
                            continue
                        km = (sb["bas_m"] + r[tc.VAR_LANEPOSITION]) / 1000
                        yorunge.writerow([t, v, arac_tip.get(v, ""), sb["yon"], round(km, 4),
                                          round(r[tc.VAR_SPEED] * 3.6, 1), r[tc.VAR_LANE_INDEX]])

            if adim % olcum_adim == 0:
                sonuc = traci.edge.getAllSubscriptionResults()
                anlik = {}
                for s in seg_idleri:
                    n = sonuc[s][tc.LAST_STEP_VEHICLE_NUMBER]
                    v = sonuc[s][tc.LAST_STEP_MEAN_SPEED] * 3.6 if n else None
                    anlik[s] = v
                    ornek[s].append((v, n))
                # FR-10: the downstream segment is clearly slower than the upstream one (online warning, its start is recorded)
                for s in seg_idleri:
                    a = asagi[s]
                    if a is None:
                        continue
                    vu = anlik[s] if anlik[s] is not None else yasal[s]
                    va = anlik[a]
                    var = (va is not None and vu - va > olc["komsu_hiz_dususu_esigi_kmh"]
                           and va < olc["dalga_hiz_esigi_kmh"])
                    if var and a not in dusus_aktif:
                        dusus_aktif.add(a)
                        olay_kaydet(t, a, "hiz_dususu_basladi", "", f"{vu:.0f} -> {va:.0f} km/h (upstream {s})")
                    elif not var and a in dusus_aktif and (va is None or va >= olc["dalga_hiz_esigi_kmh"]):
                        dusus_aktif.discard(a)
                        olay_kaydet(t, a, "hiz_dususu_bitti", "", "")

            if adim % kontrol_adim == 0 and t >= isinma:
                olcum = {}
                for s in seg_idleri:
                    dolu = [(v, n) for v, n in ornek[s] if v is not None]
                    toplam = sum(n for _, n in dolu)
                    olcum[s] = {"hiz": sum(v * n for v, n in dolu) / toplam if toplam else None,
                                "arac": toplam / max(1, len(ornek[s])), "gecerli": True}
                    ornek[s] = []
                ham = k.karar(t, olcum, limitler)
                if ham is not None:
                    guvenli, durum = filtre.uygula(ham, limitler, {s: o["gecerli"] for s, o in olcum.items()})
                    degisen = {s for s in seg_idleri if guvenli[s] != limitler[s]}
                    for s in degisen:
                        traci.edge.setMaxSpeed(s, guvenli[s] / 3.6)
                    degisiklik += len(degisen)
                    limitler.update(guvenli)
                    uyum.limitler_degisti(degisen, limitler)
                    for s in seg_idleri:
                        v = olcum[s]["hiz"]
                        w_ctl.writerow([run_id, t, s, args.kontrol, "" if v is None else round(v, 1),
                                        ham[s], guvenli[s], durum[s]])
                else:
                    for s in seg_idleri:
                        v = olcum[s]["hiz"]
                        w_ctl.writerow([run_id, t, s, args.kontrol, "" if v is None else round(v, 1),
                                        yasal[s], yasal[s], "kontrol_yok"])
            if adim % 1200 == 0:
                print(f"  t={t:6.0f}s  vehicles on the road={traci.vehicle.getIDCount():5d}  "
                      f"limit changes={degisiklik}  ({time.time() - t_duvar:.0f} s)", flush=True)
    except traci.exceptions.FatalTraCIError:
        print(f"  SUMO connection closed at t={t:.0f}s (the GUI window may have been closed). "
              "Eldeki veriyle devam ediliyor.")
    else:
        traci.close()
    f_ev.close()
    f_ctl.close()
    if yorunge is not None:
        f_yor.close()
    print(f"  simulation finished: t={t:.0f}s, {time.time() - t_duvar:.0f} s. Computing the measures...")

    satirlar = metrikler.segment_metrikleri(os.path.join(dizin, "edgedata.xml"), segmentler, run_id,
                                            os.path.join(dizin, "segment_metrics.csv"))
    metrikler.hucre_metrikleri(os.path.join(dizin, "cell.xml.gz"), hucreler, olc["olcum_araligi_s"],
                               os.path.join(dizin, "cell_metrics.csv"))
    d = metrikler.ozet(dizin, sen, segmentler, run_id, satirlar)
    print("  SUMMARY:")
    for anahtar in ("arac_sayisi", "ort_seyahat_suresi_s", "ort_hiz_kmh", "throughput_arac_saat", "hiz_std_kmh",
                    "ort_durma_sayisi", "sikisiklik_olayi", "dalga_sayisi", "ort_kuyruk_km",
                    "ttc_olayi_100_arac", "serit_degistirme_100_arac_km", "carpisma", "teleport",
                    "ort_kalkis_gecikmesi_s", "delilik_orani", "delilik_hiz_tolerans_asim_payi",
                    "delilik_kisa_takip_payi", "delilik_sol_serit_payi", "delilik_sol_seritte_agir_payi",
                    "delilik_sagdan_sollama_payi"):
        print(f"    {anahtar:32s} {d.get(anahtar)}")


if __name__ == "__main__":
    main()
