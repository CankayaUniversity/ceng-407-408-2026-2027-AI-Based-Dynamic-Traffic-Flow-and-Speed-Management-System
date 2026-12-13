"""Eskişehir Road Simulation — Streamlit entry point.

Run (from the repository root):
    streamlit run traffic_dashboard/app.py
traffic_dashboard/.streamlit/config.toml sets baseUrlPath=simulation and port 8503, so the app is meant to be
opened through the website at /simulation/ (Vite dev proxy or nginx), never directly on port 8503.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import streamlit as st  # noqa: E402

import data_loading as dl  # noqa: E402
import labels  # noqa: E402
import metrics as mt  # noqa: E402
from paths import ASSETS_DIR, OUTPUTS_DIR  # noqa: E402
from sections import comparison, heatmap, overview, replay, roads, time_analysis  # noqa: E402

st.set_page_config(page_title="Eskişehir Road Simulation", page_icon=str(ASSETS_DIR / "emblem.svg"),
                   layout="wide", initial_sidebar_state="expanded")

PREFERRED_DEFAULT_RUN = "1.7/uncontrolled_s4"   # most backward waves of 1.1–1.7 and has 1 s trajectories

PAGES = [
    st.Page(overview.render, title="1. Overview", icon=":material/dashboard:", url_path="overview", default=True),
    st.Page(replay.render, title="2. Simulation Replay", icon=":material/play_circle:", url_path="replay"),
    st.Page(heatmap.render, title="3. Traffic Heatmap", icon=":material/map:", url_path="heatmap"),
    st.Page(time_analysis.render, title="4. Time Analysis", icon=":material/timeline:", url_path="time-analysis"),
    st.Page(roads.render, title="5. Roads & Junctions", icon=":material/alt_route:", url_path="roads"),
    st.Page(comparison.render, title="6. Scenario Comparison", icon=":material/compare_arrows:", url_path="comparison"),
]


def _nearest(times: np.ndarray, t: float) -> float:
    return float(times[int(np.abs(times - t).argmin())])


def _default_time(run_key: str) -> float:
    """Interval with the lowest vehicle-weighted network speed inside the measurement window."""
    cfg = dl.run_config(run_key)
    net, segments = dl.network_for_run(run_key)
    ts = mt.network_timeseries(dl.load_segment_metrics(run_key), segments, cfg.congestion_threshold_kmh)
    w = ts[(ts["sim_time_s"] > cfg.measure_start) & (ts["sim_time_s"] <= cfg.measure_end)].dropna(subset=["mean_speed_kmh"])
    if w.empty:
        return float(ts["sim_time_s"].iloc[len(ts) // 2])
    return float(w.loc[w["mean_speed_kmh"].idxmin(), "sim_time_s"])


def _on_run_change() -> None:
    ss = st.session_state
    times = mt.time_axis(dl.load_segment_metrics(ss.run_key))
    ss.sel_time = _nearest(times, ss.get("sel_time", times[0]))
    # Switching runs while on the Replay page keeps the replay position, so the same moment can be compared.
    keep_t = ss.get("replay_t") if ss.get("_page") == "replay" else None
    for k in [k for k in ss.keys() if str(k).startswith("replay_")]:
        del ss[k]
    if keep_t is not None:
        ss._replay_resume_t = float(keep_t)


def sidebar(runs) -> None:
    ss = st.session_state
    # st.logo only accepts absolute links, so the logo is not a link; the relative "Back to website" anchor is below.
    st.logo(str(ASSETS_DIR / "emblem.svg"), size="large")
    with st.sidebar:
        st.markdown("**Eskişehir Road Simulation**")
        st.html('<a href="/" target="_self" style="font-size:0.9rem;font-weight:600;text-decoration:none">'
                '← Back to website</a>')
        for page in PAGES:
            st.page_link(page)
        st.button("7. Forecast — Temporarily unavailable", icon=":material/block:", disabled=True,
                  width="stretch", type="tertiary", help="No forecast model is connected to this dashboard.")
        st.divider()

        keys = runs["run_key"].tolist()
        if ss.get("run_key") not in keys:
            ss.run_key = PREFERRED_DEFAULT_RUN if PREFERRED_DEFAULT_RUN in keys else keys[0]
        pending = ss.pop("_pending_run", None)     # set by the Replay page's "Show vehicles" buttons
        if pending in keys and pending != ss.run_key:
            ss.run_key = pending
            _on_run_change()
        info = runs.set_index("run_key")
        n_veh_runs = int(runs["has_trajectories"].sum())
        groups = list(dict.fromkeys(runs["group"]))
        by_group = {g: runs.loc[runs["group"] == g, "run_key"].tolist() for g in groups}
        # Two pickers (scenario, then one of its runs) drive ss.run_key. Keep them in step with run_key, which can
        # also change from elsewhere (the Replay "Show vehicles" buttons, the Overview catalogue).
        current_group = info.at[ss.run_key, "group"]
        if ss.get("pick_group") != current_group:
            ss.pick_group = current_group
        if ss.get("pick_run") != ss.run_key:
            ss.pick_run = ss.run_key

        def on_group_change() -> None:
            options = by_group[ss.pick_group]
            seed = info.at[ss.run_key, "seed"]
            # On Simulation Replay: a run with vehicle positions if the scenario has one. Elsewhere: the same run
            # number as before (same random traffic), so scenarios stay comparable.
            same = [k for k in options if info.at[k, "seed"] == seed]
            with_veh = [k for k in options if info.at[k, "has_trajectories"]]
            order = (with_veh, same) if ss.get("_page") == "replay" else (same, with_veh)
            ss.run_key = (order[0] or order[1] or options)[0]
            ss.pick_run = ss.run_key
            _on_run_change()

        def on_run_change() -> None:
            ss.run_key = ss.pick_run
            _on_run_change()

        st.selectbox(
            "Scenario", groups, key="pick_group", on_change=on_group_change, format_func=dl.scenario_label,
            help=("What was simulated: traffic level (light / normal / busy / heavy), the drivers, and scripted "
                  "events such as sudden braking. 'Experiment' scenarios are the chaos sweep: the same traffic "
                  "with a growing share of aggressive drivers. The code in brackets matches the project reports. "
                  "Overview → Scenarios describes and compares them in detail."),
        )
        st.selectbox(
            "Run", by_group[ss.pick_group], key="pick_run", on_change=on_run_change,
            format_func=lambda k: dl.run_label(k, with_scenario=False)
                                  + (" · ▶ vehicle animation" if info.at[k, "has_trajectories"] else ""),
            help=("Each scenario was simulated several times with different random traffic (runs 1, 2, …). "
                  f"Only the {n_veh_runs} runs marked “▶ vehicle animation” recorded vehicle positions, so only "
                  "they animate every vehicle in Simulation Replay."),
        )
        if info.at[ss.run_key, "has_trajectories"]:
            st.caption("This run recorded vehicle positions: Simulation Replay animates every vehicle on the map.")
        else:
            veh = [k for k in by_group[ss.pick_group] if info.at[k, "has_trajectories"]]
            st.caption("This run has no vehicle positions: Simulation Replay shows road colours only."
                       + (f" Run {', '.join(str(info.at[k, 'seed']) for k in veh)} of this scenario has them."
                          if veh else ""))

        times = mt.time_axis(dl.load_segment_metrics(ss.run_key))
        if "_pending_time" in ss:
            ss.sel_time = _nearest(times, ss.pop("_pending_time"))
        if "sel_time" not in ss:
            ss.sel_time = _nearest(times, _default_time(ss.run_key))
            ss.sel_time_is_default = True
        elif ss.sel_time not in set(times.tolist()):
            ss.sel_time = _nearest(times, ss.sel_time)
        dt = mt.interval_length(times)
        st.select_slider(
            "Simulation time (elapsed, interval end)", options=times.tolist(), key="sel_time",
            format_func=lambda t: f"{t:,.0f} s", on_change=lambda: ss.update(sel_time_is_default=False),
            help=(f"End of a {dt:g} s road-measurement interval. 'Selected interval' values cover "
                  f"(t − {dt:g} s, t]. Time is elapsed simulation time since the run started, not clock time."),
        )
        st.caption(f"{labels.fmt_time(ss.sel_time)} elapsed · interval {ss.sel_time - dt:,.0f}–{ss.sel_time:,.0f} s"
                   + (" · default: lowest network speed in the measurement window" if ss.get("sel_time_is_default") else ""))
        st.toggle("Dark map", key="map_dark", help="Switches the map basemap and vehicle colours between light and dark.")
        ss.setdefault("map_names", True)          # names on by default
        st.toggle("Map names", key="map_names",
                  help="Shows or hides place and road names on every map. The vehicle animation also has its own "
                       "'Hide names' button, which switches them without restarting playback.")
        st.divider()
        st.caption("SUMO simulation data · Not live traffic.")


def main() -> None:
    runs = dl.discover_runs()
    if runs.empty:
        st.title("Eskişehir Road Simulation", anchor=False)
        st.html('<a href="/" target="_self">← Back to website</a>')
        st.error(f"No simulation runs were found in `{OUTPUTS_DIR}`. Expected folders like "
                 "`outputs/<scenario>/uncontrolled_s<seed>/` with a manifest.json.")
        st.stop()
    pg = st.navigation(PAGES, position="hidden")
    st.session_state._page = pg.url_path
    sidebar(runs)
    pg.run()


main()
