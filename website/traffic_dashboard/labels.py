"""English display labels for the Turkish identifiers used inside the simulation files.

Internal keys stay unchanged; only what the user sees is translated. Proper names
(Eskişehir Yolu, Ümitköy, Söğütözü) are kept as they are.
"""

DIRECTION = {
    "dogu": "Eastbound (Ümitköy → city)",
    "bati": "Westbound (city → Ümitköy)",
}
DIRECTION_SHORT = {"dogu": "Eastbound", "bati": "Westbound"}
DIRECTION.update(east=DIRECTION["dogu"], west=DIRECTION["bati"])
DIRECTION_SHORT.update(east="Eastbound", west="Westbound")

DEMAND = {"dusuk": "low", "orta": "medium", "orta_yuksek": "medium-high", "yuksek": "high"}
DRIVER = {"sakin": "calm", "normal": "normal", "agresif": "aggressive", "karma": "mixed", "temkinli": "cautious"}
VEHICLE_CLASS = {"otomobil": "car", "motosiklet": "motorcycle", "otobus": "bus", "kamyon": "truck", "tir": "semi-trailer"}
EVENT_TYPE = {
    "ani_fren": "Sudden braking",
    "hiz_dususu_basladi": "Speed drop started",
    "hiz_dususu_bitti": "Speed drop ended",
}
WAVE_TYPE = {"geri_yayilan": "backward wave", "buyuyen_kuyruk": "growing queue", "sabit": "stationary"}
CONTROL = {"kontrolsuz": "uncontrolled (fixed limit)", "uncontrolled": "uncontrolled (fixed limit)"}
CONTROL.update(rule="Rule-based speed control", predictive="Predictive speed control")
EVENT_TYPE.update(accident="Accident", accident_planned="Planned accident", phantom_brake="Sudden braking",
                  lane_blocked="Lane blocked", lane_reopened="Lane reopened", accident_cleared="Accident cleared",
                  accident_vehicle="Accident vehicle", speed_drop_start="Speed drop started",
                  speed_drop_end="Speed drop ended", forced_lane_change="Forced lane change",
                  missed_turn="Missed turn", rubberneck="Rubbernecking", merge_request="Merge request")
DEMAND.update(medium_high="medium-high", very_high="very high")

# Plain-language scenario names are built from each scenario's own settings (see scenario_name), so a new scenario
# gets a readable name without being listed here. The original titles below are kept for reference/reports:
# as written in sumo-eskisehir-road/README.md and src/analysis/plots.py (SENARYO_EN).
SCENARIO_TITLE = {
    "1.1": "Calm, rule-following drivers",
    "1.2": "Aggressive drivers, frequent lane changes",
    "1.3": "Normal daily traffic",
    "1.4": "Normal traffic, mixed drivers",
    "1.5": "Heavy main-road traffic",
    "1.6": "Heavy traffic, aggressive drivers",
    "1.7": "Sudden braking and traffic waves",
}

