"""
LAYER 1 (Category 3-4) — REAL CORRIDOR WITH JUNCTIONS AND SIDE ROADS

Builds the Eskişehir Road between Ümitköy and Söğütözü from the raw OpenStreetMap network, this time with its real
lane counts, the collector roads and every road that joins or leaves the carriageway:

  1. main road    the same edges as in Categories 1-2 (routes of the first demo), real lane count 2-7 per direction
  2. side roads   every on-ramp, off-ramp and side street open to cars (type tertiary or higher, plus named streets);
                  each on-ramp keeps >= FEED_M of the real road behind it, so its queue is visible and is not cut off
  3. merges       "joining without its own lane" (the ramp has to squeeze into an existing lane) is detected from the
                  connections. Such a ramp gets an acceleration lane (ACCEL_M) that ends in a ZIPPER (vehicles take
                  turns), so nobody stands at a give-way line; small streets are zippers without that lane
  4. segments     500 m control segments; a segment is a LIST of SUMO edges that ends exactly at the 500 m mark


    flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/build_corridor.py
Outputs: sumo/network/corridor[_lanes].net.xml + .json (segments, ramps, merges)
"""
import argparse
import math
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402
from build_network import cut  # noqa: E402

RAW_NET = os.path.expanduser("~/ankara_eskisehir.net.xml")       # full OSM import of the area (© OpenStreetMap)
ROUTE_IDS = {"east": "dogu_ana", "west": "bati_ana"}
MAIN_FEED = {"east": ["1073556096#0", "1073556096#1"], "west": []}  # real road before km 0 (room for a queue)
FEED_M, EXIT_M, SEG_M = 600, 250, 500
ACCEL_M = 180       # acceleration lane of a ramp without its own lane. ASSUMPTION: tapers are not tagged in OSM
ROAD_TYPES = ("trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary")
NAMED_STREETS = {"-225371720#0": "2075. Cadde", "225371720#0": "2075. Cadde",
                 "226856592#1": "2079. Cadde", "-226856592#1": "2079. Cadde"}
# junction areas (km from the start of the direction; names from the OSM motorway_junction nodes)
AREAS = {"east": [(0, 1.2, "Ümitköy"), (1.2, 2.3, "Beytepe–Hacettepe"), (2.3, 4.2, "Collector road"),
                  (4.2, 5.3, "Bilkent"), (5.3, 7.0, "ODTÜ"), (7.0, 99, "Söğütözü")],
         "west": [(0, 2.2, "Söğütözü"), (2.2, 3.3, "ODTÜ"), (3.3, 4.6, "Bilkent"), (4.6, 5.6, "Collector road"),
                  (5.6, 6.2, "Side streets"), (6.2, 7.6, "Beytepe–Hacettepe"), (7.6, 99, "Ümitköy")]}


def rtype(e):
    return (e.getType() or "").replace("highway.", "")


def chain(edge, main, metres, upstream):
    """The road behind (or after) a ramp: follows the biggest neighbouring road until `metres` are collected."""
    path, total, seen = [edge], edge.getLength(), {edge.getID()}
    while total < metres:
        nb = path[-1].getIncoming() if upstream else path[-1].getOutgoing()
        nb = [x for x in nb if x.getID() not in seen and x.getID() not in main and x.allows("passenger")
              and x.getFunction() != "internal"]
        if upstream:                                  # no U-turn, and do not run back into the carriageway
            nb = [x for x in nb if x.getFromNode() is not path[-1].getToNode()
                  and not any(i.getID() in main for i in x.getFromNode().getIncoming())]
        else:
            nb = [x for x in nb if x.getToNode() is not path[-1].getFromNode()
                  and not any(o.getID() in main for o in x.getToNode().getOutgoing())]
        if not nb:
            break
        x = max(nb, key=lambda q: (q.getLaneNumber(), q.getSpeed(), q.getLength()))
        path.append(x)
        seen.add(x.getID())
        total += x.getLength()
    return list(reversed(path)) if upstream else path


