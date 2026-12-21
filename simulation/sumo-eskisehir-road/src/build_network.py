"""
LAYER 1 — ROAD NETWORK

Builds a MAIN-ROAD-ONLY network from the Eskişehir Road map of the earlier demo (common.SOURCE_NET):
  - Alignment, curvature and length as on the map (two directions: east = Ümitköy→Söğütözü, west = reverse).
  - NO ramps, side roads or junctions (Scenario Plan, Categories 1-2).
  - A fixed number of lanes per direction (default 3). The map's auxiliary entry/exit lanes are dropped: without
    ramps they end in nowhere and create an artificial bottleneck at every ramp. Lane drop is a separate
    scenario (4.5).
  - The road is cut into segments and EACH SEGMENT IS ONE SUMO EDGE: segment_id = edge_id (e.g. east_S01).
    Measurement and speed limit go to exactly the same place (SRS guide 18.1).

Outputs (sumo/network/):
  <name>.net.xml          SUMO network
  <name>.segments.json    segment table (DI-2: id, direction, start/end, length, lanes, limit, neighbours)

Run (with the Flatpak SUMO Python; ./run.sh network ... does this):
  python3 src/build_network.py --lanes 3 --segment 500 --limit 82
"""
import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402

SOURCE_ROUTE_IDS = {"east": "dogu_ana", "west": "bati_ana"}   # route ids in common.SOURCE_ROUTES (earlier demo)
DIRECTION_LABEL = {"east": "Ümitköy → Söğütözü", "west": "Söğütözü → Ümitköy"}


def route_shape(net, edge_ids):
    """Concatenates the centre lines of the route's edges into one polyline."""
    pts = []
    for eid in edge_ids:
        for p in net.getEdge(eid).getShape():
            if not pts or math.dist(pts[-1], p) > 0.5:
                pts.append((round(p[0], 2), round(p[1], 2)))
    return pts


def length(shape):
    return sum(math.dist(a, b) for a, b in zip(shape, shape[1:]))


def cut(shape, cut_points):
    """Splits the polyline at the given distances (increasing). Returns the list of piece shapes."""
    pieces, cur, pos = [], [shape[0]], 0.0
    cuts = list(cut_points)
    for a, b in zip(shape, shape[1:]):
        d = math.dist(a, b)
        while cuts and cuts[0] <= pos + d:
            t = (cuts.pop(0) - pos) / d if d else 0
            p = (round(a[0] + t * (b[0] - a[0]), 2), round(a[1] + t * (b[1] - a[1]), 2))
            cur.append(p)
            pieces.append(cur)
            cur = [p]
        cur.append(b)
        pos += d
    pieces.append(cur)
    # drop duplicate points (a cut exactly on a vertex)
    return [[p for i, p in enumerate(s) if i == 0 or math.dist(p, s[i - 1]) > 0.01] for s in pieces]


EXTENSION = os.path.join(common.SUMO_DIR, "network", "source", "d200_beyond_umitkoy_utm36.json")
# Real speed limits of the extension (OSM maxspeed of the eastbound D200 ways), as km BEFORE Ümitköy:
# 82 km/h for the first 6.9 km (urban section), 110 km/h beyond it. The OSM lane counts are 3 on the main
# carriageway; the 4-5 lanes at interchanges are auxiliary entry/exit lanes, dropped like on the original map.
EXT_LIMITS_KMH = [(0.0, 6.90, 82), (6.90, 99.0, 110)]


def extension_limit(km_before_umitkoy, default):
    for a, b, v in EXT_LIMITS_KMH:
        if a <= km_before_umitkoy < b:
            return v
    return default


