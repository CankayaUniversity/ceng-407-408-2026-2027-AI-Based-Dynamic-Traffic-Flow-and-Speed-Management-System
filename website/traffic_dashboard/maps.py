"""PyDeck map layer builders (CARTO basemap for georeferenced networks + local fallback)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk

from config import (
    CARTO_MAP_STYLES,
    HEATMAP_METRICS,
    NO_OBSERVATION_RGBA,
    VEHICLE_CLASS_COLORS,
)
from data_loader import NetworkData


# ---------------------------------------------------------------------------
# Color scales (distinct gray for missing observations; measured 0 is colored!)
# ---------------------------------------------------------------------------


def _lerp_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> list[int]:
    t_clamped = max(0.0, min(1.0, float(t)))
    return [
        int(round(c1[0] + (c2[0] - c1[0]) * t_clamped)),
        int(round(c1[1] + (c2[1] - c1[1]) * t_clamped)),
        int(round(c1[2] + (c2[2] - c1[2]) * t_clamped)),
        235,
    ]


def value_to_rgba(
    value: float | None,
    metric_key: str,
    has_observation: bool = True,
) -> list[int]:
    """Map an observed metric value to an RGBA color; missing observations map to gray.

    Explicitly treats measured 0.0 as a valid numeric observation (never gray).
    Uses a colour-blind-friendly ramp aligned with the site's Okabe-Ito tokens:
      - Speed: Congested (#CC3311 red-vermilion) -> Unstable (#E69F00 amber) -> Free-flow (#0072B2 blue)
      - Higher-is-worse metrics (occupancy, density, time loss, waiting): Low (#0072B2) -> Medium (#E69F00) -> High (#CC3311)
      - Flow: Low (#64A8D1) -> Medium (#0072B2) -> High (#004C7A)
    """
    if not has_observation or value is None or (isinstance(value, float) and math.isnan(value)):
        return list(NO_OBSERVATION_RGBA)

    spec = HEATMAP_METRICS.get(metric_key, HEATMAP_METRICS["mean_speed_kmh"])
    vmin = float(spec["vmin"])
    vmax = float(spec["vmax"])
    t = (float(value) - vmin) / max(vmax - vmin, 1e-6)
    t = max(0.0, min(1.0, t))

    red = (204, 51, 17)       # #CC3311 (congested / high load)
    amber = (230, 159, 0)     # #E69F00 (unstable / moderate)
    blue = (0, 114, 178)      # #0072B2 (free flow / low load)
    sky = (86, 180, 233)      # #56B4E9
    deep_blue = (0, 76, 122)  # #004C7A

    if metric_key == "mean_speed_kmh":
        # 0 km/h (valid measured stop) -> deep red; 50 km/h -> amber; 82+ km/h -> blue
        if t < 0.5:
            return _lerp_rgb(red, amber, t / 0.5)
        return _lerp_rgb(amber, blue, (t - 0.5) / 0.5)

    if metric_key == "flow_veh_h":
        if t < 0.5:
            return _lerp_rgb(sky, blue, t / 0.5)
        return _lerp_rgb(blue, deep_blue, (t - 0.5) / 0.5)

    # Higher-is-worse metrics (density, occupancy, time_loss_s, waiting_time_s)
    if t < 0.5:
        return _lerp_rgb(blue, amber, t / 0.5)
    return _lerp_rgb(amber, red, (t - 0.5) / 0.5)


def speed_to_vehicle_rgba(speed_kmh: float) -> list[int]:
    """Color a single vehicle by its instantaneous speed (km/h)."""
    return value_to_rgba(speed_kmh, "mean_speed_kmh", has_observation=True)


def render_legend_html(metric_key: str) -> str:
    """Return a clean zero-indent inline HTML legend with visible units and gray 'No observation' swatch."""
    spec = HEATMAP_METRICS.get(metric_key, HEATMAP_METRICS["mean_speed_kmh"])
    label = spec["label"]
    unit = spec["unit"]
    vmin = spec["vmin"]
    vmax = spec["vmax"]
    vmid = (vmin + vmax) / 2.0

    if metric_key == "mean_speed_kmh":
        grad = "linear-gradient(90deg, #CC3311 0%, #E69F00 50%, #0072B2 100%)"
        low_lbl = f"≤ {vmin:.0f} {unit} (0 valid)"
        mid_lbl = f"{vmid:.0f} {unit}"
        high_lbl = f"≥ {vmax:.0f} {unit}"
    elif metric_key == "flow_veh_h":
        grad = "linear-gradient(90deg, #56B4E9 0%, #0072B2 50%, #004C7A 100%)"
        low_lbl = f"{vmin:.0f} {unit}"
        mid_lbl = f"{vmid:.0f} {unit}"
        high_lbl = f"≥ {vmax:.0f} {unit}"
    else:
        grad = "linear-gradient(90deg, #0072B2 0%, #E69F00 50%, #CC3311 100%)"
        low_lbl = f"{vmin:.0f} {unit}"
        mid_lbl = f"{vmid:.1f} {unit}"
        high_lbl = f"≥ {vmax:.0f} {unit}"

    return (
        '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 18px;'
        'padding:8px 12px;border:1px solid #e2e8f0;border-radius:10px;background:#ffffff;font-size:12px;color:#0f172a;">'
        f'<span style="font-weight:700;white-space:nowrap;">{label} ({unit})</span>'
        '<div style="display:flex;flex-direction:column;gap:4px;flex:1;min-width:210px;max-width:420px;">'
        f'<div style="height:9px;width:100%;border-radius:999px;background:{grad};"></div>'
        '<div style="display:flex;justify-content:space-between;gap:8px;font-size:11px;color:#475569;">'
        f'<span>{low_lbl}</span><span>{mid_lbl}</span><span>{high_lbl}</span>'
        "</div></div>"
        '<div style="display:flex;align-items:center;gap:6px;white-space:nowrap;flex-shrink:0;">'
        '<span style="display:inline-block;width:14px;height:10px;border-radius:3px;background:#94a3b8;"></span>'
        '<span style="color:#475569;font-weight:500;">No observation</span>'
        "</div></div>"
    )


# ---------------------------------------------------------------------------
# View State Fitting
# ---------------------------------------------------------------------------


def fit_network_view_state(
    network: NetworkData,
    focus_lon: float | None = None,
    focus_lat: float | None = None,
    focus_zoom: float | None = None,
) -> pdk.ViewState:
    """Compute a PyDeck ViewState fitted to the actual network geographic bounds."""
    if focus_lon is not None and focus_lat is not None:
        return pdk.ViewState(
            longitude=float(focus_lon),
            latitude=float(focus_lat),
            zoom=float(focus_zoom if focus_zoom is not None else 13.8),
            pitch=0,
            bearing=0,
        )

    if network.geo_bounds is not None:
        min_lon, min_lat, max_lon, max_lat = network.geo_bounds
        center_lon = (min_lon + max_lon) / 2.0
        center_lat = (min_lat + max_lat) / 2.0
        lon_span = max(max_lon - min_lon, 1e-4)
        lat_span = max(max_lat - min_lat, 1e-4)
        # Estimate web-mercator zoom fitting corridor width comfortably in split-column layouts
        zoom_lon = math.log2(360.0 / (lon_span * 1.85))
        zoom_lat = math.log2(180.0 / (lat_span * 2.4))
        zoom = max(10.0, min(14.5, min(zoom_lon, zoom_lat)))
        return pdk.ViewState(longitude=center_lon, latitude=center_lat, zoom=round(zoom, 2), pitch=0, bearing=0)

    return pdk.ViewState(longitude=32.76, latitude=39.91, zoom=12.0, pitch=0, bearing=0)


# ---------------------------------------------------------------------------
# Road & Layer Builders
# ---------------------------------------------------------------------------


def _fmt_metric(val: Any, fmt: str, observed: bool = True) -> str:
    if not observed or val is None or (isinstance(val, float) and math.isnan(val)):
        return "No observation"
    return fmt.format(float(val))


def build_edge_layer_records(
    network: NetworkData,
    interval_df: pd.DataFrame | None,
    metric_key: str = "mean_speed_kmh",
    selected_edge_id: str | None = None,
    connected_edge_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Prepare PathLayer records for every SUMO road edge with formatted English tooltips."""
    by_edge: dict[str, pd.Series] = {}
    if interval_df is not None and not interval_df.empty:
        for _, row in interval_df.iterrows():
            by_edge[str(row["segment_id"])] = row

    spec = HEATMAP_METRICS.get(metric_key, HEATMAP_METRICS["mean_speed_kmh"])
    connected_set = connected_edge_ids or set()
    records: list[dict[str, Any]] = []

    for eid in network.edge_order:
        edge = network.edges[eid]
        row = by_edge.get(eid)
        if row is not None:
            has_obs = bool(row.get("has_observation", False))
            # For speed, missing observation when sampledSeconds==0 -> gray "No observation"
            # For flow/density/occupancy/time_loss/waiting_time, if sampledSeconds==0 we still
            # mark no speed observation clearly and show actual recorded values or No observation.
            val = row.get(metric_key)
            metric_observed = has_obs if metric_key == "mean_speed_kmh" else (pd.notna(val) and has_obs)
            color = value_to_rgba(float(val) if pd.notna(val) else None, metric_key, has_observation=metric_observed)
            speed_str = _fmt_metric(row.get("mean_speed_kmh"), "{:.1f} km/h", has_obs)
            flow_str = _fmt_metric(row.get("flow_veh_h"), "{:.0f} veh/h", pd.notna(row.get("flow_veh_h")))
            dens_str = _fmt_metric(row.get("density_veh_km_lane"), "{:.1f} veh/km/lane", pd.notna(row.get("density_veh_km_lane")))
            occ_str = _fmt_metric(row.get("occupancy_pct"), "{:.1f}%", pd.notna(row.get("occupancy_pct")))
            tl_str = _fmt_metric(row.get("time_loss_s"), "{:.1f} s", pd.notna(row.get("time_loss_s")))
            wt_str = _fmt_metric(row.get("waiting_time_s"), "{:.2f} s", pd.notna(row.get("waiting_time_s")))
            metric_str = _fmt_metric(val, spec["fmt"], metric_observed)
        else:
            color = list(NO_OBSERVATION_RGBA)
            speed_str = flow_str = dens_str = occ_str = tl_str = wt_str = metric_str = "No observation"

        width_m = 11.0
        if selected_edge_id and eid == selected_edge_id:
            width_m = 18.0
        elif eid in connected_set:
            width_m = 15.0

        records.append(
            {
                "edge_id": eid,
                "label": eid,
                "direction_label": edge.direction_label,
                "km_span": f"km {edge.start_m / 1000:.2f}–{edge.end_m / 1000:.2f}",
                "length_m": f"{edge.length_m:.1f} m",
                "lanes": edge.num_lanes,
                "speed_limit": f"{edge.speed_limit_kmh:.0f} km/h",
                "metric_name": spec["label"],
                "metric_display": metric_str,
                "speed_display": speed_str,
                "flow_display": flow_str,
                "density_display": dens_str,
                "occupancy_display": occ_str,
                "time_loss_display": tl_str,
                "waiting_display": wt_str,
                "path": edge.shape_geo,
                "color": color,
                "width_m": width_m,
            }
        )
    return records


def build_cell_layer_records(
    cell_geoms: list[dict[str, Any]],
    cell_interval_df: pd.DataFrame | None,
    metric_key: str = "mean_speed_kmh",
) -> list[dict[str, Any]]:
    """Prepare PathLayer records for 100 m E2 detector cells."""
    by_cell: dict[str, pd.Series] = {}
    if cell_interval_df is not None and not cell_interval_df.empty:
        for _, row in cell_interval_df.iterrows():
            by_cell[str(row["cell_id"])] = row

    spec = HEATMAP_METRICS.get(metric_key, HEATMAP_METRICS["mean_speed_kmh"])
    records: list[dict[str, Any]] = []
    for geom in cell_geoms:
        cid = geom["cell_id"]
        row = by_cell.get(cid)
        if row is not None:
            has_obs = pd.notna(row.get("mean_speed_kmh"))
            val = row.get(metric_key)
            obs = has_obs if metric_key == "mean_speed_kmh" else (pd.notna(val) and has_obs)
            color = value_to_rgba(float(val) if pd.notna(val) else None, metric_key, has_observation=obs)
            speed_str = _fmt_metric(row.get("mean_speed_kmh"), "{:.1f} km/h", has_obs)
            dens_str = _fmt_metric(row.get("density_veh_km_lane"), "{:.1f} veh/km/lane", pd.notna(row.get("density_veh_km_lane")))
            metric_str = _fmt_metric(val, spec["fmt"], obs)
        else:
            color = list(NO_OBSERVATION_RGBA)
            speed_str = dens_str = metric_str = "No observation"

        records.append(
            {
                "edge_id": geom["segment_id"],
                "cell_id": cid,
                "label": f"{cid} ({geom['segment_id']})",
                "direction_label": geom["direction_label"],
                "km_span": f"km {geom['km_start']:.2f} ({geom['length_m']:.0f} m cell)",
                "metric_name": spec["label"],
                "metric_display": metric_str,
                "speed_display": speed_str,
                "flow_display": "Segment-level only",
                "density_display": dens_str,
                "occupancy_display": "Segment-level only",
                "time_loss_display": "Segment-level only",
                "waiting_display": "Segment-level only",
                "path": geom["path"],
                "color": color,
                "width_m": 11.5,
            }
        )
    return records


def build_corridor_deck(
    network: NetworkData,
    interval_df: pd.DataFrame | None = None,
    *,
    metric_key: str = "mean_speed_kmh",
    map_theme: str = "Light",
    selected_edge_id: str | None = None,
    connected_edge_ids: set[str] | None = None,
    selected_junction_id: str | None = None,
    show_junctions: bool = False,
    cell_geoms: list[dict[str, Any]] | None = None,
    cell_interval_df: pd.DataFrame | None = None,
    use_cells: bool = False,
    vehicles_df: pd.DataFrame | None = None,
    vehicle_color_mode: str = "Speed (km/h)",
    events_df: pd.DataFrame | None = None,
    collisions_df: pd.DataFrame | None = None,
    selected_t: float | None = None,
    focus_lon: float | None = None,
    focus_lat: float | None = None,
    focus_zoom: float | None = None,
) -> pdk.Deck:
    """Assemble a PyDeck Deck with CARTO basemap, road segments, optional vehicles, and highlights."""
    layers: list[pdk.Layer] = []

    # 1. Highlight casing under selected edge / connected edges
    if selected_edge_id and selected_edge_id in network.edges:
        sel_edge = network.edges[selected_edge_id]
        halo_color = [250, 204, 21, 240] if map_theme == "Dark" else [15, 23, 42, 230]
        layers.append(
            pdk.Layer(
                "PathLayer",
                id="selected_edge_halo",
                data=[{"path": sel_edge.shape_geo, "edge_id": sel_edge.edge_id, "color": halo_color, "width_m": 28}],
                get_path="path",
                get_color="color",
                width_units="meters",
                get_width="width_m",
                width_min_pixels=9,
                width_max_pixels=28,
                cap_rounded=True,
                joint_rounded=True,
                pickable=False,
            )
        )

    if connected_edge_ids:
        conn_data = [
            {"path": network.edges[eid].shape_geo, "edge_id": eid, "color": [56, 189, 248, 220], "width_m": 22}
            for eid in connected_edge_ids
            if eid in network.edges and eid != selected_edge_id
        ]
        if conn_data:
            layers.append(
                pdk.Layer(
                    "PathLayer",
                    id="connected_edges_halo",
                    data=conn_data,
                    get_path="path",
                    get_color="color",
                    width_units="meters",
                    get_width="width_m",
                    width_min_pixels=7,
                    width_max_pixels=22,
                    cap_rounded=True,
                    joint_rounded=True,
                    pickable=False,
                )
            )

    # 2. Primary road layer (500 m segments or 100 m cells)
    if use_cells and cell_geoms:
        road_data = build_cell_layer_records(cell_geoms, cell_interval_df, metric_key=metric_key)
    else:
        road_data = build_edge_layer_records(
            network,
            interval_df,
            metric_key=metric_key,
            selected_edge_id=selected_edge_id,
            connected_edge_ids=connected_edge_ids,
        )

    layers.append(
        pdk.Layer(
            "PathLayer",
            id="road_segments",
            data=road_data,
            get_path="path",
            get_color="color",
            width_units="meters",
            get_width="width_m",
            width_min_pixels=4,
            width_max_pixels=22,
            cap_rounded=True,
            joint_rounded=True,
            pickable=True,
            auto_highlight=True,
            highlight_color=[255, 255, 255, 110],
        )
    )

    # 3. Optional junction layer (subtle dots for all junctions + distinct halo for selected junction)
    if show_junctions and network.junctions:
        j_records = []
        sel_j_records = []
        for jid, jinfo in network.junctions.items():
            if jinfo.lon is None or jinfo.lat is None:
                continue
            is_sel = jid == selected_junction_id
            rec = {
                "junction_id": jid,
                "label": f"Junction {jid}",
                "direction_label": f"Type: {jinfo.junction_type} · TL: {'Yes' if jinfo.has_traffic_light else 'None'}",
                "km_span": f"In: {', '.join(jinfo.incoming_edges) or 'None'} | Out: {', '.join(jinfo.outgoing_edges) or 'None'}",
                "metric_name": "Connections",
                "metric_display": f"{len(jinfo.connections)} lane connections",
                "speed_display": "—",
                "flow_display": "—",
                "density_display": "—",
                "occupancy_display": "—",
                "time_loss_display": "—",
                "lon": jinfo.lon,
                "lat": jinfo.lat,
                "radius": 18 if is_sel else 7,
                "fill_color": [250, 204, 21, 250]
                if is_sel
                else ([226, 232, 240, 175] if map_theme == "Dark" else [15, 23, 42, 145]),
                "line_color": [204, 51, 17, 255] if is_sel else [255, 255, 255, 200],
            }
            j_records.append(rec)
            if is_sel:
                sel_j_records.append(rec)

        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                id="junctions",
                data=j_records,
                get_position="[lon, lat]",
                get_radius="radius",
                radius_units="meters",
                radius_min_pixels=2.2,
                radius_max_pixels=5.5,
                get_fill_color="fill_color",
                get_line_color="line_color",
                stroked=True,
                line_width_min_pixels=1,
                pickable=True,
                auto_highlight=True,
            )
        )
        if sel_j_records:
            layers.append(
                pdk.Layer(
                    "ScatterplotLayer",
                    id="selected_junction_highlight",
                    data=sel_j_records,
                    get_position="[lon, lat]",
                    get_radius=24,
                    radius_units="meters",
                    radius_min_pixels=7,
                    radius_max_pixels=13,
                    get_fill_color=[250, 204, 21, 250],
                    get_line_color=[204, 51, 17, 255],
                    stroked=True,
                    line_width_min_pixels=2.5,
                    pickable=False,
                )
            )

    # 4. Active sudden-braking events or collisions near selected timestamp
    incident_records: list[dict[str, Any]] = []
    if events_df is not None and not events_df.empty and selected_t is not None:
        near_ev = events_df[
            (events_df["event_type"] == "ani_fren")
            & (events_df["sim_time_s"] >= selected_t - 20.0)
            & (events_df["sim_time_s"] <= selected_t + 5.0)
        ]
        for _, ev in near_ev.iterrows():
            einfo = network.edges.get(str(ev["segment_id"]))
            if einfo is None:
                continue
            incident_records.append(
                {
                    "label": f"Sudden braking · {einfo.edge_id}",
                    "direction_label": einfo.direction_label,
                    "km_span": f"t = {float(ev['sim_time_s']):.1f} s",
                    "metric_name": "Event",
                    "metric_display": str(ev.get("details", "Sudden braking")),
                    "speed_display": "10 km/h target",
                    "flow_display": "—",
                    "density_display": "—",
                    "occupancy_display": "—",
                    "time_loss_display": "—",
                    "lon": einfo.midpoint_geo[0],
                    "lat": einfo.midpoint_geo[1],
                    "color": [230, 159, 0, 235],
                    "radius": 38,
                }
            )
    if collisions_df is not None and not collisions_df.empty and selected_t is not None:
        near_col = collisions_df[
            (collisions_df["sim_time_s"] >= selected_t - 60.0)
            & (collisions_df["sim_time_s"] <= selected_t + 10.0)
        ]
        for _, col in near_col.iterrows():
            if pd.isna(col["lon"]) or pd.isna(col["lat"]):
                continue
            incident_records.append(
                {
                    "label": f"Collision ({col['collision_type']}) · {col['edge_id']}",
                    "direction_label": f"{col['collider_class']} → {col['victim_class']}",
                    "km_span": f"t = {float(col['sim_time_s']):.1f} s · lane {col['lane']}",
                    "metric_name": "Impact speeds",
                    "metric_display": f"{col['collider_speed_kmh']} / {col['victim_speed_kmh']} km/h",
                    "speed_display": f"{col['collider_speed_kmh']} km/h",
                    "flow_display": "—",
                    "density_display": "—",
                    "occupancy_display": "—",
                    "time_loss_display": "—",
                    "lon": float(col["lon"]),
                    "lat": float(col["lat"]),
                    "color": [220, 38, 38, 250],
                    "radius": 45,
                }
            )

    if incident_records:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                id="incidents",
                data=incident_records,
                get_position="[lon, lat]",
                get_radius="radius",
                radius_units="meters",
                radius_min_pixels=6,
                radius_max_pixels=18,
                get_fill_color="color",
                get_line_color=[255, 255, 255, 240],
                stroked=True,
                line_width_min_pixels=2,
                pickable=True,
            )
        )

    # 5. Recorded vehicle positions layer (when trajectories.csv.gz exists for this run & t)
    if vehicles_df is not None and not vehicles_df.empty:
        vdf = vehicles_df.copy()
        if vehicle_color_mode == "Vehicle class":
            colors = [VEHICLE_CLASS_COLORS.get(str(c), VEHICLE_CLASS_COLORS["Other"]) for c in vdf["vehicle_class"]]
        else:
            colors = [speed_to_vehicle_rgba(float(s)) for s in vdf["speed_kmh"]]

        veh_records = [
            {
                "label": f"Vehicle {vid} ({vcls})",
                "direction_label": f"{vdir} · Lane {int(vln)}",
                "km_span": f"km {float(vkm):.3f}",
                "metric_name": "Vehicle speed",
                "metric_display": f"{float(vspd):.1f} km/h",
                "speed_display": f"{float(vspd):.1f} km/h",
                "flow_display": "—",
                "density_display": "—",
                "occupancy_display": "—",
                "time_loss_display": "—",
                "lon": float(vlon),
                "lat": float(vlat),
                "color": col,
            }
            for vid, vcls, vdir, vln, vkm, vspd, vlon, vlat, col in zip(
                vdf["vehicle_id"],
                vdf["vehicle_class"],
                vdf["direction"],
                vdf["lane"],
                vdf["km"],
                vdf["speed_kmh"],
                vdf["lon"],
                vdf["lat"],
                colors,
            )
        ]
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                id="vehicles",
                data=veh_records,
                get_position="[lon, lat]",
                get_radius=4.2,
                radius_units="meters",
                radius_min_pixels=2.8,
                radius_max_pixels=8,
                get_fill_color="color",
                get_line_color=[15, 23, 42, 180],
                stroked=True,
                line_width_min_pixels=1,
                pickable=True,
            )
        )

    view_state = fit_network_view_state(network, focus_lon=focus_lon, focus_lat=focus_lat, focus_zoom=focus_zoom)
    map_provider = "carto" if network.is_georeferenced else None
    map_style = ("dark" if map_theme == "Dark" else "light") if network.is_georeferenced else None

    tooltip = {
        "html": (
            "<div style='font-family:system-ui,sans-serif;font-size:12px;line-height:1.45;'>"
            "<div style='font-weight:700;font-size:13px;margin-bottom:2px;'>{label}</div>"
            "<div style='color:#cbd5e1;margin-bottom:4px;'>{direction_label} · {km_span}</div>"
            "<div><b>{metric_name}:</b> {metric_display}</div>"
            "<div><b>Speed:</b> {speed_display} · <b>Flow:</b> {flow_display}</div>"
            "<div><b>Density:</b> {density_display} · <b>Occupancy:</b> {occupancy_display}</div>"
            "<div><b>Time loss:</b> {time_loss_display}</div>"
            "</div>"
        ),
        "style": {
            "backgroundColor": "#0b1220",
            "color": "#f8fafc",
            "borderRadius": "8px",
            "border": "1px solid #334155",
            "padding": "8px 10px",
        },
    }

    return pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_provider=map_provider,
        map_style=map_style,
        tooltip=tooltip,
    )


