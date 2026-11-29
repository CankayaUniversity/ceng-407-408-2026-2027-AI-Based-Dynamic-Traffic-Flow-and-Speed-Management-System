"""Eskişehir Road Simulation — Streamlit Traffic Analytics Dashboard.

Mounted at `/simulation/` on the same origin as the React website (server.baseUrlPath = "simulation").
Reads strictly from ./sumo-eskisehir-road/ without modifying inputs or launching SUMO.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure sibling modules resolve cleanly regardless of terminal working directory
PACKAGE_DIR = Path(__file__).resolve().parent
if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))

import numpy as np
import pandas as pd
import streamlit as st

from config import DEFAULT_RUN_PREFERRED
from data_loader import (
    NetworkData,
    RunDescriptor,
    TrajectoryStore,
    build_cell_geometries,
    discover_runs,
    load_cell_metrics,
    load_collisions,
    load_edge_interval_data,
    load_events,
    load_network,
    load_run_statistics,
    load_trajectory_store,
    load_waves,
)
from metrics import format_sim_time, simulation_phase
from views.comparison import render_comparison
from views.heatmap import render_heatmap
from views.overview import render_overview
from views.replay import render_replay
from views.roads_junctions import render_roads_junctions
from views.time_analysis import render_time_analysis


# ---------------------------------------------------------------------------
# Page Config & Website-Matched Branding CSS
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Eskişehir Road Simulation · AI Traffic Flow",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}

.stApp {
  background-color: #f8fafc;
}

/* Generous wide desktop workspace padding */
.block-container {
  padding: 1rem 1.75rem 2.25rem 1.75rem !important;
  max-width: 100% !important;
}

section[data-testid="stSidebar"] {
  background-color: #ffffff;
  border-right: 1px solid #e2e8f0;
  min-width: 268px !important;
  max-width: 296px !important;
}

section[data-testid="stSidebar"] > div:first-child {
  padding-top: 1rem;
}

.site-brand-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #0b1220;
  color: #ffffff;
  margin-bottom: 10px;
}

.back-site-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  box-sizing: border-box;
  justify-content: center;
  padding: 7px 12px;
  border-radius: 9px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #0f172a !important;
  text-decoration: none !important;
  font-size: 13px;
  font-weight: 600;
  transition: background-color 0.15s ease, border-color 0.15s ease;
  margin-bottom: 12px;
}

.back-site-link:hover {
  background: #f1f5f9;
  border-color: #94a3b8;
}

.top-header-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 18px;
  border-radius: 14px;
  background: #0b1220;
  color: #ffffff;
  margin-bottom: 14px;
  border: 1px solid #1e293b;
}

.notice-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(230, 159, 0, 0.16);
  border: 1px solid rgba(230, 159, 0, 0.48);
  color: #fde68a;
  font-size: 12px;
  font-weight: 600;
  font-family: 'JetBrains Mono', monospace;
  white-space: nowrap;
}

.top-back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff !important;
  text-decoration: none !important;
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
}

.top-back-btn:hover {
  background: rgba(255, 255, 255, 0.16);
}

/* Disabled Forecast navigation button styling */
section[data-testid="stSidebar"] button:disabled {
  opacity: 0.68 !important;
  background-color: #f1f5f9 !important;
  border: 1px dashed #cbd5e1 !important;
  color: #64748b !important;
  cursor: not-allowed !important;
}

/* Crisp, non-truncating Streamlit metrics */
[data-testid="stMetric"] {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 10px 12px;
}

[data-testid="stMetricLabel"] p {
  font-size: 0.78rem !important;
  white-space: normal !important;
  overflow-wrap: break-word !important;
}

[data-testid="stMetricValue"] {
  font-size: 1.35rem !important;
  font-family: 'JetBrains Mono', monospace !important;
}
</style>"""

EMBLEM_SVG = (
    '<svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true" style="flex-shrink:0;">'
    '<rect width="40" height="40" rx="10" fill="#111A2C" stroke="#334155" stroke-width="1.2"/>'
    '<rect x="19.25" y="19" width="1.5" height="6" rx="0.75" fill="#94A3B8"/>'
    '<circle cx="20" cy="13.5" r="6" fill="#FFFFFF" stroke="#CC3311" stroke-width="2.25"/>'
    '<rect x="16.75" y="12.6" width="6.5" height="1.8" rx="0.9" fill="#0B1220"/>'
    '<rect x="6" y="26.5" width="8.4" height="5" rx="1.5" fill="#0072B2"/>'
    '<rect x="15.8" y="26.5" width="8.4" height="5" rx="1.5" fill="#E69F00"/>'
    '<rect x="25.6" y="26.5" width="8.4" height="5" rx="1.5" fill="#CC3311"/>'
    "</svg>"
)

NAV_SECTIONS = [
    ("overview", "Overview"),
    ("replay", "Simulation Replay"),
    ("heatmap", "Traffic Heatmap"),
    ("time_analysis", "Time Analysis"),
    ("roads_junctions", "Roads & Junctions"),
    ("comparison", "Scenario Comparison"),
]


