"""PyDeck layers built from the real network geometry (edge/lane shapes in the .net.xml).

Roads: one PathLayer feature per SUMO edge, coloured by its parent segment. A segment with no
observation is drawn gray and labelled "No observation"; a measured 0 km/h gets the normal colour scale.
Each carriageway is shifted half a line width to the right of its direction of travel (PathStyleExtension
offset, a screen-space rendering aid) so the two directions do not draw on top of each other.

Vehicles: positions are only drawn when they are known. trajectories.csv.gz gives km along the direction
of travel and the lane index. The browser player also supports FCD lane-position samples.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st
from pydeck.bindings.json_tools import default_serialize
from pydeck.types import String

# pydeck turns plain strings into data accessors ("@@=meters"); constant string props must be wrapped.
METERS = String("meters")

import basemap
import labels
from data_loading import Network
from geo import Georef, polyline_lengths

NO_OBS_RGB = [150, 156, 166]
HIGHLIGHT_RGB = [255, 0, 170]
NO_BASEMAP = "__MAP_STYLE__"

# Speed: red (stopped) -> orange -> yellow -> light blue -> brand blue (free flow). Colour-blind friendly ends
# match the website's status tokens (#cc3311 congested, #e69f00 unstable, #0072b2 free).
SPEED_STOPS = [(0.00, (128, 0, 38)), (0.30, (204, 51, 17)), (0.55, (230, 159, 0)), (0.72, (240, 228, 66)),
               (0.86, (86, 180, 233)), (1.00, (0, 114, 178))]
# Load metrics (density, occupancy, flow): light -> dark, independent of the speed meaning.
LOAD_STOPS = [(0.0, (255, 247, 236)), (0.25, (253, 212, 158)), (0.5, (252, 141, 89)), (0.75, (215, 48, 31)),
              (1.0, (127, 0, 0))]


@dataclass(frozen=True)
class ColorScale:
    metric: str
    label: str
    unit: str
    vmin: float
    vmax: float
    stops: tuple

    def rgb(self, values) -> list[list[int]]:
        v = np.asarray(values, dtype=float)
        frac = np.nan_to_num(np.clip((v - self.vmin) / (self.vmax - self.vmin or 1), 0, 1))
        xs = np.array([s[0] for s in self.stops])
        cols = np.array([s[1] for s in self.stops], dtype=float)
        out = np.stack([np.interp(frac, xs, cols[:, i]) for i in range(3)], axis=1).round().astype(int)
        out[np.isnan(v)] = NO_OBS_RGB
        return out.tolist()

    def css_gradient(self) -> str:
        return ", ".join(f"rgb{tuple(c)} {p * 100:.0f}%" for p, c in self.stops)


def color_scale(metric: str, values: pd.Series, speed_limit_kmh: float) -> ColorScale:
    label, unit = labels.SEGMENT_METRICS[metric]
    if metric == "mean_speed_kmh":
        return ColorScale(metric, label, unit, 0.0, max(speed_limit_kmh, 1.0), tuple(SPEED_STOPS))
    hi = float(np.nanpercentile(values, 99)) if values.notna().any() else 1.0
    if metric == "occupancy_pct":
        hi = min(100.0, hi)
    return ColorScale(metric, label, unit, 0.0, _nice_ceiling(hi), tuple(LOAD_STOPS))


def _nice_ceiling(x: float) -> float:
    if x <= 0 or not math.isfinite(x):
        return 1.0
    p = 10 ** math.floor(math.log10(x))
    for m in (1, 2, 2.5, 5, 10):
        if x <= m * p:
            return m * p
    return 10 * p


# --------------------------------------------------------------------------- geometry
DEFAULT_LANE_WIDTH_M = 3.2   # SUMO default; used when an edge has a single lane and no width attribute


def _offset_left(xy: np.ndarray, d: float) -> np.ndarray:
    """Polyline shifted d metres to the left of its direction of travel (mitred joints)."""
    xy = xy[np.r_[True, np.hypot(*np.diff(xy, axis=0).T) > 1e-6]]
    if len(xy) < 2:
        return xy
    u = np.diff(xy, axis=0)
    u = u / np.hypot(u[:, 0], u[:, 1])[:, None]
    n = np.column_stack([-u[:, 1], u[:, 0]])
    out = np.empty_like(xy)
    out[0], out[-1] = xy[0] + n[0] * d, xy[-1] + n[-1] * d
    if len(xy) > 2:
        dot = np.einsum("ij,ij->i", n[:-1], n[1:])
        out[1:-1] = xy[1:-1] + (n[:-1] + n[1:]) * (d / np.maximum(1 + dot, 0.5))[:, None]
    return out


def _to_map(xy: np.ndarray, geo: Georef) -> list:
    a, b = geo.convert(xy[:, 0], xy[:, 1])
    return np.column_stack([a, b]).round(7).tolist()


def edge_paths(net: Network, segments: pd.DataFrame, geo: Georef) -> pd.DataFrame:
    """path: edge centre line. inner_path: left (median-side) boundary of the carriageway, built from the
    leftmost lane's shape; carriageway_m: lanes × lane spacing. Both come from the lane shapes in the .net.xml."""
    # A physical road retains its SUMO ID for Roads & Junctions. Several physical
    # roads can share the same measurement segment. Ramps have no segment value.
    e = net.edges.merge(segments.explode("edges"), left_on="id", right_on="edges", how="left", validate="1:1")
    e["segment_id"] = e["segment_id"].fillna("")
    lanes = {k: g.sort_values("index") for k, g in net.lanes.groupby("edge")}
    paths, inner, width = [], [], []
    for eid, shape in zip(e["id"], e["shape"]):
        paths.append(_to_map(np.array(shape), geo))
        ln = lanes.get(eid)
        if ln is None or ln.empty:
            inner.append(paths[-1])
            width.append(DEFAULT_LANE_WIDTH_M)
            continue
        first = np.array([s[0] for s in ln["shape"]])
        w = float(np.median(np.hypot(*np.diff(first, axis=0).T))) if len(first) > 1 else DEFAULT_LANE_WIDTH_M
        inner.append(_to_map(_offset_left(np.array(ln["shape"].iloc[-1]), w / 2), geo))
        width.append(round(w * len(ln), 2))
    e["path"], e["inner_path"], e["carriageway_m"] = paths, inner, width
    return e


