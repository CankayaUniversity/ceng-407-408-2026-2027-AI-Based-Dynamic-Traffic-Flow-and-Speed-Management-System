"""Translate the second SUMO export format to the dashboard's Category 1 field names.

Segment IDs, original run IDs and the numerical results stay as recorded.
Corridor-only measures are kept separate from trip-based results.
"""
from pathlib import Path

import pandas as pd


def normalize_manifest(m: dict) -> dict:
    if "senaryo" in m:
        return m
    s, cmd = m["scenario"], m["command"]
    t, a, o = s["time"], s["network"], s["measurement"]
    run = s.get("_run", m)
    network = Path(cmd[cmd.index("-n") + 1]).name
    drivers = s["drivers"]
    shares = s["driver_mixes"][drivers] if isinstance(drivers, str) else drivers
    events = [dict(e, tip=e["type"]) for e in s["events"]]
    translated = {
        "kod": s["code"], "ad": s["name"], "kategori": s["category"],
        "test_amaci": s.get("purpose", s["name"]),
        "_kosu": {"kontrol": run["controller"], "seed": run["seed"]},
        "sure": {"isinma_s": t["warmup_s"], "olcum_s": t["measure_s"],
                 "bosalma_s": t["drain_s"], "adim_s": t["step_s"]},
        "ag": {"net_file": network, "serit": a["lanes"], "segment_m": a["segment_m"],
               "yasal_limit_kmh": a["legal_limit_kmh"]},
        "olcum": {"olcum_araligi_s": o["interval_s"], "hucre_m": o["cell_m"],
                  "dalga_hiz_esigi_kmh": o["wave_speed_threshold_kmh"],
                  "dalga_min_sure_s": o["wave_min_duration_s"]},
        "talep": {"dogu": s["demand"]["east"], "bati": s["demand"]["west"]},
        "talep_seviyeleri_arac_saat": s["demand_levels_veh_h"],
        "araclar": s["vehicle_mix"], "suruculer": drivers, "surucu_karisimlari": s["driver_mixes"],
        "aggressive_share": shares.get("aggressive", 0),
        "olaylar": events, "takip_modeli": s["car_following_model"],
        "alt_serit": {"acik": s["sublane"]["enabled"]},
        "dikkatsizlik": {"acik": s["distraction"]["enabled"]},
    }
    return {**m, "senaryo": translated, "komut": cmd}


SUMMARY_ALIASES = {
    "vehicles": "arac_sayisi", "unfinished_trips": "bitmeyen_yolculuk",
    "total_travel_time_h": "toplam_seyahat_suresi_saat", "mean_travel_time_s": "ort_seyahat_suresi_s",
    "mean_speed_kmh": "ort_hiz_kmh", "mean_time_loss_s": "ort_zaman_kaybi_s",
    "mean_stops": "ort_durma_sayisi", "share_vehicles_stopped": "duran_arac_orani",
    "mean_insertion_delay_s": "ort_kalkis_gecikmesi_s",
    "east_mean_travel_time_s": "dogu_ort_seyahat_suresi_s", "west_mean_travel_time_s": "bati_ort_seyahat_suresi_s",
    "east_throughput_veh_h": "dogu_throughput_arac_saat", "west_throughput_veh_h": "bati_throughput_arac_saat",
    "throughput_veh_h": "throughput_arac_saat", "speed_std_kmh": "hiz_std_kmh",
    "within_segment_speed_fluctuation_kmh": "segment_ici_hiz_dalgalanmasi_kmh",
    "mean_queue_km": "ort_kuyruk_km", "max_queue_km": "en_uzun_kuyruk_km",
    "congestion_events": "sikisiklik_olayi", "backward_waves": "dalga_sayisi",
    "mean_wave_amplitude_kmh": "ort_dalga_genligi_kmh", "ttc_events_per_100veh": "ttc_olayi_100_arac",
    "collisions": "carpisma", "emergency_braking": "acil_fren", "teleports": "teleport",
    "lane_changes_per_100veh_km": "serit_degistirme_100_arac_km", "chaos_ratio": "delilik_orani",
}


def normalize_summary(s: dict) -> dict:
    if "scenario" not in s:
        return s
    corridor = "congestion_events_east" in s
    for key, alias in SUMMARY_ALIASES.items():
        if key in s and not (corridor and key == "vehicles"):
            s[alias] = s[key]
    if corridor:
        s["sikisiklik_olayi"] = s["congestion_events_east"] + s["congestion_events_west"]
        s["dalga_sayisi"] = s["waves_east"] + s["waves_west"]
    return s


def segments(data: dict) -> pd.DataFrame:
    if "segmentler" in data:
        table = pd.DataFrame(data["segmentler"])
    else:
        table = pd.DataFrame(data["segments"]).rename(columns={
            "direction": "yon", "index": "sira", "start_m": "bas_m", "end_m": "son_m",
            "length_m": "uzunluk_m", "lanes": "serit", "legal_limit_kmh": "yasal_limit_kmh",
            "upstream": "yukari_akis", "downstream": "asagi_akis"})
    if "edges" not in table:
        table["edges"] = [[sid] for sid in table["segment_id"]]
    else:
        # A corridor segment may span several edges with different lane counts.
        table["lane_range"] = table["serit"].map(lambda ns: f"{min(ns)}–{max(ns)}" if min(ns) != max(ns) else str(ns[0]))
        table["serit"] = [sum(n * m for n, m in zip(ns, lengths)) / sum(lengths)
                          for ns, lengths in zip(table["serit"], table["edge_len_m"])]
    return table.sort_values(["yon", "sira"]).reset_index(drop=True)