def build_local_network_figure(
    network: NetworkData,
    interval_df: pd.DataFrame | None = None,
    metric_key: str = "mean_speed_kmh",
    selected_edge_id: str | None = None,
) -> go.Figure:
    """Fallback local-coordinate (x, y in meters) Plotly map when a network has no geographic reference."""
    records = build_edge_layer_records(network, interval_df, metric_key=metric_key, selected_edge_id=selected_edge_id)
    fig = go.Figure()
    for rec in records:
        edge = network.edges[rec["edge_id"]]
        xs = [p[0] for p in edge.shape_xy]
        ys = [p[1] for p in edge.shape_xy]
        r, g, b, _ = rec["color"]
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line=dict(color=f"rgb({r},{g},{b})", width=6 if rec["edge_id"] == selected_edge_id else 3),
                name=rec["edge_id"],
                hovertemplate=(
                    f"<b>{rec['edge_id']}</b><br>{rec['direction_label']} ({rec['km_span']})<br>"
                    f"{rec['metric_name']}: {rec['metric_display']}<extra></extra>"
                ),
                showlegend=False,
            )
        )
    fig.update_layout(
        title="Local-Coordinate Network View (no geographic projection)",
        xaxis_title="X (m)",
        yaxis_title="Y (m)",
        yaxis_scaleanchor="x",
        height=460,
        margin=dict(l=40, r=20, t=40, b=40),
        plot_bgcolor="#f8fafc",
    )
    return fig
