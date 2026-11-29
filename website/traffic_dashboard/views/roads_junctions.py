"""Section 5: Roads & Junctions — SUMO edge/junction inspection, map highlighting, and topology."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from charts import build_road_detail_timeseries
from data_loader import NetworkData, RunDescriptor
from maps import build_corridor_deck, build_local_network_figure, render_legend_html
from metrics import format_sim_time


def _extract_map_selection(event: Any) -> tuple[str | None, str | None]:
    """Return (clicked_edge_id, clicked_junction_id) from PyDeck selection state."""
    if event is None:
        return None, None
    sel = getattr(event, "selection", None)
    if sel is None and isinstance(event, dict):
        sel = event.get("selection")
    if sel is None:
        return None, None
    objs = getattr(sel, "objects", None)
    if objs is None and isinstance(sel, dict):
        objs = sel.get("objects")
    if not objs:
        return None, None

    j_objs = objs.get("junctions")
    if j_objs and isinstance(j_objs, list) and isinstance(j_objs[0], dict):
        jid = j_objs[0].get("junction_id")
        if jid:
            return None, str(jid)

    r_objs = objs.get("road_segments")
    if r_objs and isinstance(r_objs, list) and isinstance(r_objs[0], dict):
        eid = r_objs[0].get("edge_id")
        if eid:
            return str(eid), None

    return None, None


def render_roads_junctions(
    network: NetworkData,
    run: RunDescriptor | None,
    edge_df: pd.DataFrame,
    events_df: pd.DataFrame,
    collisions_df: pd.DataFrame,
    selected_t: float | None,
    map_theme: str,
) -> None:
    st.subheader("Roads & Junctions")

    junction_ids = sorted(network.junctions.keys())
    if st.session_state.get("selected_edge_id") not in network.edges:
        st.session_state["selected_edge_id"] = network.edge_order[0]
    if st.session_state.get("selected_junction_id") not in network.junctions and junction_ids:
        st.session_state["selected_junction_id"] = junction_ids[0]
    if "rj_mode" not in st.session_state:
        st.session_state["rj_mode"] = "Road segment (SUMO Edge)"

    c_mode, c_pick, c_zoom = st.columns([1.0, 1.5, 0.9])
    mode = c_mode.radio(
        "Inspect element type",
        options=["Road segment (SUMO Edge)", "Junction (SUMO Node)"],
        horizontal=True,
        key="rj_mode",
    )

    if mode.startswith("Road"):
        sel_edge_id = c_pick.selectbox(
            "Select SUMO edge ID",
            options=network.edge_order,
            format_func=lambda eid: f"{eid} · {network.edges[eid].direction_short} (km {network.edges[eid].start_m/1000:.1f}–{network.edges[eid].end_m/1000:.1f})",
            key="selected_edge_id",
        )
        sel_junction_id = None
        edge = network.edges[sel_edge_id]
        connected_edges = {eid for eid in (edge.upstream_id, edge.downstream_id) if eid}
        focus_lon, focus_lat = edge.midpoint_geo if network.is_georeferenced else (None, None)
    else:
        sel_junction_id = c_pick.selectbox(
            "Select SUMO junction ID",
            options=junction_ids,
            format_func=lambda jid: f"{jid} ({network.junctions[jid].junction_type})",
            key="selected_junction_id",
        )
        sel_edge_id = None
        jinfo = network.junctions[sel_junction_id]
        connected_edges = set(jinfo.incoming_edges) | set(jinfo.outgoing_edges)
        focus_lon, focus_lat = (jinfo.lon, jinfo.lat) if network.is_georeferenced else (None, None)

    zoom_to_selection = c_zoom.checkbox("Zoom to selection", value=False, key="rj_zoom_sel")

    interval_df = (
        edge_df[edge_df["sim_time_s"] == selected_t]
        if (not edge_df.empty and selected_t is not None)
        else pd.DataFrame()
    )

    st.markdown(render_legend_html("mean_speed_kmh"), unsafe_allow_html=True)
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)

    map_col, info_col = st.columns([1.45, 1.0], gap="medium")

    with map_col:
        if network.is_georeferenced:
            deck = build_corridor_deck(
                network,
                interval_df if not interval_df.empty else None,
                metric_key="mean_speed_kmh",
                map_theme=map_theme,
                selected_edge_id=sel_edge_id,
                connected_edge_ids=connected_edges,
                selected_junction_id=sel_junction_id,
                show_junctions=True,
                selected_t=selected_t,
                focus_lon=focus_lon if zoom_to_selection else None,
                focus_lat=focus_lat if zoom_to_selection else None,
                focus_zoom=14.4 if zoom_to_selection else None,
            )
            event = st.pydeck_chart(
                deck,
                width="stretch",
                height=520,
                on_select="rerun",
                selection_mode="single-object",
                key="rj_pydeck",
            )
            clicked_edge, clicked_junc = _extract_map_selection(event)
            token = f"{clicked_edge}|{clicked_junc}"
            if (clicked_edge or clicked_junc) and token != st.session_state.get("_rj_last_click"):
                st.session_state["_rj_last_click"] = token
                if clicked_junc and clicked_junc in network.junctions:
                    st.session_state["rj_mode"] = "Junction (SUMO Node)"
                    st.session_state["selected_junction_id"] = clicked_junc
                    st.rerun()
                elif clicked_edge and clicked_edge in network.edges:
                    st.session_state["rj_mode"] = "Road segment (SUMO Edge)"
                    st.session_state["selected_edge_id"] = clicked_edge
                    st.rerun()
        else:
            st.plotly_chart(
                build_local_network_figure(network, interval_df if not interval_df.empty else None, selected_edge_id=sel_edge_id),
                width="stretch",
            )

        st.caption(
            "Highlighted in dark/gold outline: selected element. Highlighted in sky blue: directly connected roads. "
            "Click any road segment or junction marker on the map to inspect it."
        )

    with info_col:
        if sel_edge_id is not None:
            _render_edge_panel(network, sel_edge_id, run, edge_df, interval_df, events_df, collisions_df, selected_t)
        elif sel_junction_id is not None:
            _render_junction_panel(network, sel_junction_id, interval_df, selected_t)

    # Show time series below when inspecting an edge with data
    if sel_edge_id is not None and run is not None and not edge_df.empty and selected_t is not None:
        road_ts = edge_df[edge_df["segment_id"] == sel_edge_id].sort_values("sim_time_s")
        st.markdown(f"#### Speed History for `{sel_edge_id}`")
        st.plotly_chart(
            build_road_detail_timeseries(road_ts, sel_edge_id, "mean_speed_kmh", selected_t, run),
            width="stretch",
        )


def _render_edge_panel(
    network: NetworkData,
    edge_id: str,
    run: RunDescriptor | None,
    edge_df: pd.DataFrame,
    interval_df: pd.DataFrame,
    events_df: pd.DataFrame,
    collisions_df: pd.DataFrame,
    selected_t: float | None,
) -> None:
    edge = network.edges[edge_id]
    st.markdown(f"#### Road Segment `{edge.edge_id}`")
    st.caption(edge.direction_label)

    props = pd.DataFrame(
        [
            {"Property": "SUMO Edge ID", "Value": edge.edge_id},
            {"Property": "From → To junction", "Value": f"{edge.from_node} → {edge.to_node}"},
            {"Property": "Corridor span", "Value": f"km {edge.start_m / 1000:.2f} – km {edge.end_m / 1000:.2f}"},
            {"Property": "Length", "Value": f"{edge.length_m:.2f} m"},
            {"Property": "Lane count", "Value": str(edge.num_lanes)},
            {"Property": "Lane IDs", "Value": ", ".join(edge.lane_ids)},
            {"Property": "Legal speed limit", "Value": f"{edge.speed_limit_kmh:.0f} km/h"},
            {"Property": "Upstream connected road", "Value": edge.upstream_id or "Entry boundary (none)"},
            {"Property": "Downstream connected road", "Value": edge.downstream_id or "Exit boundary (none)"},
        ]
    )
    st.dataframe(
        props,
        width="stretch",
        hide_index=True,
        height=352,
        column_config={
            "Property": st.column_config.TextColumn(width="small"),
            "Value": st.column_config.TextColumn(width="medium"),
        },
    )

    if not interval_df.empty and selected_t is not None:
        r = interval_df[interval_df["segment_id"] == edge_id]
        if not r.empty:
            row = r.iloc[0]
            has_obs = bool(row["has_observation"])
            st.markdown(f"**Performance at t = {selected_t:.0f} s ({format_sim_time(selected_t)})**")
            m1, m2, m3 = st.columns(3)
            m1.metric("Mean speed", f"{row['mean_speed_kmh']:.1f} km/h" if has_obs else "No observation")
            m2.metric("Flow", f"{row['flow_veh_h']:.0f} veh/h")
            m3.metric("Occupancy", f"{row['occupancy_pct']:.1f}%")

    if run is not None and not edge_df.empty:
        meas = edge_df[
            (edge_df["segment_id"] == edge_id)
            & (edge_df["sim_time_s"] > run.warmup_s)
            & (edge_df["sim_time_s"] <= run.warmup_s + run.measurement_s)
        ]
        valid_spd = meas["mean_speed_kmh"].dropna()
        ev_cnt = int((events_df["segment_id"] == edge_id).sum()) if not events_df.empty else 0
        col_cnt = int((collisions_df["edge_id"] == edge_id).sum()) if not collisions_df.empty else 0
        st.caption(
            f"Measurement window (600–4,200 s): mean speed "
            f"**{valid_spd.mean():.1f} km/h** (min {valid_spd.min():.1f} km/h) · "
            f"{ev_cnt} recorded event(s) · {col_cnt} collision(s)."
            if len(valid_spd)
            else "No observed intervals in the measurement window."
        )


def _render_junction_panel(
    network: NetworkData,
    junction_id: str,
    interval_df: pd.DataFrame,
    selected_t: float | None,
) -> None:
    j = network.junctions[junction_id]
    st.markdown(f"#### Junction `{j.junction_id}`")

    coord_str = (
        f"{j.lat:.5f}° N, {j.lon:.5f}° E (UTM 36N: {j.x:.1f}, {j.y:.1f})"
        if j.lon is not None and j.lat is not None
        else f"X = {j.x:.1f} m, Y = {j.y:.1f} m"
    )
    props = pd.DataFrame(
        [
            {"Property": "SUMO Junction ID", "Value": j.junction_id},
            {"Property": "Junction type", "Value": j.junction_type},
            {"Property": "Coordinates", "Value": coord_str},
            {"Property": "Incoming roads", "Value": ", ".join(j.incoming_edges) or "None (corridor entry)"},
            {"Property": "Outgoing roads", "Value": ", ".join(j.outgoing_edges) or "None (corridor exit)"},
            {"Property": "Lane connections", "Value": str(len(j.connections))},
        ]
    )
    st.dataframe(props, width="stretch", hide_index=True, height=248)

    # Traffic-light info ONLY when the junction actually has a traffic light
    if j.has_traffic_light and j.tl_program:
        st.markdown("**Traffic Light Program**")
        st.dataframe(pd.DataFrame(j.tl_program), width="stretch", hide_index=True)
    elif j.has_traffic_light:
        st.info("This junction is signalized, but no `<tlLogic>` phase table was defined in `.net.xml`.")
    else:
        st.caption("No traffic light at this junction (unsignalized main-carriageway node).")

    # Connected roads & their current performance measures
    connected_ids = list(dict.fromkeys(j.incoming_edges + j.outgoing_edges))
    if connected_ids:
        st.markdown("**Connected Roads Performance**")
        rows = []
        for eid in connected_ids:
            role = "Incoming" if eid in j.incoming_edges else "Outgoing"
            e = network.edges[eid]
            speed_str = flow_str = occ_str = "No observation"
            if not interval_df.empty:
                m = interval_df[interval_df["segment_id"] == eid]
                if not m.empty:
                    r = m.iloc[0]
                    speed_str = f"{r['mean_speed_kmh']:.1f} km/h" if bool(r["has_observation"]) else "No observation"
                    flow_str = f"{r['flow_veh_h']:.0f} veh/h"
                    occ_str = f"{r['occupancy_pct']:.1f}%"
            rows.append(
                {
                    "Role": role,
                    "Road ID": eid,
                    "Length (m)": round(e.length_m, 1),
                    "Speed": speed_str,
                    "Flow": flow_str,
                    "Occupancy": occ_str,
                }
            )
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    if j.connections:
        with st.expander(f"Lane-to-lane connections ({len(j.connections)})", expanded=False):
            st.dataframe(
                pd.DataFrame(j.connections).rename(
                    columns={
                        "from_edge": "From road",
                        "to_edge": "To road",
                        "from_lane": "From lane",
                        "to_lane": "To lane",
                        "dir": "Movement",
                        "state": "Priority state",
                    }
                ),
                width="stretch",
                hide_index=True,
            )
