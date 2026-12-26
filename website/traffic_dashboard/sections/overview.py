"""1. Overview — KPI row, network map, bottleneck table, run-wide time series and the scenario catalogue.

Play moves the sidebar's selected time forward on its own (one road interval step per tick), so the KPIs, the map
and the time-series marker follow the run like a clock.
"""
from __future__ import annotations

import time

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import data_loading as dl
import labels
import map_layers as ml
import metrics as mt
import scenario_catalog
import ui_common as ui

PLAY_SPEEDS = [10, 30, 60, 120, 300]   # simulated seconds per real second
TICK_S = 1.0
# While playing, Streamlit fades elements that are being rebuilt; that made the page blink on every tick.
_NO_STALE_FADE = """<style>[data-stale="true"] { opacity: 1 !important; transition: none !important; }</style>"""

RANKINGS = {
    "speed": "Lowest mean speed (selected interval)",
    "density": "Highest density (selected interval)",
    "time_below": "Time below congestion threshold (measurement window)",
}


def render() -> None:
    ctx = ui.context()
    cfg = ctx.cfg
    ui.header("Overview", ctx)
    _time_player(ctx)

    trips = dl.load_tripinfo(ctx.run_key)
    flows = dl.load_planned_flows(ctx.run_key)
    summary = dl.load_run_summary(ctx.run_key) or {}
    stats = dl.load_statistics(ctx.run_key)
    ts = mt.network_timeseries(ctx.seg, ctx.segments, cfg.congestion_threshold_kmh)
    counts = mt.vehicle_counts(trips, flows, ctx.times)
    now = ts[ts["sim_time_s"] == ctx.t].iloc[0]
    cnow = counts[counts["sim_time_s"] == ctx.t].iloc[0]
    a, b, c, d = st.columns(4, gap="small")
    speed = now["mean_speed_kmh"]
    a.metric("Mean speed", f"{speed:,.1f} km/h" if np.isfinite(speed) else "—", border=True,
             help="Mean segment speed weighted by the number of vehicles present.")
    b.metric("Main-road vehicles", f"{now['vehicles_present']:,.0f}", border=True,
             help="Average number present during the selected interval.")
    c.metric("Congested length", f"{now['congested_km']:,.1f} km", border=True,
             help=f"Sum of both directions below {cfg.congestion_threshold_kmh:g} km/h.")
    d.metric("Active vehicles", f"{cnow['active']:,.0f}", border=True,
             help="Vehicles inserted minus those that have arrived, including side roads.")
    st.subheader(f"Road speeds · {ui.interval_label(ctx)} · {ui.phase_name(ctx, ctx.t)}", anchor=False)
    scale = ml.color_scale("mean_speed_kmh", ctx.seg["mean_speed_kmh"], cfg.speed_limit_kmh)
    layer = ml.road_layer(ctx.paths, ctx.seg_now, scale, layer_id="overview_roads", pickable=True)
    st.pydeck_chart(ml.deck([layer], ml.fit_view(ctx.net, ctx.geo, width_px=790, height_px=360),
                            ctx.geo, ctx.dark, height=360), height=360, key="overview_map")
    ui.legend(scale)
    if "up20km" in ctx.net.path:
        st.caption("The eastbound approach extends 20 km beyond the original corridor. "
                   "Road speeds cover the full route. The offline street map covers the city section.")
    with st.expander("Run details and map source"):
        veh = stats.get("vehicles", {})
        st.write(f"Estimated demand {counts['planned'].iloc[-1]:,.0f} vehicles · "
                 f"Inserted {veh.get('inserted', '–')} · Arrived {counts['arrived'].iloc[-1]:,.0f}")
        st.write(f"Measurement window {cfg.measure_start:,.0f}–{cfg.measure_end:,.0f} s · "
                 f"Last interval {ctx.times.max():,.0f} s · {len(ctx.segments)} main-road segments")
        st.caption(ctx.geo.note + " Each direction is drawn slightly to the right of its centre line.")
    _run_results(ctx, summary)

    st.subheader("Bottlenecks", anchor=False)
    left, right = st.columns([1, 2], vertical_alignment="bottom")
    with left:
        rank = st.selectbox("Ranking metric", list(RANKINGS), format_func=RANKINGS.get, key="overview_rank",
                            persist_state="session")
    table, text = mt.bottlenecks(ctx.seg, ctx.segments, ctx.t, rank, cfg.congestion_threshold_kmh,
                                 (cfg.measure_start, cfg.measure_end))
    with right:
        st.caption(text)
    table = table.assign(direction=table["yon"].map(labels.DIRECTION_SHORT), start_km=table["bas_m"] / 1000).head(10)
    if rank == "time_below":
        cols = {"segment_id": "Segment", "direction": "Direction", "start_km": "Start (km)",
                "minutes_below": "Time below (min)", "min_speed_kmh": "Min speed (km/h)", "observed": "Observed intervals"}
    else:
        cols = {"segment_id": "Segment", "direction": "Direction", "start_km": "Start (km)",
                "mean_speed_kmh": "Mean speed (km/h)", "density_veh_km_lane": "Density (veh/km/lane)",
                "flow_veh_h": "Flow (veh/h)"}
    st.dataframe(table[list(cols)].rename(columns=cols), hide_index=True,
                 column_config={c: st.column_config.NumberColumn(format="%.1f") for c in cols.values()
                                if c not in ("Segment", "Direction", "Observed intervals")},
                 placeholder="No observation")

    st.subheader("Entire run — time series", anchor=False)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06,
                        subplot_titles=("Mean speed on road (km/h)", "Vehicles (veh)", "Congested length (km)"))
    fig.add_trace(go.Scatter(x=ts["sim_time_s"], y=ts["mean_speed_kmh"], name="Mean speed (km/h)",
                             line=dict(color="#0072b2"), connectgaps=False,
                             hovertemplate="%{y:.1f} km/h"), row=1, col=1)
    for col, name, color in (("planned", "Planned (cumulative)", "#94a3b8"), ("inserted", "Inserted (cumulative)", "#0072b2"),
                             ("arrived", "Arrived (cumulative)", "#009e73"), ("active", "Active on road", "#cc3311")):
        fig.add_trace(go.Scatter(x=counts["sim_time_s"], y=counts[col], name=name, line=dict(color=color),
                                 hovertemplate="%{y:,.0f} veh"), row=2, col=1)
    fig.add_trace(go.Scatter(x=ts["sim_time_s"], y=ts["congested_km"], name="Congested length (km)",
                             line=dict(color="#e69f00"), fill="tozeroy", hovertemplate="%{y:.1f} km"), row=3, col=1)
    ui.mark_phases(fig, ctx)
    for r in (1, 2, 3):
        fig.add_vline(x=ctx.t, line_width=2, line_dash="dash", line_color="#cc3311", row=r, col=1)
    fig.add_annotation(x=ctx.t, y=1.0, yref="paper", text=f"Selected: {ctx.t:,.0f} s", showarrow=False,
                       xanchor="left", font=dict(size=10, color="#cc3311"))
    ui.style_fig(fig, height=620)
    fig.update_xaxes(title_text="", row=1, col=1)
    fig.update_xaxes(title_text="", row=2, col=1)
    fig.update_xaxes(title_text="Elapsed simulation time (s)", row=3, col=1)
    st.plotly_chart(fig, key="overview_ts")
    st.caption(f"Road values are {ctx.dt:g} s interval averages labelled by interval end. Vehicle counts come from "
               "tripinfo.xml (inserted = departed, arrived = finished); planned is the demand.rou.xml flow rate × elapsed flow time.")
    if np.isnan(now["mean_speed_kmh"]):
        st.warning("No vehicle was on the road in the selected interval, so speed is shown as No observation.")

    st.divider()
    scenario_catalog.render(ctx.run_key.rsplit("/", 1)[0])