def collect(net, routes):
    main = {e for r in routes.values() for e in r}
    ramps = []
    for d, rid in ROUTE_IDS.items():
        m = 0.0
        mids = routes[rid]
        for i, eid in enumerate(mids):
            E = net.getEdge(eid)
            around = [("in", x) for x in E.getIncoming()]
            if i:
                around += [("out", x) for x in net.getEdge(mids[i - 1]).getOutgoing()]
            for kind, x in around:
                if x.getID() in main or not x.allows("passenger") or x.getID() == MAIN_FEED["east"][-1]:
                    continue
                if rtype(x) not in ROAD_TYPES and x.getID() not in NAMED_STREETS:
                    continue
                path = chain(x, main, FEED_M if kind == "in" else EXIT_M, kind == "in")
                ramps.append({"id": x.getID(), "kind": kind, "direction": d, "km_raw": m / 1000,
                              "main_edge": eid, "lanes": x.getLaneNumber(), "road_type": rtype(x),
                              "area": next(n for a, b, n in AREAS[d] if a <= m / 1000 < b),
                              "path": [p.getID() for p in path],
                              "storage_m": round(sum(p.getLength() for p in path))})
            m += E.getLength()
    # an out-ramp that leads back to the same carriageway is a collector road, not an exit
    for r in ramps:
        if r["kind"] == "out":
            stack, seen = [(net.getEdge(r["id"]), 0.0, [r["id"]])], set()
            while stack:
                e, dist, p = stack.pop(0)
                if e.getID() in seen or dist > 900:
                    continue
                seen.add(e.getID())
                for y in e.getOutgoing():
                    if y.getID() in routes[ROUTE_IDS[r["direction"]]]:
                        if y.getID() != r["main_edge"] and "rejoin" not in r and r["area"] == "Collector road":
                            r["rejoin"], r["path"] = y.getID(), p
                    elif y.getID() not in main and y.allows("passenger"):
                        stack.append((y, dist + e.getLength(), p + [y.getID()]))
    return main, ramps


def cut_edge(edges, nodes, ntree, etree, cons, e, at, lens):
    """Cuts edge e at `at` metres: e keeps the first piece, the rest becomes '<e>.a' (same lanes, same connections)."""
    E, new = edges[e], e + ".a"
    pt = lambda n: (float(nodes[n].get("x")), float(nodes[n].get("y")))
    shape = [tuple(map(float, p.split(",")[:2])) for p in (E.get("shape") or "").split()] or \
            [pt(E.get("from")), pt(E.get("to"))]
    total = sum(math.dist(p, q) for p, q in zip(shape, shape[1:]))
    s1, s2 = cut(shape, [at * total / lens[e]])
    nid = f"acc_{e.replace('#', '_')}"
    nodes[nid] = ET.SubElement(ntree.getroot(), "node", id=nid, x=f"{s1[-1][0]:.2f}", y=f"{s1[-1][1]:.2f}",
                               type="priority")
    F = ET.SubElement(etree.getroot(), "edge", dict(E.attrib, id=new))
    for l in E.findall("lane"):
        ET.SubElement(F, "lane", dict(l.attrib))
    F.set("from", nid)
    E.set("to", nid)
    for x, shp in ((E, s1), (F, s2)):
        x.set("shape", " ".join(f"{a:.2f},{b:.2f}" for a, b in shp))
        x.attrib.pop("length", None)
    edges[new] = F
    for c in cons:
        if c.get("from") == e:
            c.set("from", new)
    for k in range(int(E.get("numLanes"))):
        ET.SubElement(cons, "connection", {"from": e, "to": new, "fromLane": str(k), "toLane": str(k)})
    lens[new], lens[e] = lens[e] - at, at