def upstream_extension(metres, join_point):
    """The last `metres` of the eastbound D200 (Dumlupınar Bulvarı) carriageway before Ümitköy, from OpenStreetMap
    (sumo/network/source/, chained by chain_d200.py, © OpenStreetMap contributors, ODbL). Ends at join_point."""
    pts = [tuple(p) for p in common.read_json(EXTENSION)["east"]]
    # cut the OSM polyline where it comes closest to the start of the demo route, keep what lies before it
    j = min(range(len(pts)), key=lambda i: math.dist(pts[i], join_point))
    pts = pts[:j]
    out, acc = [pts[-1]], 0.0
    for a, b in zip(reversed(pts[:-1]), reversed(pts[1:])):
        d = math.dist(a, b)
        if acc + d >= metres:
            t = (metres - acc) / d
            out.append((round(b[0] + t * (a[0] - b[0]), 2), round(b[1] + t * (a[1] - b[1]), 2)))
            break
        out.append(a)
        acc += d
    out.reverse()
    if math.dist(out[-1], join_point) < 0.5:
        out = out[:-1]
    return [(round(x, 2), round(y, 2)) for x, y in out]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lanes", type=int, default=3)
    ap.add_argument("--segment", type=int, default=500, help="segment length (m)")
    ap.add_argument("--limit", type=float, default=82, help="legal speed limit (km/h)")
    ap.add_argument("--east-upstream-km", type=float, default=0,
                    help="extend the eastbound road this many km upstream of Ümitköy (real D200 geometry from OSM)")
    args = ap.parse_args()

    name = f"mainroad_{args.lanes}lane_{args.segment}m"
    if args.east_upstream_km:
        name += f"_up{args.east_upstream_km:g}km"
    target = os.path.join(common.SUMO_DIR, "network")
    raw = os.path.join(target, "_raw")
    os.makedirs(raw, exist_ok=True)

    net = sumolib.net.readNet(common.SOURCE_NET)
    routes = {r.id: r.edges.split() for r in sumolib.xml.parse(common.SOURCE_ROUTES, "route")}

    nodes, edges, segments = [], [], []
    for direction, route_id in SOURCE_ROUTE_IDS.items():
        shape = route_shape(net, routes[route_id])
        if direction == "east" and args.east_upstream_km:
            shape = upstream_extension(args.east_upstream_km * 1000, shape[0]) + shape
        L = length(shape)
        n = max(1, round(L / args.segment))           # the last piece is 0.5–1.5 segments long
        if L - (n - 1) * args.segment > 1.5 * args.segment:
            n += 1
        cuts = [i * args.segment for i in range(1, n)]
        pieces = cut(shape, cuts)
        bounds = [0.0] + cuts + [L]
        ext_m = L - length(route_shape(net, routes[route_id])) if direction == "east" and args.east_upstream_km else 0
        for i, piece in enumerate(pieces):
            limit = args.limit
            mid = (bounds[i] + bounds[i + 1]) / 2
            if mid < ext_m:                                   # segment on the extension beyond Ümitköy
                limit = extension_limit((ext_m - mid) / 1000, args.limit)
            nodes.append((f"{direction}_N{i:02d}", piece[0]))
            sid = f"{direction}_S{i + 1:02d}"
            edges.append((sid, f"{direction}_N{i:02d}", f"{direction}_N{i + 1:02d}", piece, limit))
            segments.append({
                "segment_id": sid, "direction": direction, "direction_name": DIRECTION_LABEL[direction],
                "index": i + 1, "start_m": round(bounds[i], 1), "end_m": round(bounds[i + 1], 1),
                "length_m": round(bounds[i + 1] - bounds[i], 1),
                "lanes": args.lanes, "legal_limit_kmh": limit,
                "upstream": f"{direction}_S{i:02d}" if i > 0 else None,
                "downstream": f"{direction}_S{i + 2:02d}" if i + 1 < len(pieces) else None,
            })
        nodes.append((f"{direction}_N{len(pieces):02d}", pieces[-1][-1]))
        print(f"{direction}: {L / 1000:.2f} km, {len(pieces)} segments")

    nod = os.path.join(raw, f"{name}.nod.xml")
    edg = os.path.join(raw, f"{name}.edg.xml")
    with open(nod, "w", encoding="utf-8") as f:
        f.write("<nodes>\n")
        for nid, (x, y) in nodes:
            f.write(f'    <node id="{nid}" x="{x}" y="{y}" type="priority"/>\n')
        f.write("</nodes>\n")
    with open(edg, "w", encoding="utf-8") as f:
        f.write("<edges>\n")
        for eid, a, b, piece, limit in edges:
            shp = " ".join(f"{x},{y}" for x, y in piece)
            f.write(f'    <edge id="{eid}" from="{a}" to="{b}" numLanes="{args.lanes}" '
                    f'speed="{limit / 3.6:.4f}" priority="10" spreadType="center" '
                    f'disallow="pedestrian bicycle" shape="{shp}"/>\n')
        f.write("</edges>\n")

    out = os.path.join(target, f"{name}.net.xml")
    subprocess.run(["netconvert", "-n", nod, "-e", edg, "-o", out,
                    "--offset.disable-normalization", "true",   # coordinates = UTM 36 (same as the source map)
                    "--no-turnarounds", "true",
                    "--geometry.remove", "false",
                    "--junctions.limit-turn-speed", "-1",
                    "--no-warnings", "true"], check=True)
    common.write_json(os.path.join(target, f"{name}.segments.json"), {
        "network": name, "source": os.path.basename(common.SOURCE_NET),
        "description": "Main road only; each segment = 1 edge. Distances from the start of the direction (m).",
        "segments": segments})
    print(f"Written: sumo/network/{name}.net.xml and {name}.segments.json ({len(segments)} segments)")


if __name__ == "__main__":
    main()