def _run_results(ctx: ui.Ctx, summary: dict) -> None:
    st.subheader("Run results", anchor=False)
    if "served_share" in summary:
        fields = ["mean_delay_s", "mean_speed_east_kmh", "mean_speed_west_kmh", "ramp_max_queue_m"]
    elif "acc_max_queue_km" in summary:
        fields = ["ort_hiz_kmh", "acc_max_queue_km", "acc_recovery_time_min", "acc_discharge_veh_h"]
    else:
        fields = ["ort_hiz_kmh", "ort_seyahat_suresi_s", "sikisiklik_olayi", "dalga_sayisi"]
    for col, field in zip(st.columns(4, gap="small"), fields):
        label, unit, _ = labels.SUMMARY_FIELDS[field]
        v = summary.get(field)
        col.metric(label, "—" if v is None else f"{v:,.1f} {unit}", border=True)
    if "served_share" in summary:
        st.caption(f"Demand served {summary['served_share']:.1%} · "
                   f"Congestion events {summary['sikisiklik_olayi']} · Near misses {summary['near_misses']}")
        if "sumo_time_loss_s" in summary:
            st.caption("Mean delay compares the travel time with driving at the legal limits, so time lost through lowered limits counts. "
                       "Categories 3–4 show SUMO's time loss, which leaves that part out: do not compare the delay of these categories.")
        ramp = dl.load_run_table(ctx.run_key, "ramp_metrics.csv")
        if not ramp.empty:
            with st.expander("Ramp demand, queues and delays"):
                st.dataframe(ramp.sort_values(["max_queue_m", "demand_veh_h"], ascending=False),
                             hide_index=True, height=300)
    if "acc_max_queue_km" in summary:
        df = dl.load_run_table(ctx.run_key, "accident_timeline.csv")
        if not df.empty:
            fig = go.Figure()
            for col, name, color in [("queue_km", "Accident direction", "#b94721"),
                                     ("opposite_queue_km", "Opposite direction", "#0072b2")]:
                fig.add_scatter(x=df.sim_time_s, y=df[col], name=name, line_color=color)
            ui.mark_time(fig, ctx.t)
            st.plotly_chart(ui.style_fig(fig, 275, "Queue (km)"), key="accident_queue")
    if ctx.cfg.control in ("rule", "predictive"):
        df = dl.load_run_table(ctx.run_key, "control_log.csv")
        if not df.empty:
            with st.expander("Speed limits applied by the controller"):
                limits = df.pivot(index="segment_id", columns="sim_time_s", values="safe_limit_kmh")
                fig = go.Figure(go.Heatmap(x=limits.columns, y=limits.index, z=limits.values,
                                            colorbar_title="km/h", colorscale="Viridis"))
                ui.mark_time(fig, ctx.t)
                st.plotly_chart(ui.style_fig(fig, 440, "Segment"), key="controlled_limits")


