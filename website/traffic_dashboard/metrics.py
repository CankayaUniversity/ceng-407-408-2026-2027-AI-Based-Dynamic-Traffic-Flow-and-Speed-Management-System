"""Pure metric computations, bottleneck rankings, time series, and scenario comparisons."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from config import DIRECTION_SHORT, VEHICLE_CLASS_LABELS
from data_loader import NetworkData, RunDescriptor


def format_sim_time(seconds: float) -> str:
    """Format elapsed simulation time in seconds as HH:MM:SS (e.g., 00:30:00)."""
    total = max(0, int(round(seconds)))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d}"


def simulation_phase(t_s: float, warmup_s: float = 600.0, measurement_s: float = 3600.0) -> str:
    """Return the recorded experiment phase for an elapsed simulation timestamp."""
    if t_s <= warmup_s:
        return "Warm-up"
    if t_s <= warmup_s + measurement_s:
        return "Measurement window"
    return "Drain phase"


def compute_interval_kpis(
    edge_df: pd.DataFrame,
    selected_t: float,
    run: RunDescriptor,
    stats: dict[str, Any],
) -> dict[str, Any]:
    """Compute KPI cards with clear separation between Selected interval and Entire run.

    Explicitly distinguishes planned demand, inserted (entered), active, and arrived vehicles.
    """
    interval_df = edge_df[edge_df["sim_time_s"] == selected_t] if not edge_df.empty else pd.DataFrame()

    # Selected interval metrics
    if not interval_df.empty:
        observed = interval_df[interval_df["mean_speed_kmh"].notna()]
        obs_count = int(len(observed))
        total_edges = int(len(interval_df))

        # Vehicle-time weighted mean speed across observed segments
        if obs_count > 0:
            weights = observed["sampled_seconds"].fillna(0.0).to_numpy(dtype=float)
            speeds = observed["mean_speed_kmh"].to_numpy(dtype=float)
            if np.sum(weights) > 0:
                interval_mean_speed = float(np.average(speeds, weights=weights))
            else:
                interval_mean_speed = float(np.mean(speeds))
        else:
            interval_mean_speed = None

        interval_entered = int(interval_df["departed"].sum())
        interval_arrived = int(interval_df["arrived"].sum())
        interval_active = (
            float(interval_df["active_vehicles"].sum())
            if interval_df["active_vehicles"].notna().any()
            else None
        )
        interval_time_loss = (
            float(interval_df["time_loss_s"].sum())
            if interval_df["time_loss_s"].notna().any()
            else None
        )
        begin_s = float(interval_df["begin_s"].iloc[0])
    else:
        obs_count = 0
        total_edges = 0
        interval_mean_speed = None
        interval_entered = None
        interval_arrived = None
        interval_active = None
        interval_time_loss = None
        begin_s = max(0.0, selected_t - run.road_agg_period_s)

    # Entire-run metrics from SUMO statistics.xml (falling back to run_summary.json when absent)
    summary = run.summary or {}
    entire_loaded = stats.get("vehicles_loaded")
    entire_inserted = stats.get("vehicles_inserted")
    entire_arrived = stats.get("completed_trips")
    entire_waiting = stats.get("vehicles_waiting_at_end")
    entire_running_end = stats.get("vehicles_running_at_end")
    entire_mean_tt_s = stats.get("mean_trip_duration_s", summary.get("ort_seyahat_suresi_s"))
    entire_mean_speed_kmh = stats.get("mean_trip_speed_kmh", summary.get("ort_hiz_kmh"))
    entire_time_loss_s = stats.get("mean_time_loss_s", summary.get("ort_zaman_kaybi_s"))
    entire_depart_delay_s = stats.get("mean_depart_delay_s", summary.get("ort_kalkis_gecikmesi_s"))
    entire_collisions = stats.get("collisions", summary.get("carpisma"))
    entire_emergency_braking = stats.get("emergency_braking", summary.get("acil_fren"))
    entire_duration_s = stats.get("duration_s")
    if entire_duration_s is None and not edge_df.empty:
        entire_duration_s = float(edge_df["sim_time_s"].max())

    return {
        "begin_s": begin_s,
        "end_s": selected_t,
        "phase": simulation_phase(selected_t, run.warmup_s, run.measurement_s),
        # Selected interval
        "interval_entered": interval_entered,
        "interval_arrived": interval_arrived,
        "interval_active": interval_active,
        "interval_mean_speed_kmh": interval_mean_speed,
        "interval_observed_segments": obs_count,
        "interval_total_segments": total_edges,
        "interval_time_loss_s": interval_time_loss,
        # Entire run
        "planned_demand": run.planned_demand_vehicles,
        "entire_loaded": entire_loaded,
        "entire_inserted": entire_inserted,
        "entire_arrived": entire_arrived,
        "entire_waiting_end": entire_waiting,
        "entire_running_end": entire_running_end,
        "entire_mean_tt_s": entire_mean_tt_s,
        "entire_mean_speed_kmh": entire_mean_speed_kmh,
        "entire_time_loss_s": entire_time_loss_s,
        "entire_depart_delay_s": entire_depart_delay_s,
        "entire_collisions": entire_collisions,
        "entire_emergency_braking": entire_emergency_braking,
        "entire_duration_s": entire_duration_s,
        # Measurement-window summary metrics (600-4200 s)
        "window_departed_completed": summary.get("arac_sayisi"),
        "window_unfinished": summary.get("bitmeyen_yolculuk"),
        "window_throughput_vph": summary.get("throughput_arac_saat"),
        "window_congestion_events": summary.get("sikisiklik_olayi"),
        "window_backward_waves": summary.get("dalga_sayisi"),
        "window_ttc_per_100": summary.get("ttc_olayi_100_arac"),
    }


def compute_bottleneck_table(
    edge_df: pd.DataFrame,
    selected_t: float,
    network: NetworkData,
    rank_metric: str = "mean_speed_kmh",
    top_n: int = 12,
) -> pd.DataFrame:
    """Rank road segments at the selected interval by the chosen bottleneck metric.

    Segments with no observation are excluded from the ranked top bottlenecks and
    counted separately so missing observations are never ranked as 0 km/h.
    """
    if edge_df.empty:
        return pd.DataFrame()
    snap = edge_df[edge_df["sim_time_s"] == selected_t].copy()
    if snap.empty:
        return pd.DataFrame()

    # Only rank segments that actually had an observation in this interval
    observed = snap[snap["has_observation"]].copy()
    if observed.empty:
        return pd.DataFrame()

    ascending = rank_metric == "mean_speed_kmh"
    observed = observed.sort_values(rank_metric, ascending=ascending, na_position="last").head(top_n)

    records = []
    for rank_idx, (_, row) in enumerate(observed.iterrows(), start=1):
        eid = row["segment_id"]
        einfo = network.edges.get(eid)
        km_span = f"km {einfo.start_m / 1000:.1f}–{einfo.end_m / 1000:.1f}" if einfo else f"km {row['start_km']:.1f}"
        speed_val = row["mean_speed_kmh"]
        records.append(
            {
                "Rank": rank_idx,
                "Road ID": eid,
                "Direction": row["direction_short"],
                "Location": km_span,
                "Mean speed (km/h)": round(float(speed_val), 1) if pd.notna(speed_val) else None,
                "Occupancy (%)": round(float(row["occupancy_pct"]), 1),
                "Lane density (veh/km/ln)": round(float(row["density_veh_km_lane"]), 1),
                "Time loss (s)": round(float(row["time_loss_s"]), 1) if pd.notna(row["time_loss_s"]) else None,
                "Flow (veh/h)": round(float(row["flow_veh_h"]), 0),
            }
        )
    return pd.DataFrame(records)


def compute_network_timeseries(edge_df: pd.DataFrame, direction_filter: str = "all") -> pd.DataFrame:
    """Aggregate 10-second road segment measurements into a run-wide network time series."""
    if edge_df.empty:
        return pd.DataFrame()
    df = edge_df if direction_filter == "all" else edge_df[edge_df["direction"] == direction_filter]
    if df.empty:
        return pd.DataFrame()

    # Vectorized weighted mean speed per timestamp
    has_ss = df["sampled_seconds"].notna().any()
    work = df.copy()
    if has_ss:
        work["w_speed"] = work["mean_speed_kmh"] * work["sampled_seconds"]
        work["w_valid"] = np.where(work["mean_speed_kmh"].notna(), work["sampled_seconds"], 0.0)
    else:
        work["w_speed"] = work["mean_speed_kmh"]
        work["w_valid"] = np.where(work["mean_speed_kmh"].notna(), 1.0, 0.0)

    grouped = work.groupby("sim_time_s", as_index=False).agg(
        w_speed_sum=("w_speed", "sum"),
        w_valid_sum=("w_valid", "sum"),
        active_vehicles=("active_vehicles", "sum"),
        entered=("departed", "sum"),
        arrived=("arrived", "sum"),
        mean_flow_veh_h=("flow_veh_h", "mean"),
        mean_density=("density_veh_km_lane", "mean"),
        mean_occupancy_pct=("occupancy_pct", "mean"),
        total_time_loss_s=("time_loss_s", "sum"),
        total_waiting_time_s=("waiting_time_s", "sum"),
        observed_segments=("has_observation", "sum"),
        total_segments=("segment_id", "count"),
        congested_segments=("mean_speed_kmh", lambda s: int((s.dropna() < 50.0).sum())),
    )
    grouped["mean_speed_kmh"] = np.where(
        grouped["w_valid_sum"] > 0,
        grouped["w_speed_sum"] / grouped["w_valid_sum"],
        np.nan,
    )
    grouped["mean_speed_kmh"] = grouped["mean_speed_kmh"].round(2)
    grouped["active_vehicles"] = grouped["active_vehicles"].round(1)
    grouped["elapsed_label"] = grouped["sim_time_s"].map(format_sim_time)
    return grouped.drop(columns=["w_speed_sum", "w_valid_sum"])


def compute_direction_timeseries(edge_df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-direction network speed and flow time series."""
    if edge_df.empty:
        return pd.DataFrame()
    parts = []
    for direction in ("dogu", "bati"):
        sub = compute_network_timeseries(edge_df, direction_filter=direction)
        if not sub.empty:
            sub["direction"] = direction
            sub["direction_short"] = DIRECTION_SHORT.get(direction, direction)
            parts.append(sub)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def compute_spatial_profile(
    edge_df: pd.DataFrame,
    t_min: float,
    t_max: float,
    direction_filter: str = "all",
) -> pd.DataFrame:
    """Compute corridor spatial profile (mean, p10, min speed and mean occupancy by segment)."""
    if edge_df.empty:
        return pd.DataFrame()
    sub = edge_df[(edge_df["sim_time_s"] > t_min) & (edge_df["sim_time_s"] <= t_max)]
    if direction_filter != "all":
        sub = sub[sub["direction"] == direction_filter]
    if sub.empty:
        return pd.DataFrame()

    rows = []
    for (direction, start_km, sid), grp in sub.groupby(["direction", "start_km", "segment_id"], sort=True):
        valid_spd = grp["mean_speed_kmh"].dropna()
        rows.append(
            {
                "segment_id": sid,
                "direction": direction,
                "direction_short": DIRECTION_SHORT.get(str(direction), str(direction)),
                "start_km": float(start_km),
                "mean_speed_kmh": round(float(valid_spd.mean()), 2) if len(valid_spd) else np.nan,
                "p10_speed_kmh": round(float(valid_spd.quantile(0.10)), 2) if len(valid_spd) else np.nan,
                "min_speed_kmh": round(float(valid_spd.min()), 2) if len(valid_spd) else np.nan,
                "mean_occupancy_pct": round(float(grp["occupancy_pct"].mean()), 2),
                "mean_density": round(float(grp["density_veh_km_lane"].mean()), 2),
                "total_time_loss_s": round(float(grp["time_loss_s"].sum()), 1),
                "observed_intervals": int(len(valid_spd)),
                "total_intervals": int(len(grp)),
            }
        )
    return pd.DataFrame(rows)


