"""Automated verification tests for Eskişehir Road Simulation data, metrics, maps, and charts."""

from __future__ import annotations

import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

DASHBOARD_DIR = Path(__file__).resolve().parent.parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from charts import (  # noqa: E402
    build_chaos_sweep_chart,
    build_multi_seed_bar_chart,
    build_overview_timeseries_chart,
    build_road_detail_timeseries,
    build_spacetime_heatmap,
)
from config import NO_OBSERVATION_RGBA, SUMO_PROJECT_DIR  # noqa: E402
from data_loader import (  # noqa: E402
    discover_runs,
    load_collisions,
    load_edge_interval_data,
    load_events,
    load_network,
    load_run_statistics,
    load_trajectory_store,
    load_waves,
)
from maps import (  # noqa: E402
    build_corridor_deck,
    build_edge_layer_records,
    build_local_network_figure,
    value_to_rgba,
)
from metrics import (  # noqa: E402
    aggregate_scenario_summary,
    build_all_runs_table,
    compute_bottleneck_table,
    compute_interval_kpis,
    compute_network_timeseries,
)


def test_network_loads_independent_of_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Paths must resolve relative to the repository/config, not the terminal working directory."""
    monkeypatch.chdir(tmp_path)
    net = load_network()
    assert len(net.edges) == 38
    assert len(net.junctions) == 40
    assert len(net.traffic_lights) == 0
    assert net.is_georeferenced is True
    assert net.utm_zone == 36
    assert net.geo_bounds is not None
    min_lon, min_lat, max_lon, max_lat = net.geo_bounds
    assert 32.70 < min_lon < max_lon < 32.83
    assert 39.90 < min_lat < max_lat < 39.92
    # Check exact SUMO edge property
    e = net.edges["bati_S08"]
    assert e.num_lanes == 3
    assert math.isclose(e.speed_limit_kmh, 82.0, abs_tol=0.1)
    assert e.direction == "bati"


def test_discover_all_recorded_runs() -> None:
    runs = discover_runs()
    assert len(runs) == 94
    traj_runs = [r for r in runs if r.has_trajectories]
    assert len(traj_runs) == 6
    r17 = next(r for r in runs if r.run_key == "1.7/uncontrolled_s4")
    assert r17.scenario_code == "1.7"
    assert r17.seed == 4
    assert r17.controller == "uncontrolled"
    assert r17.road_agg_period_s == 10.0
    assert r17.fcd_period_s == 10.0
    assert r17.fcd_has_positions is False
    assert r17.trajectory_period_s == 1.0
    assert r17.planned_demand_vehicles == 10267


def test_missing_observation_distinct_from_measured_zero() -> None:
    """No observation -> gray; valid measured 0.0 km/h -> colored (congested red), never gray."""
    missing_rgba = value_to_rgba(None, "mean_speed_kmh", has_observation=False)
    nan_rgba = value_to_rgba(float("nan"), "mean_speed_kmh", has_observation=True)
    zero_rgba = value_to_rgba(0.0, "mean_speed_kmh", has_observation=True)

    assert missing_rgba == NO_OBSERVATION_RGBA
    assert nan_rgba == NO_OBSERVATION_RGBA
    assert zero_rgba != NO_OBSERVATION_RGBA
    assert zero_rgba[:3] == [204, 51, 17]  # Deep congested red for valid 0 km/h

    net = load_network()
    synth_interval = pd.DataFrame(
        [
            {
                "segment_id": "dogu_S01",
                "has_observation": True,
                "mean_speed_kmh": 0.0,
                "flow_veh_h": 0.0,
                "density_veh_km_lane": 40.0,
                "occupancy_pct": 85.0,
                "time_loss_s": 100.0,
                "waiting_time_s": 50.0,
            },
            {
                "segment_id": "dogu_S02",
                "has_observation": False,
                "mean_speed_kmh": np.nan,
                "flow_veh_h": 0.0,
                "density_veh_km_lane": 0.0,
                "occupancy_pct": 0.0,
                "time_loss_s": 0.0,
                "waiting_time_s": 0.0,
            },
        ]
    )
    recs = {r["edge_id"]: r for r in build_edge_layer_records(net, synth_interval, "mean_speed_kmh")}
    assert recs["dogu_S01"]["speed_display"] == "0.0 km/h"
    assert recs["dogu_S01"]["color"] != NO_OBSERVATION_RGBA
    assert recs["dogu_S02"]["speed_display"] == "No observation"
    assert recs["dogu_S02"]["color"] == NO_OBSERVATION_RGBA


def test_cross_check_metric_against_raw_source_xml_and_csv() -> None:
    """Cross-check bati_S08 at interval 2270-2280 s in 1.7/uncontrolled_s4 across XML, CSV, tooltip, chart, and table."""
    run_dir = SUMO_PROJECT_DIR / "SUMO_outputs_full" / "outputs" / "1.7" / "uncontrolled_s4"
    net = load_network()
    runs = discover_runs()
    run = next(r for r in runs if r.run_key == "1.7/uncontrolled_s4")

    # 1. Read exact raw XML record from edgedata.xml
    raw_speed_ms = None
    raw_occupancy = None
    raw_time_loss = None
    raw_left = None
    raw_arrived = None
    for _, el in ET.iterparse(run_dir / "edgedata.xml", events=("end",)):
        if el.tag != "interval":
            continue
        if float(el.get("begin", -1)) == 2270.0 and float(el.get("end", -1)) == 2280.0:
            for e in el.findall("edge"):
                if e.get("id") == "bati_S08":
                    raw_speed_ms = float(e.get("speed"))
                    raw_occupancy = float(e.get("occupancy"))
                    raw_time_loss = float(e.get("timeLoss"))
                    raw_left = int(e.get("left"))
                    raw_arrived = int(e.get("arrived"))
                    break
            break
        el.clear()

    assert raw_speed_ms is not None
    expected_speed_kmh = round(raw_speed_ms * 3.6, 2)
    expected_flow_veh_h = round((raw_left + raw_arrived) / 10.0 * 3600.0, 1)

    # 2. Verify raw segment_metrics.csv matches XML
    seg_csv = pd.read_csv(run_dir / "segment_metrics.csv")
    csv_row = seg_csv[(seg_csv["sim_time_s"] == 2280.0) & (seg_csv["segment_id"] == "bati_S08")].iloc[0]
    assert math.isclose(float(csv_row["mean_speed_kmh"]), expected_speed_kmh, abs_tol=0.01)
    assert math.isclose(float(csv_row["flow_veh_h"]), expected_flow_veh_h, abs_tol=0.1)

    # 3. Verify dashboard adapter output matches XML
    edge_df = load_edge_interval_data(run_dir, net)
    dash_row = edge_df[(edge_df["sim_time_s"] == 2280.0) & (edge_df["segment_id"] == "bati_S08")].iloc[0]
    assert math.isclose(float(dash_row["mean_speed_kmh"]), expected_speed_kmh, abs_tol=0.01)
    assert math.isclose(float(dash_row["occupancy_pct"]), raw_occupancy, abs_tol=0.01)
    assert math.isclose(float(dash_row["time_loss_s"]), raw_time_loss, abs_tol=0.01)
    assert math.isclose(float(dash_row["flow_veh_h"]), expected_flow_veh_h, abs_tol=0.1)

    # 4. Verify PyDeck tooltip record agrees
    interval_df = edge_df[edge_df["sim_time_s"] == 2280.0]
    tooltip_rec = next(r for r in build_edge_layer_records(net, interval_df, "mean_speed_kmh") if r["edge_id"] == "bati_S08")
    assert tooltip_rec["speed_display"] == f"{expected_speed_kmh:.1f} km/h"
    assert tooltip_rec["metric_display"] == f"{expected_speed_kmh:.1f} km/h"

    # 5. Verify Plotly road detail chart trace agrees at x = 2280.0
    road_ts = edge_df[edge_df["segment_id"] == "bati_S08"].sort_values("sim_time_s")
    fig = build_road_detail_timeseries(road_ts, "bati_S08", "mean_speed_kmh", 2280.0, run)
    trace = fig.data[0]
    idx = list(trace.x).index(2280.0)
    assert math.isclose(float(trace.y[idx]), expected_speed_kmh, abs_tol=0.01)

    # 6. Verify bottleneck ranking table agrees (bati_S08 is rank #1 bottleneck at t=2280 s!)
    bn = compute_bottleneck_table(edge_df, 2280.0, net, rank_metric="mean_speed_kmh", top_n=5)
    assert bn.iloc[0]["Road ID"] == "bati_S08"
    assert math.isclose(float(bn.iloc[0]["Mean speed (km/h)"]), round(expected_speed_kmh, 1), abs_tol=0.05)

    # 7. Verify planned / inserted / active / arrived lifecycle metrics against statistics.xml
    stats = load_run_statistics(run_dir)
    kpis = compute_interval_kpis(edge_df, 2280.0, run, stats)
    assert kpis["planned_demand"] == 10267
    assert kpis["entire_inserted"] == 10270
    assert kpis["entire_arrived"] == 10270
    assert kpis["interval_entered"] == int(interval_df["departed"].sum())
    assert kpis["interval_active"] > 1000


def test_trajectories_and_visual_builders() -> None:
    run_dir = SUMO_PROJECT_DIR / "SUMO_outputs_full" / "outputs" / "1.7" / "uncontrolled_s4"
    net = load_network()
    runs = discover_runs()
    run = next(r for r in runs if r.run_key == "1.7/uncontrolled_s4")

    tstore = load_trajectory_store(run_dir)
    assert tstore is not None
    frame = tstore.frame_at(2280.0, net)
    assert len(frame) > 900
    assert frame["lat"].between(39.90, 39.92).all()
    assert frame["lon"].between(32.70, 32.83).all()
    # Outside recorded trajectory window (warm-up t=100 s) returns empty frame cleanly
    assert tstore.frame_at(100.0, net).empty

    # Build PyDeck deck, local fallback figure, and comparison charts without errors
    edge_df = load_edge_interval_data(run_dir, net)
    events_df = load_events(run_dir)
    waves_df = load_waves(run_dir)
    collisions_df = load_collisions(run_dir, net)
    assert not events_df.empty
    assert not waves_df.empty
    assert len(collisions_df) == 3

    deck = build_corridor_deck(
        net,
        edge_df[edge_df["sim_time_s"] == 2280.0],
        vehicles_df=frame,
        events_df=events_df,
        collisions_df=collisions_df,
        selected_t=2280.0,
        show_junctions=True,
    )
    assert len(deck.layers) >= 3

    local_fig = build_local_network_figure(net, edge_df[edge_df["sim_time_s"] == 2280.0])
    assert len(local_fig.data) == 38

    net_ts = compute_network_timeseries(edge_df)
    ov_fig = build_overview_timeseries_chart(net_ts, 2280.0, run, events_df=events_df)
    assert len(ov_fig.data) >= 2

    st_fig = build_spacetime_heatmap(edge_df, "bati", 600.0, 4200.0, 2280.0, is_cells=False)
    assert len(st_fig.data) >= 1

    all_df = build_all_runs_table(runs)
    agg = aggregate_scenario_summary(all_df[all_df["Group"] == "Core Scenarios (1.1–1.7)"])
    assert len(agg) == 7
    assert len(build_multi_seed_bar_chart(agg, "Mean speed (km/h)").data) == 1

    sweep_agg = aggregate_scenario_summary(all_df[all_df["Group"] == "Driver Chaos Sweep (0.0–1.0)"])
    assert len(sweep_agg) == 12
    assert len(build_chaos_sweep_chart(sweep_agg, "Backward waves").data) == 2
