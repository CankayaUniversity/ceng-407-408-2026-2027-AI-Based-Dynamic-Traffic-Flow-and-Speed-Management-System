"""Build the offline basemap used by every map of the dashboard (public/vendor/basemap/).

    py tools/build_basemap.py                    # download OpenStreetMap data for the corridor, then build
    py tools/build_basemap.py --raw osm.json     # build from an Overpass JSON file you already have

The maps never call a tile server: roads, buildings, green areas, water and place names around Eskişehir Yolu are
read from small GeoJSON files served by the website, so they look the same with or without internet access.
Data © OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright).

Only the standard library is used. The download is one Overpass API query (run it again to refresh the data).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "public" / "vendor" / "basemap"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# south, west, north, east: the simulated corridor (lon 32.708–32.818, lat 39.905–39.914) plus a margin
BBOX = (39.880, 32.680, 39.940, 32.845)
DECIMALS = 5          # ~1 m, enough for a basemap and keeps the files small
# The dashboard road maps open at zoom ~11.3 (map_layers.fit_view) and cannot hide overlapping text, so they get
# only names that still fit 0.6 zoom levels further out.
OVERVIEW_ZOOM = 10.75

QUERY = """
[out:json][timeout:180][bbox:{s},{w},{n},{e}];
(
  way[highway~"^(motorway|trunk|primary|secondary|tertiary|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|residential|unclassified|living_street|service|pedestrian)$"];
  way[railway~"^(rail|light_rail|subway|tram)$"];
  way[building];
  relation[building][type=multipolygon];
  way[landuse~"^(grass|forest|meadow|recreation_ground|cemetery|village_green|allotments|orchard|education)$"];
  relation[landuse~"^(grass|forest|meadow|recreation_ground|cemetery|education)$"][type=multipolygon];
  way[leisure~"^(park|garden|pitch|golf_course|stadium|playground|sports_centre|nature_reserve)$"];
  relation[leisure~"^(park|garden|golf_course|nature_reserve)$"][type=multipolygon];
  way[natural~"^(wood|scrub|grassland|water|heath)$"];
  relation[natural~"^(wood|water|scrub|grassland)$"][type=multipolygon];
  way[amenity~"^(university|college|school|hospital)$"];
  relation[amenity~"^(university|college|hospital)$"][type=multipolygon];
  way[waterway~"^(river|stream|canal|riverbank)$"];
  node[place~"^(suburb|neighbourhood|quarter|locality)$"];
);
out geom qt;
"""

ROAD_CLASS = {   # highway -> (class, fill width m, casing width m, label?)
    "motorway": ("major", 16, 20, True), "trunk": ("major", 16, 20, True), "primary": ("major", 13, 16, True),
    "motorway_link": ("major", 7, 9, False), "trunk_link": ("major", 7, 9, False), "primary_link": ("major", 7, 9, False),
    "secondary": ("secondary", 10, 12.5, True), "secondary_link": ("secondary", 6, 8, False),
    "tertiary": ("minor", 8, 10, False), "tertiary_link": ("minor", 5, 6.5, False),
    "residential": ("minor", 6, 7.5, False), "unclassified": ("minor", 6, 7.5, False),
    "living_street": ("minor", 5, 6.5, False), "pedestrian": ("path", 4, 5, False), "service": ("service", 3.5, 4.5, False),
}
GREEN = {"park", "garden", "grass", "forest", "wood", "scrub", "meadow", "grassland", "heath", "recreation_ground",
         "golf_course", "village_green", "allotments", "orchard", "cemetery", "nature_reserve", "pitch", "playground"}
WOOD = {"forest", "wood", "scrub", "nature_reserve"}
AREA = {"university", "college", "school", "hospital", "education", "stadium", "sports_centre"}


def download() -> dict:
    s, w, n, e = BBOX
    body = urllib.parse.urlencode({"data": QUERY.format(s=s, w=w, n=n, e=e)}).encode()
    req = urllib.request.Request(OVERPASS_URL, data=body, headers={"User-Agent": "eskisehir-road-basemap/1.0"})
    print("downloading OpenStreetMap data from the Overpass API …", flush=True)
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))


def rnd(pt) -> list[float]:
    return [round(pt["lon"], DECIMALS), round(pt["lat"], DECIMALS)]


def line(geom) -> list[list[float]]:
    out = []
    for p in geom or []:
        q = rnd(p)
        if not out or out[-1] != q:
            out.append(q)
    return out


def join_rings(parts: list[list[list[float]]]) -> list[list[list[float]]]:
    """Join way segments of a multipolygon member list into closed rings (by matching endpoints)."""
    parts = [p for p in parts if len(p) >= 2]
    rings = []
    while parts:
        ring = parts.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, p in enumerate(parts):
                if p[0] == ring[-1]:
                    ring += p[1:]
                elif p[-1] == ring[-1]:
                    ring += p[-2::-1]
                elif p[-1] == ring[0]:
                    ring = p[:-1] + ring
                elif p[0] == ring[0]:
                    ring = p[:0:-1] + ring
                else:
                    continue
                parts.pop(i)
                changed = True
                break
        if ring[0] == ring[-1] and len(ring) >= 4:
            rings.append(ring)
    return rings


def polygons(el) -> list[list[list[list[float]]]]:
    """Polygon list ([outer, hole, …] each) of a closed way or a multipolygon relation."""
    if el["type"] == "way":
        ring = line(el.get("geometry"))
        return [[ring]] if len(ring) >= 4 and ring[0] == ring[-1] else []
    outers = join_rings([line(m.get("geometry")) for m in el.get("members", []) if m.get("role") == "outer"])
    inners = join_rings([line(m.get("geometry")) for m in el.get("members", []) if m.get("role") == "inner"])
    polys = [[o] for o in outers]
    for hole in inners:      # attach each hole to the first outer ring whose bbox contains it
        hx, hy = hole[0]
        for p in polys:
            xs = [c[0] for c in p[0]]
            ys = [c[1] for c in p[0]]
            if min(xs) <= hx <= max(xs) and min(ys) <= hy <= max(ys):
                p.append(hole)
                break
    return polys


def feature(geom_type: str, coords, **props) -> dict:
    return {"type": "Feature", "properties": props, "geometry": {"type": geom_type, "coordinates": coords}}


def tr_upper(text: str) -> str:
    return text.replace("i", "İ").replace("ı", "I").upper()


def bearing_deg(a, b) -> float:
    """Screen angle of segment a->b (degrees, counter-clockwise from east), kept upright for labels."""
    lat = math.radians((a[1] + b[1]) / 2)
    ang = math.degrees(math.atan2(b[1] - a[1], (b[0] - a[0]) * math.cos(lat)))
    if ang > 90:
        ang -= 180
    elif ang <= -90:
        ang += 180
    return round(ang, 1)


def build(osm: dict) -> dict[str, dict]:
    water, green, areas, buildings, roads, rails, labels = [], [], [], [], [], [], []
    road_names: dict[str, tuple[float, list, str]] = {}
    for el in osm.get("elements", []):
        t = el.get("tags", {})
        if el["type"] == "node":
            if t.get("place") and t.get("name"):
                labels.append({"p": [round(el["lon"], DECIMALS), round(el["lat"], DECIMALS)],
                               "t": tr_upper(t["name"]), "k": "place", "a": 0})
            continue
        hw, rw = t.get("highway"), t.get("railway")
        if hw in ROAD_CLASS:
            coords = line(el.get("geometry"))
            if len(coords) < 2:
                continue
            cls, w, cw, label = ROAD_CLASS[hw]
            roads.append(feature("LineString", coords, c=cls, w=w, cw=cw))
            name = t.get("name")
            if label and name:
                length = sum(math.dist(coords[i], coords[i + 1]) for i in range(len(coords) - 1))
                if length > road_names.get(name, (0,))[0]:
                    road_names[name] = (length, coords, cls)
            continue
        if rw:
            coords = line(el.get("geometry"))
            if len(coords) >= 2:
                rails.append(feature("LineString", coords, u=1 if t.get("tunnel") == "yes" or rw == "subway" else 0))
            continue
        ww = t.get("waterway")
        if ww in ("river", "stream", "canal"):
            coords = line(el.get("geometry"))
            if len(coords) >= 2:
                water.append(feature("LineString", coords, w=8 if ww == "river" else 3))
            continue
        kind = None
        if t.get("building"):
            target, kind = buildings, "building"
        elif t.get("natural") == "water" or ww == "riverbank":
            target, kind = water, "water"
        else:
            key = next((t.get(k) for k in ("leisure", "landuse", "natural", "amenity") if t.get(k) in GREEN | AREA), None)
            if key in GREEN:
                target, kind = green, ("wood" if key in WOOD else "pitch" if key in ("pitch", "playground") else "park")
            elif key in AREA:
                target, kind = areas, ("hospital" if key == "hospital" else "sport" if key in ("stadium", "sports_centre")
                                       else "education")
        if kind is None:
            continue
        for poly in polygons(el):
            target.append(feature("Polygon", poly, k=kind))

    for name, (_, coords, cls) in road_names.items():
        mid = len(coords) // 2
        a, b = coords[max(0, mid - 1)], coords[min(len(coords) - 1, mid)]
        p = [round((a[0] + b[0]) / 2, DECIMALS), round((a[1] + b[1]) / 2, DECIMALS)]
        labels.append({"p": p, "t": name, "k": "road-" + cls, "a": bearing_deg(a, b)})

    def fc(features):
        return {"type": "FeatureCollection", "features": features}

    # One file per drawing style, so every map layer has a fixed colour (no per-feature expressions needed).
    by_class = {c: [f for f in roads if f["properties"]["c"] == c] for c in ("major", "secondary", "minor", "service", "path")}
    priority = {"place": 3, "road-major": 2, "road-secondary": 1, "road-minor": 0}
    for lab in labels:
        lab["r"] = priority.get(lab["k"], 0)
    labels = dedupe_places(labels)
    place_zoom(labels)
    places = [lab for lab in labels if lab["k"] == "place"]
    road_labels = sorted((lab for lab in labels if lab["k"] != "place"), key=lambda lab: -lab["r"])
    return {
        "water.geojson": fc([f for f in water if f["geometry"]["type"] == "Polygon"]),
        "waterways.geojson": fc([f for f in water if f["geometry"]["type"] == "LineString"]),
        "green.geojson": fc(green), "areas.geojson": fc(areas), "buildings.geojson": fc(buildings),
        "roads-major.geojson": fc(by_class["major"]), "roads-secondary.geojson": fc(by_class["secondary"]),
        "roads-minor.geojson": fc(by_class["minor"]),
        "roads-service.geojson": fc(by_class["service"] + by_class["path"]),
        "rail.geojson": fc([f for f in rails if not f["properties"]["u"]]),
        "labels-places.json": places,
        "labels-roads.json": road_labels,
        # names that do not overlap at OVERVIEW_ZOOM; the dashboard road maps cannot hide colliding text
        # themselves, so they draw only these
        "labels-places-overview.json": [lab for lab in places if lab["z"] <= OVERVIEW_ZOOM],
        "labels-roads-overview.json": [lab for lab in road_labels if lab["z"] <= OVERVIEW_ZOOM],
    }


def dedupe_places(labels: list[dict], within_m: float = 1500) -> list[dict]:
    """OpenStreetMap often has two points for one neighbourhood; keep one name per place within `within_m`."""
    out: list[dict] = []
    for lab in labels:
        if lab["k"] == "place" and any(
                o["k"] == "place" and o["t"] == lab["t"]
                and math.dist(((o["p"][0] - lab["p"][0]) * 85_000, (o["p"][1] - lab["p"][1]) * 111_000), (0, 0)) < within_m
                for o in out):
            continue
        out.append(lab)
    return out


def place_zoom(labels: list[dict]) -> None:
    """Set lab["z"]: the lowest zoom at which the label does not overlap a more important one (greedy, like a map
    renderer's label placement, done once here). Box size: text width at the drawn pixel size, rotated."""
    zooms = [z / 4 for z in range(40, 77)]          # 10 .. 19 in quarter steps
    placed: list[tuple[float, float, float, float, float, float]] = []   # (minzoom, x, y, half-w, half-h) in world px @ z0
    for lab in sorted(labels, key=lambda lab: (-lab["r"], -len(lab["t"]))):
        size = 11.5 if lab["k"] == "place" else 11
        per_char = 0.92 if lab["k"] == "place" else 0.66   # bold capitals are wide
        w = len(lab["t"]) * size * per_char + 18     # + space around the name
        h = size + 10
        ang = math.radians(lab["a"])
        hw = (abs(w * math.cos(ang)) + abs(h * math.sin(ang))) / 2
        hh = (abs(w * math.sin(ang)) + abs(h * math.cos(ang))) / 2
        x, y = _world(lab["p"])
        lab["z"] = 99
        for z in zooms:
            # two names are both shown from the larger of their zooms on, and are closest there
            hit = any(abs(x - px) * 2 ** max(z, mz) < hw + phw and abs(y - py) * 2 ** max(z, mz) < hh + phh
                      for mz, px, py, phw, phh in placed)
            if not hit:
                lab["z"] = z
                placed.append((z, x, y, hw, hh))
                break


def _world(p) -> tuple[float, float]:
    """Web Mercator world pixels at zoom 0 (512 px world, as MapLibre / deck.gl)."""
    lon, lat = p
    x = (lon + 180) / 360 * 512
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * 512
    return x, y


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", help="Overpass JSON file to build from instead of downloading")
    ap.add_argument("--save-raw", help="also write the downloaded Overpass JSON here")
    ap.add_argument("--out", default=str(OUT_DIR))
    args = ap.parse_args()

    if args.raw:
        osm = json.loads(Path(args.raw).read_text(encoding="utf-8"))
    else:
        osm = download()
        if args.save_raw:
            Path(args.save_raw).write_text(json.dumps(osm), encoding="utf-8")
    if not osm.get("elements"):
        print("ERROR: no OpenStreetMap elements in the response", file=sys.stderr)
        sys.exit(1)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("*.geojson"), *out.glob("*.json")]:      # files of an earlier layout
        old.unlink()
    total = 0
    for name, data in build(osm).items():
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        (out / name).write_text(text, encoding="utf-8")
        size = len(text.encode("utf-8"))
        total += size
        count = len(data["features"] if isinstance(data, dict) else data)
        print(f"  {name:18s} {count:7,d} items  {size / 1e6:6.2f} MB")
    (out / "ATTRIBUTION.txt").write_text(
        "Basemap data © OpenStreetMap contributors, available under the Open Database License (ODbL) 1.0:\n"
        "https://www.openstreetmap.org/copyright\nBuilt by tools/build_basemap.py from an Overpass API extract.\n",
        encoding="utf-8")
    print(f"done: {out}  ({total / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
