"""Section 4: Time Analysis — elapsed-time dynamics, space-time waves, and corridor profiles."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from charts import (
    build_direction_comparison_chart,
    build_spacetime_heatmap,
    build_spatial_profile_chart,
)
from data_loader import RunDescriptor
from metrics import (
    compute_direction_timeseries,
    compute_spatial_profile,
    extract_vehicle_class_summary,
    format_sim_time,
)


def render_time_analysis(
    run: RunDescriptor | None,
    edge_df: pd.DataFrame,
    cell_df: pd.DataFrame,
    events_df: pd.DataFrame,
    waves_df: pd.DataFrame,
    collisions_df: pd.DataFrame,
    selected_t: float | None,
) -> None:
    # Do NOT use "24-Hour Analysis" because actual run duration is ~4,698 s (~78 min), not a full day.
    st.subheader("Time Analysis")

    if run is None or edge_df.empty or selected_t is None:
        st.warning("No time-series output is available for this run (`edgedata.xml` / `segment_metrics.csv` missing).")
        return

    t_max = float(edge_df["sim_time_s"].max())
    meas_start = run.warmup_s
    meas_end = run.warmup_s + run.measurement_s

    st.caption(
        f"Recorded elapsed simulation duration: **0 to {t_max:.0f} s ({format_sim_time(t_max)})** — "
        f"composed of {meas_start:.0f} s warm-up, {run.measurement_s:.0f} s measurement window "
        f"({meas_start:.0f}–{meas_end:.0f} s), and drain phase (> {meas_end:.0f} s). "
        "Timestamps are elapsed simulation seconds rather than wall-clock time of day."
    )

    # Direction & recorded phase filters (reliably derived from source metadata)
    f1, f2, f3 = st.columns([1.2, 1.2, 1.0])
    dir_option = f1.selectbox(
        "Corridor direction",
        options=[
            "All directions",
            "Eastbound (Ümitköy → Söğütözü)",
            "Westbound (Söğütözü → Ümitköy)",
        ],
        index=0,
        key="time_dir_filter",
    )
    dir_code = (
        "dogu"
        if dir_option.startswith("Eastbound")
        else ("bati" if dir_option.startswith("Westbound") else "all")
    )

    window_option = f2.selectbox(
        "Simulation window",
        options=[
            f"Full recording (0–{t_max:.0f} s)",
            f"Measurement window ({meas_start:.0f}–{meas_end:.0f} s)",
            f"Warm-up (0–{meas_start:.0f} s)",
            f"Drain phase ({meas_end:.0f}–{t_max:.0f} s)",
        ],
        index=1,
        key="time_window_filter",
    )
    if window_option.startswith("Measurement"):
        w_min, w_max = meas_start, meas_end
    elif window_option.startswith("Warm-up"):
        w_min, w_max = 0.0, meas_start
    elif window_option.startswith("Drain"):
        w_min, w_max = meas_end, t_max
    else:
        w_min, w_max = 0.0, t_max

    metric_opt = f3.selectbox(
        "Time-series metric",
        options=[
            ("mean_speed_kmh", "Mean speed (km/h)"),
            ("mean_flow_veh_h", "Mean segment flow (veh/h)"),
            ("active_vehicles", "Active vehicles (count)"),
            ("mean_occupancy_pct", "Mean occupancy (%)"),
            ("total_time_loss_s", "Total time loss per 10 s (s)"),
        ],
        format_func=lambda item: item[1],
        key="time_ts_metric",
    )

    # 1. Direction time-series evolution over elapsed time
    dir_ts = compute_direction_timeseries(edge_df)
    if dir_code != "all":
        dir_ts = dir_ts[dir_ts["direction"] == dir_code]
    dir_ts_win = dir_ts[(dir_ts["sim_time_s"] >= w_min) & (dir_ts["sim_time_s"] <= w_max)]

    st.markdown(f"#### {metric_opt[1]} Over Elapsed Simulation Time")
    fig_dir = build_direction_comparison_chart(
        dir_ts_win,
        selected_t,
        run,
        y_col=metric_opt[0],
        y_label=metric_opt[1],
    )
    st.plotly_chart(fig_dir, width="stretch")

    # 2. Space–Time Speed Heatmap (classic shock-wave visualization)
    st.markdown("#### Space–Time Speed Diagram (Stop-and-Go Wave Detection)")
    use_cells = not cell_df.empty
    res_src = st.radio(
        "Space–time resolution",
        options=["100 m detector cells", "500 m road segments"] if use_cells else ["500 m road segments"],
        horizontal=True,
        key="time_spacetime_res",
    )
    st_is_cells = res_src == "100 m detector cells" and use_cells
    src_df = cell_df if st_is_cells else edge_df

    dirs_to_plot = ["dogu", "bati"] if dir_code == "all" else [dir_code]
    for d in dirs_to_plot:
        fig_st = build_spacetime_heatmap(
            src_df,
            d,
            w_min,
            w_max,
            selected_t,
            is_cells=st_is_cells,
            events_df=events_df,
            collisions_df=collisions_df,
        )
        st.plotly_chart(fig_st, width="stretch")

    # 3. Spatial profile along corridor km + Vehicle class breakdown
    col_prof, col_veh = st.columns([1.35, 1.0], gap="medium")

    with col_prof:
        st.markdown("#### Corridor Spatial Speed Profile")
        prof_df = compute_spatial_profile(edge_df, w_min, w_max, direction_filter=dir_code)
        fig_prof = build_spatial_profile_chart(prof_df)
        st.plotly_chart(fig_prof, width="stretch")

    with col_veh:
        st.markdown("#### Vehicle Class Performance (Measurement Window)")
        vclass_df = extract_vehicle_class_summary(run.summary or {})
        if vclass_df.empty:
            st.info("Vehicle-class summary is not present in `run_summary.json`.")
        else:
            st.dataframe(vclass_df, width="stretch", hide_index=True)

        # Phase comparison table (factual warm-up vs measurement vs drain)
        st.markdown("#### Phase Breakdown")
        phase_rows = []
        for pname, p0, p1 in [
            ("Warm-up", 0.0, meas_start),
            ("Measurement window", meas_start, meas_end),
            ("Drain phase", meas_end, t_max),
        ]:
            sub = edge_df[(edge_df["sim_time_s"] > p0) & (edge_df["sim_time_s"] <= p1)]
            if dir_code != "all":
                sub = sub[sub["direction"] == dir_code]
            obs = sub[sub["has_observation"]]
            mean_v = round(float(obs["mean_speed_kmh"].mean()), 1) if not obs.empty else None
            phase_rows.append(
                {
                    "Phase": pname,
                    "Span (s)": f"{p0:.0f}–{p1:.0f}",
                    "Mean speed (km/h)": mean_v if mean_v is not None else "No observation",
                    "Entered (veh)": int(sub["departed"].sum()),
                    "Arrived (veh)": int(sub["arrived"].sum()),
                }
            )
        st.dataframe(pd.DataFrame(phase_rows), width="stretch", hide_index=True)

    # 4. Congestion / Wave events & Sudden-braking log
    t_waves, t_events = st.tabs(["Detected Congestion & Waves", "Recorded Events & Collisions"])

    with t_waves:
        w_view = waves_df if dir_code == "all" or waves_df.empty else waves_df[waves_df["direction"] == dir_code]
        if w_view.empty:
            st.info("No congestion events or backward waves were detected in this run.")
        else:
            show_cols = [
                "direction_short",
                "start_s",
                "end_s",
                "duration_s",
                "wave_type",
                "start_km",
                "end_km",
                "min_speed_kmh",
                "amplitude_kmh",
                "backward_speed_kmh",
            ]
            st.dataframe(
                w_view[[c for c in show_cols if c in w_view.columns]].rename(
                    columns={
                        "direction_short": "Direction",
                        "start_s": "Start (s)",
                        "end_s": "End (s)",
                        "duration_s": "Duration (s)",
                        "wave_type": "Type",
                        "start_km": "Start (km)",
                        "end_km": "End (km)",
                        "min_speed_kmh": "Min speed (km/h)",
                        "amplitude_kmh": "Speed drop (km/h)",
                        "backward_speed_kmh": "Upstream wave speed (km/h)",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    with t_events:
        ev_view = events_df if dir_code == "all" or events_df.empty else events_df[events_df["direction"] == dir_code]
        if ev_view.empty:
            st.info("No sudden-braking or adjacent speed-drop events were recorded in this run.")
        else:
            st.dataframe(
                ev_view[["sim_time_s", "segment_id", "direction_short", "event_label", "vehicles", "details"]].rename(
                    columns={
                        "sim_time_s": "Elapsed time (s)",
                        "segment_id": "Road ID",
                        "direction_short": "Direction",
                        "event_label": "Event",
                        "vehicles": "Involved vehicles",
                        "details": "Details",
                    }
                ),
                width="stretch",
                hide_index=True,
            )
        if not collisions_df.empty:
            st.markdown("##### Recorded Collisions (`collisions.xml`)")
            st.dataframe(
                collisions_df[
                    [
                        "sim_time_s",
                        "collision_type",
                        "edge_id",
                        "lane",
                        "collider_class",
                        "victim_class",
                        "collider_speed_kmh",
                        "victim_speed_kmh",
                    ]
                ].rename(
                    columns={
                        "sim_time_s": "Elapsed time (s)",
                        "collision_type": "Type",
                        "edge_id": "Road ID",
                        "lane": "Lane",
                        "collider_class": "Collider class",
                        "victim_class": "Victim class",
                        "collider_speed_kmh": "Collider speed (km/h)",
                        "victim_speed_kmh": "Victim speed (km/h)",
                    }
                ),
                width="stretch",
                hide_index=True,
            )
