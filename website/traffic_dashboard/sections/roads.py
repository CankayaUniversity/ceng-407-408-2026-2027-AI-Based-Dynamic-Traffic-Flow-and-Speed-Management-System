"""5. Roads & Junctions — select a SUMO edge or junction, highlight it, list connected roads and their metrics."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import labels
import map_layers as ml
import ui_common as ui
from sections.heatmap import details


def _on_map_select() -> None:
    sel = st.session_state.get("chart_roads_map")
    objs = (sel or {}).get("selection", {}).get("objects", {}) if sel else {}
    if objs.get("roads_roads"):
        st.session_state.roads_kind = "edge"
        st.session_state.roads_edge = objs["roads_roads"][0].get("id")
    elif objs.get("junctions"):
        st.session_state.roads_kind = "junction"
        st.session_state.roads_junction = objs["junctions"][0].get("id")


def _metrics_for(ctx: ui.Ctx, edge_ids: list[str]) -> pd.DataFrame:
    now = ctx.seg_now.set_index("segment_id")
    e = ctx.net.edges.set_index("id")
    segments = ctx.paths.set_index("id")["segment_id"]
    rows = []
    for eid in edge_ids:
        sid = segments.get(eid)
        r = now.loc[sid] if sid in now.index else None
        rows.append({
            "Road (edge ID)": eid,
            "Segment": sid,
            "Direction": labels.DIRECTION_SHORT.get(sid.split("_")[0], "") if sid else "",
            "From → to junction": f"{e.at[eid, 'from']} → {e.at[eid, 'to']}",
            "Lanes": int(e.at[eid, "lanes"]),
            "Mean speed (km/h)": None if r is None else r["mean_speed_kmh"],
            "Flow (veh/h)": None if r is None else r["flow_veh_h"],
            "Density (veh/km/lane)": None if r is None else r["density_veh_km_lane"],
        })
    return pd.DataFrame(rows)


def render() -> None:
    ctx = ui.context()
    ss = st.session_state
    ui.header("Roads & Junctions", ctx)

    segments = ctx.paths.set_index("id")["segment_id"].to_dict()
    edge_ids = sorted(segments, key=lambda eid: not segments[eid])
    junction_ids = ctx.net.junctions["id"].tolist()
    ss.setdefault("roads_kind", "edge")
    if ss.get("roads_edge") not in edge_ids:
        ss.roads_edge = edge_ids[0]
    if ss.get("roads_junction") not in junction_ids:
        ss.roads_junction = junction_ids[0]

    c1, c2 = st.columns([1, 3], vertical_alignment="bottom")
    with c1:
        st.segmented_control("Select by", ["edge", "junction"], key="roads_kind", required=True,
                             format_func=lambda k: "SUMO edge" if k == "edge" else "Junction")
    with c2:
        if ss.roads_kind == "edge":
            st.selectbox("SUMO edge ID — type to search", edge_ids, key="roads_edge",
                         format_func=lambda s: f"{s} · {segments[s] or 'Connecting road'}")
        else:
            jt = ctx.net.junctions.set_index("id")["type"]
            st.selectbox("Junction ID — type to search", junction_ids, key="roads_junction",
                         format_func=lambda j: f"{j} · {jt[j]}")

    edges = ctx.net.edges.set_index("id")
    if ss.roads_kind == "edge":
        eid = ss.roads_edge
        highlight = {eid}
        upstream = sorted(set(ctx.net.connections.loc[ctx.net.connections["to"] == eid, "from"]))
        downstream = sorted(set(ctx.net.connections.loc[ctx.net.connections["from"] == eid, "to"]))
        connected = upstream + downstream
        jsel = None
    else:
        jsel = ss.roads_junction
        incoming = edges.index[edges["to"] == jsel].tolist()
        outgoing = edges.index[edges["from"] == jsel].tolist()
        connected = incoming + outgoing
        highlight = set(connected)

    scale = ml.color_scale("mean_speed_kmh", ctx.seg["mean_speed_kmh"], ctx.cfg.speed_limit_kmh)
    layers = [ml.road_layer(ctx.paths, ctx.seg_now, scale, layer_id="roads_roads", highlight=highlight),
              ml.junction_layer(ctx.net, ctx.geo, highlight=jsel)]
    st.pydeck_chart(ml.deck(layers, ml.fit_view(ctx.net, ctx.geo), ctx.geo, ctx.dark, height=460), height=460,
                    key="chart_roads_map", on_select=_on_map_select, selection_mode="single-object")
    ui.legend(scale)
    st.caption("Magenta = selected road or the roads attached to the selected junction. Dots are junctions. "
               "Click a road or a junction to select it.")

    if ctx.net.tl_count == 0:
        st.caption("Traffic lights: this network has no traffic-light programs (no <tlLogic> in the .net.xml), "
                   "so no signal information is shown.")

    if ss.roads_kind == "junction":
        j = ctx.net.junctions.set_index("id").loc[jsel]
        st.subheader(f"Junction {jsel}", anchor=False)
        a, b, c = st.columns(3)
        kind = {"priority": "Priority node (no traffic light)", "dead_end": "Network boundary (dead end)",
                "traffic_light": "Traffic light"}.get(j["type"], j["type"])
        a.metric("Type", kind, border=True)
        b.metric("Incoming lanes", f"{len(j['inc_lanes'])}", border=True)
        c.metric("Connected roads", f"{len(connected)}", border=True)
        st.markdown(f"**Connected roads — selected interval ({ui.interval_label(ctx)})**")
        if connected:
            st.dataframe(_metrics_for(ctx, connected), hide_index=True, placeholder="No observation",
                         column_config={k: st.column_config.NumberColumn(format="%.1f") for k in
                                        ("Mean speed (km/h)", "Flow (veh/h)", "Density (veh/km/lane)")})
        else:
            st.caption("No roads are attached to this junction.")
        if j["type"] == "dead_end":
            st.caption("Dead-end junctions are where the corridor starts or ends; vehicles are inserted or removed here.")
        return

    st.markdown(f"**Connected roads — selected interval ({ui.interval_label(ctx)})**")
    if connected:
        t = _metrics_for(ctx, connected)
        t.insert(1, "Relation", ["upstream (feeds this road)"] * len(upstream) + ["downstream (fed by this road)"] * len(downstream))
        st.dataframe(t, hide_index=True, placeholder="No observation",
                     column_config={k: st.column_config.NumberColumn(format="%.1f") for k in
                                    ("Mean speed (km/h)", "Flow (veh/h)", "Density (veh/km/lane)")})
    else:
        st.caption("No connected roads.")
    st.caption("Connections come from <connection> elements in the .net.xml (internal junction lanes excluded). "
               "The two directions are separate carriageways and are not connected to each other.")
    if segments[eid]:
        details(ctx, segments[eid], key_prefix="roads")
    else:
        st.caption("This connecting road has no main-road segment measurement.")