def extract_vehicle_class_summary(summary: dict[str, Any]) -> pd.DataFrame:
    """Extract per-vehicle-class trip counts, mean speed, and mean time loss from run_summary.json."""
    rows = []
    for raw_cls, label in VEHICLE_CLASS_LABELS.items():
        cnt = summary.get(f"tur_{raw_cls}_arac_sayisi")
        spd = summary.get(f"tur_{raw_cls}_ort_hiz_kmh")
        tl = summary.get(f"tur_{raw_cls}_ort_zaman_kaybi_s")
        if cnt is not None:
            rows.append(
                {
                    "Vehicle class": label,
                    "Vehicles (measurement window)": int(cnt),
                    "Mean speed (km/h)": round(float(spd), 2) if spd is not None else None,
                    "Mean time loss (s/veh)": round(float(tl), 2) if tl is not None else None,
                }
            )
    return pd.DataFrame(rows)


def build_all_runs_table(runs: list[RunDescriptor]) -> pd.DataFrame:
    """Build a flat English comparison DataFrame across all discovered recorded runs."""
    rows = []
    for r in runs:
        s = r.summary or {}
        rows.append(
            {
                "run_key": r.run_key,
                "Scenario": r.scenario_code,
                "Scenario name": r.scenario_title,
                "Group": r.scenario_group,
                "Controller": r.controller_label,
                "Seed": r.seed,
                "Demand (veh/h/dir)": r.demand_east_vph,
                "Chaos ratio": r.chaos_ratio,
                "Event": r.event_label,
                "Vehicles (window)": s.get("arac_sayisi"),
                "Throughput (veh/h)": s.get("throughput_arac_saat"),
                "Mean speed (km/h)": s.get("ort_hiz_kmh"),
                "Speed std (km/h)": s.get("hiz_std_kmh"),
                "Mean travel time (s)": s.get("ort_seyahat_suresi_s"),
                "Time loss (s/veh)": s.get("ort_zaman_kaybi_s"),
                "Insertion delay (s)": s.get("ort_kalkis_gecikmesi_s"),
                "Congestion events": s.get("sikisiklik_olayi"),
                "Backward waves": s.get("dalga_sayisi"),
                "Max queue (km)": s.get("en_uzun_kuyruk_km"),
                "Collisions": s.get("carpisma"),
                "Emergency braking": s.get("acil_fren"),
                "TTC < 1.5 s / 100 veh": s.get("ttc_olayi_100_arac"),
                "Lane changes / 100 veh-km": s.get("serit_degistirme_100_arac_km"),
                "Has 1s trajectories": r.has_trajectories,
            }
        )
    return pd.DataFrame(rows)


