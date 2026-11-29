"""Section 2: Simulation Replay — Play/Pause, speed, seekable timeline, and recorded vehicle layer."""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd
import streamlit as st

from data_loader import NetworkData, RunDescriptor, TrajectoryStore
from maps import build_corridor_deck, build_local_network_figure, render_legend_html
from metrics import format_sim_time, simulation_phase


SPEED_STEP_OPTIONS = {
    "1× (1 s / tick)": 1.0,
    "2× (2 s / tick)": 2.0,
    "5× (5 s / tick)": 5.0,
    "10× (10 s / tick)": 10.0,
    "30× (30 s / tick)": 30.0,
}

ROAD_ONLY_SPEED_OPTIONS = {
    "1× (10 s / tick)": 10.0,
    "2× (20 s / tick)": 20.0,
    "5× (50 s / tick)": 50.0,
    "10× (100 s / tick)": 100.0,
}


def _nearest_road_time(available_times: np.ndarray, t_val: float) -> float:
    idx = int(np.searchsorted(available_times, t_val))
    if idx >= len(available_times):
        return float(available_times[-1])
    if idx > 0 and abs(available_times[idx - 1] - t_val) < abs(available_times[idx] - t_val):
        return float(available_times[idx - 1])
    return float(available_times[idx])


def _info_cards_grid(cards: list[tuple[str, str, str]], min_w: int = 210) -> str:
    items = "".join(
        '<div style="border:1px solid #e2e8f0;border-radius:10px;background:#ffffff;padding:10px 13px;min-width:0;">'
        f'<div style="font-size:11px;font-weight:700;color:#475569;">{title}</div>'
        f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:17px;font-weight:800;color:#0f172a;margin-top:3px;white-space:nowrap;">{val}</div>'
        f'<div style="font-size:11px;color:#64748b;margin-top:3px;line-height:1.3;">{sub}</div>'
        "</div>"
        for title, val, sub in cards
    )
    return f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax({min_w}px,1fr));gap:10px;margin-bottom:10px;">{items}</div>'


