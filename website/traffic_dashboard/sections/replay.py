"""2. Simulation Replay — play/pause, speed, seekable timeline.

Runs that were converted with tools/build_animation.py play in the browser (vehicle_player.py): every vehicle as a
speed-coloured rectangle on its lane, on top of the basemap, with an optional BEFORE/AFTER view of two runs.
The section below describes the older server-side replay, still used for runs without animation files.

Vehicles come from 1 s trajectories or 10 s FCD lane-position samples. Where neither exists the replay
animates road colours and optionally reports vehicle counts per lane.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import data_loading as dl
import labels
import map_layers as ml
import ui_common as ui
import vehicle_player as vp

SPEEDS = [1, 2, 5, 10, 30, 60]
TICK_S = 0.5

# While the server rebuilds the fragment, Streamlit marks it stale and fades it to 33 % opacity once a run takes
# longer than 0.5 s. During playback that made the map blink, so the fade is switched off inside the player.
_NO_STALE_FADE = """<style>
.st-key-replay_player [data-stale="true"] { opacity: 1 !important; transition: none !important; }
</style>"""


@st.cache_resource(show_spinner=False)
def _positioner(net_path: str, seg_path: str, mode: str, note: str, origin: tuple) -> ml.LanePositioner:
    from geo import Georef
    return ml.LanePositioner(dl.load_network(net_path), dl.load_segments(seg_path), Georef(mode, note, origin))


def _timeline(ctx: ui.Ctx, traj: dl.Trajectories | None) -> np.ndarray:
    if traj is not None:
        return np.arange(0.0, float(ctx.times.max()) + 1.0, 1.0)
    return ctx.times


def _road_time(ctx: ui.Ctx, t: float) -> float:
    """End of the road-measurement interval that contains t, i.e. t in (end − Δ, end]."""
    i = min(int(np.searchsorted(ctx.times, t, side="left")), len(ctx.times) - 1)
    return float(ctx.times[i])


def render() -> None:
    ctx = ui.context()
    ss = st.session_state
    ui.header("Simulation Replay", ctx)
    info = dl.discover_runs().set_index("run_key").loc[ctx.run_key]
    if dl.playback_run(info.group):
        _animated(ctx)
        return
    if info.has_trajectories and not vp.has_animation(ctx.run_key):
        with st.spinner("Preparing vehicle playback from the saved SUMO samples…"):
            try:
                vp.prepare(ctx.run_key)
            except (OSError, ValueError) as exc:
                st.warning(f"Could not prepare playback. {exc}")
    if vp.has_animation(ctx.run_key):
        _animated(ctx)
        return

    has_traj = dl.run_files(ctx.run_key)["trajectories.csv.gz"]
    traj = None
    if has_traj:
        with st.spinner("Loading 1 s vehicle trajectories (first load of this run takes a few seconds)…"):
            traj = dl.load_trajectories(ctx.run_key)
    timeline = _timeline(ctx, traj)
    step = float(timeline[1] - timeline[0]) if len(timeline) > 1 else ctx.dt

    if ss.get("replay_run") != ctx.run_key or "replay_t" not in ss:
        resume = ss.pop("_replay_resume_t", None)       # replay position kept across a run switch (app.py)
        target = ctx.t if resume is None else resume
        ss.replay_run = ctx.run_key
        ss.replay_t = float(timeline[int(np.abs(timeline - target).argmin())])
        ss.replay_playing = False
    ss.setdefault("replay_playing", False)
    ss.setdefault("replay_speed", 10 if traj is not None else 30)

    c1, c2, c3, c4 = st.columns([1, 1, 2, 2], vertical_alignment="bottom")
    with c1:
        if ss.replay_playing:
            if st.button("Pause", icon=":material/pause:", key="btn_replay_pause", width="stretch", type="primary"):
                ss.replay_playing = False
                st.rerun()
        elif st.button("Play", icon=":material/play_arrow:", key="btn_replay_play", width="stretch", type="primary"):
            if ss.replay_t >= timeline[-1]:
                ss.replay_t = float(timeline[0])
            ss.replay_playing = True
            ss.replay_carry = 0.0
            st.rerun()
    with c2:
        if st.button("Use as selected time", key="btn_replay_sync", width="stretch",
                     help="Set the sidebar's simulation time to the road interval that contains the replay position."):
            ss._pending_time = _road_time(ctx, ss.replay_t)
            st.rerun()
    with c3:
        st.select_slider("Playback speed (simulated seconds per real second)", SPEEDS, key="replay_speed",
                         format_func=lambda v: f"×{v}", persist_state="session")
    with c4:
        st.markdown(
            f"**Vehicle sampling:** {'1 s (trajectories.csv.gz)' if traj is not None else 'no positions recorded'}  \n"
            f"**Road aggregation:** {ctx.dt:g} s (segment_metrics.csv)"
            + (f"  \n**FCD sampling:** {ctx.cfg.fcd_period_s:g} s, speeds and lanes only" if ctx.cfg.fcd_period_s else ""))

    if traj is None and not info.has_trajectories:
        _no_vehicles_notice(ctx)
    elif traj is not None:
        st.caption(f"Vehicle positions exist from {traj.times.min():,.0f} s to {traj.times.max():,.0f} s elapsed "
                   "(the measurement window). Outside it only road colours are shown.")

    run_every = TICK_S if ss.replay_playing else None
    st.html(_NO_STALE_FADE)
    with st.container(key="replay_player"):
        _player(ctx, traj, timeline, step, run_every)


def _run_label(run_key: str) -> str:
    recorded = run_key.removeprefix(vp.PLAYBACK)
    return dl.run_label(recorded) + (" (1 s replay)" if recorded != run_key else "")


def _family(run_key: str) -> str:
    return run_key.removeprefix(vp.PLAYBACK).split("/")[0].split("_")[0]


def _animated(ctx: ui.Ctx) -> None:
    """Browser-side animation of the sidebar run, or of two freely chosen runs (Case 1 above, Case 2 below)."""
    ss = st.session_state
    runs = dl.discover_runs()
    # Scenarios with a 1 s playback run show that one; the others show their recorded runs.
    samples = {}
    for r in runs.itertuples():
        play = dl.playback_run(r.group)
        samples[vp.PLAYBACK + play if play else r.run_key] = 1 if play else r.position_s
    play = dl.playback_run(runs.set_index("run_key").at[ctx.run_key, "group"])
    current = vp.PLAYBACK + play if play else ctx.run_key
    animated = [key for key, dt in samples.items() if dt]
    c1, c2, c3 = st.columns([1.55, 2, 2], vertical_alignment="bottom")
    with c1:
        mode = st.segmented_control("View", ["Single run", "Compare two runs"], key="replay_view_mode",
                                    format_func=lambda x: "Single" if x == "Single run" else "Compare",
                                    required=True,
                                    default="Single run", disabled=len(animated) < 2,
                                    help="Compare two runs plays two runs one above the other, on one clock and one "
                                         "map view. Both runs are chosen here, independently of the sidebar.")
    if mode == "Compare two runs" and len(animated) >= 2:
        if ss.get("replay_case1") not in animated:
            ss.replay_case1 = current
        if ss.get("replay_case2") not in animated:
            # default partner: another run of the same family (e.g. the other chaos-sweep run), else the next one
            family = _family(ss.replay_case1)
            rest = [k for k in animated if k != ss.replay_case1]
            # of these: another scenario with the same seed (its twin or the run with control), if possible already converted
            group, folder = ss.replay_case1.rsplit("/", 1)
            seed = folder.rsplit("_s", 1)[-1]
            ss.replay_case2 = min(rest, key=lambda k: (_family(k) != family, k.rsplit("/", 1)[0] == group,
                                                       not k.endswith(f"_s{seed}"), not vp.has_animation(k)))
        with c2:
            case1 = st.selectbox("Case 1 (top)", animated, key="replay_case1", format_func=_run_label)
        with c3:
            case2 = st.selectbox("Case 2 (bottom)", animated, key="replay_case2", format_func=_run_label)
        if case1 == case2:
            st.warning("Case 1 and Case 2 are the same run; pick a different run for one of them.",
                       icon=":material/warning:")
        elif "uncontrolled" in case1 and "uncontrolled" in case2:
            st.caption("Both runs use fixed limits. Differences can reflect demand, network and driver settings.")
        keys = [case1, case2]
    else:
        keys = [current]
    for key in keys:
        if not vp.has_animation(key):
            with st.spinner("Preparing the comparison from recorded vehicle positions…"):
                try:
                    vp.prepare(key)
                except (OSError, ValueError) as exc:
                    st.warning(f"Could not prepare the selected comparison. {exc}")
                    return
    periods = " / ".join(f"{p} s" for p in dict.fromkeys(samples[k] for k in keys))
    exact = st.checkbox("Show recorded positions only", key="replay_exact",
                        help="Keep each sample on screen until the next recorded sample.")
    note = "recorded frames" if exact else "motion along the lanes between samples"
    st.caption(f"Sampling interval {periods} · {note} · Space to play or pause · Ctrl + scroll to zoom")
    if any(k.startswith(vp.PLAYBACK) for k in keys):
        st.caption("This replay is a new simulation of the scenario with the settings of its slowest run and a position "
                   "every second. Individual vehicles differ from the recorded run that the other pages show.")
    # The player starts at the sidebar's selected time (start of that road interval).
    vp.render(keys, ctx.geo, start_t=ctx.t - ctx.dt, dark=ctx.dark, labels=[_run_label(k) for k in keys],
              show_names=st.session_state.get("map_names", True), interpolate=not exact)
    st.caption("Vehicle colors indicate speed. Basemap © OpenStreetMap contributors.")



def _no_vehicles_notice(ctx: ui.Ctx) -> None:
    """Runs without trajectories.csv.gz have no vehicle positions; offer the runs that do, same scenario first."""
    runs = dl.discover_runs()
    info = runs.set_index("run_key").loc[ctx.run_key]
    veh = runs[runs["has_trajectories"] & (runs["category"] == info.category)]
    same = veh[veh["group"] == info.group]
    st.caption("This run recorded speeds and lanes without exact vehicle locations. "
               "Replay shows road speeds. Select a run below to see individual vehicles.")
    if not veh.empty:
        options = (same if not same.empty else veh)["run_key"].tolist()
        with st.container(horizontal=True, vertical_alignment="bottom"):
            key = st.selectbox("Runs with positions", options, format_func=dl.run_label, key="replay_alternative")
            if st.button("Show vehicles", icon=":material/directions_car:"):
                st.session_state._pending_run = key
                st.rerun()



def _player(ctx: ui.Ctx, traj, timeline: np.ndarray, step: float, run_every):
    @st.fragment(run_every=run_every)
    def player():
        ss = st.session_state
        if ss.replay_playing:
            # Each tick adds (playback speed × tick length) simulated seconds. Whole sample steps are applied and
            # the remainder is carried, so speeds slower than one sample per tick still average out correctly.
            carry = ss.get("replay_carry", 0.0) + float(ss.replay_speed) * TICK_S
            adv = np.floor(carry / step + 1e-9) * step
            ss.replay_carry = carry - adv
            if adv > 0:
                nxt = ss.replay_t + adv
                ss.replay_t = float(timeline[min(int(np.searchsorted(timeline, nxt - 1e-9)), len(timeline) - 1)])
            if ss.replay_t >= timeline[-1]:
                ss.replay_playing = False
                st.rerun(scope="app")
        st.slider("Timeline (elapsed simulation time, s)", min_value=float(timeline[0]), max_value=float(timeline[-1]),
                  step=step, key="replay_t", format="%.0f s", persist_state="session")
        t = float(ss.replay_t)
        rt = _road_time(ctx, t)
        st.markdown(f"**{ui.time_label(t)}** · phase *{ui.phase_name(ctx, t)}* · road colours from interval "
                    f"{rt - ctx.dt:,.0f}–{rt:,.0f} s" + ("  ·  ▶ playing" if ss.replay_playing else "  ·  ❚❚ paused"))

        scale = ml.color_scale("mean_speed_kmh", ctx.seg["mean_speed_kmh"], ctx.cfg.speed_limit_kmh)
        has_veh = traj is not None
        layers = [ml.road_layer(ctx.paths, ctx.seg[ctx.seg["sim_time_s"] == rt], scale, layer_id="replay_roads",
                                carriageway=has_veh)]
        n_veh = None
        if traj is not None:
            sl = traj.at(t)
            if sl is not None:
                from paths import network_files
                net_path, seg_path = network_files(ctx.cfg.network_settings)
                pos = _positioner(str(net_path), str(seg_path), ctx.geo.mode, ctx.geo.note, ctx.geo.origin)
                xy = pos.positions(traj.direction[sl], traj.km[sl], traj.lane[sl])
                ok = ~np.isnan(xy[:, 0])
                vt = traj.vtype[sl][ok]
                frame = pd.DataFrame({"position": xy[ok].round(6).tolist(),
                                      "class": [labels.vehicle_class(v) for v in vt]})
                if not ss.replay_playing:
                    # Vehicle tooltips only when paused: they would move away under the cursor while playing,
                    # and leaving them out keeps each playback tick small.
                    frame["name"] = traj.vehicle[sl][ok]
                    frame["l1"] = [labels.vehicle_type(v) for v in vt]
                    frame["l2"] = [f"Speed: {s:.1f} km/h" for s in traj.speed_kmh[sl][ok]]
                    frame["l3"] = [f"{labels.DIRECTION_SHORT.get(d, d)} · km {k:.3f} · lane {int(ln)} (0 = rightmost)"
                                   for d, k, ln in zip(traj.direction[sl][ok], traj.km[sl][ok], traj.lane[sl][ok])]
                    frame["l4"] = ""
                n_veh = len(frame)
                layers.append(ml.vehicle_layer(frame, ctx.dark, pickable=not ss.replay_playing))
        st.pydeck_chart(ml.deck(layers, ml.fit_view(ctx.net, ctx.geo), ctx.geo, ctx.dark, height=540), height=540,
                        key="chart_replay_map")
        ui.legend(scale)
        if traj is not None:
            st.caption((f"{n_veh:,} vehicles drawn at {t:,.0f} s. " if n_veh is not None else
                        "No vehicle positions recorded at this time. ")
                       + "Vehicle colours: car (dark), motorcycle (orange), bus (green), truck (gray), semi-trailer (purple). "
                       "Road bands cover each carriageway's lanes. Pause to hover a vehicle for its details.")

    player()

    fcd = None
    if traj is None and dl.run_files(ctx.run_key)["fcd.xml.gz"]:
        if st.checkbox("Load vehicle counts per lane at the nearest recorded sample", key="replay_fcd"):
            fcd = dl.load_fcd(ctx.run_key)
            ft = np.unique(fcd["time"])
            t = float(ft[int(np.abs(ft - st.session_state.replay_t).argmin())])
            import metrics as mt
            tab = mt.fcd_lane_counts(fcd, t)
            st.caption(f"FCD sample at {t:,.0f} s elapsed. {int(tab['vehicles'].sum()):,} vehicles on the network.")
            st.dataframe(tab.rename(columns={"edge": "Segment", "lane_index": "Lane (0 = rightmost)",
                                             "vehicles": "Vehicles (veh)", "mean_speed_kmh": "Mean speed (km/h)"}),
                         hide_index=True, column_config={"Mean speed (km/h)": st.column_config.NumberColumn(format="%.1f")})