# run_summary.json keys -> (label, unit, "lower"/"higher"/None = which direction is better)
SUMMARY_FIELDS = {
    "arac_sayisi": ("Completed trips in measurement window", "veh", None),
    "bitmeyen_yolculuk": ("Unfinished trips", "veh", "lower"),
    "toplam_seyahat_suresi_saat": ("Total travel time", "veh·h", "lower"),
    "ort_seyahat_suresi_s": ("Mean travel time", "s", "lower"),
    "ort_hiz_kmh": ("Mean trip speed", "km/h", "higher"),
    "ort_zaman_kaybi_s": ("Mean time loss", "s/veh", "lower"),
    "ort_durma_sayisi": ("Mean stops per vehicle", "stops", "lower"),
    "duran_arac_orani": ("Share of vehicles that stopped", "share", "lower"),
    "ort_kalkis_gecikmesi_s": ("Mean insertion delay", "s", "lower"),
    "dogu_ort_seyahat_suresi_s": ("Eastbound mean travel time", "s", "lower"),
    "bati_ort_seyahat_suresi_s": ("Westbound mean travel time", "s", "lower"),
    "dogu_throughput_arac_saat": ("Eastbound throughput", "veh/h", "higher"),
    "bati_throughput_arac_saat": ("Westbound throughput", "veh/h", "higher"),
    "throughput_arac_saat": ("Throughput, both directions", "veh/h", "higher"),
    "hiz_std_kmh": ("Speed std, space-time", "km/h", "lower"),
    "segment_ici_hiz_dalgalanmasi_kmh": ("Within-segment speed fluctuation", "km/h", "lower"),
    "ort_kuyruk_km": ("Mean queue length (speed < 30 km/h)", "km", "lower"),
    "en_uzun_kuyruk_km": ("Longest queue (speed < 30 km/h)", "km", "lower"),
    "sikisiklik_olayi": ("Congestion events", "events", "lower"),
    "dalga_sayisi": ("Backward waves", "waves", "lower"),
    "ort_dalga_genligi_kmh": ("Mean congestion-event amplitude", "km/h", "lower"),
    "ttc_olayi_100_arac": ("TTC < 1.5 s events", "per 100 veh", "lower"),
    "carpisma": ("Collisions (whole run)", "collisions", "lower"),
    "acil_fren": ("Emergency braking (whole run)", "events", "lower"),
    "teleport": ("Teleports", "events", "lower"),
    "serit_degistirme_100_arac_km": ("Lane changes", "per 100 veh·km", None),
    "delilik_orani": ("Chaos ratio (input: share of aggressive drivers)", "share", None),
    "delilik_hiz_tolerans_asim_payi": ("Samples above limit + 10%", "share", "lower"),
    "delilik_kisa_takip_payi": ("Headways < 1 s", "share", "lower"),
    "delilik_sol_serit_payi": ("Samples in left lane", "share", None),
    "delilik_sol_seritte_agir_payi": ("Heavy vehicles in left lane", "share", "lower"),
    "delilik_sagdan_sollama_payi": ("Passing on the right (share of lane changes)", "share", "lower"),
}

SUMMARY_FIELDS.update({
    "mean_delay_s": ("Mean delay", "s/veh", "lower"),
    "served_share": ("Demand served", "share", "higher"),
    "mean_speed_east_kmh": ("Mean eastbound speed", "km/h", "higher"),
    "mean_speed_west_kmh": ("Mean westbound speed", "km/h", "higher"),
    "max_jam_km_east": ("Longest eastbound jam", "km", "lower"),
    "max_jam_km_west": ("Longest westbound jam", "km", "lower"),
    "ramp_max_queue_m": ("Longest ramp queue", "m", "lower"),
    "ramp_delay_s": ("Ramp delay", "s", "lower"),
    "acc_max_queue_km": ("Longest accident queue", "km", "lower"),
    "acc_recovery_time_min": ("Accident recovery time", "min", "lower"),
    "acc_discharge_veh_h": ("Accident discharge flow", "veh/h", "higher"),
    "near_misses": ("Near misses", "events", "lower"),
    "limit_changes": ("Speed limit changes", "changes", None),
    "limit_reversals": ("Limit reversed within 5 min", "changes", "lower"),
    "reduced_limit_segmin": ("Lowered limits", "segment-minutes", None),
    "needless_limit_segmin": ("Lowered limits on a free road", "segment-minutes", "lower"),
})

SEGMENT_METRICS = {
    "mean_speed_kmh": ("Mean speed", "km/h"),
    "flow_veh_h": ("Traffic flow", "veh/h"),
    "density_veh_km_lane": ("Density", "veh/km/lane"),
    "occupancy_pct": ("Occupancy", "%"),
}


