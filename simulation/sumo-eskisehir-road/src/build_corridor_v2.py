"""
LAYER 1 (Category 5 on) - SIMPLIFIED CORRIDOR (map version 2, 26 Dec 2026)

Categories 1-4 stay on their own networks. From Category 5 on the road is the redrawn map: both directions start and end
at the same cross-section, four lanes per direction all the way, seven interchanges, side roads of equal length.
Input  sumo/network/source/corridor_v2_map.json   geometry of the drawing (metres, UTM 36N)
Output sumo/network/corridor_v2[_moto].net.xml + .json   same format as corridor.json, so demand, control and metrics are shared

What the drawing does not show but the simulation needs:
  1. acceleration lane  a joining ramp gets its own lane for ACCEL_M metres; it ends in a zipper (drivers take turns)
  2. weaving lane       when the next exit is closer than WEAVE_M, that lane runs on to the exit
  3. traffic lights     where the Söğütözü ramps cross the side road at the same level (actuated, ASSUMPTION)
  4. speed limits       main road 82 km/h, side roads 50, ramps 30-60 from their tightest curve (ASSUMPTION)

    python src/build_corridor_v2.py
"""
import bisect
import math
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402

NAME = "corridor_v2"
ND = os.path.join(common.SUMO_DIR, "network")
ACCEL_M, WEAVE_M, SEG_M, SNAP_M, ENTRY_M, STRIP_M = 200, 330, 500, 30, 90, 1.0
PROJ = "+proj=utm +zone=36 +ellps=WGS84 +datum=WGS84 +units=m +no_defs"
AREA_ORDER = ["Ümitköy", "Beytepe–Hacettepe", "Türkan Saylan", "Bilkent", "ODTÜ", "Söğütözü", "Konya Yolu"]


class Main:
    """One carriageway: u = metres along the direction of travel, offset = metres right of the median edge."""

    def __init__(self, m):
        self.u, self.p, self.r, self.len = m["u"], m["median_edge"], m["right"], m["length_m"]

    def at(self, u, off):
        u = min(max(u, 0.0), self.len)
        i = min(max(bisect.bisect_right(self.u, u) - 1, 0), len(self.u) - 2)
        f = (u - self.u[i]) / (self.u[i + 1] - self.u[i])
        x, y = (self.p[i][k] + (self.p[i + 1][k] - self.p[i][k]) * f for k in (0, 1))
        a, b = (self.r[i][k] + (self.r[i + 1][k] - self.r[i][k]) * f for k in (0, 1))
        n = math.hypot(a, b)
        return x + a / n * off, y + b / n * off

    def project(self, q):
        best = (1e9, 0, 0)
        for i in range(len(self.u) - 1):
            (x0, y0), (x1, y1) = self.p[i], self.p[i + 1]
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            f = min(max(((q[0] - x0) * dx + (q[1] - y0) * dy) / L2, 0), 1)
            px, py = x0 + dx * f, y0 + dy * f
            d = math.dist(q, (px, py))
            if d < best[0]:
                a, b = self.r[i]
                best = (d, self.u[i] + (self.u[i + 1] - self.u[i]) * f, d if (q[0] - px) * a + (q[1] - py) * b > 0 else -d)
        return best[1], best[2]


def trim(points, main, target):
    """Cuts a ramp that runs into (or, reversed, out of) the main road where its centre line reaches `target` metres
    from the median: from there on the lane belongs to the main road. -> kept points, u of the cut."""
    k = len(points) - 1
    u1, o1 = main.project(points[k])
    while k > 1:
        u0, o0 = main.project(points[k - 1])
        if o0 >= target:
            f = (o0 - target) / (o0 - o1) if o0 > o1 else 1.0
            u = u0 + (u1 - u0) * f
            return points[:k] + [list(main.at(u, target))], u
        k, u1, o1 = k - 1, u0, o0
    raise SystemExit("ramp never leaves the main road")


