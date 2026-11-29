"""Section 1: Overview — KPIs, corridor map, bottleneck ranking, and run-wide time series."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from charts import build_overview_timeseries_chart
from data_loader import NetworkData, RunDescriptor
from maps import build_corridor_deck, build_local_network_figure, render_legend_html
from metrics import (
    compute_bottleneck_table,
    compute_interval_kpis,
    compute_network_timeseries,
    format_sim_time,
)

RANK_METRIC_OPTIONS = {
    "Lowest mean speed (km/h)": "mean_speed_kmh",
    "Highest time loss (s)": "time_loss_s",
    "Highest occupancy (%)": "occupancy_pct",
    "Highest lane density (veh/km/lane)": "density_veh_km_lane",
}


def _kpi_card(title: str, value: str, scope_label: str, subtitle: str) -> str:
    badge_bg = "#e6f1f8" if scope_label == "Selected interval" else "#f1f5f9"
    badge_fg = "#005a8c" if scope_label == "Selected interval" else "#334155"
    return (
        '<div style="border:1px solid #e2e8f0;border-radius:12px;background:#ffffff;padding:12px 13px;'
        'border-top:3px solid #0072b2;min-width:0;box-sizing:border-box;height:100%;">'
        f'<div style="margin-bottom:5px;"><span style="display:inline-block;font-size:10px;font-weight:700;'
        f'padding:2px 8px;border-radius:999px;background:{badge_bg};color:{badge_fg};white-space:nowrap;">'
        f"{scope_label}</span></div>"
        f'<div style="font-size:12px;font-weight:700;color:#475569;line-height:1.25;">{title}</div>'
        f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:20px;font-weight:800;color:#0f172a;'
        f'line-height:1.2;margin-top:4px;white-space:nowrap;">{value}</div>'
        f'<div style="font-size:11px;color:#64748b;margin-top:5px;line-height:1.35;">{subtitle}</div>'
        "</div>"
    )


def _mini_stat_strip(items: list[tuple[str, str]]) -> str:
    cells = "".join(
        '<div style="flex:1;min-width:170px;border:1px solid #e2e8f0;border-radius:10px;background:#ffffff;padding:9px 12px;">'
        f'<div style="font-size:11px;font-weight:600;color:#475569;">{lbl}</div>'
        f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:18px;font-weight:800;color:#0f172a;margin-top:2px;">{val}</div>'
        "</div>"
        for lbl, val in items
    )
    return f'<div style="display:flex;flex-wrap:wrap;gap:10px;margin:10px 0 6px 0;">{cells}</div>'


def render_overview(
    network: NetworkData,
    run: RunDescriptor | None,
    edge_df: pd.DataFrame,
    stats: dict[str, Any],
    events_df: pd.DataFrame,
    collisions_df: pd.DataFrame,
    selected_t: float | None,
    map_theme: str,
) -> None:
    st.subheader("Overview")

    if run is None or edge_df.empty or selected_t is None:
        st.warning(
            "No recorded traffic measurements were found for the selected run "
            "(missing `edgedata.xml` and `segment_metrics.csv`). "
            "Rendering the road network geometry only. See the README for recording outputs with `./run.sh`."
        )
        if network.is_georeferenced:
            deck = build_corridor_deck(network, None, map_theme=map_theme)
            st.pydeck_chart(deck, width="stretch", height=460)
        else:
            st.plotly_chart(build_local_network_figure(network, None), width="stretch")
        return

    kpis = compute_interval_kpis(edge_df, selected_t, run, stats)

    st.caption(
        f"**Run:** `{run.run_key}` · **Scenario:** {run.scenario_title} · **Controller:** {run.controller_label} · "
        f"**Interval:** {kpis['begin_s']:.0f}–{kpis['end_s']:.0f} s ({format_sim_time(kpis['end_s'])}, {kpis['phase']}) · "
        f"**Recorded duration:** {kpis['entire_duration_s']:.0f} s ({format_sim_time(kpis['entire_duration_s'])})"
    )

    # Responsive 5-card CSS grid so KPI cards never collide or mid-wrap numbers
    entered_val = f"{kpis['interval_entered']:,}" if kpis["interval_entered"] is not None else "N/A"
    planned_str = f"{kpis['planned_demand']:,}" if kpis["planned_demand"] is not None else "—"
    inserted_str = f"{kpis['entire_inserted']:,}" if kpis["entire_inserted"] is not None else "—"

    active_val = f"{kpis['interval_active']:,.0f}" if kpis["interval_active"] is not None else "N/A"
    spd_val = (
        f"{kpis['interval_mean_speed_kmh']:.1f} km/h"
        if kpis["interval_mean_speed_kmh"] is not None
        else "No observation"
    )
    entire_spd_str = (
        f"{kpis['entire_mean_speed_kmh']:.1f} km/h" if kpis["entire_mean_speed_kmh"] is not None else "—"
    )

    arrived_val = f"{kpis['entire_arrived']:,}" if kpis["entire_arrived"] is not None else "N/A"
    int_arr = f"{kpis['interval_arrived']:,}" if kpis["interval_arrived"] is not None else "—"
    waiting_end = kpis["entire_waiting_end"] if kpis["entire_waiting_end"] is not None else 0

    tt_val = f"{kpis['entire_mean_tt_s']:.1f} s" if kpis["entire_mean_tt_s"] is not None else "N/A"
    tl_str = f"{kpis['entire_time_loss_s']:.1f} s" if kpis["entire_time_loss_s"] is not None else "—"
    dd_str = f"{kpis['entire_depart_delay_s']:.1f} s" if kpis["entire_depart_delay_s"] is not None else "—"

    cards_html = (
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;">'
        + _kpi_card(
            "Vehicles entered",
            entered_val,
            "Selected interval",
            f"Entire run: {inserted_str} inserted · {planned_str} planned demand",
        )
        + _kpi_card(
            "Active vehicles",
            active_val,
            "Selected interval",
            f"Mean on network ({kpis['interval_observed_segments']}/{kpis['interval_total_segments']} roads observed)",
        )
        + _kpi_card(
            "Mean network speed",
            spd_val,
            "Selected interval",
            f"Entire run trip mean: {entire_spd_str} · Limit: 82 km/h",
        )
        + _kpi_card(
            "Completed trips",
            arrived_val,
            "Entire run",
            f"Interval arrived: {int_arr} · Waiting at end: {waiting_end}",
        )
        + _kpi_card(
            "Mean travel time",
            tt_val,
            "Entire run",
            f"Time loss: {tl_str} · Insertion delay: {dd_str}",
        )
        + "</div>"
    )
    st.markdown(cards_html, unsafe_allow_html=True)

    if kpis["window_congestion_events"] is not None:
        st.markdown(
            _mini_stat_strip(
                [
                    ("Congestion events (600–4,200 s)", f"{int(kpis['window_congestion_events'])}"),
                    ("Backward stop-and-go waves", f"{int(kpis['window_backward_waves'] or 0)}"),
                    ("Collisions (entire run)", f"{int(kpis['entire_collisions'] or 0)}"),
                    ("Emergency braking events", f"{int(kpis['entire_emergency_braking'] or 0):,}"),
                ]
            ),
            unsafe_allow_html=True,
        )

    # Main 2-column area: large road map (left) + bottleneck table (right)
    map_col, bn_col = st.columns([1.45, 1.0], gap="medium")

    interval_df = edge_df[edge_df["sim_time_s"] == selected_t]
    unobserved_count = int((~interval_df["has_observation"]).sum()) if not interval_df.empty else 0

    with map_col:
        st.markdown("#### Corridor Speed Map")
        st.markdown(render_legend_html("mean_speed_kmh"), unsafe_allow_html=True)
        st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
        if network.is_georeferenced:
            deck = build_corridor_deck(
                network,
                interval_df,
                metric_key="mean_speed_kmh",
                map_theme=map_theme,
                events_df=events_df,
                collisions_df=collisions_df,
                selected_t=selected_t,
            )
            st.pydeck_chart(deck, width="stretch", height=450, key="overview_map")
        else:
            st.plotly_chart(build_local_network_figure(network, interval_df, "mean_speed_kmh"), width="stretch")

        if unobserved_count > 0:
            st.caption(
                f"{unobserved_count} of {len(network.edges)} road segments had no vehicle observation "
                f"in interval {kpis['begin_s']:.0f}–{selected_t:.0f} s (shown in gray)."
            )

    with bn_col:
        st.markdown("#### Bottleneck Ranking")
        rank_label = st.selectbox(
            "Rank bottlenecks by",
            options=list(RANK_METRIC_OPTIONS.keys()),
            index=0,
            key="overview_bn_metric",
        )
        rank_key = RANK_METRIC_OPTIONS[rank_label]
        st.caption(f"Ranking metric: **{rank_label}** (interval {kpis['begin_s']:.0f}–{selected_t:.0f} s).")

        bn_df = compute_bottleneck_table(edge_df, selected_t, network, rank_metric=rank_key, top_n=12)
        if bn_df.empty:
            st.info("No road segments had observed vehicles in this interval.")
        else:
            compact_bn = bn_df.rename(
                columns={
                    "Direction": "Dir",
                    "Mean speed (km/h)": "Speed (km/h)",
                    "Occupancy (%)": "Occ (%)",
                    "Lane density (veh/km/ln)": "Density",
                    "Time loss (s)": "Time loss (s)",
                }
            )[["Rank", "Road ID", "Dir", "Location", "Speed (km/h)", "Occ (%)", "Time loss (s)"]]
            st.dataframe(
                compact_bn,
                width="stretch",
                hide_index=True,
                height=390,
            )
            if unobserved_count > 0:
                st.caption(
                    f"Excluded {unobserved_count} unobserved segment(s) (`No observation`); "
                    "unobserved roads are never ranked as 0 km/h."
                )

    st.markdown("#### Run-Wide Traffic Time Series")
    net_ts = compute_network_timeseries(edge_df)
    fig = build_overview_timeseries_chart(net_ts, selected_t, run, events_df=events_df)
    st.plotly_chart(fig, width="stretch")