def run(*cmd):
    subprocess.run(list(cmd), check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.parse_args()
    name = "corridor"
    out = os.path.join(common.SUMO_DIR, "network")
    raw = os.path.join(out, "_raw")
    os.makedirs(raw, exist_ok=True)

    net = sumolib.net.readNet(RAW_NET)
    routes = {r.id: r.edges.split() for r in sumolib.xml.parse(common.SOURCE_ROUTES, "route") if r.id}
    main_edges, ramps = collect(net, routes)
    keep = main_edges | {e for r in ramps for e in r["path"]} | set(MAIN_FEED["east"])

    stem = os.path.join(raw, name)
    with open(stem + ".keep.txt", "w") as f:
        f.write("\n".join(sorted(keep)))
    run("netconvert", "-s", RAW_NET, "--keep-edges.input-file", stem + ".keep.txt", "--plain-output-prefix", stem,
        "--tls.discard-loaded", "true", "--no-warnings", "true", "-o", stem + ".tmp.net.xml")

    lens = {e.getID(): e.getLength() for e in sumolib.net.readNet(stem + ".tmp.net.xml").getEdges()}
    etree = ET.parse(stem + ".edg.xml")
    edges = {e.get("id"): e for e in etree.getroot().findall("edge")}
    ntree = ET.parse(stem + ".nod.xml")
    nodes = {n.get("id"): n for n in ntree.getroot().findall("node")}
    ctree = ET.parse(stem + ".con.xml")
    cons = ctree.getroot()

    # ---- main road has priority everywhere
    for e in main_edges:
        edges[e].set("priority", "14")
    for r in ramps:
        for e in r["path"]:
            if e not in main_edges and int(edges[e].get("priority", 1)) >= 13:
                edges[e].set("priority", "11")
    nlanes = lambda e: int(edges[e].get("numLanes"))
    link = lambda f, t: [c for c in cons.findall("connection") if c.get("from") == f and c.get("to") == t
                         and c.get("fromLane") is not None]

    def connect(f, t, pairs):
        for c in link(f, t):
            cons.remove(c)
        for i, j in pairs:
            ET.SubElement(cons, "connection", {"from": f, "to": t, "fromLane": str(i), "toLane": str(j)})

    def widen(e, n):
        edges[e].set("numLanes", str(n))
        for l in list(edges[e].findall("lane")):
            edges[e].remove(l)

    merges, widened = [], []
    exit_at = {x["main_edge"]: x for x in ramps if x["kind"] == "out" and x["road_type"] not in ("tertiary", "residential")}
    joins = {x["main_edge"] for x in ramps if x["kind"] == "in" and x["road_type"] not in ("tertiary", "residential")}

    for r in sorted((x for x in ramps if x["kind"] == "in"), key=lambda x: (x["direction"], x["km_raw"])):
        route, E = routes[ROUTE_IDS[r["direction"]]], r["main_edge"]
        i = route.index(E)
        mine, up = link(r["id"], E), link(route[i - 1], E)
        r["shared_lanes"] = sorted({int(c.get("toLane")) for c in mine} & {int(c.get("toLane")) for c in up})
        r["lanes_before"], r["lanes_after"] = nlanes(route[i - 1]), nlanes(E)
        node = nodes[edges[E].get("from")]
        merges.append(r)
        if not r["shared_lanes"]:
            r["merge"] = "own lane"
            continue
        if r["road_type"] in ("tertiary", "residential"):    # small street: takes turns with the right lane
            connect(r["id"], E, [(0, 0)])
            connect(route[i - 1], E, [(k, min(k, nlanes(E) - 1)) for k in range(nlanes(route[i - 1]))])
            node.set("type", "zipper")
            r["merge"] = "zipper"
            continue
        # ramp joins in its own acceleration lane(s): the cross-section after the merge is main + ramp lanes
        extra = nlanes(route[i - 1]) + r["lanes"] - nlanes(E)
        want = ACCEL_M
        done, j, zone = 0.0, i, []
        while True:
            e = route[j]
            zone.append(e)
            if done + lens[e] >= want:
                cut_at = want - done
                if lens[e] - cut_at > 40:                    # split: the acceleration lane ends inside this edge
                    cut_edge(edges, nodes, ntree, etree, cons, e, cut_at, lens)
                    route.insert(j + 1, e + ".a")
                    main_edges.add(e + ".a")
                break
            done += lens[e]
            if j + 1 >= len(route) or route[j + 1] in exit_at or route[j + 1] in joins:
                break
            j += 1
        before = {e: nlanes(e) for e in zone}
        after_edge = route[j + 1] if j + 1 < len(route) else None
        tail = {t: [(int(c.get("fromLane")), int(c.get("toLane"))) for c in link(zone[-1], t)]
                for t in {c.get("to") for c in cons.findall("connection") if c.get("from") == zone[-1]}}
        for e in zone:
            widen(e, before[e] + extra)
            widened.append(e)
        up_n = nlanes(route[i - 1])
        connect(r["id"], E, [(k, k) for k in range(r["lanes"])])
        connect(route[i - 1], E, [(k, k + r["lanes"]) for k in range(up_n)])
        for e, f in zip(zone, zone[1:]):
            m, n = nlanes(e), nlanes(f)
            connect(e, f, [(k, max(0, k - (m - n))) for k in range(m)] + [(m - 1, k) for k in range(m, n)])
        m = nlanes(zone[-1])
        for t, old in tail.items():
            if t != after_edge and old:                      # an exit right after the zone: use it from the right lanes
                n = nlanes(t)
                connect(zone[-1], t, [(k, min(k, n - 1)) for k in range(min(m - 1, max(n, 1)))])
        if after_edge:
            n = nlanes(after_edge)
            avail = list(range(m))
            k_over = max(0, len(avail) - n)                  # lanes too many: share pairwise from the right
            pairs, tgt = [], 0
            src = list(avail)
            while src:
                pairs.append((src.pop(0), min(tgt, n - 1)))
                if k_over and src:
                    pairs.append((src.pop(0), min(tgt, n - 1)))
                    k_over -= 1
                tgt += 1
            if tgt < n:
                pairs += [(avail[-1], x) for x in range(tgt, n)]
            connect(zone[-1], after_edge, pairs)
            if len(avail) > n:
                nodes[edges[after_edge].get("from")].set("type", "zipper")
        r["merge"] = "acceleration lane"
        r["accel_m"] = round(sum(lens[e] for e in zone))

    # ---- lanes that led to a bay / service road outside the model would end in nowhere: they merge instead
    for rid in ROUTE_IDS.values():
        for e, f in zip(routes[rid], routes[rid][1:]):
            used = {int(c.get("fromLane")) for c in cons.findall("connection")
                    if c.get("from") == e and c.get("fromLane") is not None and c.get("to")}
            for k in set(range(nlanes(e))) - used:
                ET.SubElement(cons, "connection", {"from": e, "to": f, "fromLane": str(k),
                                                   "toLane": "0" if k < nlanes(e) / 2 else str(nlanes(f) - 1)})
                nodes[edges[f].get("from")].set("type", "zipper")
                print("dead-end lane now merges:", e, k)

    # ---- the road behind the ramps: where two kept roads join, they take turns as well (no give-way line)
    feeder_edges = {e for r in ramps if r["kind"] == "in" for e in r["path"]}
    into = {}
    for c in cons.findall("connection"):
        if c.get("to") in edges and c.get("from") in edges:
            into.setdefault(c.get("to"), set()).add(c.get("from"))
    for e in sorted(feeder_edges):
        if len(into.get(e, ())) > 1:
            nodes[edges[e].get("from")].set("type", "zipper")

    # ---- a 2-lane ramp is fed by two lanes of the road behind it when that road has them (OSM import kept only one)
    for r in ramps:
        if r["kind"] == "in":
            for e, f in zip(r["path"], r["path"][1:]):
                n = min(nlanes(e), nlanes(f))
                if len({c.get("fromLane") for c in link(e, f)}) < n:
                    connect(e, f, [(k, k) for k in range(n)])

    # ---- forks: lanes of the branch that leaves to the right must lie right of the lanes that go straight on, otherwise
    #      the two streams cross each other at the fork and both stop
    turn = {(c.get("from"), c.get("to")): c.get("dir") for c in ET.parse(f"{stem}.tmp.net.xml").getroot().findall("connection")}
    for e in list(edges):
        out_ = [c for c in cons.findall("connection") if c.get("from") == e and c.get("to") in edges]
        to = {c.get("to") for c in out_}
        right = [t for t in to if turn.get((e, t), "").lower() == "r"]
        if len(to) != 2 or len(right) != 1 or turn.get((e, (to - set(right)).pop())) != "s":
            continue
        r_, s_ = right[0], (to - set(right)).pop()
        if max(int(c.get("fromLane")) for c in out_ if c.get("to") == r_) > \
                min(int(c.get("fromLane")) for c in out_ if c.get("to") == s_):
            last_r = max(int(c.get("fromLane")) for c in out_ if c.get("to") == r_)
            stay = [c for c in out_ if c.get("to") == s_ and int(c.get("fromLane")) >= last_r]
            if {c.get("toLane") for c in stay} == {str(j) for j in range(nlanes(s_))}:
                for c in out_:                       # enough: the lanes right of a shared lane are exit-only
                    if c.get("to") == s_ and c not in stay:
                        cons.remove(c)
                print("fork without crossing:", e, "lanes right of", last_r, "exit only, lane", last_r, "shared")
                continue
            n, m, k = nlanes(e), min(nlanes(r_), nlanes(e)), nlanes(s_)
            connect(e, r_, [(j, j) for j in range(m)])
            first = max(n - k, m - 1)
            connect(e, s_, [(min(first + j, n - 1), j) for j in range(k)])
            print("fork without crossing:", e, f"{n} lanes -> {m} right, {k} straight")

    # ---- collector road: the lanes that through traffic enters but that lead nowhere (4 lanes -> 2) merge too
    for e in sorted({x for r in ramps if "rejoin" in r for x in r["path"]} - main_edges):
        out_ = [c for c in cons.findall("connection") if c.get("from") == e and c.get("to") in edges]
        dead = set(range(nlanes(e))) - {int(c.get("fromLane")) for c in out_ if c.get("fromLane") is not None}
        fed = {int(c.get("toLane")) for c in cons.findall("connection") if c.get("to") == e and c.get("toLane") is not None}
        if len({c.get("to") for c in out_}) == 1 and dead & fed:
            f = out_[0].get("to")
            m, n = nlanes(e), nlanes(f)
            connect(e, f, [(k, k * n // m) for k in range(m)])
            nodes[edges[f].get("from")].set("type", "zipper")
            print("collector lanes merge:", e, m, "->", f, n)

    # ---- 500 m marks: split the edge that contains the mark
    segs = []
    for d, rid in ROUTE_IDS.items():
        m, cur, start = 0.0, [], 0.0
        total = sum(lens[e] for e in routes[rid])
        nseg = round(total / SEG_M)
        marks = [SEG_M * k for k in range(1, nseg)]
        parts = []                                  # (edge id, length, start metre)
        for e in routes[rid]:
            L, cuts = lens[e], []
            for mk in marks:
                off = mk - m
                if 15 < off < L - 15:
                    cuts.append(off)
            prev = 0.0
            ids = [e] + [f"{e}.s{k + 1}" for k in range(len(cuts))]
            for k, c in enumerate(cuts):
                ET.SubElement(edges[e], "split", pos=f"{c:.2f}", id=f"cut_{d}_{e.replace('#', '_')}_{k}",
                              idBefore=ids[k], idAfter=ids[k + 1])
                parts.append((ids[k], c - prev, m + prev))
                prev = c
            parts.append((ids[-1], L - prev, m + prev))
            if cuts:                                # what leaves the edge now leaves its last piece
                for c in cons:
                    if c.get("from") == e:
                        c.set("from", ids[-1])
            m += L
        for eid, L, s0 in parts:
            idx = min(int((s0 + L / 2) // SEG_M), nseg - 1)
            if idx >= len(segs_d := [s for s in segs if s["direction"] == d]):
                segs.append({"segment_id": f"{d}_S{idx + 1:02d}", "direction": d, "index": idx + 1,
                             "start_m": round(s0, 1), "edges": [], "edge_start_m": [], "edge_len_m": []})
                segs_d = [s for s in segs if s["direction"] == d]
            s = segs_d[-1]
            s["edges"].append(eid)
            s["edge_start_m"].append(round(s0, 1))
            s["edge_len_m"].append(round(L, 1))
            s["end_m"] = round(s0 + L, 1)
    by_dir = {}
    for s in segs:
        by_dir.setdefault(s["direction"], []).append(s)
    for lst in by_dir.values():
        for i, s in enumerate(lst):
            s["length_m"] = round(s["end_m"] - s["start_m"], 1)
            s["legal_limit_kmh"] = 82
            s["upstream"] = lst[i - 1]["segment_id"] if i else None
            s["downstream"] = lst[i + 1]["segment_id"] if i + 1 < len(lst) else None
    for e in main_edges:                            # OSM: 82 km/h along the corridor (a few short edges say 80/100)
        edges[e].set("speed", f"{82 / 3.6:.3f}")
        for l in edges[e].findall("lane"):
            l.attrib.pop("speed", None)

    for t, ext in ((etree, "edg"), (ntree, "nod"), (ctree, "con")):
        t.write(f"{stem}.{ext}.xml", encoding="utf-8", xml_declaration=True)
    target = os.path.join(out, f"{name}.net.xml")
    run("netconvert", "-n", stem + ".nod.xml", "-e", stem + ".edg.xml", "-x", stem + ".con.xml",
        "-t", stem + ".typ.xml", "-o", target, "--offset.disable-normalization", "true", "--no-turnarounds", "true",
        "--no-warnings", "true", "--junctions.limit-turn-speed", "-1")

    # ---- final edge ids (after splitting) and positions on the real axis
    final = sumolib.net.readNet(target)
    pos = {e: (s["direction"], a0, L) for s in segs for e, a0, L in zip(s["edges"], s["edge_start_m"], s["edge_len_m"])}
    missing = [e for e in pos if not final.hasEdge(e)]
    if missing:
        raise SystemExit(f"edges lost in netconvert: {missing[:5]}")
    for s in segs:
        s["lanes"] = [final.getEdge(e).getLaneNumber() for e in s["edges"]]
    main_seq = {d: [e for s in by_dir[d] for e in s["edges"]] for d in by_dir}
    for r in ramps:
        r["km"] = round(pos[r["main_edge"]][1] / 1000, 3)
        r.pop("km_raw")
    common.write_json(os.path.join(out, f"{name}.json"),
                      {"network": name, "main_feed": MAIN_FEED, "main_edges": main_seq, "segments": segs, "ramps": ramps,
                       "widened_edges": widened})
    for d in main_seq:
        print(d, f"{by_dir[d][-1]['end_m'] / 1000:.2f} km", len(by_dir[d]), "segments",
              "lanes", sorted({n for s in by_dir[d] for n in s["lanes"]}))
    for r in ramps:
        print(f"{r['direction']:4} {r['km']:5.2f} {r['kind']:3} {r['area']:18} lanes={r['lanes']} {r['road_type']:13}"
              f" storage={r['storage_m']:4} m {r.get('merge', 'rejoins ' + r['rejoin'] if 'rejoin' in r else '')} {r['id']}")


if __name__ == "__main__":
    main()
