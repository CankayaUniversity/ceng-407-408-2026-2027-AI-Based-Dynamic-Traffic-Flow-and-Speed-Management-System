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
from paths import ASSETS_DIR, CATEGORIES, ARCHIVE_ROOT, count_problem  # noqa: E402
from sections import comparison, heatmap, overview, replay, roads, time_analysis  # noqa: E402

st.set_page_config(page_title="ARTIS · Eskişehir Road Simulation", page_icon=str(ASSETS_DIR / "emblem.svg"),
                   layout="wide", initial_sidebar_state="expanded")

PREFERRED_RUNS = {1: "1.7/uncontrolled_s4", 2: "2.4_M/uncontrolled_s1",
                  3: "3.3/uncontrolled_s1", 4: "4.6_pred/predictive_s1",
                  5: "5.1/uncontrolled_s1"}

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
    if ss.get("sel_time_is_default", True):
        ss.sel_time = _nearest(times, _default_time(ss.run_key))
    else:
        ss.sel_time = _nearest(times, ss.get("sel_time", times[0]))
    ss.ov_playing = False
    for key in ("selected_segment", "roads_edge", "roads_junction", "cat_selected", "cat_pick",
                "cmp_scenarios", "cmp_metrics", "time_direction", "heatmap_res", "cmp_base"):
        ss.pop(key, None)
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
        st.markdown("**ARTIS** · Eskişehir Road Simulation")
        st.html('<a href="/" target="_self" style="font-size:0.9rem;font-weight:600;text-decoration:none">'
                '← Back to website</a>')
        for page in PAGES:
            st.page_link(page)
        st.divider()

        keys = runs["run_key"].tolist()
        if ss.get("run_key") not in keys:
            ss.run_key = next((k for k in reversed(PREFERRED_RUNS.values()) if k in keys), keys[0])
        pending = ss.pop("_pending_run", None)     # set by the Replay page's "Show vehicles" buttons
        if pending in keys and pending != ss.run_key:
            ss.run_key = pending
            _on_run_change()
        info = runs.set_index("run_key")
        # Simulation Replay plays one 1 s run per Category 3-4 scenario: select that run, so all pages show the same one.
        playback = dl.playback_run(info.at[ss.run_key, "group"]) if ss.get("_page") == "replay" else None
        if playback in keys and playback != ss.run_key:
            ss.run_key = playback
            _on_run_change()
        counts = runs.groupby("category").size().to_dict()
        ss.category_defaults = {w: PREFERRED_RUNS[w] if PREFERRED_RUNS[w] in keys else
                            runs.loc[runs["category"] == w, "run_key"].iloc[0] for w in counts}
        current_category = int(info.at[ss.run_key, "category"])
        if ss.get("pick_category") != current_category:
            ss.pick_category = current_category

        def on_category_change() -> None:
            ss.run_key = ss.category_defaults[ss.pick_category]
            _on_run_change()

        st.selectbox("Category", list(counts), key="pick_category", on_change=on_category_change,
                     format_func=lambda w: f"{w} · {CATEGORIES[w]} ({counts[w]})")
        subset = runs.loc[runs["category"] == current_category]
        by_group = subset.groupby("group", sort=False)["run_key"].agg(list).to_dict()
        groups = list(by_group)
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
            if ss.pick_run not in keys:      # leaving Simulation Replay: the browser still sends the label of its 1 s run
                return
            ss.run_key = ss.pick_run
            _on_run_change()

        st.selectbox(
            "Scenario", groups, key="pick_group", on_change=on_group_change, format_func=dl.scenario_label,
            help="Select a scenario or demand sweep. Codes match the folders in the SUMO export.",
        )
        st.selectbox(
            "Run", [playback] if playback else by_group[ss.pick_group], key="pick_run", on_change=on_run_change,
            format_func=lambda k: f"Run {info.at[k, 'seed']}"
                                  + (" · ▶ 1 s positions" if playback else f" · ▶ {info.at[k, 'position_s']} s positions" if info.at[k, "has_trajectories"] else " · Road speeds"),
            help="Each run uses a different random seed. The interval indicates how often vehicle positions were saved.",
        )
        if not info.at[ss.run_key, "has_trajectories"]:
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
            "Simulation time", options=times.tolist(), key="sel_time",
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
    st.html("""<style>
        .stMainBlockContainer {padding-top: 3.6rem; max-width: 1580px;}
        [data-testid="stSidebarUserContent"] {padding-top: .5rem;}
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: .46rem;}
        [data-testid="stSidebar"] hr {margin: .45rem 0;}
        [data-testid="stMetricValue"] {font-size: clamp(1.2rem, 1.95vw, 1.85rem); font-weight: 700;}
        .stMain h1 {font-size: 2rem; line-height: 1.18; padding: .15rem 0 .3rem;}
        .stMain h2, .stMain h3 {font-size: 1.25rem; padding: .35rem 0 .15rem;}
        </style>""")
    runs = dl.discover_runs()
    if runs.empty:
        st.title("Eskişehir Road Simulation", anchor=False)
        st.html('<a href="/" target="_self">← Back to website</a>')
        st.error("No SUMO runs found. See website/outputs/README.md for the Google Drive download. "
                 "Extract the archive into website/outputs/ and restart the dashboard.")
        st.stop()
    counts = runs.groupby("category").size().to_dict()
    if ARCHIVE_ROOT and count_problem(counts):
        st.warning(f"Some runs are missing. {count_problem(counts)}. "
                   "Check the category folders in website/outputs/ and restart after extraction.")
    elif not ARCHIVE_ROOT:
        st.caption("Standalone Category 1 data · See website/outputs/README.md to add Categories 2–5.")
    pg = st.navigation(PAGES, position="hidden")
    st.session_state._page = pg.url_path
    sidebar(runs)
    pg.run()


main()
