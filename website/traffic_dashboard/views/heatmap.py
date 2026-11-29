"""Section 3: Traffic Heatmap — selectable metric map, click/search road details, and CSV export."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from charts import build_road_detail_timeseries
from config import HEATMAP_METRICS
from data_loader import NetworkData, RunDescriptor
from maps import build_corridor_deck, build_local_network_figure, render_legend_html
from metrics import format_sim_time


def _extract_clicked_edge(selection_state: Any) -> str | None:
    """Safely read clicked edge_id from Streamlit's st.pydeck_chart selection state."""
    if selection_state is None:
        return None
    sel = getattr(selection_state, "selection", None)
    if sel is None and isinstance(selection_state, dict):
        sel = selection_state.get("selection")
    if sel is None:
        return None
    objects = getattr(sel, "objects", None)
    if objects is None and isinstance(sel, dict):
        objects = sel.get("objects")
    if not objects:
        return None
    road_objs = objects.get("road_segments")
    if road_objs and isinstance(road_objs, list):
        first = road_objs[0]
        if isinstance(first, dict) and first.get("edge_id"):
            return str(first["edge_id"])
    return None


def _road_props_strip(lanes: int, speed_limit_kmh: float, length_m: float) -> str:
    chips = [
        ("Lanes", f"{lanes}"),
        ("Speed limit", f"{speed_limit_kmh:.0f} km/h"),
        ("Length", f"{length_m:.1f} m"),
    ]
    inner = "".join(
        '<div style="flex:1;min-width:92px;border:1px solid #e2e8f0;border-radius:9px;background:#ffffff;padding:8px 10px;">'
        f'<div style="font-size:11px;font-weight:600;color:#64748b;">{lbl}</div>'
        f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:15px;font-weight:800;color:#0f172a;margin-top:2px;white-space:nowrap;">{val}</div>'
        "</div>"
        for lbl, val in chips
    )
    return f'<div style="display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 10px 0;">{inner}</div>'


