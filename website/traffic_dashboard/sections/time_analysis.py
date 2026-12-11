"""4. Time Analysis — time–space diagrams and per-direction time series over the run's real time span.

Titled "24-Hour Analysis" only if the data covers a full day (it does not for these runs: ~1.3 h).
No peak-hour comparison is made: the runs have a constant demand rate, so there are no peaks to compare.
"""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import data_loading as dl
import labels
import metrics as mt
import ui_common as ui

FULL_DAY_S = 24 * 3600


def title_for(span_s: float) -> str:
    return "24-Hour Analysis" if span_s >= FULL_DAY_S else "Time Analysis"


def render() -> None:
    ctx = ui.context()
    span = float(ctx.times.max() - (ctx.times.min() - ctx.dt))
    ui.header(title_for(span), ctx)
    st.markdown(
        f"Data covers **{ctx.times.min() - ctx.dt:,.0f}–{ctx.times.max():,.0f} s elapsed** "
        f"({span / 3600:.2f} h of simulated time) in {ctx.dt:g} s intervals. This is not a full day, so no "
        "hour-of-day or peak-hour comparison is shown. Demand in this run is a constant rate "
        f"({labels.demand_text(ctx.cfg.demand, ctx.cfg.demand_levels)}) from 0 to {ctx.cfg.measure_end:,.0f} s.")

    c1, c2, c3 = st.columns(3)
    with c1:
        dirs = sorted(ctx.segments["yon"].unique())
        direction = st.segmented_control("Direction", ["both"] + dirs, default="both", required=True,
                                         key="time_direction", persist_state="session",
                                         format_func=lambda d: "Both" if d == "both" else labels.DIRECTION[d],
                                         help="Derived from the segment table's 'yon' field (one SUMO edge per direction segment).")
    with c2:
        metric = st.selectbox("Metric", list(labels.SEGMENT_METRICS), key="time_metric", persist_state="session",
                              format_func=lambda m: f"{labels.SEGMENT_METRICS[m][0]} ({labels.SEGMENT_METRICS[m][1]})")
    with c3:
        options = [ctx.dt * k for k in (1, 3, 6, 30) if ctx.dt * k <= span / 4]
        bin_s = st.select_slider("Aggregation", options=options, key="time_bin", persist_state="session",
                                 format_func=lambda b: f"{b:g} s" + (" (as recorded)" if b == ctx.dt else ""),
                                 help="Coarser bins re-aggregate the recorded intervals; speed stays vehicle-weighted.")
    name, unit = labels.SEGMENT_METRICS[metric]
    data = ctx.seg if bin_s == ctx.dt else mt.aggregate_bins(ctx.seg, ctx.segments, bin_s)

    show = dirs if direction == "both" else [direction]
    st.subheader(f"Time–space diagram — {name} ({unit})", anchor=False)
    cols = st.columns(len(show))
    for col, yon in zip(cols, show):
        with col:
            st.plotly_chart(_time_space(ctx, data, yon, metric, name, unit), key=f"time_ts_{yon}")
    if metric == "mean_speed_kmh":
        ui.no_obs_note()

    st.subheader(f"Corridor time series — {name} ({unit})", anchor=False)
    fig = go.Figure()
    g = mt.with_geometry(data, ctx.segments)
    for yon in show:
        d = g[g["yon"] == yon]
        if metric == "mean_speed_kmh":
            s = d.groupby("sim_time_s").apply(mt.weighted_speed, include_groups=False)
            how = "vehicle-weighted mean over segments"
        else:
            s = d.groupby("sim_time_s")[metric].mean()
            how = "mean over segments"
        fig.add_trace(go.Scatter(x=s.index, y=s.values, name=labels.DIRECTION[yon], connectgaps=False,
                                 line=dict(color="#0072b2" if yon == "dogu" else "#cc3311"),
                                 hovertemplate=f"%{{y:.1f}} {unit}"))
    ui.mark_phases(fig, ctx)
    ui.mark_time(fig, ctx.t)
    ui.style_fig(fig, height=340, y_title=f"{name} ({unit})")
    st.plotly_chart(fig, key="time_series")
    st.caption(f"Each point is the {how} for a {bin_s:g} s bin, labelled by bin end.")

    events = dl.load_events(ctx.run_key)
    waves = dl.load_waves(ctx.run_key)
    with st.expander(f"Recorded events ({len(events):,}) and congestion events ({len(waves):,})"):
        if not events.empty:
            e = events.assign(event=events["event_type"].map(labels.EVENT_TYPE).fillna(events["event_type"]))
            st.dataframe(e[["sim_time_s", "segment_id", "event"]].rename(columns={
                "sim_time_s": "Time (s elapsed)", "segment_id": "Segment", "event": "Event"}), hide_index=True, height=240)
        else:
            st.caption("No events recorded for this run.")
        if not waves.empty:
            w = waves.rename(columns={"yon": "direction", "baslangic_s": "start_s", "bitis_s": "end_s", "sure_s": "duration_s",
                                      "tur": "type", "bas_km": "from_km", "son_km": "to_km",
                                      "en_dusuk_hiz_kmh": "min_speed_kmh", "genlik_kmh": "amplitude_kmh",
                                      "geri_yayilim_hizi_kmh": "upstream_speed_kmh"})
            w["direction"] = w["direction"].map(labels.DIRECTION_SHORT)
            w["type"] = w["type"].map(labels.WAVE_TYPE).fillna(w["type"])
            st.dataframe(w[["direction", "start_s", "end_s", "duration_s", "type", "from_km", "to_km", "min_speed_kmh",
                            "amplitude_kmh", "upstream_speed_kmh"]], hide_index=True, height=240)
            st.caption("waves.csv: 100 m cells below 50 km/h for ≥ 30 s; times are elapsed simulation seconds.")


