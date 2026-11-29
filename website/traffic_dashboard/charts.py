"""Interactive Plotly chart builders with English labels, units, and website styling."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import BRAND_COLORS, DIRECTION_SHORT, HEATMAP_METRICS
from data_loader import RunDescriptor
from metrics import format_sim_time


BASE_LAYOUT = dict(
    font=dict(family="Plus Jakarta Sans, Segoe UI, system-ui, sans-serif", color="#0f172a", size=12),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#ffffff",
    hovermode="x unified",
    margin=dict(l=52, r=24, t=64, b=48),
    legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="left", x=0),
)


def _add_phase_shading(fig: go.Figure, warmup_s: float, measurement_s: float, max_t: float) -> None:
    """Shade warm-up and drain regions lightly so the 1-hour measurement window stands out."""
    if warmup_s > 0:
        fig.add_vrect(
            x0=0,
            x1=warmup_s,
            fillcolor="rgba(148, 163, 184, 0.12)",
            line_width=0,
            annotation_text="Warm-up",
            annotation_position="bottom left",
            annotation_font_size=10,
            annotation_font_color="#64748b",
        )
    meas_end = warmup_s + measurement_s
    if max_t > meas_end + 10:
        fig.add_vrect(
            x0=meas_end,
            x1=max_t,
            fillcolor="rgba(148, 163, 184, 0.12)",
            line_width=0,
            annotation_text="Drain",
            annotation_position="bottom left",
            annotation_font_size=10,
            annotation_font_color="#64748b",
        )


def _add_selected_time_marker(fig: go.Figure, selected_t: float | None) -> None:
    if selected_t is None:
        return
    fig.add_vline(
        x=selected_t,
        line_width=2,
        line_dash="dash",
        line_color=BRAND_COLORS["flow_congested"],
        annotation_text=f"t = {selected_t:.0f} s ({format_sim_time(selected_t)})",
        annotation_position="bottom right",
        annotation_font_color=BRAND_COLORS["flow_congested"],
        annotation_font_size=11,
        annotation_bgcolor="rgba(255,255,255,0.85)",
    )


def build_overview_timeseries_chart(
    net_ts: pd.DataFrame,
    selected_t: float,
    run: RunDescriptor,
    events_df: pd.DataFrame | None = None,
) -> go.Figure:
    """Run-wide mean network speed (km/h) and active vehicles over elapsed simulation time."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    if net_ts.empty:
        fig.update_layout(**BASE_LAYOUT, title="No time-series data available")
        return fig

    fig.add_trace(
        go.Scatter(
            x=net_ts["sim_time_s"],
            y=net_ts["mean_speed_kmh"],
            name="Mean network speed (km/h)",
            mode="lines",
            line=dict(color=BRAND_COLORS["brand"], width=2.4),
            hovertemplate="Elapsed: %{x:.0f} s<br>Mean speed: %{y:.1f} km/h<extra></extra>",
        ),
        secondary_y=False,
    )

    if net_ts["active_vehicles"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=net_ts["sim_time_s"],
                y=net_ts["active_vehicles"],
                name="Active vehicles (count)",
                mode="lines",
                line=dict(color="#64748b", width=1.6, dash="dot"),
                fill="tozeroy",
                fillcolor="rgba(100, 116, 139, 0.08)",
                hovertemplate="Elapsed: %{x:.0f} s<br>Active vehicles: %{y:.0f}<extra></extra>",
            ),
            secondary_y=True,
        )

    # Mark sudden-braking trigger times along top of speed axis
    if events_df is not None and not events_df.empty:
        brakes = events_df[events_df["event_type"] == "ani_fren"]
        if not brakes.empty:
            y_pos = float(net_ts["mean_speed_kmh"].max(skipna=True) or 90.0) + 2.0
            fig.add_trace(
                go.Scatter(
                    x=brakes["sim_time_s"],
                    y=[y_pos] * len(brakes),
                    mode="markers",
                    name="Sudden-braking trigger",
                    marker=dict(symbol="triangle-down", size=7, color=BRAND_COLORS["flow_unstable"]),
                    customdata=brakes[["segment_id", "details"]].to_numpy(),
                    hovertemplate="<b>Sudden braking</b> at t=%{x:.1f} s<br>Road: %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
                ),
                secondary_y=False,
            )

    max_t = float(net_ts["sim_time_s"].max())
    _add_phase_shading(fig, run.warmup_s, run.measurement_s, max_t)
    _add_selected_time_marker(fig, selected_t)

    fig.update_layout(
        **BASE_LAYOUT,
        height=320,
        xaxis=dict(title="Elapsed simulation time (s)", showgrid=True, gridcolor="#f1f5f9"),
    )
    fig.update_yaxes(title_text="Mean network speed (km/h)", secondary_y=False, showgrid=True, gridcolor="#f1f5f9")
    fig.update_yaxes(title_text="Active vehicles (count)", secondary_y=True, showgrid=False)
    return fig


