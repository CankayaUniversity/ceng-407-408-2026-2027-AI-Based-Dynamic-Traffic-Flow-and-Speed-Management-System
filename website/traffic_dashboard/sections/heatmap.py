"""3. Traffic Heatmap — metric map with legend; map click or ID search opens the same segment details."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

import data_loading as dl
import labels
import map_layers as ml
import metrics as mt
import ui_common as ui

RESOLUTIONS = {"segment": "500 m segments (segment_metrics.csv)", "cell": "100 m cells (cell_metrics.csv, speed only)"}


def _on_map_select() -> None:
    sel = st.session_state.get("chart_heatmap_map")
    objs = (sel or {}).get("selection", {}).get("objects", {}) if sel else {}
    for layer in ("heatmap_roads", "cells"):
        if objs.get(layer):
            obj = objs[layer][0]
            st.session_state.selected_segment = obj.get("segment_id") or obj.get("id")
            return


def render() -> None:
    ctx = ui.context()
    ss = st.session_state
    ui.header("Traffic Heatmap", ctx)
    st.markdown(f"**Selected interval:** {ui.interval_label(ctx)} ({ui.phase_name(ctx, ctx.t)})")

    c1, c2 = st.columns([2, 2])
    with c1:
        metric = st.selectbox("Metric", list(labels.SEGMENT_METRICS), key="heatmap_metric", persist_state="session",
                              format_func=lambda m: f"{labels.SEGMENT_METRICS[m][0]} ({labels.SEGMENT_METRICS[m][1]})")
    with c2:
        cells_ok = dl.run_files(ctx.run_key)["cell_metrics.csv"] and dl.run_files(ctx.run_key)["cells.json"]
        res = st.segmented_control("Resolution", list(RESOLUTIONS), format_func=RESOLUTIONS.get, key="heatmap_res",
                                   default="segment", required=True, persist_state="session",
                                   disabled=not cells_ok or metric != "mean_speed_kmh",
                                   help="100 m cells exist for mean speed and density; this map shows cell speed.")
    if metric != "mean_speed_kmh":
        res = "segment"

    seg_ids = ctx.segments["segment_id"].tolist()
    ss.setdefault("selected_segment", seg_ids[0])
    scale = ml.color_scale(metric, ctx.seg[metric], ctx.cfg.speed_limit_kmh)
    layers = []
    if res == "cell":
        cells = dl.load_cells(ctx.run_key)
        cm = dl.load_cell_metrics(ctx.run_key)
        cpaths = _cell_paths(ctx, cells)
        layers.append(ml.cell_layer(cpaths, cm[cm["sim_time_s"] == ctx.t], scale))
        hl = ml.road_layer(ctx.paths[ctx.paths["id"] == ss.selected_segment], None, None, layer_id="hl", pickable=False)
        hl.get_color, hl.get_width, hl.opacity = list(ml.HIGHLIGHT_RGB) + [90], 40, 0.5
        layers.insert(0, hl)
    else:
        layers.append(ml.road_layer(ctx.paths, ctx.seg_now, scale, layer_id="heatmap_roads",
                                    highlight={ss.selected_segment}))
    st.pydeck_chart(ml.deck(layers, ml.fit_view(ctx.net, ctx.geo), ctx.geo, ctx.dark, height=520), height=520,
                    key="chart_heatmap_map", on_select=_on_map_select, selection_mode="single-object")
    ui.legend(scale)
    st.caption("Click a road to open its details below, or pick an ID from the list. The selected segment is drawn in magenta.")

    st.selectbox("Road (SUMO edge ID) — type to search", seg_ids, key="selected_segment",
                 format_func=lambda s: f"{s} · {labels.DIRECTION_SHORT[s.split('_')[0]]} · "
                                       f"km {ctx.segments.set_index('segment_id').at[s, 'bas_m'] / 1000:.1f}")
    details(ctx, ss.selected_segment, key_prefix="heatmap")


@st.cache_resource(show_spinner=False, max_entries=4)
def _cell_paths_cached(run_key: str, net_path: str, seg_path: str, mode: str, note: str, origin: tuple):
    from geo import Georef
    return ml.cell_paths(dl.load_network(net_path), dl.load_segments(seg_path), dl.load_cells(run_key),
                         Georef(mode, note, origin))


def _cell_paths(ctx: ui.Ctx, cells):
    from paths import network_files
    net_path, seg_path = network_files(ctx.cfg.network_settings)
    return _cell_paths_cached(ctx.run_key, str(net_path), str(seg_path), ctx.geo.mode, ctx.geo.note, ctx.geo.origin)


def details(ctx: ui.Ctx, segment_id: str, key_prefix: str) -> None:
    """Road details shared by the heatmap and Roads & Junctions sections."""
    info = ctx.segments.set_index("segment_id").loc[segment_id]
    edge = ctx.net.edges.set_index("id").loc[segment_id]
    obs = mt.observation_summary(ctx.seg, segment_id)
    st.subheader(f"Road {segment_id}", anchor=False)
    a, b, c, d, e = st.columns(5)
    a.metric("Direction", labels.DIRECTION_SHORT[info["yon"]], help=labels.DIRECTION[info["yon"]], border=True)
    b.metric("Lanes", f"{int(edge['lanes'])}", border=True)
    c.metric("Speed limit", f"{edge['speed_ms'] * 3.6:.0f} km/h", help="Lane speed in the .net.xml (m/s × 3.6).", border=True)
    d.metric("Length", f"{info['uzunluk_m']:,.0f} m", help=f"Segment table length; SUMO lane length is {edge['length_m']:,.1f} m "
             f"(slightly shorter because of the junction area).", border=True)
    e.metric("Observations", f"{obs['with_speed']:,} / {obs['intervals']:,}",
             help=f"Intervals with a speed value / all intervals. {obs['no_observation']:,} intervals had no vehicle "
                  f"(No observation).", border=True)
    def neighbour(v, missing: str) -> str:
        return v if isinstance(v, str) and v else missing

    st.caption(f"{labels.DIRECTION[info['yon']]} · position km {info['bas_m'] / 1000:.2f}–{info['son_m'] / 1000:.2f} · "
               f"upstream: {neighbour(info['yukari_akis'], 'none (network entry)')} · "
               f"downstream: {neighbour(info['asagi_akis'], 'none (network exit)')}")

    s = ctx.seg[ctx.seg["segment_id"] == segment_id].sort_values("sim_time_s")
    cur = s[s["sim_time_s"] == ctx.t]
    if not cur.empty:
        r = cur.iloc[0]
        st.markdown(
            f"**Selected interval ({ui.interval_label(ctx)}):** mean speed "
            f"**{'No observation' if r['mean_speed_kmh'] != r['mean_speed_kmh'] else f'{r.mean_speed_kmh:.2f} km/h'}** · "
            f"flow {r['flow_veh_h']:,.1f} veh/h · density {r['density_veh_km_lane']:.2f} veh/km/lane · "
            f"occupancy {r['occupancy_pct']:.2f} %")
    metric = st.selectbox("Chart metric", list(labels.SEGMENT_METRICS), key=f"{key_prefix}_detail_metric",
                          format_func=lambda m: f"{labels.SEGMENT_METRICS[m][0]} ({labels.SEGMENT_METRICS[m][1]})",
                          persist_state="session")
    name, unit = labels.SEGMENT_METRICS[metric]
    fig = go.Figure(go.Scatter(x=s["sim_time_s"], y=s[metric], mode="lines", name=f"{name} ({unit})",
                               line=dict(color="#0072b2"), connectgaps=False,
                               hovertemplate=f"%{{x:,.0f}} s: %{{y:.2f}} {unit}<extra>{segment_id}</extra>"))
    ui.mark_phases(fig, ctx)
    ui.mark_time(fig, ctx.t)
    ui.style_fig(fig, height=320, y_title=f"{name} ({unit})")
    fig.update_layout(hovermode="closest", title=dict(text=f"{segment_id} — {name} ({unit}), entire run", font_size=13))
    st.plotly_chart(fig, key=f"{key_prefix}_detail_chart")
    if metric == "mean_speed_kmh":
        ui.no_obs_note()

    out = s[["sim_time_s", "segment_id", "yon", "mean_speed_kmh", "flow_veh_h", "density_veh_km_lane", "occupancy_pct"]].copy()
    out.insert(0, "interval_start_s", out["sim_time_s"] - ctx.dt)
    out = out.rename(columns={"sim_time_s": "interval_end_s", "yon": "direction"})
    out["direction"] = out["direction"].map(labels.DIRECTION_SHORT)
    out["observation"] = out["mean_speed_kmh"].isna().map({True: "No observation", False: "measured"})
    out.insert(0, "run", ctx.run_key)
    st.download_button("Download CSV (this road, entire run)", ui.to_csv(out),
                       file_name=f"{ctx.run_key.replace('/', '_')}_{segment_id}.csv", mime="text/csv",
                       icon=":material/download:", key=f"{key_prefix}_csv")
    st.caption("CSV columns: interval_start_s, interval_end_s (elapsed simulation s), mean_speed_kmh (empty = No observation), "
               "flow_veh_h, density_veh_km_lane, occupancy_pct. Values are copied unchanged from segment_metrics.csv.")