def render_heatmap(
    network: NetworkData,
    run: RunDescriptor | None,
    edge_df: pd.DataFrame,
    cell_df: pd.DataFrame,
    cell_geoms: list[dict[str, Any]],
    selected_t: float | None,
    map_theme: str,
) -> None:
    st.subheader("Traffic Heatmap")

    if run is None or edge_df.empty or selected_t is None:
        st.warning(
            "No road-segment metric observations are available for this run "
            "(missing `edgedata.xml` and `segment_metrics.csv`). Rendering road geometry only."
        )
        if network.is_georeferenced:
            st.pydeck_chart(build_corridor_deck(network, None, map_theme=map_theme), width="stretch", height=460)
        else:
            st.plotly_chart(build_local_network_figure(network, None), width="stretch")
        return

    available_metric_keys = [
        k for k in HEATMAP_METRICS if k in edge_df.columns and edge_df[k].notna().any()
    ]
    if not available_metric_keys:
        available_metric_keys = ["mean_speed_kmh"]

    if st.session_state.get("heatmap_metric") not in available_metric_keys:
        st.session_state["heatmap_metric"] = available_metric_keys[0]
    if st.session_state.get("selected_edge_id") not in network.edges:
        st.session_state["selected_edge_id"] = network.edge_order[0]

    c_metric, c_res, c_road = st.columns([1.25, 0.95, 1.5])

    metric_key = c_metric.selectbox(
        "Heatmap metric",
        options=available_metric_keys,
        format_func=lambda k: f"{HEATMAP_METRICS[k]['label']} ({HEATMAP_METRICS[k]['unit']})",
        key="heatmap_metric",
    )
    spec = HEATMAP_METRICS[metric_key]

    can_use_cells = bool(spec.get("supports_cells")) and not cell_df.empty and bool(cell_geoms)
    res_choice = c_res.radio(
        "Spatial resolution",
        options=["500 m segments", "100 m cells"] if can_use_cells else ["500 m segments"],
        horizontal=True,
        key="heatmap_resolution",
    )
    use_cells = res_choice == "100 m cells" and can_use_cells

    def _edge_option_label(eid: str) -> str:
        e = network.edges[eid]
        return f"{eid} · {e.direction_short} (km {e.start_m / 1000:.1f}–{e.end_m / 1000:.1f})"

    selected_edge_id = c_road.selectbox(
        "Search or select road segment ID (or click on map)",
        options=network.edge_order,
        format_func=_edge_option_label,
        key="selected_edge_id",
    )

    st.caption(spec["description"])
    st.markdown(render_legend_html(metric_key), unsafe_allow_html=True)
    st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)

    interval_df = edge_df[edge_df["sim_time_s"] == selected_t]
    cell_interval_df = cell_df[cell_df["sim_time_s"] == selected_t] if use_cells else None

    map_col, detail_col = st.columns([1.4, 1.0], gap="medium")

    with map_col:
        if network.is_georeferenced:
            deck = build_corridor_deck(
                network,
                interval_df,
                metric_key=metric_key,
                map_theme=map_theme,
                selected_edge_id=selected_edge_id,
                cell_geoms=cell_geoms if use_cells else None,
                cell_interval_df=cell_interval_df,
                use_cells=use_cells,
                selected_t=selected_t,
            )
            event = st.pydeck_chart(
                deck,
                width="stretch",
                height=500,
                on_select="rerun",
                selection_mode="single-object",
                key="heatmap_pydeck",
            )
            clicked = _extract_clicked_edge(event)
            if clicked and clicked in network.edges and clicked != st.session_state.get("_heatmap_last_click"):
                st.session_state["_heatmap_last_click"] = clicked
                if clicked != selected_edge_id:
                    st.session_state["selected_edge_id"] = clicked
                    st.rerun()
        else:
            st.plotly_chart(
                build_local_network_figure(network, interval_df, metric_key, selected_edge_id=selected_edge_id),
                width="stretch",
            )

        st.caption(
            f"Tip: Click any road segment on the map or search by SUMO edge ID above. "
            f"Showing elapsed interval {selected_t - run.road_agg_period_s:.0f}–{selected_t:.0f} s ({format_sim_time(selected_t)})."
        )

    with detail_col:
        edge = network.edges[selected_edge_id]
        road_ts = edge_df[edge_df["segment_id"] == selected_edge_id].sort_values("sim_time_s")
        row_at_t = road_ts[road_ts["sim_time_s"] == selected_t]

        st.markdown(f"#### Road Details · `{edge.edge_id}`")
        st.caption(f"{edge.direction_label} · km {edge.start_m / 1000:.2f}–{edge.end_m / 1000:.2f}")

        st.markdown(_road_props_strip(edge.num_lanes, edge.speed_limit_kmh, edge.length_m), unsafe_allow_html=True)

        obs_total = int(road_ts["has_observation"].sum())
        all_total = int(len(road_ts))
        st.markdown(
            f"**Observations at t = {selected_t:.0f} s** "
            f"(coverage: {obs_total}/{all_total} intervals observed)"
        )

        if not row_at_t.empty:
            r = row_at_t.iloc[0]
            has_obs = bool(r["has_observation"])
            obs_table = pd.DataFrame(
                [
                    {
                        "Metric": "Mean speed",
                        "Value": f"{r['mean_speed_kmh']:.2f} km/h" if has_obs and pd.notna(r["mean_speed_kmh"]) else "No observation",
                    },
                    {"Metric": "Flow", "Value": f"{r['flow_veh_h']:.1f} veh/h"},
                    {"Metric": "Lane density", "Value": f"{r['density_veh_km_lane']:.2f} veh/km/ln"},
                    {"Metric": "Occupancy", "Value": f"{r['occupancy_pct']:.2f}%"},
                    {
                        "Metric": "Time loss",
                        "Value": f"{r['time_loss_s']:.2f} s" if pd.notna(r["time_loss_s"]) else "Unavailable",
                    },
                    {
                        "Metric": "Waiting time",
                        "Value": f"{r['waiting_time_s']:.2f} s" if pd.notna(r["waiting_time_s"]) else "Unavailable",
                    },
                    {
                        "Metric": "Active vehicles",
                        "Value": f"{r['active_vehicles']:.2f}" if pd.notna(r["active_vehicles"]) else "Unavailable",
                    },
                ]
            )
            st.dataframe(
                obs_table,
                width="stretch",
                hide_index=True,
                height=282,
                column_config={
                    "Metric": st.column_config.TextColumn(width="small"),
                    "Value": st.column_config.TextColumn(width="medium"),
                },
            )
        else:
            st.info("No interval record found at this timestamp for the selected road.")

        export_cols = [
            "begin_s",
            "sim_time_s",
            "segment_id",
            "direction_short",
            "start_km",
            "has_observation",
            "mean_speed_kmh",
            "flow_veh_h",
            "density_veh_km_lane",
            "occupancy_pct",
            "time_loss_s",
            "waiting_time_s",
            "active_vehicles",
            "departed",
            "arrived",
            "entered",
            "left",
        ]
        export_df = road_ts[[c for c in export_cols if c in road_ts.columns]].rename(
            columns={
                "begin_s": "interval_begin_s",
                "sim_time_s": "elapsed_time_s",
                "segment_id": "road_id",
                "direction_short": "direction",
                "active_vehicles": "active_vehicles_mean",
            }
        )
        csv_bytes = export_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"Download {edge.edge_id} CSV",
            data=csv_bytes,
            file_name=f"{run.scenario_code.replace('/', '_')}_s{run.seed}_{edge.edge_id}_metrics.csv",
            mime="text/csv",
            width="stretch",
            key="heatmap_road_csv_dl",
        )

    st.markdown(f"#### Time Series for Road `{edge.edge_id}` ({spec['label']})")
    fig = build_road_detail_timeseries(road_ts, edge.edge_id, metric_key, selected_t, run)
    st.plotly_chart(fig, width="stretch")