def aggregate_scenario_summary(all_runs_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate multi-seed runs into Mean ± Std per scenario."""
    if all_runs_df.empty:
        return pd.DataFrame()
    numeric_cols = [
        "Mean speed (km/h)",
        "Mean travel time (s)",
        "Time loss (s/veh)",
        "Insertion delay (s)",
        "Throughput (veh/h)",
        "Congestion events",
        "Backward waves",
        "Collisions",
        "Emergency braking",
        "TTC < 1.5 s / 100 veh",
    ]
    rows = []
    for (grp_name, scen, title, ctrl, demand, chaos, event), g in all_runs_df.groupby(
        ["Group", "Scenario", "Scenario name", "Controller", "Demand (veh/h/dir)", "Chaos ratio", "Event"],
        dropna=False,
        sort=False,
    ):
        rec: dict[str, Any] = {
            "Group": grp_name,
            "Scenario": scen,
            "Scenario name": title,
            "Controller": ctrl,
            "Seeds": int(len(g)),
            "Demand (veh/h/dir)": demand,
            "Chaos ratio": chaos,
            "Event": event,
        }
        for col in numeric_cols:
            vals = pd.to_numeric(g[col], errors="coerce").dropna()
            rec[f"{col} (mean)"] = round(float(vals.mean()), 2) if len(vals) else None
            rec[f"{col} (std)"] = round(float(vals.std(ddof=1)), 2) if len(vals) > 1 else 0.0
            rec[f"{col} (max)"] = round(float(vals.max()), 2) if len(vals) else None
        rows.append(rec)
    return pd.DataFrame(rows)