def _time_space(ctx: ui.Ctx, data, yon: str, metric: str, name: str, unit: str) -> go.Figure:
    segs = ctx.segments[ctx.segments["yon"] == yon].sort_values("sira")
    piv = data[data["yon"] == yon].pivot_table(index="segment_id", columns="sim_time_s", values=metric, dropna=False)
    piv = piv.reindex(segs["segment_id"])
    km = (segs["bas_m"].to_numpy() + segs["uzunluk_m"].to_numpy() / 2) / 1000
    z = piv.to_numpy(dtype=float)
    if metric == "mean_speed_kmh":
        cs = [[0, "#800026"], [0.3, "#cc3311"], [0.55, "#e69f00"], [0.72, "#f0e442"], [0.86, "#56b4e9"], [1, "#0072b2"]]
        zmin, zmax = 0, ctx.cfg.speed_limit_kmh
    else:
        cs = [[0, "#fff7ec"], [0.25, "#fdd49e"], [0.5, "#fc8d59"], [0.75, "#d7301f"], [1, "#7f0000"]]
        zmin, zmax = 0, float(np.nanpercentile(z, 99)) if np.isfinite(z).any() else 1
    fig = go.Figure()
    fig.add_trace(go.Heatmap(x=piv.columns, y=km, z=np.where(np.isnan(z), 0, np.nan), showscale=False, hoverinfo="skip",
                             colorscale=[[0, "#9aa0a6"], [1, "#9aa0a6"]]))
    fig.add_trace(go.Heatmap(
        x=piv.columns, y=km, z=z, zmin=zmin, zmax=zmax, colorscale=cs,
        colorbar=dict(title=dict(text=unit, side="right"), thickness=12), customdata=np.array(piv.index)[:, None].repeat(z.shape[1], 1),
        hovertemplate=f"%{{customdata}}<br>t = %{{x:,.0f}} s<br>km %{{y:.2f}}<br>{name}: %{{z:.1f}} {unit}<extra></extra>"))
    ui.mark_time(fig, ctx.t, "Selected")
    ui.style_fig(fig, height=420, y_title="Position along direction (km)")
    fig.update_layout(title=dict(text=f"{labels.DIRECTION[yon]} — gray = No observation", font_size=13), hovermode="closest")
    return fig