def build_road_detail_timeseries(
    road_df: pd.DataFrame,
    edge_id: str,
    metric_key: str,
    selected_t: float,
    run: RunDescriptor,
) -> go.Figure:
    """Selected road segment time series (selected metric + speed reference) with selected t marked."""
    spec = HEATMAP_METRICS.get(metric_key, HEATMAP_METRICS["mean_speed_kmh"])
    fig = make_subplots(specs=[[{"secondary_y": metric_key != "mean_speed_kmh"}]])

    if road_df.empty:
        fig.update_layout(**BASE_LAYOUT, title=f"No observations for {edge_id}")
        return fig

    # Keep NaN gaps broken (connectgaps=False) so unobserved intervals are visibly distinct from 0
    fig.add_trace(
        go.Scatter(
            x=road_df["sim_time_s"],
            y=road_df[metric_key],
            name=f"{spec['label']} ({spec['unit']})",
            mode="lines",
            connectgaps=False,
            line=dict(color=BRAND_COLORS["brand"], width=2.2),
            hovertemplate=f"Elapsed: %{{x:.0f}} s<br>{spec['label']}: %{{y:.2f}} {spec['unit']}<extra></extra>",
        ),
        secondary_y=False,
    )

    if metric_key != "mean_speed_kmh":
        fig.add_trace(
            go.Scatter(
                x=road_df["sim_time_s"],
                y=road_df["mean_speed_kmh"],
                name="Mean speed (km/h)",
                mode="lines",
                connectgaps=False,
                line=dict(color=BRAND_COLORS["flow_unstable"], width=1.6, dash="dot"),
                hovertemplate="Elapsed: %{x:.0f} s<br>Mean speed: %{y:.1f} km/h<extra></extra>",
            ),
            secondary_y=True,
        )

    max_t = float(road_df["sim_time_s"].max())
    _add_phase_shading(fig, run.warmup_s, run.measurement_s, max_t)
    _add_selected_time_marker(fig, selected_t)

    fig.update_layout(
        **BASE_LAYOUT,
        height=300,
        xaxis=dict(title="Elapsed simulation time (s)", showgrid=True, gridcolor="#f1f5f9"),
    )
    fig.update_yaxes(title_text=f"{spec['label']} ({spec['unit']})", secondary_y=False, showgrid=True, gridcolor="#f1f5f9")
    if metric_key != "mean_speed_kmh":
        fig.update_yaxes(title_text="Mean speed (km/h)", secondary_y=True, showgrid=False)
    return fig


