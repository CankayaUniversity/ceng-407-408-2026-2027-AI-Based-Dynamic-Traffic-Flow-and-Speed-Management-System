"""
Demand for the corridor with junctions (Categories 3-4): who enters where, who leaves where.

Origins       the start of the carriageway and every on-ramp / side street
Destinations  every exit further on and the end of the carriageway
Balance       exits together take as many vehicles as the side roads bring in, so the main-road volume stays near the
              scenario's demand level along the corridor; the share of each exit follows its lane count and road type.
              No turning counts exist for these junctions: RAMP volumes are an ASSUMPTION (veh/h per ramp lane).
Arrivals      Poisson (period = exp(rate)), so traffic enters in irregular bunches like on a real road.
Over time     "demand_curve" (Category 5) multiplies the flows by a factor that changes during the run, in 1-minute slices.
"""
import common
import demand as base
import drivers

# veh/h per ramp lane for each side-road level
RAMP = {"link": {"none": 0, "low": 120, "medium": 280, "high": 420, "very_high": 650},
        "tertiary": {"none": 0, "low": 50, "medium": 120, "high": 200, "very_high": 300},
        "residential": {"none": 0, "low": 25, "medium": 50, "high": 80, "very_high": 120}}
COLLECTOR_SHARE = {1: 0.10, 2: 0.25, 4: 0.30}          # through traffic using the parallel collector road, by its lanes
MIN_TRIP_M = 600                                       # nobody joins and leaves again within this distance


def ramp_class(r):
    return r["road_type"] if r["road_type"] in ("tertiary", "residential") else "link"


def prepare(cor):
    """Splits the ramp list into origins, exits and collector roads."""
    coll = [r for r in cor["ramps"] if r["kind"] == "out" and "rejoin" in r]
    coll_edges = {e for r in coll for e in r["path"]}
    for r in cor["ramps"]:
        r["collector_end"] = r["kind"] == "in" and (r["id"] in coll_edges or r["path"][0] in coll_edges)
    return ([r for r in cor["ramps"] if r["kind"] == "in" and not r["collector_end"]],
            [r for r in cor["ramps"] if r["kind"] == "out" and "rejoin" not in r], coll)


def od_flows(sc, cor):
    """[{id, origin, dest, route, begin, end, q}] for both directions."""
    origins, exits, coll = prepare(cor)
    t_end = sc["time"]["warmup_s"] + sc["time"]["measure_s"]
    out = []
    for d, seq in cor["main_edges"].items():
        index = {e: i for i, e in enumerate(seq)}
        # a split edge keeps its name for the first piece; ramps refer to the original edge id = first piece
        main_level = base._level(sc, sc["demand"][d]) * sc["main_entry_share"][d]
        side = sc["side_demand"][d]
        src = [{"id": f"{d}_main", "km": 0.0, "q": main_level, "i": 0, "pre": cor["main_feed"][d]}]
        for r in origins:
            if r["direction"] == d:
                q = RAMP[ramp_class(r)][side] * r["lanes"] * r.get("share", 1) * sc.get("ramp_factor", {}).get(r["id"], 1.0)
                q = sc.get("ramp_q", {}).get(r["id"], q)           # Category 4: veh/h set directly for the studied ramp
                src.append({"id": r["id"], "km": r["km"], "q": q, "i": index[r["main_edge"]], "pre": r["path"]})
        ex = [r for r in exits if r["direction"] == d]
        weight = {r["id"]: RAMP[ramp_class(r)]["high"] * r["lanes"] * r.get("share", 1) * sc.get("exit_factor", {}).get(r["id"], 1.0)
                  for r in ex}
        total_in = sum(s["q"] for s in src[1:])
        # the carriageway ends with fewer lanes than it starts with; the rest must have left by then
        want_out = max(0.0, total_in + main_level - sc["end_flow"][d] * main_level / sc["main_entry_share"][d])
        k = want_out / sum(weight.values()) if ex else 0
        events = sorted([(s["km"], 0, s) for s in src[1:]] + [(r["km"], 1, r) for r in ex], key=lambda x: x[:2])
        q, p_exit = main_level, {}
        for _, kind, o in events:
            if kind == 0:
                q += o["q"]
            else:
                p_exit[o["id"]] = min(0.45, weight[o["id"]] * k / q) if q > 0 else 0
                q -= p_exit[o["id"]] * q
        for s in src:
            stay = 1.0
            for r in sorted(ex, key=lambda r: r["km"]):
                if r["km"] <= s["km"] or (s["pre"] and s is not src[0] and (r["km"] - s["km"]) * 1000 < MIN_TRIP_M):
                    continue
                p = stay * p_exit[r["id"]]
                stay -= p
                out += _split(d, s, r["id"], s["q"] * p, seq[s["i"]:index[r["main_edge"]]], r["path"], coll, index)
            out += _split(d, s, "end", s["q"] * stay, seq[s["i"]:], [], coll, index)
    flows = []
    for f in out:
        if f["q"] < 0.5:
            continue
        flows.append(dict(f, begin=0, end=t_end))
    # a sudden wave from one side road (3.6): extra vehicles on top, same destinations
    for w in sc.get("side_waves", []):
        mine = [f for f in flows if f["origin"] == w["ramp"] and f["begin"] == 0]
        tot = sum(f["q"] for f in mine)
        for f in mine:
            flows.append(dict(f, id=f["id"] + "_wave", q=f["q"] / tot * w["extra_veh_h"], begin=w["begin"], end=w["end"]))
    if "profile" in sc:                                # day profile: the same flows scaled by time of day
        sliced = []
        for f in flows:
            for j, sl in enumerate(sc["profile"]):
                k = sl[f["direction"]]
                sliced.append(dict(f, id=f"{f['id']}_t{j}", q=f["q"] * k, begin=sl["begin"], end=sl["end"]))
        flows = sliced
    if "demand_curve" in sc:                           # Category 5: demand that changes during the run
        step = sc["demand_curve"].get("slice_s", 60)
        sliced = []
        for f in flows:
            c = curve_of(sc["demand_curve"], f["origin"], f["direction"])
            pulse = sc["demand_curve"].get("pulse") if f["origin"].endswith("_main") else None
            for j, t in enumerate(range(0, t_end, step)):
                b, e = max(t, f["begin"]), min(t + step, f["end"])
                if b < e:
                    k = curve_mean(c, b, e) * (pulse_mean(pulse, b, e, f["direction"]) if pulse else 1)
                    sliced.append(dict(f, id=f"{f['id']}_t{j}", q=f["q"] * k, begin=b, end=e))
        flows = sliced
    return flows