def vehicle_type(vtype: str) -> str:
    """'otomobil_agresif_dikkatsiz' -> 'car · aggressive · distracted'."""
    if not vtype:
        return "unknown"
    parts = vtype.split("_")
    out = [VEHICLE_CLASS.get(parts[0], parts[0])]
    for p in parts[1:]:
        if p == "dikkatsiz":
            out.append("distracted")
        elif p == "deli":
            out.append("reckless")
        else:
            out.append(DRIVER.get(p, p))
    return " · ".join(out)


def vehicle_class(vtype: str) -> str:
    return VEHICLE_CLASS.get((vtype or "").split("_")[0], "unknown")


def demand_text(demand: dict, levels: dict, curve: dict | None = None) -> str:
    """curve: Category 5, the demand_curve of the scenario ({east, west: [[second, factor], ...], pulse})."""
    parts = []
    for d in ("dogu", "bati"):
        lvl = demand.get(d)
        if lvl is None:
            continue
        vph = levels.get(lvl)
        if curve:
            steps = [f"{round((vph or lvl) * k, -2):,.0f}" for _, k in curve["east" if d == "dogu" else "west"]]
            steps = [x for i, x in enumerate(steps) if i == 0 or x != steps[i - 1]]
            parts.append(f"{DIRECTION_SHORT[d]} {' → '.join(steps)} veh/h" + (" in platoons" if curve.get("pulse") else ""))
            continue
        if isinstance(lvl, (int, float)):
            parts.append(f"{DIRECTION_SHORT[d]} {lvl:,} veh/h")
            continue
        parts.append(f"{DIRECTION_SHORT[d]} {DEMAND.get(lvl, lvl)}" + (f" ({vph:,} veh/h)" if vph else ""))
    return " · ".join(parts)


def driver_text(drivers) -> str:
    if isinstance(drivers, str):
        return DRIVER.get(drivers, drivers)
    return ", ".join(f"{DRIVER.get(k, k)} {v * 100:.1f}%".replace(".0%", "%") for k, v in drivers.items())


def fmt_time(seconds: float) -> str:
    """Elapsed simulation time, e.g. 3725 -> '1:02:05'."""
    s = int(round(seconds))
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


# demand level -> traffic word used in scenario names
TRAFFIC_WORD = {"dusuk": "Light", "orta": "Normal", "orta_yuksek": "Busy", "yuksek": "Heavy"}
EVENT_NAME = {"ani_fren": "sudden braking"}


def scenario_name(demand: dict, drivers, mix, events: list) -> str:
    """Readable name from a scenario's settings, e.g. 'Heavy traffic, aggressive drivers' or
    'Busy traffic, mixed drivers (20% aggressive), sudden braking'."""
    levels = [demand.get(d) for d in ("dogu", "bati") if demand.get(d)]
    if levels and len(set(levels)) == 1:
        traffic = f"{TRAFFIC_WORD.get(levels[0], DEMAND.get(levels[0], levels[0]).capitalize())} traffic"
    elif levels:
        traffic = (f"{TRAFFIC_WORD.get(levels[0], levels[0])} eastbound / "
                   f"{TRAFFIC_WORD.get(levels[1], levels[1]).lower()} westbound traffic")
    else:
        traffic = "Traffic"
    shares = mix if isinstance(mix, dict) else {}
    aggressive = float(shares.get("agresif", 0.0))
    if isinstance(drivers, str) and len(shares) <= 1:
        who = f"{DRIVER.get(drivers, drivers)} drivers"                                   # one profile
    elif isinstance(drivers, str):
        who = f"{DRIVER.get(drivers, drivers)} drivers ({aggressive * 100:.0f}% aggressive)"  # named mix
    elif aggressive > 0:
        who = f"{aggressive * 100:.0f}% aggressive drivers"                               # sweep mix
    else:
        who = "no aggressive drivers"
    parts = [traffic, who]
    kinds = list(dict.fromkeys(EVENT_NAME.get(e.get("tip"), EVENT_TYPE.get(e.get("tip"), str(e.get("tip"))).lower())
                               for e in events or []))
    parts += kinds
    return ", ".join(parts)