def build_direction_comparison_chart(
    dir_ts: pd.DataFrame,
    selected_t: float,
    run: RunDescriptor,
    y_col: str = "mean_speed_kmh",
    y_label: str = "Mean speed (km/h)",
) -> go.Figure:
    """Compare Eastbound vs Westbound time series across elapsed simulation time."""
    fig = go.Figure()
    colors = {"dogu": BRAND_COLORS["brand"], "bati": BRAND_COLORS["flow_unstable"]}
    for direction, grp in dir_ts.groupby("direction"):
        label = DIRECTION_SHORT.get(str(direction), str(direction))
        fig.add_trace(
            go.Scatter(
                x=grp["sim_time_s"],
                y=grp[y_col],
                name=label,
                mode="lines",
                connectgaps=False,
                line=dict(color=colors.get(str(direction), "#334155"), width=2.2),
                hovertemplate=f"<b>{label}</b><br>Elapsed: %{{x:.0f}} s<br>{y_label}: %{{y:.1f}}<extra></extra>",
            )
        )
    if not dir_ts.empty:
        _add_phase_shading(fig, run.warmup_s, run.measurement_s, float(dir_ts["sim_time_s"].max()))
    _add_selected_time_marker(fig, selected_t)
    fig.update_layout(
        **BASE_LAYOUT,
        height=320,
        xaxis=dict(title="Elapsed simulation time (s)", showgrid=True, gridcolor="#f1f5f9"),
        yaxis=dict(title=y_label, showgrid=True, gridcolor="#f1f5f9"),
    )
    return fig


def build_spacetime_heatmap(
    source_df: pd.DataFrame,
    direction: str,
    t_min: float,
    t_max: float,
    selected_t: float,
    *,
    is_cells: bool = False,
    events_df: pd.DataFrame | None = None,
    collisions_df: pd.DataFrame | None = None,
) -> go.Figure:
    """Time–space speed diagram (elapsed time s × corridor km) highlighting stop-and-go shock waves."""
    fig = go.Figure()
    if source_df.empty:
        fig.update_layout(**BASE_LAYOUT, title="No observations available")
        return fig

    km_col = "km_start" if is_cells else "start_km"
    sub = source_df[
        (source_df["direction"] == direction)
        & (source_df["sim_time_s"] >= t_min)
        & (source_df["sim_time_s"] <= t_max)
    ]
    if sub.empty:
        fig.update_layout(**BASE_LAYOUT, title="No observations in selected window")
        return fig

    pivot = sub.pivot_table(index=km_col, columns="sim_time_s", values="mean_speed_kmh", aggfunc="mean")
    pivot = pivot.sort_index()

    fig.add_trace(
        go.Heatmap(
            x=pivot.columns.to_numpy(dtype=float),
            y=pivot.index.to_numpy(dtype=float),
            z=pivot.to_numpy(dtype=float),
            zmin=15.0,
            zmax=90.0,
            colorscale=[
                [0.0, "#CC3311"],
                [0.45, "#E69F00"],
                [0.75, "#56B4E9"],
                [1.0, "#0072B2"],
            ],
            colorbar=dict(title="Speed (km/h)"),
            hoverongaps=False,
            hovertemplate="Elapsed: %{x:.0f} s<br>Position: km %{y:.2f}<br>Speed: %{z:.1f} km/h<extra></extra>",
        )
    )

    if events_df is not None and not events_df.empty:
        brakes = events_df[
            (events_df["event_type"] == "ani_fren")
            & (events_df["direction"] == direction)
            & (events_df["sim_time_s"] >= t_min)
            & (events_df["sim_time_s"] <= t_max)
        ]
        if not brakes.empty:
            # Map segment number S01..S19 -> approximate midpoint km
            seg_kms = []
            for sid in brakes["segment_id"]:
                try:
                    s_num = int(str(sid).split("_S")[1])
                    seg_kms.append((s_num - 0.5) * 0.5)
                except (IndexError, ValueError):
                    seg_kms.append(np.nan)
            fig.add_trace(
                go.Scatter(
                    x=brakes["sim_time_s"],
                    y=seg_kms,
                    mode="markers",
                    name="Sudden braking",
                    marker=dict(symbol="triangle-down", size=8, color="#0f172a", line=dict(width=1, color="#ffffff")),
                    hovertemplate="<b>Sudden braking</b><br>t=%{x:.1f} s · km %{y:.2f}<extra></extra>",
                )
            )

    if collisions_df is not None and not collisions_df.empty:
        cols = collisions_df[
            collisions_df["edge_id"].astype(str).str.startswith(direction)
            & (collisions_df["sim_time_s"] >= t_min)
            & (collisions_df["sim_time_s"] <= t_max)
        ]
        if not cols.empty:
            col_kms = []
            for _, row in cols.iterrows():
                try:
                    s_num = int(str(row["edge_id"]).split("_S")[1])
                    col_kms.append(((s_num - 1) * 500.0 + float(row["pos_m"])) / 1000.0)
                except (IndexError, ValueError):
                    col_kms.append(np.nan)
            fig.add_trace(
                go.Scatter(
                    x=cols["sim_time_s"],
                    y=col_kms,
                    mode="markers",
                    name="Collision",
                    marker=dict(symbol="x", size=10, color="#ffffff", line=dict(width=2, color="#dc2626")),
                    hovertemplate="<b>Collision</b><br>t=%{x:.1f} s · km %{y:.2f}<extra></extra>",
                )
            )

    if t_min <= selected_t <= t_max:
        fig.add_vline(x=selected_t, line_width=2, line_dash="dash", line_color="#0f172a")

    dir_title = "Eastbound (Ümitköy → Söğütözü)" if direction == "dogu" else "Westbound (Söğütözü → Ümitköy)"
    res_label = "100 m cells" if is_cells else "500 m segments"
    fig.update_layout(
        **BASE_LAYOUT,
        title=f"Space–Time Speed Diagram — {dir_title} ({res_label}, gray = No observation)",
        height=390,
        xaxis=dict(title="Elapsed simulation time (s)"),
        yaxis=dict(title="Distance from direction entry (km)"),
    )
    # Gray canvas behind NaN gaps in heatmap so missing observations show gray!
    fig.update_layout(plot_bgcolor="#e2e8f0")
    return fig