def curve_of(dc, origin, direction):
    """The curve of one origin: "east" / "west" for the main road, "side" (default: the same as the main road) for ramps."""
    if origin.endswith("_main") or "side" not in dc:
        return dc[direction]
    return dc["side"]


def curve_value(points, t):
    """points: [[second, factor], ...]; straight line between two points, constant before the first and after the last.
    Two points at the same second make a jump."""
    if t < points[0][0]:
        return points[0][1]
    for (t0, k0), (t1, k1) in zip(points, points[1:]):
        if t0 <= t < t1:
            return k0 + (k1 - k0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def pulse_mean(p, a, b, direction):
    """Platoons on the main road, as behind a traffic light: during the first `on_s` seconds of every `cycle_s` the flow
    is `on` times the mean, in the rest it is what keeps the mean unchanged. begin_s: no platoons before."""
    if a < p.get("begin_s", 0):
        return 1.0
    off = (p["cycle_s"] - p["on"] * p["on_s"]) / (p["cycle_s"] - p["on_s"])
    x = (a + p.get("shift_s", {}).get(direction, 0)) % p["cycle_s"]
    n = max(1, int(b - a))
    return sum(p["on"] if (x + i) % p["cycle_s"] < p["on_s"] else off for i in range(n)) / n


def curve_mean(points, a, b):
    """Mean factor between two seconds (exact: the curve is made of straight lines)."""
    cuts = sorted({a, b} | {t for t, _ in points if a < t < b})
    tot = 0.0
    for x, y in zip(cuts, cuts[1:]):
        e = (y - x) * 1e-6
        tot += (y - x) * (curve_value(points, x + e) + curve_value(points, y - e)) / 2
    return tot / (b - a)


def _split(d, s, dest, q, main, post, coll, index):
    """Main-road route, plus the version that uses a collector road where one runs alongside."""
    res, share_left = [], 1.0
    for c in coll:
        if c["direction"] != d or c["rejoin"] not in main:
            continue
        a = index[c["main_edge"]] - 1                  # last main edge before the collector leaves
        pre_seq = [e for e in main if index[e] <= a]
        post_seq = [e for e in main if index[e] >= index[c["rejoin"]]]
        if len(pre_seq) < 4 or not post_seq or (dest != "end" and len(post_seq) < 6):
            continue
        sh = COLLECTOR_SHARE[c["lanes"]]
        share_left -= sh
        res.append({"route": s["pre"] + pre_seq + c["path"] + post_seq + post, "q": q * sh, "via": c["id"]})
    res.insert(0, {"route": s["pre"] + main + post, "q": q * share_left, "via": ""})
    return [dict(x, id=f"{s['id']}-{dest}-{i}".replace("#", "_"), origin=s["id"], dest=dest, direction=d)
            for i, x in enumerate(res)]


def type_xml(sc):
    """vTypes of Categories 1-2 plus the merging behaviour of the driver profile (drivers.MERGE)."""
    forced = sc.get("merge_behaviour", "forced") == "forced"
    lines = ['    <vTypeDistribution id="mix">']
    for vid, p, d, prm, _ in base.type_mix(sc):
        if forced:
            prof = next((x for x in vid.split("_") if x in drivers.MERGE), "heavy")
            d = dict(d, **drivers.MERGE[prof])
        d = dict(d, **sc.get("vtype_override", {}))
        if sc["sublane"]["enabled"] and not vid.startswith(("moto", "courier")):
            d = dict(d, **sc["sublane"].get("non_motorcycle", {}))
        attr = " ".join(f"{k}={base.quoteattr(str(v))}" for k, v in d.items())
        lines.append(f'        <vType id="{vid}" probability="{p:.5f}" {attr}>{base._param_xml(prm)}</vType>')
    return lines + ["    </vTypeDistribution>"]


def write(path, sc, cor, has_edge):
    flows = od_flows(sc, cor)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<!-- corridor_demand.py: {sc["code"]} {sc["name"]} -->',
             "<routes>"] + type_xml(sc)
    routes = {}
    for f in flows:
        miss = [e for e in f["route"] if not has_edge(e)]
        if miss:
            raise SystemExit(f"route {f['id']}: unknown edges {miss[:3]}")
        key = " ".join(f["route"])
        if key not in routes:
            routes[key] = f"r{len(routes)}"
            lines.append(f'    <route id="{routes[key]}" edges="{key}"/>')
        f["rid"] = routes[key]
    for f in sorted(flows, key=lambda f: f["begin"]):
        if f["q"] >= 0.5:
            lines.append(f'    <flow id="{f["id"]}" type="mix" route="{f["rid"]}" begin="{f["begin"]}" end="{f["end"]}" '
                         f'period="exp({f["q"] / 3600:.6f})" departLane="best" departSpeed="desired"/>')
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines + ["</routes>", ""]))
    return flows