def _cut(xy: np.ndarray, a: float, b: float) -> np.ndarray:
    """Part of a projected polyline between distances a and b (m)."""
    cum = polyline_lengths(xy)
    a, b = max(0.0, a), min(cum[-1], b)
    inner = xy[(cum > a) & (cum < b)]
    pa = [np.interp(a, cum, xy[:, 0]), np.interp(a, cum, xy[:, 1])]
    pb = [np.interp(b, cum, xy[:, 0]), np.interp(b, cum, xy[:, 1])]
    return np.vstack([pa, inner, pb]) if len(inner) else np.array([pa, pb])


def cell_paths(net: Network, segments: pd.DataFrame, cells: pd.DataFrame, geo: Georef) -> pd.DataFrame:
    """Geometry of the 100 m detector cells (cells.json): cut from each edge's centre line by km position."""
    shapes = dict(zip(net.edges["id"], net.edges["shape"]))
    if "edge_start_m" in segments:
        # Categories 3/4 measure snapshots on a continuous 100 m grid. Split a
        # cell across boundaries so each piece follows the correct edge.
        pieces = []
        for s in segments.itertuples():
            for eid, start, length in zip(s.edges, s.edge_start_m, s.edge_len_m):
                xy = np.array(shapes[eid])
                scale = polyline_lengths(xy)[-1] / length
                for i in range(math.floor(start / 100), math.ceil((start + length) / 100)):
                    part = _cut(xy, (100 * i - start) * scale, (100 * (i + 1) - start) * scale)
                    pieces.append({"hucre_id": f"{s.yon}_{i}", "segment_id": s.segment_id, "yon": s.yon,
                                   "km_bas": i / 10, "path": _to_map(part, geo)})
        return pd.DataFrame(pieces)
    seg = segments.set_index("segment_id")
    rows = []
    for c in cells.itertuples():
        xy = np.array(shapes[c.segment_id])
        total = polyline_lengths(xy)[-1]
        scale = total / float(seg.at[c.segment_id, "uzunluk_m"])
        start = (c.km_bas * 1000 - float(seg.at[c.segment_id, "bas_m"])) * scale
        part = _cut(xy, start, start + c.uzunluk_m)
        a, b = geo.convert(part[:, 0], part[:, 1])
        rows.append({"hucre_id": c.hucre_id, "segment_id": c.segment_id, "yon": c.yon, "km_bas": c.km_bas,
                     "path": np.column_stack([a, b]).round(7).tolist()})
    return pd.DataFrame(rows)