def curve_speed(pts):
    """Comfortable speed (2.2 m/s2 sideways) in the tightest curve, 30-60 km/h in steps of 10."""
    r = 1e9
    for i in range(6, len(pts) - 6, 2):
        a, b, c = pts[i - 6], pts[i], pts[i + 6]
        A = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
        if A > 1e-6:
            r = min(r, math.dist(a, b) * math.dist(b, c) * math.dist(a, c) / (4 * A))
    return max(30, min(60, int(math.sqrt(2.2 * r) * 3.6 // 10 * 10)))


def main():
    mp = common.read_json(os.path.join(ND, "source", NAME + "_map.json"))
    LW, N = mp["lane_width_m"], mp["main_lanes"]
    mains = {d: Main(m) for d, m in mp["main"].items()}
    roads = {r["id"]: r for r in mp["roads"]}
    nodes, edges, cons = {}, {}, []

    def node(i, xy, t="priority"):
        nodes.setdefault(i, [xy[0], xy[1], t])
        return i

    def edge(i, a, b, lanes, kmh, prio, shape, **kw):
        edges[i] = dict(id=i, a=a, b=b, lanes=lanes, kmh=kmh, prio=prio, shape=shape, **kw)

    def connect(a, b, pairs):
        cons.extend((a, b, i, j) for i, j in pairs)

    # ---- where ramps meet the main road. Joining: beside the four lanes. Leaving: from the fourth lane, or from the
    #      weaving lane beside it
    ev = {d: [] for d in mains}
    for r in roads.values():
        if r["end"]["type"] == "main":
            d = r["end"]["direction"]
            r["points"], u = trim(r["points"], mains[d], (N + 0.5) * LW)
            r["lanes"], r["layer"] = (x[:len(r["points"])] for x in (r["lanes"], r["layer"]))
            ev[d].append([u, "in", r["id"]])
        if r["start"]["type"] == "main":
            ev[r["start"]["direction"]].append([r["start"]["u"], "out", r["id"]])
    zones = {d: [] for d in mains}                       # (from, to, True = ends at an exit)
    for d, lst in ev.items():
        lst.sort()
        for k, (u, kind, _) in enumerate(lst):
            if kind != "in":
                continue
            nxt = lst[k + 1] if k + 1 < len(lst) else None
            if nxt and nxt[1] == "out" and nxt[0] - u < WEAVE_M:
                zones[d].append((u, k + 1))
            else:
                z = min(u + ACCEL_M, mains[d].len)
                if mains[d].len - z < 60:
                    z = mains[d].len                     # the extra lane simply runs out of the model
                if nxt and nxt[0] < z + 40:
                    raise SystemExit(f"{d}: acceleration lane at {u:.0f} m overlaps the next ramp")
                zones[d].append((u, z))
        for k, e in enumerate(lst):                      # final cut of the exits
            if e[1] == "out":
                r = roads[e[2]]
                weave = any(z[1] == k and isinstance(z[1], int) and lst[k - 1][1] == "in" for z in zones[d])
                q, u = trim(r["points"][::-1], mains[d], (N + (0.5 if weave else -0.5)) * LW)
                cut = len(r["points"]) - len(q)
                r["points"], r["lanes"], r["layer"] = q[::-1], r["lanes"][cut:], r["layer"][cut:]
                r["_cut"] = cut
                e[0] = u
        zones[d] = [(a, lst[b][0] if isinstance(b, int) else b, isinstance(b, int)) for a, b in zones[d]]

    # ---- main road: cut at every ramp, at the end of the extra lanes and at the 500 m marks
    main_edges, segments, main_after, main_before, pos = {}, [], {}, {}, {}
    for d, M in mains.items():
        hard = sorted({0.0, M.len} | {e[0] for e in ev[d]} | {z[1] for z in zones[d]})
        marks = []
        for k in range(1, int(round(M.len / SEG_M)) + 1):
            m = k * SEG_M
            if m > M.len - 150:
                break
            near = min(hard, key=lambda h: abs(h - m))
            marks.append(near if abs(near - m) < SNAP_M and 0 < near < M.len else float(m))
        cuts = sorted(set(hard) | set(marks))
        seq = []
        lanes_at = lambda u: N + any(a - 0.01 <= u < b - 0.01 for a, b, _ in zones[d])
        for k, u in enumerate(cuts):
            node(f"{d}_{k}", M.at(u, N * LW / 2), "dead_end" if k in (0, len(cuts) - 1) else "priority")
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            n, eid = lanes_at(a), f"{d}_{k + 1:02d}"
            us = [a] + [x for x in M.u if a + 1 < x < b - 1] + [b]
            edge(eid, f"{d}_{k}", f"{d}_{k + 1}", n, 82, 14, [M.at(x, n * LW / 2) for x in us],
                 strip=[M.at(x, (n * LW - STRIP_M) / 2) for x in us])
            seq.append(eid)
            pos[eid] = (a, b)
        main_edges[d] = seq
        at = {round(c, 3): k for k, c in enumerate(cuts)}
        joins = {at[round(e[0], 3)]: e for e in ev[d]}
        for k in range(1, len(cuts) - 1):
            a, b = seq[k - 1], seq[k]
            na, nb, e = edges[a]["lanes"], edges[b]["lanes"], joins.get(k)
            if e:
                main_after[e[2], e[1]], main_before[e[2], e[1]] = b, a
            if nb > na:                                  # a ramp adds its lane on the right
                connect(a, b, [(i, i + 1) for i in range(na)])
            elif na > nb:                                # the extra lane ends: the two right lanes take turns
                connect(a, b, [(0, 0)] + [(i, i - 1) for i in range(1, na)])
                nodes[f"{d}_{k}"][2] = "zipper"
            else:
                connect(a, b, [(i, i) for i in range(na)])
        bounds = [0.0] + marks + [M.len]
        for k, (a, b) in enumerate(zip(bounds, bounds[1:])):
            es = [x for x in seq if a - 0.01 <= pos[x][0] < b - 0.01]
            segments.append({"segment_id": f"{d}_S{k + 1:02d}", "direction": d, "index": k + 1, "start_m": round(a, 1),
                             "edges": es, "edge_start_m": [round(pos[x][0], 1) for x in es],
                             "edge_len_m": [round(pos[x][1] - pos[x][0], 1) for x in es], "end_m": round(b, 1),
                             "length_m": round(b - a, 1), "legal_limit_kmh": 82,
                             "upstream": f"{d}_S{k:02d}" if k else None,
                             "downstream": f"{d}_S{k + 2:02d}" if k + 2 < len(bounds) else None,
                             "lanes": [edges[x]["lanes"] for x in es]})

    # ---- a side road whose first ramp leaves right at its open end gets ENTRY_M more road, so a queue has some room
    for r in roads.values():
        if r["start"]["type"] == "open":
            first = min([h["index"] for x in roads.values() for h in (x["start"], x["end"])
                         if h["type"] == "road" and h["road"] == r["id"]], default=99)
            if first * 3 < ENTRY_M:
                (x0, y0), (x1, y1) = r["points"][0], r["points"][4]
                L, n = math.dist((x0, y0), (x1, y1)), ENTRY_M // 3
                r["points"] = [[x0 - (x1 - x0) / L * 3 * k, y0 - (y1 - y0) / L * 3 * k] for k in range(n, 0, -1)] + r["points"]
                r["lanes"], r["layer"] = r["lanes"][:1] * n + r["lanes"], r["layer"][:1] * n + r["layer"]
                r["_cut"] = r.get("_cut", 0) - n

    # ---- side roads: cut where ramps leave or join and at the level crossings
    cuts = {i: [] for i in roads}
    for r in roads.values():
        for key in ("start", "end"):
            if r[key]["type"] == "road":
                h = r[key]
                cuts[h["road"]].append((h["index"] - roads[h["road"]].get("_cut", 0), f"n_{r['id']}_{key}"))
    for k, c in enumerate(mp["crossings"]):
        node(f"tl_{k + 1}", c["xy"], "traffic_light")
        for i, x in c["roads"]:
            cuts[i].append((x - roads[i].get("_cut", 0), f"tl_{k + 1}"))
    pieces = {}
    for i, r in roads.items():
        P, ln = r["points"], r["lanes"]
        fixed = [0] + sorted(x for x, _ in cuts[i]) + [len(P) - 1]
        for k in range(1, len(P)):                       # a side road that gets wider or narrower between two ramps
            if ln[k] != ln[k - 1] and min(abs(k - x) for x in fixed) > 25:
                cuts[i].append((k, f"w_{i}_{k}"))
        for x, n in cuts[i]:
            node(n, P[x])
    for i, r in roads.items():
        P, last = r["points"], len(r["points"]) - 1
        ends = []
        for key, k in (("start", 0), ("end", last)):
            t = r[key]
            if t["type"] == "main":
                e = main_after[i, "out" if key == "start" else "in"]
                ends.append(edges[e]["a"])
            elif t["type"] == "road":
                ends.append(f"n_{i}_{key}")
            else:
                ends.append(node(f"{i}_{key}", P[k], "dead_end"))
        cs = [(0, ends[0])] + sorted(cuts[i]) + [(last, ends[1])]
        v = curve_speed(P) if r["link"] else 50
        ids = []
        for k, ((a, na), (b, nb)) in enumerate(zip(cs, cs[1:])):
            ln = r["lanes"][a:b + 1]
            n = max(set(ln), key=ln.count)
            eid = i if len(cs) == 2 else f"{i}.{k + 1}"
            edge(eid, na, nb, n, v, 8 if r["link"] else 10, P[a:b + 1], road=i)
            ids.append(eid)
        pieces[i] = ids

    # ---- connections beside the main road
    for (i, kind), e in main_after.items():
        if kind == "in":
            connect(pieces[i][-1], e, [(0, 0)])
        else:
            connect(main_before[i, kind], pieces[i][0], [(0, 0)])
    into = lambda n: [e for e in edges.values() if e["b"] == n]
    outof = lambda n: [e for e in edges.values() if e["a"] == n]

    def side(ramp, host, at_end):
        a, b = (host["shape"][-1], host["shape"][-2]) if at_end else (host["shape"][0], host["shape"][1])
        v = (a[0] - b[0], a[1] - b[1]) if at_end else (b[0] - a[0], b[1] - a[1])
        s = ramp["shape"]
        q = s[-min(12, len(s))] if at_end else s[min(11, len(s) - 1)]
        return "left" if v[0] * (q[1] - a[1]) - v[1] * (q[0] - a[0]) > 0 else "right"

    for n in [x for x in nodes if x.startswith("n_")]:
        I, O = into(n), outof(n)
        if len(I) == 2 and len(O) == 1:                  # a ramp joins a side road
            ramp = next(e for e in I if n.startswith(f"n_{e['road']}_"))
            host = next(e for e in I if e is not ramp)
            o, s = O[0], side(ramp, host, True)
            grow = o["lanes"] - host["lanes"]
            if grow >= ramp["lanes"]:
                connect(ramp["id"], o["id"], [(0, 0 if s == "right" else o["lanes"] - 1)])
                connect(host["id"], o["id"], [(k, k + (1 if s == "right" else 0)) for k in range(host["lanes"])])
            else:
                connect(ramp["id"], o["id"], [(0, 0 if s == "right" else o["lanes"] - 1)])
                connect(host["id"], o["id"], [(k, k) for k in range(host["lanes"])])
                nodes[n][2] = "zipper"
        elif len(I) == 1 and len(O) == 2:                # a ramp leaves a side road
            ramp = next(e for e in O if n.startswith(f"n_{e['road']}_"))
            host = next(e for e in O if e is not ramp)
            i, s = I[0], side(ramp, host, False)
            connect(i["id"], ramp["id"], [(0 if s == "right" else i["lanes"] - 1, 0)])
            connect(i["id"], host["id"], [(k, min(k, host["lanes"] - 1)) for k in range(i["lanes"])])
        else:
            raise SystemExit(f"unexpected junction {n}: {len(I)} in, {len(O)} out")

    for n in [x for x in nodes if x.startswith("w_")]:
        a, b = into(n)[0], outof(n)[0]
        if a["lanes"] > b["lanes"]:
            nodes[n][2] = "zipper"
        connect(a["id"], b["id"], sorted({(min(k, a["lanes"] - 1), min(k, b["lanes"] - 1)) for k in range(max(a["lanes"], b["lanes"]))}))

    # ---- write and convert: the plain network and the one with the motorcycle strip beside the leftmost lane (see
    #      build_filter_lane.py and filtering.py; written here because every lane must stay exactly in place)
    follows = {(a, b) for seq in main_edges.values() for a, b in zip(seq, seq[1:])}
    for name in (NAME, NAME + "_moto"):
        moto = name != NAME
        raw = os.path.join(ND, "_raw", name)
        g = lambda s: " ".join(f"{x:.2f},{y:.2f}" for x, y in s)
        with open(raw + ".nod.xml", "w", encoding="utf-8") as f:
            f.write(f'<nodes>\n  <location netOffset="0.00,0.00" convBoundary="0,0,0,0" origBoundary="0,0,0,0" projParameter="{PROJ}"/>\n')
            f.writelines(f'  <node id="{i}" x="{x:.2f}" y="{y:.2f}" type="{t}"/>\n' for i, (x, y, t) in nodes.items())
            f.write("</nodes>\n")
        with open(raw + ".edg.xml", "w", encoding="utf-8") as f:
            f.write("<edges>\n")
            for e in edges.values():
                strip = moto and "strip" in e
                f.write(f'  <edge id="{e["id"]}" from="{e["a"]}" to="{e["b"]}" numLanes="{e["lanes"] + strip}" speed="{e["kmh"] / 3.6:.3f}" '
                        f'priority="{e["prio"]}" spreadType="center" width="{LW}" shape="{g(e["strip"] if strip else e["shape"])}"'
                        + (f'>\n    <lane index="{e["lanes"]}" allow="motorcycle" width="{STRIP_M:.2f}"/>\n  </edge>\n' if strip else "/>\n"))
            f.write("</edges>\n")
        with open(raw + ".con.xml", "w", encoding="utf-8") as f:
            f.write("<connections>\n")
            f.writelines(f'  <connection from="{a}" to="{b}" fromLane="{i}" toLane="{j}"/>\n' for a, b, i, j in cons)
            if moto:
                f.writelines(f'  <connection from="{a}" to="{b}" fromLane="{edges[a]["lanes"]}" toLane="{edges[b]["lanes"]}"/>\n'
                             for a, b in sorted(follows))
            f.write("</connections>\n")
        subprocess.run([shutil.which("netconvert") or os.path.join(os.environ["SUMO_HOME"], "bin", "netconvert"),
                        "-n", raw + ".nod.xml", "-e", raw + ".edg.xml", "-x", raw + ".con.xml",
                        "-o", os.path.join(ND, name + ".net.xml"), "--offset.disable-normalization", "true",
                        "--no-turnarounds", "true", "--no-warnings", "true", "--junctions.limit-turn-speed", "-1",
                        "--tls.default-type", "actuated", "--junctions.corner-detail", "5"], check=True)

    # ---- ramp list: every way between the open end of a side road and the main road
    net = sumolib.net.readNet(os.path.join(ND, NAME + ".net.xml"))
    on_main = {e for s in main_edges.values() for e in s}
    nxt, prv = {}, {}
    for e in net.getEdges():
        for o in e.getOutgoing():
            if e.getID() not in on_main and o.getID() not in on_main:
                nxt.setdefault(e.getID(), []).append(o.getID())
                prv.setdefault(o.getID(), []).append(e.getID())
    length = {e.getID(): e.getLength() for e in net.getEdges()}

    def ways(e, step):
        """All simple ways from e to an open end."""
        out, stack = [], [[e]]
        while stack:
            p = stack.pop()
            more = [x for x in step.get(p[-1], []) if x not in p]
            n = nodes[edges[p[-1]]["a" if step is prv else "b"]]
            if n[2] == "dead_end":
                out.append(p)
            stack += [p + [x] for x in more]
        return sorted(out, key=lambda p: sum(length[x] for x in p))

    ramps = []
    for (i, kind), e in main_after.items():
        r, first = roads[i], pieces[i][-1 if kind == "in" else 0]
        d = e.split("_")[0]
        ws = ways(first, prv if kind == "in" else nxt)
        done = set()
        for w in ws:                                     # one way per open end (the shortest)
            if w[-1] in done:
                continue
            done.add(w[-1])
            path = w[::-1] if kind == "in" else w
            ramps.append({"id": first if len({x[-1] for x in ws}) == 1 else f"{first}-{edges[w[-1]]['road']}", "kind": kind,
                          "direction": d, "main_edge": e, "lanes": 1, "road_type": "trunk_link", "area": r["area"],
                          "path": path, "storage_m": round(sum(length[x] for x in path)),
                          "merge": "acceleration lane" if kind == "in" else "exit", "km": round(pos[e][0] / 1000, 3)})
    for r in ramps:                                      # one ramp with two open ends: its traffic is shared between them
        n = sum(x["main_edge"] == r["main_edge"] and x["kind"] == r["kind"] for x in ramps)
        if n > 1:
            r["share"] = round(1 / n, 3)
    ramps.sort(key=lambda r: (r["direction"], r["km"], r["id"]))
    table = {"network": NAME, "map_version": 2, "main_feed": {d: [] for d in mains}, "main_edges": main_edges,
             "segments": segments, "ramps": ramps,
             "extra_lanes": {d: [[round(a), round(b), "weaving" if w else "acceleration"] for a, b, w in z]
                             for d, z in zones.items()}}
    common.write_json(os.path.join(ND, NAME + ".json"), table)
    common.write_json(os.path.join(ND, NAME + "_moto.json"),
                      dict(table, network=NAME + "_moto", filter_lanes={e: edges[e]["lanes"] for q in main_edges.values() for e in q}))
    for d in mains:
        print(d, f"{mains[d].len / 1000:.2f} km", sum(s["direction"] == d for s in segments), "segments,", len(main_edges[d]),
              "edges, extra lanes", [f"{a:.0f}-{b:.0f}{'w' if w else ''}" for a, b, w in zones[d]])
    for r in ramps:
        print(f"{r['direction']:4} {r['km']:6.2f} {r['kind']:3} {r['area']:18} {r["id"]:28} {r['storage_m']:4} m  {' '.join(r['path'])}")


if __name__ == "__main__":
    main()