def _time_player(ctx: ui.Ctx) -> None:
    """Play / pause for the selected time. Each tick sets the sidebar time for the next run (app.py reads
    _pending_time before drawing the slider) and reruns the page."""
    ss = st.session_state
    ss.setdefault("ov_playing", False)
    times = ctx.times
    c1, c2, c3 = st.columns([1, 2.2, 3], vertical_alignment="bottom")
    with c1:
        if ss.ov_playing:
            if st.button("Pause", icon=":material/pause:", key="ov_pause", width="stretch", type="primary"):
                ss.ov_playing = False
                st.rerun()
        elif st.button("Play", icon=":material/play_arrow:", key="ov_play", width="stretch", type="primary",
                       help="Moves the selected time forward on its own; the whole page follows it."):
            if ctx.t >= times[-1]:
                ss._pending_time = float(times[0])
            ss.ov_playing = True
            ss.ov_last_tick = time.monotonic()
            st.rerun()
    with c2:
        st.select_slider("Playback speed", PLAY_SPEEDS, value=60,
                         key="ov_speed", format_func=lambda v: f"×{v}", persist_state="session")
    with c3:
        st.caption(f"{'▶ Playing' if ss.ov_playing else '❚❚ Paused'} · {ui.time_label(ctx.t)} of "
                   f"{times[-1]:,.0f} s · road values change every {ctx.dt:g} s interval.")
    if not ss.ov_playing:
        return
    st.html(_NO_STALE_FADE)

    @st.fragment(run_every=TICK_S)
    def ticker():
        # The fragment also runs inside every full page run; only advance once a real tick has passed.
        now = time.monotonic()
        if not ss.get("ov_playing") or now - ss.get("ov_last_tick", 0.0) < TICK_S * 0.9:
            return
        ss.ov_last_tick = now
        i = int(np.abs(times - float(ss.sel_time)).argmin())
        step = max(1, int(round(ss.get("ov_speed", 60) * TICK_S / ctx.dt)))
        j = min(i + step, len(times) - 1)
        if j >= len(times) - 1:
            ss.ov_playing = False
        ss._pending_time = float(times[j])
        ss.sel_time_is_default = False
        st.rerun(scope="app")

    ticker()