def cell_layer(paths: pd.DataFrame, values: pd.DataFrame, scale: ColorScale) -> pdk.Layer:
    d = paths.merge(values[["hucre_id", "mean_speed_kmh", "density_veh_km_lane"]], on="hucre_id", how="left")
    d["color"] = scale.rgb(d["mean_speed_kmh"])
    d["name"] = d["hucre_id"]
    d["l1"] = d["yon"].map(labels.DIRECTION)
    d["l2"] = [f"Cell from km {k:.1f} (segment {s})" for k, s in zip(d["km_bas"], d["segment_id"])]
    d["l3"] = ["Mean speed: " + _fmt(v, "km/h") for v in d["mean_speed_kmh"]]
    d["l4"] = [f"Density: {_fmt(k, 'veh/km/lane')}" for k in d["density_veh_km_lane"]]
    return pdk.Layer("PathLayer", d.drop(columns=["mean_speed_kmh", "density_veh_km_lane"]), id="cells",
                     get_path="path", get_color="color", get_width=18, width_units=METERS, width_min_pixels=4,
                     width_max_pixels=26, get_offset=0.55, extensions=_OFFSET_EXT, pickable=True)


def bounds(net: Network, geo: Georef) -> tuple[float, float, float, float]:
    xy = np.array([p for s in net.edges["shape"] for p in s])
    a, b = geo.convert(xy[:, 0], xy[:, 1])
    return float(a.min()), float(b.min()), float(a.max()), float(b.max())


def fit_view(net: Network, geo: Georef, width_px: int = 440, height_px: int = 520):
    """Initial view that fits the network bounds into a map of at least width_px × height_px. The deck has no
    fit-to-container option; 440 px covers a map next to the open sidebar on a small laptop or tablet, wider maps
    show extra margin."""
    x0, y0, x1, y1 = bounds(net, geo)
    if geo.mode == "geo":
        lat = (y0 + y1) / 2
        span_x = (x1 - x0) * 111_320 * math.cos(math.radians(lat))
        span_y = (y1 - y0) * 110_540
        mpp = max(span_x / (width_px * 0.92), span_y / (height_px * 0.85), 1e-6)
        # deck.gl / MapLibre zoom uses 512 px tiles: metres per pixel at zoom 0 = 40,075,016.7 m / 512 at the equator.
        zoom = math.log2(78_271.52 * math.cos(math.radians(lat)) / mpp)
        return pdk.ViewState(longitude=(x0 + x1) / 2, latitude=lat, zoom=round(zoom, 2), pitch=0, bearing=0)
    span = max((x1 - x0) / (width_px * 0.92), (y1 - y0) / (height_px * 0.85), 1e-6)
    return pdk.ViewState(target=[(x0 + x1) / 2, (y0 + y1) / 2, 0], zoom=round(math.log2(1 / span), 2))


_OFFSET_EXT = [{"@@type": "PathStyleExtension", "offset": True}]


