"""Offline basemap: OpenStreetMap roads, buildings, green areas, water and place names around Eskişehir Yolu.

The data lives in the website's public/vendor/basemap/ (built once by tools/build_basemap.py) and is served by the
website at /vendor/basemap/, so every map looks the same with or without internet access: no tile server, no CDN.
One definition is used by both kinds of map:

* deck_layers(dark)     -> pydeck layers drawn under the dashboard's road maps (Overview, Roads, Heatmap, Replay)
* maplibre_style(dark)  -> MapLibre style of the vehicle animation (assets/vehicle_player.js)
* label_specs(dark)     -> place and road names; drawn with deck.gl's TextLayer in both, since MapLibre text needs a
                           glyph server and deck.gl draws text with the page's own (bundled) fonts.

Data © OpenStreetMap contributors (ODbL).
"""
from __future__ import annotations

import math

from paths import REPO_ROOT

URL = "/vendor/basemap"
DIRS = [REPO_ROOT / "public" / "vendor" / "basemap", REPO_ROOT / "dist" / "vendor" / "basemap"]
ATTRIBUTION = "Basemap © OpenStreetMap contributors"
LAT0 = 39.91                      # latitude of the corridor, for metre <-> pixel widths
EXTENT = [32.18, 39.38, 33.35, 40.44]  # land background: the data bbox plus ~0.5° on every side
FONT = "'Plus Jakarta Sans', 'Segoe UI', Arial, sans-serif"

THEMES = {
    "light": {
        "land": [242, 242, 238], "green": [221, 233, 211], "area": [236, 233, 228], "water": [196, 214, 226],
        "building": [228, 227, 222], "building_line": [214, 212, 206], "rail": [196, 196, 196],
        "casing": {"major": [206, 206, 201], "secondary": [214, 214, 209], "minor": [222, 222, 218], "service": [228, 228, 224]},
        "road": {"major": [255, 255, 255], "secondary": [255, 255, 255], "minor": [255, 255, 255], "service": [250, 250, 247]},
        "place": [112, 118, 128], "road_label": [128, 134, 143],
    },
    "dark": {
        "land": [21, 24, 29], "green": [24, 34, 28], "area": [28, 30, 37], "water": [14, 26, 38],
        "building": [31, 35, 41], "building_line": [38, 43, 50], "rail": [52, 57, 64],
        "casing": {"major": [13, 15, 19], "secondary": [15, 17, 21], "minor": [17, 19, 23], "service": [19, 21, 26]},
        "road": {"major": [56, 62, 72], "secondary": [47, 52, 61], "minor": [39, 43, 51], "service": [33, 37, 44]},
        "place": [128, 136, 148], "road_label": [108, 116, 128],
    },
}

# road class -> (fill width m, casing width m, fill min px, casing min px)
ROADS = {
    "major": (16, 20, 1.6, 2.6),
    "secondary": (10, 12.5, 1.1, 1.8),
    "minor": (7, 9, 0.6, 1.0),
    "service": (3.5, 4.5, 0.3, 0.5),
}


def available() -> bool:
    return any((d / "roads-major.geojson").exists() for d in DIRS)


def _theme(dark: bool) -> dict:
    return THEMES["dark" if dark else "light"]


def _hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(rgb)


# ---------------------------------------------------------------- labels (both maps)
def label_specs(dark: bool, overview: bool = False) -> list[dict]:
    """deck.gl TextLayer props (camelCase); accessors are the field names of labels-*.json.

    overview=True: only the names placed without overlap at the road maps' opening zoom (chosen by
    tools/build_basemap.py), for pydeck maps, which cannot hide colliding text. The animation player hides
    collisions live (CollisionFilterExtension) and gets every name."""
    suffix = "-overview" if overview else ""
    t = _theme(dark)
    common = {
        "characterSet": "auto", "fontFamily": FONT, "fontSettings": {"sdf": True, "buffer": 6},
        "outlineWidth": 4, "outlineColor": t["land"] + [235], "sizeUnits": "pixels",
        "getTextAnchor": "middle", "getAlignmentBaseline": "center", "billboard": True,
    }
    return [
        {**common, "id": "basemap-road-names", "data": f"{URL}/labels-roads{suffix}.json", "getSize": 11, "fontWeight": 600,
         "getColor": t["road_label"]},
        {**common, "id": "basemap-places", "data": f"{URL}/labels-places{suffix}.json", "getSize": 11.5, "fontWeight": 700,
         "getColor": t["place"]},
    ]


