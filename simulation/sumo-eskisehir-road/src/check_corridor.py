"""Junction check: every ramp really flows into the main road. ./run.sh check  (Flatpak SUMO Python)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
common.add_sumo_path()
import sumolib  # noqa: E402
import corridor_demand as cd  # noqa: E402

bad = 0
for name in [n for n in ("corridor", "corridor_drop", "corridor_moto", "corridor_drop_moto", "corridor_v2", "corridor_v2_moto")
             if os.path.exists(os.path.join(common.SUMO_DIR, "network", n + ".net.xml"))]:
    base = os.path.join(common.SUMO_DIR, "network", name)
    net, cor = sumolib.net.readNet(base + ".net.xml"), common.read_json(base + ".json")
    main = {e for s in cor["main_edges"].values() for e in s}
    last = {s[-1] for s in cor["main_edges"].values()}
    for e in main - last:
        for l in net.getEdge(e).getLanes():
            if not l.getOutgoing():
                bad += 1
                print(name, "main lane leads nowhere:", l.getID(), "of", net.getEdge(e).getLaneNumber())
    for r in cor["ramps"]:
        if r["kind"] == "in":
            for l in net.getEdge(r["path"][-1]).getLanes():
                st = {c.getState() for c in l.getOutgoing()}
                if not st or st & {"m", "s", "w"}:
                    bad += 1
                    print(name, "ramp lane waits at a give-way line:", l.getID(), r["area"], st)
    side = {"R": 0, "r": 0, "s": 1, "l": 2, "L": 2}
    for e in net.getEdges():                        # at a fork no lane may cross the neighbouring stream
        con = [(side.get(c.getDirection(), 1), c.getFromLane().getIndex(), c.getTo().getID())
               for lst in e.getOutgoing().values() for c in lst]
        hit = {(a[2], b[2]) for a in con for b in con if a[2] != b[2] and a[0] < b[0] and a[1] > b[1]}
        for h in hit:
            bad += 1
            print(name, "streams cross at the fork after", e.getID(), "->", *h)
    sc = common.deep_merge(common.load_scenario("corridor_defaults"), {"demand": {"east": "high", "west": "high"},
                                                                       "side_demand": {"east": "high", "west": "high"}})
    flows = cd.od_flows(sc, cor)
    for f in flows:
        for a, b in zip(f["route"], f["route"][1:]):
            if net.getEdge(b) not in net.getEdge(a).getOutgoing():
                bad += 1
                print(name, "route broken:", f["id"], a, "->", b)
                break
    ins = [r for r in cor["ramps"] if r["kind"] == "in"]
    print(f"{name}: {len(ins)} joining roads, {sum(r['kind'] == 'out' for r in cor['ramps'])} exits, {len(flows)} routes")
    for d in ("east", "west"):
        o = {}
        for f in flows:
            if f["direction"] == d:
                o[f["origin"]] = o.get(f["origin"], 0) + f["q"]
        print("  ", d, "entering veh/h:", round(sum(o.values())), " main", round(o[d + "_main"]), " to the end",
              round(sum(f["q"] for f in flows if f["direction"] == d and f["dest"] == "end")))
print("problems:", bad)