# ---------------------------------------------------------------------------
# Cached Data Loaders
# ---------------------------------------------------------------------------


@st.cache_resource(show_spinner=False)
def get_network() -> NetworkData:
    return load_network()


@st.cache_data(show_spinner=False)
def get_runs() -> list[RunDescriptor]:
    return discover_runs()


@st.cache_data(show_spinner=False, max_entries=10)
def get_edge_df(run_dir_str: str) -> pd.DataFrame:
    return load_edge_interval_data(Path(run_dir_str), get_network())


@st.cache_data(show_spinner=False, max_entries=4)
def get_cell_df(run_dir_str: str) -> pd.DataFrame:
    return load_cell_metrics(Path(run_dir_str))


@st.cache_data(show_spinner=False, max_entries=4)
def get_cell_geoms(run_dir_str: str) -> list[dict]:
    return build_cell_geometries(get_network(), Path(run_dir_str) / "cells.json")


@st.cache_data(show_spinner=False, max_entries=20)
def get_run_aux(run_dir_str: str) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rdir = Path(run_dir_str)
    net = get_network()
    return (
        load_run_statistics(rdir),
        load_events(rdir),
        load_waves(rdir),
        load_collisions(rdir, net),
    )


@st.cache_resource(show_spinner=False, max_entries=2)
def get_trajectories(run_dir_str: str) -> TrajectoryStore | None:
    return load_trajectory_store(Path(run_dir_str))


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    try:
        network = get_network()
    except FileNotFoundError as exc:
        st.error(f"Could not load the Eskişehir Yolu SUMO network: {exc}")
        st.stop()

    runs = get_runs()
    run_map = {r.run_key: r for r in runs}

    # Initialize persistent session state across section switches
    if "active_section" not in st.session_state:
        st.session_state["active_section"] = "overview"
    if "map_theme" not in st.session_state:
        st.session_state["map_theme"] = "Light"
    if runs and st.session_state.get("selected_run_key") not in run_map:
        st.session_state["selected_run_key"] = (
            DEFAULT_RUN_PREFERRED if DEFAULT_RUN_PREFERRED in run_map else runs[0].run_key
        )

    # ------------------------------------------------------------------
    # Sidebar: Brand, Back to Website, Navigation (+ disabled Forecast),
    #          Run Selector, Simulation Time Selector, Light/Dark Map Toggle
    # ------------------------------------------------------------------
    with st.sidebar:
        brand_html = (
            f'<div class="site-brand-card">{EMBLEM_SVG}'
            '<div><div style="font-size:14px;font-weight:800;line-height:1.15;">AI Traffic Flow</div>'
            '<div style="font-family:\'JetBrains Mono\',monospace;font-size:10px;color:#94a3b8;margin-top:2px;">'
            "ÇANKAYA · CENG 407/408</div></div></div>"
            '<a class="back-site-link" href="/" target="_self">← Back to website</a>'
        )
        st.markdown(brand_html, unsafe_allow_html=True)

        st.markdown("##### Navigation")
        active = st.session_state["active_section"]
        for sec_id, sec_label in NAV_SECTIONS:
            btn_type = "primary" if active == sec_id else "secondary"
            if st.button(sec_label, key=f"nav_{sec_id}", type=btn_type, width="stretch"):
                st.session_state["active_section"] = sec_id
                # Pause replay cleanly if navigating away from replay
                if sec_id != "replay":
                    st.session_state["replay_playing"] = False
                st.rerun()

        # Section 7: Forecast — Temporarily unavailable (visibly disabled, cannot open a page)
        st.button(
            "Forecast — Temporarily unavailable",
            key="nav_forecast_disabled",
            disabled=True,
            width="stretch",
            help="Traffic forecasting is temporarily unavailable in this release.",
        )

        st.divider()
        st.markdown("##### Simulation Controls")

        selected_run: RunDescriptor | None = None
        if runs:
            groups = ["All recorded runs", "Core Scenarios (1.1–1.7)", "Driver Chaos Sweep (0.0–1.0)", "Runs with 1s trajectories"]
            group_filter = st.selectbox(
                "Run filter",
                options=groups,
                index=0,
                key="sidebar_run_group",
            )
            if group_filter == "Core Scenarios (1.1–1.7)":
                filtered_runs = [r for r in runs if r.scenario_group == "Core Scenarios (1.1–1.7)"]
            elif group_filter == "Driver Chaos Sweep (0.0–1.0)":
                filtered_runs = [r for r in runs if r.scenario_group == "Driver Chaos Sweep (0.0–1.0)"]
            elif group_filter == "Runs with 1s trajectories":
                filtered_runs = [r for r in runs if r.has_trajectories]
            else:
                filtered_runs = runs

            filtered_keys = [r.run_key for r in filtered_runs]
            if st.session_state.get("selected_run_key") not in filtered_keys and filtered_keys:
                st.session_state["selected_run_key"] = filtered_keys[0]

            selected_run_key = st.selectbox(
                "Recorded run",
                options=filtered_keys,
                format_func=lambda k: run_map[k].display_label,
                key="selected_run_key",
            )
            selected_run = run_map[selected_run_key]
        else:
            st.warning("No recorded run directories found under `sumo-eskisehir-road/`.")

        # Load interval data for the selected run so the sidebar time selector uses exact timestamps
        edge_df = get_edge_df(str(selected_run.run_dir)) if selected_run else pd.DataFrame()
        selected_t: float | None = None
        if not edge_df.empty and selected_run is not None:
            available_times = np.sort(edge_df["sim_time_s"].unique().astype(float)).tolist()
            # Default to a vivid measurement-window timestamp (2280 s if available, else midpoint)
            cur_t = st.session_state.get("selected_time_s")
            if cur_t not in available_times:
                preferred_t = 2280.0 if 2280.0 in available_times else available_times[len(available_times) // 2]
                st.session_state["selected_time_s"] = preferred_t

            selected_t = float(
                st.select_slider(
                    "Simulation time (elapsed)",
                    options=available_times,
                    format_func=lambda t: f"{t:.0f} s ({format_sim_time(t)})",
                    key="selected_time_s",
                )
            )
            phase_lbl = simulation_phase(selected_t, selected_run.warmup_s, selected_run.measurement_s)
            st.caption(f"Phase: **{phase_lbl}** · Interval {selected_t - selected_run.road_agg_period_s:.0f}–{selected_t:.0f} s")

        map_theme = st.radio(
            "Map basemap theme",
            options=["Light", "Dark"],
            horizontal=True,
            key="map_theme",
        )

        st.divider()
        st.caption(
            f"Network: `{network.net_path.name}` ({len(network.edges)} edges, {len(network.junctions)} junctions) · "
            f"{'CARTO georeferenced (UTM 36N)' if network.is_georeferenced else 'Local coordinates'}"
        )

    # ------------------------------------------------------------------
    # Top Page Header (Title + Compact Notice + Back to Website Link)
    # ------------------------------------------------------------------
    header_html = (
        '<div class="top-header-bar">'
        '<div>'
        '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px;">'
        '<h1 style="margin:0;font-size:21px;font-weight:800;letter-spacing:-0.02em;color:#ffffff;">'
        "Eskişehir Road Simulation</h1>"
        '<span class="notice-pill">SUMO simulation data · Not live traffic.</span>'
        "</div>"
        '<div style="font-size:12.5px;color:#94a3b8;margin-top:4px;">'
        "Ankara Eskişehir Yolu (Ümitköy ↔ Söğütözü, 3 lanes/direction, 500 m segments) · Read-only replay &amp; analytics"
        "</div>"
        "</div>"
        '<a class="top-back-btn" href="/" target="_self">← Back to website</a>'
        "</div>"
    )
    st.markdown(header_html, unsafe_allow_html=True)

    # Load auxiliary files for the active run
    if selected_run is not None:
        stats, events_df, waves_df, collisions_df = get_run_aux(str(selected_run.run_dir))
    else:
        stats, events_df, waves_df, collisions_df = {}, pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    # ------------------------------------------------------------------
    # Dispatch Active Section
    # ------------------------------------------------------------------
    active_section = st.session_state["active_section"]

    if active_section == "overview":
        render_overview(
            network=network,
            run=selected_run,
            edge_df=edge_df,
            stats=stats,
            events_df=events_df,
            collisions_df=collisions_df,
            selected_t=selected_t,
            map_theme=map_theme,
        )
    elif active_section == "replay":
        cell_df = get_cell_df(str(selected_run.run_dir)) if selected_run else pd.DataFrame()
        cell_geoms = get_cell_geoms(str(selected_run.run_dir)) if selected_run else []
        render_replay(
            network=network,
            run=selected_run,
            edge_df=edge_df,
            cell_df=cell_df,
            cell_geoms=cell_geoms,
            events_df=events_df,
            waves_df=waves_df,
            collisions_df=collisions_df,
            load_trajectories_fn=get_trajectories,
            map_theme=map_theme,
        )
    elif active_section == "heatmap":
        cell_df = get_cell_df(str(selected_run.run_dir)) if selected_run else pd.DataFrame()
        cell_geoms = get_cell_geoms(str(selected_run.run_dir)) if selected_run else []
        render_heatmap(
            network=network,
            run=selected_run,
            edge_df=edge_df,
            cell_df=cell_df,
            cell_geoms=cell_geoms,
            selected_t=selected_t,
            map_theme=map_theme,
        )
    elif active_section == "time_analysis":
        cell_df = get_cell_df(str(selected_run.run_dir)) if selected_run else pd.DataFrame()
        render_time_analysis(
            run=selected_run,
            edge_df=edge_df,
            cell_df=cell_df,
            events_df=events_df,
            waves_df=waves_df,
            collisions_df=collisions_df,
            selected_t=selected_t,
        )
    elif active_section == "roads_junctions":
        render_roads_junctions(
            network=network,
            run=selected_run,
            edge_df=edge_df,
            events_df=events_df,
            collisions_df=collisions_df,
            selected_t=selected_t,
            map_theme=map_theme,
        )
    elif active_section == "comparison":
        render_comparison(
            runs=runs,
            load_edge_df_fn=get_edge_df,
        )


if __name__ == "__main__":
    main()