def render_replay(
    network: NetworkData,
    run: RunDescriptor | None,
    edge_df: pd.DataFrame,
    cell_df: pd.DataFrame,
    cell_geoms: list[dict[str, Any]],
    events_df: pd.DataFrame,
    waves_df: pd.DataFrame,
    collisions_df: pd.DataFrame,
    load_trajectories_fn: Callable[[str], TrajectoryStore | None],
    map_theme: str,
) -> None:
    st.subheader("Simulation Replay")

    if run is None or edge_df.empty:
        st.warning(
            "No time-indexed simulation records are available for playback "
            "(missing `edgedata.xml` / `segment_metrics.csv`)."
        )
        return

    road_times = np.sort(edge_df["sim_time_s"].unique().astype(float))
    t_min = float(road_times[0])
    t_max = float(road_times[-1])

    traj_store: TrajectoryStore | None = None
    if run.has_trajectories:
        with st.spinner("Loading recorded 1-second vehicle trajectories..."):
            traj_store = load_trajectories_fn(str(run.run_dir))

    # Display vehicle sampling frequency SEPARATELY from road aggregation frequency
    if traj_store is not None:
        t_traj_min = float(traj_store.times_sorted[0])
        t_traj_max = float(traj_store.times_sorted[-1])
        veh_card = (
            "Vehicle position sampling",
            f"{run.trajectory_period_s:.1f} s",
            f"trajectories.csv.gz · t = {t_traj_min:.0f}–{t_traj_max:.0f} s",
        )
    else:
        fcd_desc = (
            f"fcd.xml.gz logs lane/speed every {run.fcd_period_s:.0f} s (no x/y coords)"
            if run.has_fcd and run.fcd_period_s
            else "No vehicle position file recorded"
        )
        veh_card = ("Vehicle position sampling", "Not recorded", fcd_desc)

    road_card = (
        "Road aggregation frequency",
        f"{run.road_agg_period_s:.1f} s",
        "500 m segments (edgedata.xml) · 100 m cells",
    )
    span_card = (
        "Recorded simulation span",
        f"{t_max:.0f} s ({format_sim_time(t_max)})",
        f"Warm-up 0–{run.warmup_s:.0f} s · Measurement {run.warmup_s:.0f}–{run.warmup_s + run.measurement_s:.0f} s",
    )
    st.markdown(_info_cards_grid([veh_card, road_card, span_card], min_w=240), unsafe_allow_html=True)

    if traj_store is None:
        st.info(
            "Per-vehicle position coordinates were not recorded for this run "
            "(`fcd.xml.gz` was configured with `speed,lane,type,leaderGap,leaderSpeed` only). "
            "Animating time-indexed road segment colors at 10 s resolution instead. "
            "Select one of the 6 runs tagged **1s trajectories** (such as `1.7 | seed 4` or `sweep/c020_high | seed 1`) "
            "to view individual vehicles at their recorded lane positions."
        )

    # Preserve replay timestamp per run across pauses, resumes, and section switches
    if st.session_state.get("replay_run_key") != run.run_key:
        st.session_state["replay_run_key"] = run.run_key
        st.session_state["replay_playing"] = False
        default_t = float(st.session_state.get("selected_time_s", run.warmup_s + 60.0))
        if traj_store is not None:
            default_t = max(float(traj_store.times_sorted[0]), min(float(traj_store.times_sorted[-1]), default_t))
        else:
            default_t = _nearest_road_time(road_times, default_t)
        st.session_state["replay_time_s"] = default_t
        st.session_state["replay_slider_val"] = default_t

    has_veh = traj_store is not None
    speed_options = SPEED_STEP_OPTIONS if has_veh else ROAD_ONLY_SPEED_OPTIONS
    base_step = 1.0 if has_veh else float(run.road_agg_period_s)

    # Row 1: spacious transport buttons (zero truncation)
    b1, b2, b3, b4 = st.columns(4)
    playing = bool(st.session_state.get("replay_playing", False))

    if b1.button("Pause" if playing else "Play", type="primary", width="stretch", key="replay_play_btn"):
        st.session_state["replay_playing"] = not playing
        st.rerun()

    if b2.button("Step -", width="stretch", key="replay_step_back"):
        st.session_state["replay_playing"] = False
        new_t = max(t_min, float(st.session_state["replay_time_s"]) - base_step)
        st.session_state["replay_time_s"] = new_t
        st.session_state["replay_slider_val"] = new_t

    if b3.button("Step +", width="stretch", key="replay_step_fwd"):
        st.session_state["replay_playing"] = False
        new_t = min(t_max, float(st.session_state["replay_time_s"]) + base_step)
        st.session_state["replay_time_s"] = new_t
        st.session_state["replay_slider_val"] = new_t

    if b4.button("Reset", width="stretch", key="replay_reset_btn"):
        st.session_state["replay_playing"] = False
        reset_t = float(traj_store.times_sorted[0]) if traj_store is not None else t_min
        st.session_state["replay_time_s"] = reset_t
        st.session_state["replay_slider_val"] = reset_t

    # Row 2: playback speed, visual layer mode, and quick jump to wave
    s1, s2, s3 = st.columns([1.0, 1.0, 1.5])
    speed_label = s1.selectbox(
        "Playback speed",
        options=list(speed_options.keys()),
        index=2 if has_veh else 0,
        key="replay_speed_select",
    )
    step_per_tick = speed_options[speed_label]

    if has_veh:
        veh_color_mode = s2.selectbox(
            "Vehicle color",
            options=["Speed (km/h)", "Vehicle class"],
            index=0,
            key="replay_veh_color",
        )
        use_cells = False
    else:
        layer_res = s2.selectbox(
            "Road layer",
            options=["500 m segments", "100 m detector cells"] if (not cell_df.empty and cell_geoms) else ["500 m segments"],
            index=0,
            key="replay_road_res",
        )
        use_cells = layer_res == "100 m detector cells"
        veh_color_mode = "Speed (km/h)"

    if not waves_df.empty:
        wave_labels = ["Jump to detected wave..."] + [
            f"t = {row['start_s']:.0f} s · {row['direction_short']} km {row['start_km']:.1f} ({row['min_speed_kmh']:.0f} km/h)"
            for _, row in waves_df.iterrows()
        ]
        chosen_wave = s3.selectbox("Quick jump to wave", options=wave_labels, index=0, key="replay_wave_jump")
        if chosen_wave != wave_labels[0]:
            w_idx = wave_labels.index(chosen_wave) - 1
            jump_t = float(waves_df.iloc[w_idx]["start_s"])
            if st.session_state.get("replay_last_jump") != chosen_wave:
                st.session_state["replay_last_jump"] = chosen_wave
                st.session_state["replay_playing"] = False
                st.session_state["replay_time_s"] = jump_t
                st.session_state["replay_slider_val"] = jump_t

    def _on_slider_change() -> None:
        val = float(st.session_state["replay_slider_val"])
        st.session_state["replay_time_s"] = val

    run_every = 0.9 if st.session_state.get("replay_playing", False) else None

    @st.fragment(run_every=run_every)
    def _replay_stage() -> None:
        if st.session_state.get("active_section") != "replay":
            return

        cur_t = float(st.session_state["replay_time_s"])
        if st.session_state.get("replay_playing", False):
            if st.session_state.get("replay_tick_armed", False):
                next_t = cur_t + step_per_tick
                if next_t > t_max:
                    next_t = t_max
                    st.session_state["replay_playing"] = False
                    st.session_state["replay_tick_armed"] = False
                cur_t = next_t
                st.session_state["replay_time_s"] = cur_t
                st.session_state["replay_slider_val"] = cur_t
            else:
                st.session_state["replay_tick_armed"] = True
        else:
            st.session_state["replay_tick_armed"] = False

        st.session_state["replay_slider_val"] = cur_t
        st.slider(
            "Elapsed simulation time (s)",
            min_value=t_min,
            max_value=t_max,
            step=base_step,
            key="replay_slider_val",
            on_change=_on_slider_change,
            format="%.0f s",
        )

        road_t = _nearest_road_time(road_times, cur_t)
        interval_df = edge_df[edge_df["sim_time_s"] == road_t]
        cell_interval_df = cell_df[cell_df["sim_time_s"] == road_t] if (use_cells and not cell_df.empty) else None

        vehicles_df = traj_store.frame_at(cur_t, network) if traj_store is not None else pd.DataFrame()
        phase = simulation_phase(cur_t, run.warmup_s, run.measurement_s)

        if not vehicles_df.empty:
            c2 = (
                "Recorded vehicles on road",
                f"{len(vehicles_df):,}",
                f"Trajectory frame t = {vehicles_df['t'].iloc[0]:.0f} s",
            )
            c3 = (
                "Mean vehicle speed",
                f"{vehicles_df['speed_kmh'].mean():.1f} km/h",
                f"Min vehicle speed: {vehicles_df['speed_kmh'].min():.1f} km/h",
            )
        else:
            obs = interval_df[interval_df["has_observation"]]
            act = interval_df["active_vehicles"].sum() if "active_vehicles" in interval_df else np.nan
            c2 = (
                "Active vehicles (10 s mean)",
                f"{act:,.0f}" if pd.notna(act) else "N/A",
                f"Road interval {road_t - run.road_agg_period_s:.0f}–{road_t:.0f} s",
            )
            if not obs.empty:
                w = obs["sampled_seconds"].fillna(1.0).to_numpy(dtype=float)
                mean_v = (
                    float(np.average(obs["mean_speed_kmh"], weights=w))
                    if np.sum(w) > 0
                    else float(obs["mean_speed_kmh"].mean())
                )
                c3 = ("Road mean speed", f"{mean_v:.1f} km/h", f"{len(obs)}/{len(interval_df)} roads observed")
            else:
                c3 = ("Road mean speed", "No observation", "0 roads observed")

        congested_n = int((interval_df["mean_speed_kmh"].dropna() < 50.0).sum())
        telem_cards = [
            ("Elapsed time", f"{cur_t:.0f} s ({format_sim_time(cur_t)})", phase),
            c2,
            c3,
            ("Congested segments (< 50 km/h)", f"{congested_n} / {len(network.edges)}", f"Interval {road_t:.0f} s"),
        ]
        st.markdown(_info_cards_grid(telem_cards, min_w=190), unsafe_allow_html=True)

        if traj_store is not None and vehicles_df.empty:
            st.caption(
                f"Vehicle trajectories are recorded for the measurement window "
                f"({traj_store.times_sorted[0]:.0f}–{traj_store.times_sorted[-1]:.0f} s). "
                "Showing 10 s road segment colors outside that window."
            )

        st.markdown(render_legend_html("mean_speed_kmh"), unsafe_allow_html=True)
        st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)

        if network.is_georeferenced:
            deck = build_corridor_deck(
                network,
                interval_df,
                metric_key="mean_speed_kmh",
                map_theme=map_theme,
                cell_geoms=cell_geoms if use_cells else None,
                cell_interval_df=cell_interval_df,
                use_cells=use_cells,
                vehicles_df=vehicles_df if not vehicles_df.empty else None,
                vehicle_color_mode=veh_color_mode,
                events_df=events_df,
                collisions_df=collisions_df,
                selected_t=cur_t,
            )
            st.pydeck_chart(deck, width="stretch", height=520, key="replay_map")
        else:
            st.plotly_chart(build_local_network_figure(network, interval_df, "mean_speed_kmh"), width="stretch")

        if not events_df.empty:
            recent = events_df[(events_df["sim_time_s"] >= cur_t - 30.0) & (events_df["sim_time_s"] <= cur_t + 10.0)]
            if not recent.empty:
                st.caption("Events near current timestamp:")
                st.dataframe(
                    recent[["sim_time_s", "segment_id", "direction_short", "event_label", "details"]].rename(
                        columns={
                            "sim_time_s": "Elapsed (s)",
                            "segment_id": "Road ID",
                            "direction_short": "Dir",
                            "event_label": "Event",
                            "details": "Details",
                        }
                    ),
                    width="stretch",
                    hide_index=True,
                )

    _replay_stage()
