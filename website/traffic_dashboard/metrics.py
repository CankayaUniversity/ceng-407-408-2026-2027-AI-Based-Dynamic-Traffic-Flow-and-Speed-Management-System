"""Derived metrics. Pure pandas/numpy, no Streamlit calls, so the numbers can be checked in isolation.

Conventions
- segment_metrics.csv `sim_time_s` is the END of a measurement interval; "selected interval" = (t - Δ, t].
- An empty speed means no vehicle was observed on that segment in the interval. It stays NaN and is
  never replaced by 0 or by the speed limit; 0 km/h is a valid measured value.
- Vehicle-weighted segment speed weights each segment by its vehicles present
  (laneDensity × lanes × length), which equals SUMO's sampledSeconds weighting.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PHASES = ("Warm-up", "Measurement", "Drain")


def time_axis(seg: pd.DataFrame) -> np.ndarray:
    return np.sort(seg["sim_time_s"].unique())


def interval_length(times: np.ndarray) -> float:
    return float(np.median(np.diff(times))) if len(times) > 1 else float("nan")


def phase_of(t, warmup_end: float, measure_end: float):
    t = np.asarray(t, dtype=float)
    return np.where(t <= warmup_end, PHASES[0], np.where(t <= measure_end, PHASES[1], PHASES[2]))


def with_geometry(seg: pd.DataFrame, segments: pd.DataFrame) -> pd.DataFrame:
    info = segments[["segment_id", "serit", "uzunluk_m", "yasal_limit_kmh", "sira"]]
    out = seg.merge(info, on="segment_id", how="left")
    if "vehicles" in out:
        out["vehicles_present"] = out["vehicles"]
    else:
        out["vehicles_present"] = out["density_veh_km_lane"] * out["serit"] * out["uzunluk_m"] / 1000.0
    return out


def weighted_speed(df: pd.DataFrame) -> float:
    m = df["mean_speed_kmh"].notna() & (df["vehicles_present"] > 0)
    w = df.loc[m, "vehicles_present"]
    return float((df.loc[m, "mean_speed_kmh"] * w).sum() / w.sum()) if w.sum() > 0 else float("nan")


def network_timeseries(seg: pd.DataFrame, segments: pd.DataFrame, threshold_kmh: float,
                       by_direction: bool = False) -> pd.DataFrame:
    """Per interval end (and optionally per direction): weighted speed, vehicles on road, congested length."""
    g = with_geometry(seg, segments)
    g["congested_km"] = np.where(g["mean_speed_kmh"] < threshold_kmh, g["uzunluk_m"] / 1000.0, 0.0)
    g["no_obs"] = g["mean_speed_kmh"].isna().astype(int)
    g["_ws"] = g["mean_speed_kmh"].fillna(0) * g["vehicles_present"]
    keys = ["sim_time_s", "yon"] if by_direction else ["sim_time_s"]
    a = g.groupby(keys).agg(vehicles_present=("vehicles_present", "sum"), _ws=("_ws", "sum"),
                            congested_km=("congested_km", "sum"), no_obs_segments=("no_obs", "sum"),
                            segments=("segment_id", "count")).reset_index()
    a["mean_speed_kmh"] = np.where(a["vehicles_present"] > 0, a["_ws"] / a["vehicles_present"].where(a["vehicles_present"] > 0), np.nan)
    return a.drop(columns="_ws")


def exit_flow(seg: pd.DataFrame, segments: pd.DataFrame) -> pd.DataFrame:
    """Flow leaving the last segment of each direction (veh/h) per interval end."""
    last = segments.loc[segments.groupby("yon")["sira"].idxmax(), "segment_id"]
    return seg[seg["segment_id"].isin(last)][["sim_time_s", "yon", "flow_veh_h"]]


def vehicle_counts(trips: pd.DataFrame, flows: pd.DataFrame, times: np.ndarray) -> pd.DataFrame:
    """Planned, inserted, active and arrived vehicles at each time (cumulative except active).

    planned  : expected from <flow> definitions in demand.rou.xml (vehsPerHour × elapsed flow time)
    inserted : tripinfo depart ≤ t (depart ≥ 0)
    arrived  : tripinfo arrival ≤ t (arrival ≥ 0, not vaporized)
    active   : inserted − arrived (on the network at t)
    """
    times = np.asarray(times, dtype=float)
    planned = np.zeros_like(times)
    for f in flows.itertuples():
        if np.isnan(f.planned):
            continue
        span = f.end - f.begin
        if span <= 0:
            planned += np.where(times >= f.begin, f.planned, 0.0)
        else:
            planned += np.clip((times - f.begin) / span, 0, 1) * f.planned
    dep = np.sort(trips.loc[trips["depart"] >= 0, "depart"].to_numpy())
    arr = np.sort(trips.loc[(trips["arrival"] >= 0) & ~trips["vaporized"], "arrival"].to_numpy())
    inserted = np.searchsorted(dep, times, side="right")
    arrived = np.searchsorted(arr, times, side="right")
    return pd.DataFrame({"sim_time_s": times, "planned": planned, "inserted": inserted,
                         "active": inserted - arrived, "arrived": arrived})


def bottlenecks(seg: pd.DataFrame, segments: pd.DataFrame, t: float, metric: str,
                threshold_kmh: float, window: tuple[float, float]) -> tuple[pd.DataFrame, str]:
    """Segment ranking. Returns the table and a sentence describing how it was ranked."""
    g = with_geometry(seg, segments)
    if metric == "time_below":
        lo, hi = window
        w = g[(g["sim_time_s"] > lo) & (g["sim_time_s"] <= hi)]
        dt = interval_length(time_axis(seg))
        r = w.assign(below=(w["mean_speed_kmh"] < threshold_kmh)).groupby("segment_id").agg(
            minutes_below=("below", lambda s: s.sum() * dt / 60.0),
            observed=("mean_speed_kmh", lambda s: s.notna().sum()),
            min_speed_kmh=("mean_speed_kmh", "min")).reset_index()
        r = r.merge(segments[["segment_id", "yon", "bas_m"]], on="segment_id")
        r = r.sort_values(["minutes_below", "min_speed_kmh"], ascending=[False, True])
        text = (f"Ranked by time with mean speed below {threshold_kmh:.0f} km/h over the measurement window "
                f"({lo:.0f}–{hi:.0f} s), in minutes. Ties: lower minimum speed first.")
        return r, text
    cur = g[g["sim_time_s"] == t].copy()
    if metric == "speed":
        cur = cur.sort_values("mean_speed_kmh", ascending=True, na_position="last")
        text = "Ranked by lowest mean speed (km/h) in the selected interval. Segments with no observation are listed last."
    else:
        cur = cur.sort_values("density_veh_km_lane", ascending=False)
        text = "Ranked by highest density (veh/km/lane) in the selected interval."
    cols = ["segment_id", "yon", "bas_m", "mean_speed_kmh", "density_veh_km_lane", "flow_veh_h", "occupancy_pct"]
    return cur.merge(segments[["segment_id", "bas_m"]], on="segment_id", suffixes=("", "_s"))[cols], text


def observation_summary(seg: pd.DataFrame, segment_id: str) -> dict:
    s = seg[seg["segment_id"] == segment_id]
    return {"intervals": int(len(s)), "with_speed": int(s["mean_speed_kmh"].notna().sum()),
            "no_observation": int(s["mean_speed_kmh"].isna().sum())}


def aggregate_bins(seg: pd.DataFrame, segments: pd.DataFrame, bin_s: float) -> pd.DataFrame:
    """Re-aggregate segment rows into coarser bins (labelled by bin end). Speed is vehicle-weighted, so a
    bin with no vehicles stays NaN; flow, density and occupancy are time averages."""
    g = with_geometry(seg, segments)
    g["bin_end"] = np.ceil(g["sim_time_s"] / bin_s) * bin_s
    g["_ws"] = g["mean_speed_kmh"].fillna(0) * g["vehicles_present"]
    a = g.groupby(["bin_end", "segment_id", "yon"]).agg(
        _ws=("_ws", "sum"), _w=("vehicles_present", "sum"), flow_veh_h=("flow_veh_h", "mean"),
        density_veh_km_lane=("density_veh_km_lane", "mean"), occupancy_pct=("occupancy_pct", "mean"),
        samples=("sim_time_s", "count"), observed=("mean_speed_kmh", lambda s: s.notna().sum())).reset_index()
    a["mean_speed_kmh"] = np.where(a["_w"] > 0, a["_ws"] / a["_w"].where(a["_w"] > 0), np.nan)
    a["vehicles"] = a["_w"] / a["samples"]
    return a.drop(columns=["_ws", "_w"]).rename(columns={"bin_end": "sim_time_s"})


def fcd_lane_counts(fcd: pd.DataFrame, t: float) -> pd.DataFrame:
    """Vehicles per edge and lane in the FCD sample at time t (FCD has no along-lane position)."""
    s = fcd[fcd["time"] == t]
    return s.groupby(["edge", "lane_index"]).agg(vehicles=("id", "count"),
                                                 mean_speed_kmh=("speed_ms", lambda v: v.mean() * 3.6)).reset_index()


def seed_pairing(summary: pd.DataFrame, scenarios: list[str]) -> list[int]:
    """Seeds present in every selected scenario (for paired comparison)."""
    sets = [set(summary.loc[summary["scenario"] == s, "seed"]) for s in scenarios]
    return sorted(set.intersection(*sets)) if sets else []