def build_spatial_profile_chart(profile_df: pd.DataFrame) -> go.Figure:
    """Mean and 10th-percentile speed along corridor distance (km)."""
    fig = go.Figure()
    if profile_df.empty:
        fig.update_layout(**BASE_LAYOUT, title="No spatial profile data")
        return fig

    colors = {"dogu": BRAND_COLORS["brand"], "bati": BRAND_COLORS["flow_unstable"]}
    for direction, grp in profile_df.groupby("direction"):
        grp_s = grp.sort_values("start_km")
        lbl = DIRECTION_SHORT.get(str(direction), str(direction))
        c = colors.get(str(direction), "#334155")
        fig.add_trace(
            go.Scatter(
                x=grp_s["start_km"],
                y=grp_s["mean_speed_kmh"],
                name=f"{lbl} mean speed",
                mode="lines+markers",
                line=dict(color=c, width=2.4),
                hovertemplate=f"<b>{lbl}</b><br>km %{{x:.1f}}<br>Mean speed: %{{y:.1f}} km/h<extra></extra>",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=grp_s["start_km"],
                y=grp_s["p10_speed_kmh"],
                name=f"{lbl} 10th-percentile speed",
                mode="lines",
                line=dict(color=c, width=1.4, dash="dash"),
                hovertemplate=f"<b>{lbl} (p10)</b><br>km %{{x:.1f}}<br>10th pct speed: %{{y:.1f}} km/h<extra></extra>",
            )
        )

    fig.update_layout(
        **BASE_LAYOUT,
        height=320,
        xaxis=dict(title="Corridor distance from direction entry (km)", showgrid=True, gridcolor="#f1f5f9"),
        yaxis=dict(title="Speed (km/h)", showgrid=True, gridcolor="#f1f5f9"),
    )
    return fig