def road_layer(paths: pd.DataFrame, values: pd.DataFrame | None, scale: ColorScale | None,
               layer_id: str = "roads", highlight: set[str] | None = None, pickable: bool = True,
               carriageway: bool = False) -> pdk.Layer:
    """values: one row per segment_id with the metric columns of the selected interval.

    carriageway=True draws each band over the real carriageway (from its median-side edge, lane count × lane
    spacing wide, no pixel cap) so vehicle dots placed on lane shapes stay on the band at every zoom level.
    The default is an 18 m band beside the centre line, capped at 26 px."""
    d = paths[["id", "segment_id", "yon", "sira", "lanes", "length_m", "uzunluk_m", "yasal_limit_kmh",
               "inner_path" if carriageway else "path"] + (["carriageway_m"] if carriageway else [])].copy()
    if carriageway:
        d = d.rename(columns={"inner_path": "path"})
    if values is not None:
        keep = ["segment_id"] + [c for c in ("mean_speed_kmh", "flow_veh_h", "density_veh_km_lane", "occupancy_pct")
                                 if c in values]
        d = d.merge(values[keep], on="segment_id", how="left")
    if scale is not None:
        d["color"] = scale.rgb(d[scale.metric])
        d["value_text"] = [_fmt(v, scale.unit) for v in d[scale.metric]]
    else:
        d["color"] = [[90, 100, 115]] * len(d)
        d["value_text"] = ""
    hl = highlight or set()
    base = d.pop("carriageway_m").to_numpy(float) if carriageway else 18.0
    selected = d["id"].isin(hl) | d["segment_id"].isin(hl)
    d["width"] = np.round(np.where(selected, base * 34 / 18, base), 2)
    d["color"] = [HIGHLIGHT_RGB if h else c for h, c in zip(selected, d["color"])]
    d["name"] = d["segment_id"].where(d["segment_id"] != "", d["id"])
    d["l1"] = d["yon"].map(labels.DIRECTION).fillna("Connecting road")
    d["l2"] = [f"Segment {s:g} · {n} lanes · {u:,.0f} m · limit {lim:g} km/h" if pd.notna(s) else f"{n} lanes"
               for s, n, u, lim in zip(d["sira"], d["lanes"], d["uzunluk_m"], d["yasal_limit_kmh"])]
    if "mean_speed_kmh" in d:
        d["l3"] = ["Mean speed: " + _fmt(v, "km/h") for v in d["mean_speed_kmh"]]
        d["l4"] = [f"Flow: {_fmt(f, 'veh/h')} · Density: {_fmt(k, 'veh/km/lane')} · Occupancy: {_fmt(o, '%')}"
                   for f, k, o in zip(d["flow_veh_h"], d["density_veh_km_lane"], d["occupancy_pct"])]
    else:
        d["l3"], d["l4"] = "", ""
    d = d.drop(columns=["sira", "yon", "uzunluk_m", "yasal_limit_kmh",
                        "mean_speed_kmh", "flow_veh_h", "density_veh_km_lane", "occupancy_pct"], errors="ignore")
    return pdk.Layer(
        "PathLayer", d, id=layer_id, get_path="path", get_color="color", get_width="width",
        width_units=METERS, width_min_pixels=4, width_max_pixels=None if carriageway else 26, cap_rounded=False,
        joint_rounded=True, get_offset=0.5 if carriageway else 0.55, extensions=_OFFSET_EXT, pickable=pickable,
        auto_highlight=pickable, highlight_color=[255, 255, 255, 90],
    )


def _fmt(v, unit: str) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "No observation" if unit == "km/h" else "–"
    return f"{v:,.1f} {unit}"


def junction_layer(net: Network, geo: Georef, highlight: str | None = None) -> pdk.Layer:
    j = net.junctions.copy()
    a, b = geo.convert(j["x"].to_numpy(), j["y"].to_numpy())
    j["position"] = np.column_stack([a, b]).tolist()
    j["color"] = [HIGHLIGHT_RGB + [255] if i == highlight else [15, 23, 42, 200] for i in j["id"]]
    j["radius"] = np.where(j["id"] == highlight, 40, 12)
    j["name"] = "Junction " + j["id"]
    j["l1"] = j["type"].map({"priority": "priority node (no traffic light)", "dead_end": "network boundary (dead end)",
                             "traffic_light": "traffic light"}).fillna(j["type"])
    j["l2"] = [f"{len(i)} incoming lanes" for i in j["inc_lanes"]]
    j["l3"], j["l4"] = "", ""
    return pdk.Layer("ScatterplotLayer", j[["id", "name", "l1", "l2", "l3", "l4", "position", "color", "radius"]], id="junctions",
                     get_position="position", get_fill_color="color", get_radius="radius", radius_units=METERS,
                     radius_min_pixels=2, radius_max_pixels=12, pickable=True, stroked=False)