# ---------------------------------------------------------------- pydeck (dashboard road maps)
def deck_layers(dark: bool) -> tuple[list, list]:
    """(layers under the data, label layers above it) for pydeck."""
    import pydeck as pdk
    from pydeck.types import String

    meters = String("meters")    # pydeck reads other plain strings as data accessors
    t = _theme(dark)
    x0, y0, x1, y1 = EXTENT
    under = [
        pdk.Layer("SolidPolygonLayer", [{"p": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}], id="basemap-land",
                  get_polygon="p", get_fill_color=t["land"]),
        pdk.Layer("GeoJsonLayer", f"{URL}/green.geojson", id="basemap-green", stroked=False,
                  get_fill_color=t["green"]),
        pdk.Layer("GeoJsonLayer", f"{URL}/areas.geojson", id="basemap-areas", stroked=False, get_fill_color=t["area"]),
        pdk.Layer("GeoJsonLayer", f"{URL}/water.geojson", id="basemap-water", stroked=False,
                  get_fill_color=t["water"]),
        pdk.Layer("GeoJsonLayer", f"{URL}/waterways.geojson", id="basemap-waterways", get_line_color=t["water"],
                  get_line_width=4, line_width_units=meters, line_width_min_pixels=0.6),
        pdk.Layer("GeoJsonLayer", f"{URL}/buildings.geojson", id="basemap-buildings", stroked=True,
                  get_fill_color=t["building"], get_line_color=t["building_line"], get_line_width=1,
                  line_width_units=String("pixels")),
        pdk.Layer("GeoJsonLayer", f"{URL}/rail.geojson", id="basemap-rail", get_line_color=t["rail"],
                  get_line_width=2, line_width_units=meters, line_width_min_pixels=0.8),
    ]
    order = ["service", "minor", "secondary", "major"]
    for part in ("casing", "road"):
        for cls in order:
            w, cw, mn, cmn = ROADS[cls]
            under.append(pdk.Layer(
                "GeoJsonLayer", f"{URL}/roads-{cls}.geojson", id=f"basemap-{part}-{cls}",
                get_line_color=t[part][cls], get_line_width=cw if part == "casing" else w, line_width_units=meters,
                line_width_min_pixels=cmn if part == "casing" else mn, line_cap_rounded=True,
                line_joint_rounded=True))
    labels = []
    for spec in label_specs(dark, overview=True):
        props = {k: v for k, v in spec.items() if k not in ("id", "data")}
        labels.append(pdk.Layer(
            "TextLayer", spec["data"], id=spec["id"], get_position="p", get_text="t", get_angle="a",
            **{_snake(k): String(v) if isinstance(v, str) else v for k, v in props.items()}))
    return under, labels


def _snake(name: str) -> str:
    return "".join("_" + c.lower() if c.isupper() else c for c in name)


# ---------------------------------------------------------------- MapLibre (vehicle animation)
def _px_stops(metres: float, min_px: float) -> list:
    """Zoom stops giving a width of `metres` on the ground, never thinner than `min_px` (512 px tiles)."""
    stops = []
    for z in range(10, 23):
        mpp = 40075016.686 * math.cos(math.radians(LAT0)) / (512 * 2 ** z)
        stops += [z, round(max(min_px, metres / mpp), 2)]
    return ["interpolate", ["exponential", 2], ["zoom"], *stops]


def maplibre_style(dark: bool) -> dict:
    """Style with GeoJSON sources at site-relative URLs; the player turns them into absolute URLs."""
    t = _theme(dark)
    names = ["green", "areas", "water", "waterways", "buildings", "rail"] + [f"roads-{c}" for c in ROADS]
    sources = {n: {"type": "geojson", "data": f"{URL}/{n}.geojson"} for n in names}
    layers = [
        {"id": "land", "type": "background", "paint": {"background-color": _hex(t["land"])}},
        {"id": "green", "type": "fill", "source": "green", "paint": {"fill-color": _hex(t["green"])}},
        {"id": "areas", "type": "fill", "source": "areas", "paint": {"fill-color": _hex(t["area"])}},
        {"id": "water", "type": "fill", "source": "water", "paint": {"fill-color": _hex(t["water"])}},
        {"id": "waterways", "type": "line", "source": "waterways",
         "paint": {"line-color": _hex(t["water"]), "line-width": _px_stops(4, 0.6)}},
        {"id": "buildings", "type": "fill", "source": "buildings",
         "paint": {"fill-color": _hex(t["building"]), "fill-outline-color": _hex(t["building_line"])}},
        {"id": "rail", "type": "line", "source": "rail",
         "paint": {"line-color": _hex(t["rail"]), "line-width": _px_stops(2, 0.8)}},
    ]
    round_line = {"line-cap": "round", "line-join": "round"}
    for part in ("casing", "road"):
        for cls in ("service", "minor", "secondary", "major"):
            w, cw, mn, cmn = ROADS[cls]
            width = _px_stops(cw, cmn) if part == "casing" else _px_stops(w, mn)
            layers.append({"id": f"{part}-{cls}", "type": "line", "source": f"roads-{cls}", "layout": round_line,
                           "paint": {"line-color": _hex(t[part][cls]), "line-width": width}})
    return {"version": 8, "sources": sources, "layers": layers}