def build_multi_seed_bar_chart(agg_df: pd.DataFrame, metric_col: str) -> go.Figure:
    """Grouped bar chart with ±1 std error bars across scenarios."""
    fig = go.Figure()
    mean_col = f"{metric_col} (mean)"
    std_col = f"{metric_col} (std)"
    if agg_df.empty or mean_col not in agg_df.columns:
        fig.update_layout(**BASE_LAYOUT, title="No aggregated scenario metrics")
        return fig

    fig.add_trace(
        go.Bar(
            x=agg_df["Scenario"],
            y=agg_df[mean_col],
            error_y=dict(type="data", array=agg_df[std_col], visible=True, color="#0f172a"),
            marker_color=BRAND_COLORS["brand"],
            customdata=agg_df[["Scenario name", "Seeds", "Demand (veh/h/dir)", "Chaos ratio"]].to_numpy(),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                f"{metric_col}: %{{y:.2f}}<br>"
                "Seeds: %{customdata[1]} · Demand: %{customdata[2]} veh/h/dir · Chaos: %{customdata[3]}<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        **BASE_LAYOUT,
        height=340,
        xaxis=dict(title="Scenario"),
        yaxis=dict(title=metric_col, showgrid=True, gridcolor="#f1f5f9"),
    )
    return fig


def build_chaos_sweep_chart(sweep_agg_df: pd.DataFrame, y_metric: str) -> go.Figure:
    """Plot chaos-ratio sweep (0.0 -> 1.0) split by demand level."""
    fig = go.Figure()
    mean_col = f"{y_metric} (mean)"
    std_col = f"{y_metric} (std)"
    if sweep_agg_df.empty or mean_col not in sweep_agg_df.columns:
        fig.update_layout(**BASE_LAYOUT, title="No chaos-sweep runs available")
        return fig

    palette = {4400: BRAND_COLORS["brand"], 5100: BRAND_COLORS["flow_congested"]}
    for demand_val, grp in sweep_agg_df.groupby("Demand (veh/h/dir)"):
        grp_s = grp.sort_values("Chaos ratio")
        lbl = f"{int(demand_val):,} veh/h/dir ({'High' if int(demand_val) >= 5000 else 'Medium-high'})"
        fig.add_trace(
            go.Scatter(
                x=grp_s["Chaos ratio"],
                y=grp_s[mean_col],
                error_y=dict(type="data", array=grp_s[std_col], visible=True),
                mode="lines+markers",
                name=lbl,
                line=dict(color=palette.get(int(demand_val), "#334155"), width=2.6),
                marker=dict(size=8),
                hovertemplate=f"<b>{lbl}</b><br>Chaos ratio: %{{x:.1f}}<br>{y_metric}: %{{y:.2f}}<extra></extra>",
            )
        )
    fig.update_layout(
        **BASE_LAYOUT,
        height=350,
        xaxis=dict(title="Driver chaos ratio (aggressive driver share, 0.0–1.0)", dtick=0.2, showgrid=True, gridcolor="#f1f5f9"),
        yaxis=dict(title=y_metric, showgrid=True, gridcolor="#f1f5f9"),
    )
    return fig


def build_run_overlay_timeseries(
    run_series: dict[str, pd.DataFrame],
    y_col: str = "mean_speed_kmh",
    y_label: str = "Mean network speed (km/h)",
) -> go.Figure:
    """Overlay run-wide time series of two or more selected runs for direct comparison."""
    fig = go.Figure()
    palette = ["#0072B2", "#CC3311", "#E69F00", "#009E73", "#CC79A7", "#56B4E9"]
    for idx, (label, ts_df) in enumerate(run_series.items()):
        if ts_df.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=ts_df["sim_time_s"],
                y=ts_df[y_col],
                name=label,
                mode="lines",
                line=dict(color=palette[idx % len(palette)], width=2.2),
                hovertemplate=f"<b>{label}</b><br>Elapsed: %{{x:.0f}} s<br>{y_label}: %{{y:.2f}}<extra></extra>",
            )
        )
    fig.update_layout(
        **BASE_LAYOUT,
        height=340,
        xaxis=dict(title="Elapsed simulation time (s)", showgrid=True, gridcolor="#f1f5f9"),
        yaxis=dict(title=y_label, showgrid=True, gridcolor="#f1f5f9"),
    )
    return fig
