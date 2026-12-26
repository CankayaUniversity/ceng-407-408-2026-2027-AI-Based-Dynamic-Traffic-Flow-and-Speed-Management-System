"""Shared UI pieces: the selection context, header, KPI cards, legends and chart styling."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import data_loading as dl
import labels
import map_layers as ml
import metrics as mt
from geo import Georef, detect_georef
from paths import CATEGORIES, category_of

NOTICE = "SUMO simulation data · Not live traffic."
PHASE_FILL = {"Warm-up": "rgba(100,116,139,0.10)", "Drain": "rgba(100,116,139,0.10)"}


@dataclass
class Ctx:
    run_key: str
    cfg: dl.RunConfig
    net: dl.Network
    segments: pd.DataFrame
    geo: Georef
    paths: pd.DataFrame
    seg: pd.DataFrame
    times: np.ndarray
    dt: float
    t: float
    dark: bool

    @property
    def interval(self) -> tuple[float, float]:
        return self.t - self.dt, self.t

    @property
    def seg_now(self) -> pd.DataFrame:
        return self.seg[self.seg["sim_time_s"] == self.t]


@st.cache_resource(show_spinner=False)
def _paths(net_path: str, seg_path: str, mode: str, note: str, origin: tuple) -> pd.DataFrame:
    net = dl.load_network(net_path)
    return ml.edge_paths(net, dl.load_segments(seg_path), Georef(mode, note, origin))


def context() -> Ctx:
    ss = st.session_state
    run_key = ss["run_key"]
    cfg = dl.run_config(run_key)
    net, segments = dl.network_for_run(run_key)
    # Use the full speed range for the approach where the posted limit changes.
    cfg.speed_limit_kmh = float(segments["yasal_limit_kmh"].max())
    geo = detect_georef(net.location)
    from paths import network_files
    net_path, seg_path = network_files(cfg.network_settings)
    seg = dl.load_segment_metrics(run_key)
    times = mt.time_axis(seg)
    return Ctx(run_key, cfg, net, segments, geo, _paths(str(net_path), str(seg_path), geo.mode, geo.note, geo.origin),
               seg, times, mt.interval_length(times), float(ss["sel_time"]), bool(ss.get("map_dark", False)))


def available_metrics(ctx: Ctx) -> list[str]:
    return [key for key in labels.SEGMENT_METRICS if ctx.seg[key].notna().any()]


def time_label(t: float) -> str:
    return f"{t:,.0f} s elapsed ({labels.fmt_time(t)})"


def interval_label(ctx: Ctx) -> str:
    a, b = ctx.interval
    return f"{a:,.0f}–{b:,.0f} s elapsed"


def phase_name(ctx: Ctx, t: float) -> str:
    return str(mt.phase_of(t, ctx.cfg.measure_start, ctx.cfg.measure_end))


def header(title: str, ctx: Ctx | None = None, subtitle: str | None = None) -> None:
    runs = dl.discover_runs()
    st.html('<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:0.84rem">'
            f'<span style="color:#475569;font-weight:600">Eskişehir Road &nbsp; / &nbsp; SUMO archive &nbsp; · &nbsp; {len(runs):,} runs &nbsp; · &nbsp; {runs["group"].nunique()} scenarios</span>'
            '<a href="/" target="_self" style="font-weight:600;text-decoration:none;white-space:nowrap">'
            '← Back to website</a></div>')
    st.title(title, anchor=False)
    if ctx is not None:
        c = ctx.cfg
        category = category_of(ctx.run_key)
        if title == "Overview":
            counts = runs.groupby("category").size().to_dict()
            def switch(w):
                st.session_state._pending_run = st.session_state.category_defaults[w]

            for col, (w, n) in zip(st.columns(len(counts), gap="small"), counts.items()):
                col.button(f"{w} · {CATEGORIES[w]}", help=f"{n} runs", key=f"category_{w}", width="stretch",
                           type="primary" if category == w else "secondary", on_click=switch, args=(w,))
        group = ctx.run_key.rsplit("/", 1)[0]
        control = labels.CONTROL.get(c.control, c.control)
        title_text = dl.group_title(group)
        suffix = "" if "speed control" in title_text.lower() else f" &nbsp; · &nbsp; {control}"
        st.markdown(f"**{group} · {title_text}** &nbsp; · &nbsp; Run {c.seed}{suffix}")
    if subtitle:
        st.caption(subtitle)


def kpi_row():
    """Horizontal container whose KPI cards wrap onto new rows instead of being squeezed on narrow screens."""
    return st.container(horizontal=True, wrap=True, gap="small")


def kpi(row, label: str, value, unit: str, scope: str, help: str | None = None, fmt: str = "{:,.1f}") -> None:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        text = "No observation"
    else:
        text = f"{fmt.format(value)} {unit}".strip()
    with row:
        with st.container(border=True, width=230, gap=None):
            st.metric(label, text, help=help)
            st.caption(scope)


def legend(scale: ml.ColorScale) -> None:
    st.html(
        f"""
        <div style="font-size:12px;line-height:1.4">
          <div style="font-weight:600">{scale.label} ({scale.unit})</div>
          <div style="display:flex;align-items:center;gap:10px;margin-top:4px;flex-wrap:wrap">
            <div style="min-width:220px;flex:1">
              <div style="height:10px;border-radius:3px;background:linear-gradient(90deg,{scale.css_gradient()})"></div>
              <div style="display:flex;justify-content:space-between;font-family:'JetBrains Mono',monospace">
                <span>{scale.vmin:g} {scale.unit}</span><span>{scale.vmax:g}{'+' if scale.metric != 'mean_speed_kmh' else ''} {scale.unit}</span>
              </div>
            </div>
            <span style="display:inline-flex;align-items:center;gap:6px">
              <span style="display:inline-block;width:22px;height:10px;border-radius:3px;background:rgb{tuple(ml.NO_OBS_RGB)}"></span>
              No observation (no vehicle in the interval)
            </span>
          </div>
        </div>""")


def style_fig(fig: go.Figure, height: int = 320, y_title: str | None = None, x_title: str = "Elapsed simulation time (s)") -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=36, b=10), hovermode="x unified",
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      font=dict(family="Plus Jakarta Sans, sans-serif"))
    fig.update_xaxes(title_text=x_title)
    if y_title:
        fig.update_yaxes(title_text=y_title)
    return fig


def mark_phases(fig: go.Figure, ctx: Ctx, t_max: float | None = None) -> None:
    c = ctx.cfg
    end = t_max if t_max is not None else float(ctx.times.max())
    fig.add_vrect(x0=0, x1=c.measure_start, fillcolor=PHASE_FILL["Warm-up"], line_width=0, layer="below",
                  annotation_text="Warm-up", annotation_position="top left", annotation_font_size=10)
    if end > c.measure_end:
        fig.add_vrect(x0=c.measure_end, x1=end, fillcolor=PHASE_FILL["Drain"], line_width=0, layer="below",
                      annotation_text="Drain", annotation_position="top left", annotation_font_size=10)


def mark_time(fig: go.Figure, t: float, text: str = "Selected time") -> None:
    fig.add_vline(x=t, line_width=2, line_dash="dash", line_color="#cc3311",
                  annotation_text=f"{text}: {t:,.0f} s", annotation_position="top right", annotation_font_size=10)


def no_obs_note() -> None:
    st.caption("Gaps in lines and gray cells mean **No observation** (no vehicle on the segment in that interval). "
               "They are not zero; a measured 0 km/h is shown as a value.")


def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")