# --------------------------------------------------------------------------- vehicles
class LanePositioner:
    """Maps (segment, lane index, metres from segment start) to coordinates along the lane shape."""

    def __init__(self, net: Network, segments: pd.DataFrame, geo: Georef):
        self.geo = geo
        self.seg = segments.sort_values(["yon", "sira"])
        self.lanes = {}
        for ln in net.lanes.itertuples():
            xy = np.array(ln.shape)
            self.lanes[(ln.edge, ln.index)] = (xy, polyline_lengths(xy), ln.length_m)

    def positions(self, direction: np.ndarray, km: np.ndarray, lane: np.ndarray) -> np.ndarray:
        out = np.full((len(km), 2), np.nan)
        dist_m = km.astype(float) * 1000.0
        for yon, segs in self.seg.groupby("yon"):
            starts = segs["bas_m"].to_numpy(float)
            ids = segs["segment_id"].to_numpy()
            m = direction == yon
            if not m.any():
                continue
            idx = np.clip(np.searchsorted(starts, dist_m[m], side="right") - 1, 0, len(starts) - 1)
            local = dist_m[m] - starts[idx]
            rows = np.flatnonzero(m)
            for k in np.unique(idx):
                for li in np.unique(lane[rows[idx == k]]):
                    key = (ids[k], int(li))
                    if key not in self.lanes:
                        continue
                    xy, cum, length = self.lanes[key]
                    sel = rows[(idx == k) & (lane[rows] == li)]
                    s = np.clip(local[(idx == k) & (lane[rows] == li)] * (cum[-1] / length if length else 1), 0, cum[-1])
                    out[sel, 0] = np.interp(s, cum, xy[:, 0])
                    out[sel, 1] = np.interp(s, cum, xy[:, 1])
        ok = ~np.isnan(out[:, 0])
        if ok.any():
            a, b = self.geo.convert(out[ok, 0], out[ok, 1])
            out[ok, 0], out[ok, 1] = a, b
        return out


VEHICLE_RGB = {"car": [20, 30, 50], "motorcycle": [230, 159, 0], "bus": [0, 158, 115], "truck": [86, 86, 86],
               "semi-trailer": [117, 112, 179], "unknown": [0, 0, 0]}


def vehicle_layer(frame: pd.DataFrame, dark: bool, pickable: bool = True) -> pdk.Layer:
    """frame columns: position, class and, when pickable, name and l1..l4 (prepared by the replay section)."""
    d = frame.copy()
    d["color"] = [([235, 240, 250] if dark and c == "car" else VEHICLE_RGB.get(c, VEHICLE_RGB["unknown"])) + [235]
                  for c in d["class"]]
    d = d.drop(columns="class")
    return pdk.Layer("ScatterplotLayer", d, id="vehicles", get_position="position", get_fill_color="color",
                     get_radius=3.2, radius_units=METERS, radius_min_pixels=1.6, radius_max_pixels=6,
                     pickable=pickable, stroked=False)


# --------------------------------------------------------------------------- deck
ROAD_TOOLTIP = {
    "html": "<b>{name}</b><br/>{l1}<br/>{l2}<br/>{l3}<br/>{l4}",
    "style": {"fontSize": "12px", "fontFamily": "Plus Jakarta Sans, sans-serif"},
}


class CompactDeck(pdk.Deck):
    """pydeck serialises with indent=2, which roughly doubles the map payload. The replay sends a new spec
    on every tick, so the spec is written without whitespace."""

    def to_json(self):
        return json.dumps(self, sort_keys=True, default=default_serialize, separators=(",", ":"))


def deck(layers: list[pdk.Layer], view: pdk.ViewState, geo: Georef, dark: bool, tooltip=None, height: int = 520) -> pdk.Deck:
    if geo.mode == "geo":
        # Offline OpenStreetMap basemap served by the website (basemap.py): no tile server, works without internet.
        under, names = basemap.deck_layers(dark) if basemap.available() else ([], [])
        if not st.session_state.get("map_names", True):      # sidebar "Map names" off
            names = []
        # map_style=None would make Streamlit fall back to its CARTO basemap (internet); "__MAP_STYLE__" is the value
        # Streamlit's chart treats as "no basemap at all".
        return CompactDeck(layers=[*under, *layers, *names], initial_view_state=view, map_provider=None,
                           map_style=NO_BASEMAP, tooltip=tooltip or ROAD_TOOLTIP, height=height)
    return CompactDeck(layers=layers, initial_view_state=view, map_provider=None, map_style=None,
                       views=[pdk.View(type="OrthographicView", controller=True)], tooltip=tooltip or ROAD_TOOLTIP,
                       height=height)
