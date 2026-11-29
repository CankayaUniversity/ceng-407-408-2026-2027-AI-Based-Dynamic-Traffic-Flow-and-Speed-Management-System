"""Read-only data adapter for ./sumo-eskisehir-road/ network and simulation outputs.

All file paths are resolved relative to the repository/config location rather than
the terminal working directory. Original files under sumo-eskisehir-road/ are never
modified.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import (
    CONTROLLER_LABELS,
    DEFAULT_NET_FILE,
    DEFAULT_SEGMENTS_FILE,
    DIRECTION_LABELS,
    DIRECTION_SHORT,
    EVENT_TYPE_LABELS,
    OUTPUT_ROOT_CANDIDATES,
    VEHICLE_CLASS_LABELS,
    WAVE_TYPE_LABELS,
    normalize_scenario_code,
    scenario_display_meta,
)


# ---------------------------------------------------------------------------
# Coordinate conversion: WGS84 UTM Zone 36N -> Geographic (lon, lat)
# ---------------------------------------------------------------------------
# Documented in sumo-eskisehir-road/src/build_network.py (line 129) and
# sumo-eskisehir-road/docs/dataset_and_preprocessing_TR.md (lines 35, 106):
# coordinates were exported from OSM in UTM Zone 36N with normalization disabled.

ANKARA_UTM36N_BOUNDS = (400_000.0, 4_300_000.0, 600_000.0, 4_600_000.0)


def utm_to_wgs84(easting: float, northing: float, zone: int = 36, northern: bool = True) -> tuple[float, float]:
    """Convert WGS84 UTM (easting, northing) in meters to (lon, lat) in degrees."""
    a = 6378137.0
    e2 = 0.00669437999014
    e_prime2 = e2 / (1.0 - e2)
    k0 = 0.9996

    x = easting - 500000.0
    y = northing if northern else northing - 10_000_000.0

    m_val = y / k0
    mu = m_val / (a * (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0))
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))

    j1 = 3.0 * e1 / 2.0 - 27.0 * e1**3 / 32.0
    j2 = 21.0 * e1**2 / 16.0 - 55.0 * e1**4 / 32.0
    j3 = 151.0 * e1**3 / 96.0
    j4 = 1097.0 * e1**4 / 512.0

    fp = mu + j1 * math.sin(2.0 * mu) + j2 * math.sin(4.0 * mu) + j3 * math.sin(6.0 * mu) + j4 * math.sin(8.0 * mu)

    sin_fp = math.sin(fp)
    cos_fp = math.cos(fp)
    tan_fp = math.tan(fp)

    c1 = e_prime2 * cos_fp**2
    t1 = tan_fp**2
    r1 = a * (1.0 - e2) / (1.0 - e2 * sin_fp**2) ** 1.5
    n1 = a / math.sqrt(1.0 - e2 * sin_fp**2)
    d = x / (n1 * k0)

    lat_rad = fp - (n1 * tan_fp / r1) * (
        d**2 / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1**2 - 9.0 * e_prime2) * d**4 / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1**2 - 252.0 * e_prime2 - 3.0 * c1**2) * d**6 / 720.0
    )
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)
    lon_rad = lon0_rad + (
        d
        - (1.0 + 2.0 * t1 + c1) * d**3 / 6.0
        + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1**2 + 8.0 * e_prime2 + 24.0 * t1**2) * d**5 / 120.0
    ) / cos_fp

    return math.degrees(lon_rad), math.degrees(lat_rad)


def utm_arrays_to_wgs84(eastings: np.ndarray, northings: np.ndarray, zone: int = 36) -> tuple[np.ndarray, np.ndarray]:
    """Vectorized WGS84 UTM Zone N (easting, northing) -> (lon, lat) arrays."""
    a = 6378137.0
    e2 = 0.00669437999014
    e_prime2 = e2 / (1.0 - e2)
    k0 = 0.9996

    x = eastings.astype(np.float64) - 500000.0
    y = northings.astype(np.float64)

    m_val = y / k0
    mu = m_val / (a * (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0))
    e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))

    j1 = 3.0 * e1 / 2.0 - 27.0 * e1**3 / 32.0
    j2 = 21.0 * e1**2 / 16.0 - 55.0 * e1**4 / 32.0
    j3 = 151.0 * e1**3 / 96.0
    j4 = 1097.0 * e1**4 / 512.0

    fp = mu + j1 * np.sin(2.0 * mu) + j2 * np.sin(4.0 * mu) + j3 * np.sin(6.0 * mu) + j4 * np.sin(8.0 * mu)

    sin_fp = np.sin(fp)
    cos_fp = np.cos(fp)
    tan_fp = np.tan(fp)

    c1 = e_prime2 * cos_fp**2
    t1 = tan_fp**2
    denom = 1.0 - e2 * sin_fp**2
    r1 = a * (1.0 - e2) / np.power(denom, 1.5)
    n1 = a / np.sqrt(denom)
    d = x / (n1 * k0)

    lat_rad = fp - (n1 * tan_fp / r1) * (
        d**2 / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1**2 - 9.0 * e_prime2) * d**4 / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1**2 - 252.0 * e_prime2 - 3.0 * c1**2) * d**6 / 720.0
    )
    lon0_rad = math.radians((zone - 1) * 6 - 180 + 3)
    lon_rad = lon0_rad + (
        d
        - (1.0 + 2.0 * t1 + c1) * d**3 / 6.0
        + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1**2 + 8.0 * e_prime2 + 24.0 * t1**2) * d**5 / 120.0
    ) / cos_fp

    return np.degrees(lon_rad), np.degrees(lat_rad)


def _parse_shape(shape_str: str) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    if not shape_str:
        return pts
    for pair in shape_str.strip().split():
        parts = pair.split(",")
        if len(parts) >= 2:
            pts.append((float(parts[0]), float(parts[1])))
    return pts


def _detect_utm_zone(proj_param: str, conv_boundary: tuple[float, float, float, float]) -> int | None:
    """Determine usable UTM zone from SUMO location header or documented Ankara UTM 36N bounds."""
    if proj_param and proj_param != "!":
        # Parse explicit +zone=XX from PROJ string (e.g. "+proj=utm +zone=36 ...")
        for token in proj_param.split():
            if token.startswith("+zone="):
                try:
                    return int(token.split("=", 1)[1])
                except ValueError:
                    pass
    # If netconvert wrote projParameter="!" with --offset.disable-normalization true
    # while keeping documented Ankara UTM 36N coordinates:
    xmin, ymin, xmax, ymax = conv_boundary
    b_xmin, b_ymin, b_xmax, b_ymax = ANKARA_UTM36N_BOUNDS
    if b_xmin <= xmin <= xmax <= b_xmax and b_ymin <= ymin <= ymax <= b_ymax:
        return 36
    return None


def _cumulative_distances(pts: list[tuple[float, float]]) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    if len(arr) < 2:
        return np.array([0.0], dtype=np.float64)
    diffs = np.diff(arr, axis=0)
    seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
    return np.concatenate(([0.0], np.cumsum(seg_lens)))


def _slice_polyline_xy(pts: list[tuple[float, float]], d_start: float, d_end: float) -> list[tuple[float, float]]:
    """Extract sub-polyline between arc-length distances d_start and d_end."""
    if len(pts) < 2:
        return pts
    cum = _cumulative_distances(pts)
    total = float(cum[-1])
    if total <= 0:
        return pts
    d0 = max(0.0, min(d_start, total))
    d1 = max(d0, min(d_end, total))

    def interp_at(dist: float) -> tuple[float, float]:
        idx = int(np.searchsorted(cum, dist, side="right")) - 1
        idx = max(0, min(idx, len(pts) - 2))
        seg_len = cum[idx + 1] - cum[idx]
        t = (dist - cum[idx]) / seg_len if seg_len > 1e-9 else 0.0
        x = pts[idx][0] + t * (pts[idx + 1][0] - pts[idx][0])
        y = pts[idx][1] + t * (pts[idx + 1][1] - pts[idx][1])
        return (x, y)

    out = [interp_at(d0)]
    for i in range(1, len(pts) - 1):
        if d0 < cum[i] < d1:
            out.append(pts[i])
    out.append(interp_at(d1))
    return out


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class EdgeInfo:
    edge_id: str
    from_node: str
    to_node: str
    direction: str
    direction_label: str
    direction_short: str
    order: int
    start_m: float
    end_m: float
    length_m: float
    num_lanes: int
    speed_limit_kmh: float
    upstream_id: str | None
    downstream_id: str | None
    shape_xy: list[tuple[float, float]]
    shape_geo: list[list[float]]  # [[lon, lat], ...] or [[x, y], ...] if local
    midpoint_geo: tuple[float, float]
    midpoint_xy: tuple[float, float]
    lane_ids: list[str]
    lane_shapes_xy: dict[int, list[tuple[float, float]]]


@dataclass
class JunctionInfo:
    junction_id: str
    junction_type: str
    x: float
    y: float
    lon: float | None
    lat: float | None
    incoming_edges: list[str]
    outgoing_edges: list[str]
    connections: list[dict[str, Any]]
    has_traffic_light: bool
    tl_program: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class NetworkData:
    net_path: Path
    segments_path: Path | None
    is_georeferenced: bool
    utm_zone: int | None
    proj_note: str
    net_offset: tuple[float, float]
    conv_boundary: tuple[float, float, float, float]
    geo_bounds: tuple[float, float, float, float] | None  # min_lon, min_lat, max_lon, max_lat
    edges: dict[str, EdgeInfo]
    edge_order: list[str]
    junctions: dict[str, JunctionInfo]
    traffic_lights: dict[str, list[dict[str, Any]]]
    # Precomputed lane polylines per (direction, lane_idx) for fast trajectory -> (lon, lat) mapping
    corridor_lane_polylines: dict[tuple[str, int], dict[str, np.ndarray]] = field(default_factory=dict)


@dataclass
class RunDescriptor:
    run_key: str  # e.g. "1.7/uncontrolled_s4" or "sweep/c020_high/uncontrolled_s1"
    run_dir: Path
    scenario_code: str  # canonical e.g. "1.7" or "sweep/c020_high"
    scenario_title: str
    scenario_group: str
    controller: str  # normalized e.g. "uncontrolled"
    controller_label: str
    seed: int
    compliance: float
    demand_east_vph: int
    demand_west_vph: int
    demand_label: str
    drivers_label: str
    event_label: str
    chaos_ratio: float | None
    has_trajectories: bool
    has_edgedata: bool
    has_segment_metrics: bool
    has_cell_metrics: bool
    has_fcd: bool
    has_statistics: bool
    warmup_s: float
    measurement_s: float
    drain_s: float
    step_length_s: float
    road_agg_period_s: float
    fcd_period_s: float | None
    fcd_has_positions: bool
    trajectory_period_s: float | None
    summary: dict[str, Any]
    planned_demand_vehicles: int | None

    @property
    def display_label(self) -> str:
        traj_tag = " · 1s trajectories" if self.has_trajectories else ""
        return f"{self.scenario_code} | seed {self.seed} | {self.scenario_title.split('—', 1)[-1].strip()}{traj_tag}"


# ---------------------------------------------------------------------------
# Network Loader
# ---------------------------------------------------------------------------


def load_network(
    net_path: Path = DEFAULT_NET_FILE,
    segments_path: Path = DEFAULT_SEGMENTS_FILE,
) -> NetworkData:
    """Parse SUMO .net.xml and optional .segments.json into structured NetworkData."""
    if not net_path.exists():
        raise FileNotFoundError(f"SUMO network file not found: {net_path}")

    seg_meta: dict[str, dict[str, Any]] = {}
    if segments_path and segments_path.exists():
        raw_seg = json.loads(segments_path.read_text(encoding="utf-8"))
        for s in raw_seg.get("segmentler", []):
            seg_meta[s["segment_id"]] = s

    tree = ET.parse(net_path)
    root = tree.getroot()

    loc = root.find("location")
    net_offset = (0.0, 0.0)
    conv_boundary = (0.0, 0.0, 0.0, 0.0)
    proj_param = "!"
    if loc is not None:
        ox, oy = (float(v) for v in loc.get("netOffset", "0,0").split(","))
        net_offset = (ox, oy)
        cb = [float(v) for v in loc.get("convBoundary", "0,0,0,0").split(",")]
        if len(cb) == 4:
            conv_boundary = (cb[0], cb[1], cb[2], cb[3])
        proj_param = loc.get("projParameter", "!")

    utm_zone = _detect_utm_zone(proj_param, conv_boundary)
    is_georef = utm_zone is not None
    if proj_param and proj_param != "!" and is_georef:
        proj_note = f"SUMO network projection: UTM Zone {utm_zone}N ({proj_param})"
    elif is_georef:
        proj_note = (
            f"UTM Zone {utm_zone}N (EPSG:326{utm_zone:02d}, un-normalized OSM coordinates "
            "as documented in sumo-eskisehir-road/src/build_network.py)"
        )
    else:
        proj_note = "Local SUMO coordinates (no geographic projection available)"

    def to_geo(x: float, y: float) -> tuple[float, float]:
        if is_georef and utm_zone is not None:
            return utm_to_wgs84(x - net_offset[0], y - net_offset[1], zone=utm_zone)
        return (x, y)

    # Parse traffic lights (if any exist in the network)
    traffic_lights: dict[str, list[dict[str, Any]]] = {}
    for tl in root.findall("tlLogic"):
        tl_id = tl.get("id", "")
        phases = []
        for idx, ph in enumerate(tl.findall("phase")):
            phases.append(
                {
                    "phase_index": idx,
                    "duration_s": float(ph.get("duration", 0.0)),
                    "state": ph.get("state", ""),
                    "tl_type": tl.get("type", ""),
                    "program_id": tl.get("programID", "0"),
                }
            )
        traffic_lights[tl_id] = phases

    # Parse normal edges
    edges: dict[str, EdgeInfo] = {}
    incoming_by_node: dict[str, list[str]] = {}
    outgoing_by_node: dict[str, list[str]] = {}

    for edge_el in root.findall("edge"):
        if edge_el.get("function") == "internal":
            continue
        eid = edge_el.get("id", "")
        from_node = edge_el.get("from", "")
        to_node = edge_el.get("to", "")
        lanes = edge_el.findall("lane")
        lane_ids = [ln.get("id", "") for ln in lanes]
        lane_shapes_xy: dict[int, list[tuple[float, float]]] = {}
        for ln in lanes:
            ln_idx = int(ln.get("index", 0))
            lane_shapes_xy[ln_idx] = _parse_shape(ln.get("shape", ""))

        shape_xy = _parse_shape(edge_el.get("shape", ""))
        if not shape_xy and 1 in lane_shapes_xy:
            shape_xy = lane_shapes_xy[1]
        elif not shape_xy and lane_shapes_xy:
            shape_xy = next(iter(lane_shapes_xy.values()))

        shape_geo = [[round(pt[0], 6), round(pt[1], 6)] for pt in (to_geo(x, y) for x, y in shape_xy)]

        # Midpoint along polyline
        if shape_xy:
            mid_idx = len(shape_xy) // 2
            mid_xy = shape_xy[mid_idx]
            mid_geo = to_geo(mid_xy[0], mid_xy[1])
        else:
            mid_xy = (0.0, 0.0)
            mid_geo = (0.0, 0.0)

        meta = seg_meta.get(eid, {})
        direction = meta.get("yon") or ("dogu" if eid.startswith("dogu") else ("bati" if eid.startswith("bati") else "unknown"))
        lane0 = lanes[0] if lanes else None
        xml_len = float(lane0.get("length", 0.0)) if lane0 is not None else 0.0
        xml_speed_kmh = round(float(lane0.get("speed", 0.0)) * 3.6, 2) if lane0 is not None else 0.0

        start_m = float(meta.get("bas_m", 0.0))
        end_m = float(meta.get("son_m", start_m + xml_len))
        order = int(meta.get("sira", 0))

        edges[eid] = EdgeInfo(
            edge_id=eid,
            from_node=from_node,
            to_node=to_node,
            direction=direction,
            direction_label=DIRECTION_LABELS.get(direction, direction),
            direction_short=DIRECTION_SHORT.get(direction, direction),
            order=order,
            start_m=start_m,
            end_m=end_m,
            length_m=round(xml_len if xml_len > 0 else float(meta.get("uzunluk_m", 0.0)), 2),
            num_lanes=len(lanes) if lanes else int(meta.get("serit", 1)),
            speed_limit_kmh=float(meta.get("yasal_limit_kmh", xml_speed_kmh)),
            upstream_id=meta.get("yukari_akis"),
            downstream_id=meta.get("asagi_akis"),
            shape_xy=shape_xy,
            shape_geo=shape_geo,
            midpoint_geo=mid_geo,
            midpoint_xy=mid_xy,
            lane_ids=lane_ids,
            lane_shapes_xy=lane_shapes_xy,
        )
        incoming_by_node.setdefault(to_node, []).append(eid)
        outgoing_by_node.setdefault(from_node, []).append(eid)

    # Parse non-internal connections by junction
    connections_by_node: dict[str, list[dict[str, Any]]] = {}
    for conn in root.findall("connection"):
        fr = conn.get("from", "")
        to = conn.get("to", "")
        if fr.startswith(":") or to.startswith(":"):
            continue
        if fr in edges:
            node_id = edges[fr].to_node
            connections_by_node.setdefault(node_id, []).append(
                {
                    "from_edge": fr,
                    "to_edge": to,
                    "from_lane": int(conn.get("fromLane", 0)),
                    "to_lane": int(conn.get("toLane", 0)),
                    "dir": conn.get("dir", ""),
                    "state": conn.get("state", ""),
                }
            )

    # Fill upstream/downstream from graph if segments.json wasn't present
    for eid, einfo in edges.items():
        if einfo.upstream_id is None and einfo.from_node in incoming_by_node:
            inc = incoming_by_node[einfo.from_node]
            if inc:
                einfo.upstream_id = inc[0]
        if einfo.downstream_id is None and einfo.to_node in outgoing_by_node:
            out = outgoing_by_node[einfo.to_node]
            if out:
                einfo.downstream_id = out[0]

    # Parse junctions
    junctions: dict[str, JunctionInfo] = {}
    for j_el in root.findall("junction"):
        jid = j_el.get("id", "")
        if jid.startswith(":"):
            continue
        jtype = j_el.get("type", "unknown")
        jx = float(j_el.get("x", 0.0))
        jy = float(j_el.get("y", 0.0))
        lon, lat = to_geo(jx, jy) if is_georef else (None, None)
        has_tl = jid in traffic_lights or "traffic_light" in jtype
        junctions[jid] = JunctionInfo(
            junction_id=jid,
            junction_type=jtype,
            x=jx,
            y=jy,
            lon=lon,
            lat=lat,
            incoming_edges=incoming_by_node.get(jid, []),
            outgoing_edges=outgoing_by_node.get(jid, []),
            connections=connections_by_node.get(jid, []),
            has_traffic_light=has_tl,
            tl_program=traffic_lights.get(jid, []),
        )

    # Sort edges logically: eastbound 1..N, then westbound 1..N
    edge_order = sorted(
        edges.keys(),
        key=lambda k: (0 if edges[k].direction == "dogu" else 1, edges[k].order, k),
    )

    # Compute geographic bounds
    geo_bounds = None
    if is_georef and edges:
        all_lons = [pt[0] for e in edges.values() for pt in e.shape_geo]
        all_lats = [pt[1] for e in edges.values() for pt in e.shape_geo]
        geo_bounds = (min(all_lons), min(all_lats), max(all_lons), max(all_lats))

    # Build continuous corridor lane polylines for fast trajectory km -> (lon, lat) interpolation
    corridor_lane_polylines: dict[tuple[str, int], dict[str, np.ndarray]] = {}
    for direction in ("dogu", "bati"):
        dir_edges = [edges[eid] for eid in edge_order if edges[eid].direction == direction]
        if not dir_edges:
            continue
        max_lanes = max(e.num_lanes for e in dir_edges)
        for lane_idx in range(max_lanes):
            km_pts: list[float] = []
            x_pts: list[float] = []
            y_pts: list[float] = []
            for e in dir_edges:
                pts = e.lane_shapes_xy.get(lane_idx) or e.shape_xy
                if len(pts) < 2:
                    continue
                cum = _cumulative_distances(pts)
                total = float(cum[-1])
                span_m = max(e.end_m - e.start_m, e.length_m)
                scale = (span_m / total) if total > 0 else 1.0
                for idx_pt, (px, py) in enumerate(pts):
                    km_val = (e.start_m + float(cum[idx_pt]) * scale) / 1000.0
                    if km_pts and km_val <= km_pts[-1] + 1e-6:
                        continue
                    km_pts.append(km_val)
                    x_pts.append(px)
                    y_pts.append(py)
            if km_pts:
                corridor_lane_polylines[(direction, lane_idx)] = {
                    "km": np.asarray(km_pts, dtype=np.float64),
                    "x": np.asarray(x_pts, dtype=np.float64),
                    "y": np.asarray(y_pts, dtype=np.float64),
                }

    return NetworkData(
        net_path=net_path,
        segments_path=segments_path if segments_path and segments_path.exists() else None,
        is_georeferenced=is_georef,
        utm_zone=utm_zone,
        proj_note=proj_note,
        net_offset=net_offset,
        conv_boundary=conv_boundary,
        geo_bounds=geo_bounds,
        edges=edges,
        edge_order=edge_order,
        junctions=junctions,
        traffic_lights=traffic_lights,
        corridor_lane_polylines=corridor_lane_polylines,
    )


def build_cell_geometries(network: NetworkData, cells_json_path: Path) -> list[dict[str, Any]]:
    """Project 100 m E2 detector cells from cells.json onto the actual road edge geometry."""
    if not cells_json_path.exists():
        return []
    raw_cells = json.loads(cells_json_path.read_text(encoding="utf-8"))
    by_edge: dict[str, list[dict[str, Any]]] = {}
    for c in raw_cells:
        by_edge.setdefault(c["segment_id"], []).append(c)

    out: list[dict[str, Any]] = []
    for edge_id, cell_list in by_edge.items():
        edge = network.edges.get(edge_id)
        if edge is None or len(edge.shape_xy) < 2:
            continue
        cell_list_sorted = sorted(cell_list, key=lambda c: float(c.get("km_bas", 0.0)))
        cum = _cumulative_distances(edge.shape_xy)
        total_len = float(cum[-1])
        n = len(cell_list_sorted)
        for idx, c in enumerate(cell_list_sorted):
            d0 = total_len * (idx / n)
            d1 = total_len * ((idx + 1) / n)
            sub_xy = _slice_polyline_xy(edge.shape_xy, d0, d1)
            if network.is_georeferenced and network.utm_zone is not None:
                path_geo = [
                    [round(lon, 6), round(lat, 6)]
                    for lon, lat in (
                        utm_to_wgs84(x - network.net_offset[0], y - network.net_offset[1], zone=network.utm_zone)
                        for x, y in sub_xy
                    )
                ]
            else:
                path_geo = [[x, y] for x, y in sub_xy]
            out.append(
                {
                    "cell_id": c["hucre_id"],
                    "segment_id": edge_id,
                    "direction": edge.direction,
                    "direction_label": edge.direction_label,
                    "km_start": float(c["km_bas"]),
                    "length_m": float(c["uzunluk_m"]),
                    "path": path_geo,
                }
            )
    return out


# ---------------------------------------------------------------------------
# Run Discovery & Per-Run Loaders
# ---------------------------------------------------------------------------


def _parse_planned_demand(rou_path: Path) -> int | None:
    """Compute planned demand vehicle count from SUMO <flow> definitions in demand.rou.xml."""
    if not rou_path.exists():
        return None
    total = 0.0
    found_flow = False
    try:
        for _, el in ET.iterparse(rou_path, events=("end",)):
            if el.tag == "flow":
                found_flow = True
                begin = float(el.get("begin", 0.0))
                end = float(el.get("end", 0.0))
                if el.get("number") is not None:
                    total += float(el.get("number"))
                elif el.get("vehsPerHour") is not None:
                    total += float(el.get("vehsPerHour")) * max(0.0, end - begin) / 3600.0
                elif el.get("period") is not None and float(el.get("period")) > 0:
                    total += max(0.0, end - begin) / float(el.get("period"))
            elif el.tag in ("vehicle", "trip"):
                found_flow = True
                total += 1.0
            el.clear()
    except ET.ParseError:
        return None
    return int(round(total)) if found_flow else None


def _parse_fcd_metadata(manifest: dict[str, Any]) -> tuple[float | None, bool]:
    """Read FCD recording period and whether x/y/pos coordinates were recorded."""
    cmd = manifest.get("komut", [])
    fcd_period: float | None = None
    fcd_attrs: set[str] = set()
    for i, token in enumerate(cmd):
        if token == "--device.fcd.period" and i + 1 < len(cmd):
            try:
                fcd_period = float(cmd[i + 1])
            except ValueError:
                pass
        elif token == "--fcd-output.attributes" and i + 1 < len(cmd):
            fcd_attrs = {a.strip() for a in cmd[i + 1].split(",") if a.strip()}
    # In SUMO, if --fcd-output.attributes is omitted, x and y are recorded by default;
    # if explicitly specified, only listed attributes are included.
    if not fcd_attrs:
        has_pos = "--fcd-output" in cmd
    else:
        has_pos = bool(fcd_attrs & {"x", "y", "pos"})
    return fcd_period, has_pos


def discover_runs(output_roots: tuple[Path, ...] = OUTPUT_ROOT_CANDIDATES) -> list[RunDescriptor]:
    """Scan recorded SUMO run directories inside sumo-eskisehir-road/ without modifying any inputs."""
    runs: list[RunDescriptor] = []
    seen_keys: set[str] = set()

    for root in output_roots:
        if not root.exists():
            continue
        # Discover runs by manifest.json or run_summary.json
        candidate_dirs: set[Path] = set()
        for pattern in ("run_summary.json", "manifest.json", "edgedata.xml"):
            for p in root.rglob(pattern):
                candidate_dirs.add(p.parent)

        for rdir in sorted(candidate_dirs):
            rel = rdir.relative_to(root).as_posix()
            if rel in seen_keys:
                continue
            seen_keys.add(rel)

            manifest_path = rdir / "manifest.json"
            summary_path = rdir / "run_summary.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
            summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}

            sen = manifest.get("senaryo", {})
            rel_parent = rdir.parent.relative_to(root).as_posix()
            raw_scen_code = str(summary.get("senaryo") or sen.get("kod") or rel_parent)
            scenario_code = normalize_scenario_code(raw_scen_code, fallback_rel_dir=rel_parent)
            meta = scenario_display_meta(scenario_code, sen)

            raw_ctrl = str(summary.get("kontrol") or sen.get("_kosu", {}).get("kontrol") or "uncontrolled")
            ctrl_norm = "uncontrolled" if raw_ctrl in ("kontrolsuz", "uncontrolled") else raw_ctrl
            ctrl_label = CONTROLLER_LABELS.get(raw_ctrl, CONTROLLER_LABELS.get(ctrl_norm, ctrl_norm))

            seed = int(summary.get("seed") or sen.get("_kosu", {}).get("seed") or 1)
            compliance = float(summary.get("uyum_orani") or sen.get("_kosu", {}).get("uyum") or 1.0)

            sure = sen.get("sure", {})
            warmup_s = float(sure.get("isinma_s", 600.0))
            measurement_s = float(sure.get("olcum_s", 3600.0))
            drain_s = float(sure.get("bosalma_s", 1200.0))
            step_length_s = float(sure.get("adim_s", 0.5))

            olc = sen.get("olcum", {})
            road_agg_period_s = float(olc.get("olcum_araligi_s", 10.0))

            levels = sen.get("talep_seviyeleri_arac_saat", {"dusuk": 1800, "orta": 3600, "orta_yuksek": 4400, "yuksek": 5100})
            talep = sen.get("talep", {})
            demand_east = int(levels.get(talep.get("dogu", ""), 0))
            demand_west = int(levels.get(talep.get("bati", ""), 0))

            chaos_ratio = summary.get("delilik_orani")
            if chaos_ratio is None:
                sur = sen.get("suruculer")
                if isinstance(sur, dict):
                    chaos_ratio = float(sur.get("agresif", 0.0))
                elif isinstance(sur, str):
                    mix = sen.get("surucu_karisimlari", {}).get(sur, {})
                    chaos_ratio = float(mix.get("agresif", 0.0))

            fcd_period_s, fcd_has_pos = _parse_fcd_metadata(manifest)
            has_traj = (rdir / "trajectories.csv.gz").exists()
            planned_demand = _parse_planned_demand(rdir / "demand.rou.xml")

            runs.append(
                RunDescriptor(
                    run_key=rel,
                    run_dir=rdir,
                    scenario_code=scenario_code,
                    scenario_title=meta["title"],
                    scenario_group=meta["group"],
                    controller=ctrl_norm,
                    controller_label=ctrl_label,
                    seed=seed,
                    compliance=compliance,
                    demand_east_vph=demand_east,
                    demand_west_vph=demand_west,
                    demand_label=meta["demand_label"],
                    drivers_label=meta["drivers_label"],
                    event_label=meta["event_label"],
                    chaos_ratio=float(chaos_ratio) if chaos_ratio is not None else None,
                    has_trajectories=has_traj,
                    has_edgedata=(rdir / "edgedata.xml").exists(),
                    has_segment_metrics=(rdir / "segment_metrics.csv").exists(),
                    has_cell_metrics=(rdir / "cell_metrics.csv").exists(),
                    has_fcd=(rdir / "fcd.xml.gz").exists(),
                    has_statistics=(rdir / "statistics.xml").exists(),
                    warmup_s=warmup_s,
                    measurement_s=measurement_s,
                    drain_s=drain_s,
                    step_length_s=step_length_s,
                    road_agg_period_s=road_agg_period_s,
                    fcd_period_s=fcd_period_s,
                    fcd_has_positions=fcd_has_pos,
                    trajectory_period_s=1.0 if has_traj else None,
                    summary=summary,
                    planned_demand_vehicles=planned_demand,
                )
            )

    # Sort cleanly: core 1.1..1.7 first, then sweep scenarios, then seed
    def sort_key(r: RunDescriptor) -> tuple[int, str, int, str]:
        is_sweep = 1 if r.scenario_code.startswith("sweep/") else 0
        return (is_sweep, r.scenario_code, r.seed, r.controller)

    runs.sort(key=sort_key)
    return runs


def load_run_statistics(run_dir: Path) -> dict[str, Any]:
    """Parse SUMO statistics.xml for run-wide vehicle lifecycle and trip statistics."""
    stats_path = run_dir / "statistics.xml"
    if not stats_path.exists():
        return {}
    tree = ET.parse(stats_path)
    root = tree.getroot()
    perf = root.find("performance")
    veh = root.find("vehicles")
    tele = root.find("teleports")
    safety = root.find("safety")
    trips = root.find("vehicleTripStatistics")

    def fget(el: ET.Element | None, attr: str, default: float = 0.0) -> float:
        return float(el.get(attr, default)) if el is not None and el.get(attr) is not None else default

    def iget(el: ET.Element | None, attr: str, default: int = 0) -> int:
        return int(float(el.get(attr, default))) if el is not None and el.get(attr) is not None else default

    return {
        "begin_s": fget(perf, "begin"),
        "end_s": fget(perf, "end"),
        "duration_s": fget(perf, "duration"),
        "vehicles_loaded": iget(veh, "loaded"),
        "vehicles_inserted": iget(veh, "inserted"),
        "vehicles_running_at_end": iget(veh, "running"),
        "vehicles_waiting_at_end": iget(veh, "waiting"),
        "teleports_total": iget(tele, "total"),
        "collisions": iget(safety, "collisions"),
        "emergency_stops": iget(safety, "emergencyStops"),
        "emergency_braking": iget(safety, "emergencyBraking"),
        "completed_trips": iget(trips, "count"),
        "mean_route_length_m": fget(trips, "routeLength"),
        "mean_trip_speed_kmh": round(fget(trips, "speed") * 3.6, 3),
        "mean_trip_duration_s": fget(trips, "duration"),
        "mean_waiting_time_s": fget(trips, "waitingTime"),
        "mean_time_loss_s": fget(trips, "timeLoss"),
        "mean_depart_delay_s": fget(trips, "departDelay"),
        "total_travel_time_s": fget(trips, "totalTravelTime"),
    }


def load_edge_interval_data(run_dir: Path, network: NetworkData) -> pd.DataFrame:
    """Load 10-second road-segment interval records from edgedata.xml (enriched with segment_metrics.csv).

    Missing speed observations (sampledSeconds == 0 or speed attribute omitted by SUMO)
    remain NaN so they are never conflated with a measured 0.0 km/h speed.
    """
    edgedata_path = run_dir / "edgedata.xml"
    seg_csv_path = run_dir / "segment_metrics.csv"

    if edgedata_path.exists():
        rows: list[dict[str, Any]] = []
        valid_edges = set(network.edges.keys())
        for _, el in ET.iterparse(edgedata_path, events=("end",)):
            if el.tag != "interval":
                continue
            t0 = float(el.get("begin", 0.0))
            t1 = float(el.get("end", 0.0))
            dt = max(t1 - t0, 1e-6)
            for edge_el in el.findall("edge"):
                eid = edge_el.get("id", "")
                if eid not in valid_edges:
                    continue
                einfo = network.edges[eid]
                sampled_s = float(edge_el.get("sampledSeconds", 0.0))
                speed_attr = edge_el.get("speed")
                # Missing observation vs valid 0.0 km/h:
                # SUMO omits 'speed' (and sampledSeconds==0) when no vehicle was observed.
                if speed_attr is not None and sampled_s > 0.0:
                    mean_speed_kmh = round(float(speed_attr) * 3.6, 2)
                else:
                    mean_speed_kmh = np.nan

                departed = int(edge_el.get("departed", 0))
                arrived = int(edge_el.get("arrived", 0))
                entered = int(edge_el.get("entered", 0))
                left = int(edge_el.get("left", 0))
                exited = left + arrived
                flow_veh_h = round(exited / dt * 3600.0, 1)

                lane_density = float(edge_el.get("laneDensity", 0.0))
                occupancy_pct = float(edge_el.get("occupancy", 0.0))
                waiting_time_s = float(edge_el.get("waitingTime", 0.0)) if edge_el.get("waitingTime") is not None else 0.0
                time_loss_s = float(edge_el.get("timeLoss", 0.0)) if edge_el.get("timeLoss") is not None else 0.0
                travel_time_s = float(edge_el.get("traveltime")) if edge_el.get("traveltime") is not None and sampled_s > 0 else np.nan
                lane_changes = int(edge_el.get("laneChangedFrom", 0))

                rows.append(
                    {
                        "begin_s": t0,
                        "sim_time_s": t1,
                        "dt_s": dt,
                        "segment_id": eid,
                        "direction": einfo.direction,
                        "direction_short": einfo.direction_short,
                        "start_km": round(einfo.start_m / 1000.0, 3),
                        "sampled_seconds": sampled_s,
                        "active_vehicles": sampled_s / dt,
                        "mean_speed_kmh": mean_speed_kmh,
                        "flow_veh_h": flow_veh_h,
                        "density_veh_km_lane": round(lane_density, 2),
                        "occupancy_pct": round(occupancy_pct, 2),
                        "waiting_time_s": round(waiting_time_s, 2),
                        "time_loss_s": round(time_loss_s, 2),
                        "travel_time_s": round(travel_time_s, 2) if not math.isnan(travel_time_s) else np.nan,
                        "departed": departed,
                        "arrived": arrived,
                        "entered": entered,
                        "left": left,
                        "lane_changes": lane_changes,
                        "has_observation": not math.isnan(mean_speed_kmh),
                    }
                )
            el.clear()
        return pd.DataFrame(rows)

    if seg_csv_path.exists():
        df = pd.read_csv(seg_csv_path)
        df = df.rename(columns={"yon": "direction", "bas_km": "start_km"})
        df["begin_s"] = (df["sim_time_s"] - 10.0).clip(lower=0.0)
        df["dt_s"] = df["sim_time_s"] - df["begin_s"]
        df["direction_short"] = df["direction"].map(DIRECTION_SHORT).fillna(df["direction"])
        df["mean_speed_kmh"] = pd.to_numeric(df["mean_speed_kmh"], errors="coerce")
        df["has_observation"] = df["mean_speed_kmh"].notna()
        # Fields unavailable when edgedata.xml is missing remain NaN (never fabricated)
        for col in ("sampled_seconds", "active_vehicles", "waiting_time_s", "time_loss_s", "travel_time_s"):
            df[col] = np.nan
        for col in ("departed", "arrived", "entered", "left", "lane_changes"):
            df[col] = 0
        return df

    return pd.DataFrame()


def load_cell_metrics(run_dir: Path) -> pd.DataFrame:
    """Load 100 m cell metrics (cell_metrics.csv) preserving NaN for missing observations."""
    path = run_dir / "cell_metrics.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(
        path,
        dtype={
            "sim_time_s": np.float32,
            "hucre_id": "category",
            "segment_id": "category",
            "yon": "category",
            "km_bas": np.float32,
            "density_veh_km_lane": np.float32,
        },
    )
    df = df.rename(columns={"hucre_id": "cell_id", "yon": "direction", "km_bas": "km_start"})
    df["mean_speed_kmh"] = pd.to_numeric(df["mean_speed_kmh"], errors="coerce").astype(np.float32)
    return df


def load_events(run_dir: Path) -> pd.DataFrame:
    """Load sudden-braking and speed-drop events from events.csv with English labels."""
    path = run_dir / "events.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    if df.empty:
        return pd.DataFrame(columns=["sim_time_s", "segment_id", "event_type", "event_label", "vehicles", "details"])
    df = df.rename(columns={"arac": "vehicles", "aciklama": "details"})
    df["sim_time_s"] = pd.to_numeric(df["sim_time_s"], errors="coerce")
    df["event_label"] = df["event_type"].map(EVENT_TYPE_LABELS).fillna(df["event_type"])
    # Translate brief Turkish descriptions cleanly to English
    def _translate_detail(val: Any) -> str:
        s = "" if pd.isna(val) else str(val)
        return (
            s.replace("araç, ort.", "vehicles, mean")
            .replace("km/sa", "km/h")
            .replace("yukarı akış", "upstream")
        )

    df["details"] = df["details"].map(_translate_detail)
    df["direction"] = df["segment_id"].astype(str).apply(
        lambda s: "dogu" if s.startswith("dogu") else ("bati" if s.startswith("bati") else "unknown")
    )
    df["direction_short"] = df["direction"].map(DIRECTION_SHORT).fillna(df["direction"])
    return df


def load_waves(run_dir: Path) -> pd.DataFrame:
    """Load congestion events and backward-propagating shock waves from waves.csv."""
    path = run_dir / "waves.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    if df.empty:
        return pd.DataFrame(
            columns=[
                "direction",
                "direction_short",
                "start_s",
                "end_s",
                "duration_s",
                "wave_type",
                "start_km",
                "end_km",
                "cell_count",
                "min_speed_kmh",
                "amplitude_kmh",
                "backward_speed_kmh",
            ]
        )
    df = df.rename(
        columns={
            "yon": "direction",
            "baslangic_s": "start_s",
            "bitis_s": "end_s",
            "sure_s": "duration_s",
            "tur": "wave_type_raw",
            "bas_km": "start_km",
            "son_km": "end_km",
            "segment_sayisi": "cell_count",
            "en_dusuk_hiz_kmh": "min_speed_kmh",
            "genlik_kmh": "amplitude_kmh",
            "geri_yayilim_hizi_kmh": "backward_speed_kmh",
        }
    )
    df["direction_short"] = df["direction"].map(DIRECTION_SHORT).fillna(df["direction"])
    df["wave_type"] = df["wave_type_raw"].map(WAVE_TYPE_LABELS).fillna(df["wave_type_raw"])
    return df


def load_collisions(run_dir: Path, network: NetworkData) -> pd.DataFrame:
    """Load collision records from collisions.xml and project UTM coordinates to WGS84."""
    path = run_dir / "collisions.xml"
    if not path.exists():
        return pd.DataFrame()
    rows: list[dict[str, Any]] = []
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except ET.ParseError:
        return pd.DataFrame()

    for col in root.findall("collision"):
        lane = col.get("lane", "")
        edge_id = lane.rsplit("_", 1)[0] if "_" in lane else lane
        front_xy = _parse_shape(col.get("colliderFront", ""))
        lon = lat = np.nan
        if front_xy:
            x, y = front_xy[0]
            if network.is_georeferenced and network.utm_zone is not None:
                lon, lat = utm_to_wgs84(x - network.net_offset[0], y - network.net_offset[1], zone=network.utm_zone)
            else:
                lon, lat = x, y
        c_type = col.get("colliderType", "")
        v_type = col.get("victimType", "")
        rows.append(
            {
                "sim_time_s": float(col.get("time", 0.0)),
                "collision_type": col.get("type", "collision"),
                "edge_id": edge_id,
                "lane": lane,
                "pos_m": float(col.get("pos", 0.0)),
                "collider": col.get("collider", ""),
                "victim": col.get("victim", ""),
                "collider_class": VEHICLE_CLASS_LABELS.get(c_type.split("_")[0], c_type),
                "victim_class": VEHICLE_CLASS_LABELS.get(v_type.split("_")[0], v_type),
                "collider_speed_kmh": round(float(col.get("colliderSpeed", 0.0)) * 3.6, 1),
                "victim_speed_kmh": round(float(col.get("victimSpeed", 0.0)) * 3.6, 1),
                "lon": lon,
                "lat": lat,
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Fast 1-second Trajectory Index (for the 6 runs with trajectories.csv.gz)
# ---------------------------------------------------------------------------


@dataclass
class TrajectoryStore:
    """Compact, sorted in-memory index for O(log N) per-second vehicle playback."""

    times_sorted: np.ndarray  # unique sorted timestamps (float32)
    t_col: np.ndarray  # float32 (N,)
    veh_id: np.ndarray  # str/object (N,)
    veh_class: np.ndarray  # str/category codes -> label (N,)
    direction_code: np.ndarray  # int8: 0=dogu, 1=bati (N,)
    km: np.ndarray  # float32 (N,)
    speed_kmh: np.ndarray  # float32 (N,)
    lane_idx: np.ndarray  # int8 (N,)
    row_starts: np.ndarray  # index bounds for each timestamp in times_sorted

    def frame_at(self, t_sec: float, network: NetworkData) -> pd.DataFrame:
        """Return DataFrame of vehicles at the nearest 1-second timestamp with exact (lon, lat)."""
        if len(self.times_sorted) == 0:
            return pd.DataFrame()
        idx = int(np.searchsorted(self.times_sorted, t_sec))
        if idx >= len(self.times_sorted):
            idx = len(self.times_sorted) - 1
        elif idx > 0 and abs(self.times_sorted[idx - 1] - t_sec) < abs(self.times_sorted[idx] - t_sec):
            idx -= 1

        # Only return a vehicle frame if within 1.5 s of a recorded trajectory timestamp
        if abs(float(self.times_sorted[idx]) - t_sec) > 1.5:
            return pd.DataFrame()

        start = int(self.row_starts[idx])
        end = int(self.row_starts[idx + 1])
        if start >= end:
            return pd.DataFrame()

        dir_codes = self.direction_code[start:end]
        lanes = self.lane_idx[start:end]
        kms = self.km[start:end].astype(np.float64)
        speeds = self.speed_kmh[start:end].astype(np.float64)
        veh_ids = self.veh_id[start:end]
        vclasses = self.veh_class[start:end]

        xs = np.empty(len(kms), dtype=np.float64)
        ys = np.empty(len(kms), dtype=np.float64)
        valid = np.zeros(len(kms), dtype=bool)

        for d_code, d_name in ((0, "dogu"), (1, "bati")):
            d_mask = dir_codes == d_code
            if not np.any(d_mask):
                continue
            for ln in (0, 1, 2):
                mask = d_mask & (lanes == ln)
                if not np.any(mask):
                    continue
                poly = network.corridor_lane_polylines.get((d_name, ln)) or network.corridor_lane_polylines.get((d_name, 0))
                if poly is None:
                    continue
                xs[mask] = np.interp(kms[mask], poly["km"], poly["x"])
                ys[mask] = np.interp(kms[mask], poly["km"], poly["y"])
                valid[mask] = True

        if not np.any(valid):
            return pd.DataFrame()

        xs = xs[valid]
        ys = ys[valid]
        if network.is_georeferenced and network.utm_zone is not None:
            lons, lats = utm_arrays_to_wgs84(
                xs - network.net_offset[0],
                ys - network.net_offset[1],
                zone=network.utm_zone,
            )
        else:
            lons, lats = xs, ys

        dir_labels = np.where(dir_codes[valid] == 0, DIRECTION_SHORT["dogu"], DIRECTION_SHORT["bati"])
        return pd.DataFrame(
            {
                "t": float(self.times_sorted[idx]),
                "vehicle_id": veh_ids[valid],
                "vehicle_class": vclasses[valid],
                "direction": dir_labels,
                "km": np.round(kms[valid], 3),
                "speed_kmh": np.round(speeds[valid], 1),
                "lane": lanes[valid].astype(int),
                "lon": lons,
                "lat": lats,
            }
        )


def load_trajectory_store(run_dir: Path) -> TrajectoryStore | None:
    """Load trajectories.csv.gz into a compact sorted TrajectoryStore."""
    path = run_dir / "trajectories.csv.gz"
    if not path.exists():
        return None
    df = pd.read_csv(
        path,
        dtype={
            "t": np.float32,
            "arac": "string",
            "tip": "category",
            "yon": "category",
            "km": np.float32,
            "hiz_kmh": np.float32,
            "serit": np.int8,
        },
    )
    if df.empty:
        return None

    # Ensure sorted by t for O(log N) slicing
    if not df["t"].is_monotonic_increasing:
        df = df.sort_values("t", kind="mergesort")

    t_arr = df["t"].to_numpy(dtype=np.float32)
    unique_t, first_idx = np.unique(t_arr, return_index=True)
    row_starts = np.append(first_idx, len(t_arr))

    raw_cats = df["tip"].cat.categories
    mapped_cats = [VEHICLE_CLASS_LABELS.get(str(c).split("_")[0], "Other") for c in raw_cats]
    vclass_arr = np.asarray(mapped_cats, dtype=object)[df["tip"].cat.codes.to_numpy()]

    dir_arr = (df["yon"].astype(str).to_numpy() == "bati").astype(np.int8)

    return TrajectoryStore(
        times_sorted=unique_t,
        t_col=t_arr,
        veh_id=df["arac"].to_numpy(dtype=object),
        veh_class=vclass_arr,
        direction_code=dir_arr,
        km=df["km"].to_numpy(dtype=np.float32),
        speed_kmh=df["hiz_kmh"].to_numpy(dtype=np.float32),
        lane_idx=df["serit"].to_numpy(dtype=np.int8),
        row_starts=row_starts,
    )
