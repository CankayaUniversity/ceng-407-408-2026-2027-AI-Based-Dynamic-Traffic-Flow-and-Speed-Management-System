"""Network of scenario 4.5: the corridor with a 3 -> 2 lane drop in both directions.      (Flatpak python, see run.sh)
Two real 3-lane pieces without junctions lose one lane (right lane ends, drivers take turns). Where the drop is and that
it exists at all is an ASSUMPTION (roadworks, or the narrowing the road has towards Ismet Inonu Bulvari).
    -> sumo/network/corridor_drop.net.xml / .json"""
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402

DROP = ["1073556129.s1", "1456471582.s1"]               # eastbound km 2.5-3.0, westbound km 5.0-5.35
ND = os.path.join(common.SUMO_DIR, "network")


def main():
    stem = os.path.join(ND, "_raw", "corridor_drop")
    subprocess.run(["netconvert", "-s", f"{ND}/corridor.net.xml", "--plain-output-prefix", stem, "--no-warnings", "true"],
                   check=True)
    e, n, c = (ET.parse(f"{stem}.{x}.xml") for x in ("edg", "nod", "con"))
    nodes = {x.get("id"): x for x in n.getroot().findall("node")}
    for x in e.getroot().findall("edge"):
        if x.get("id") not in DROP:
            continue
        assert x.get("numLanes") == "3", x.attrib
        x.set("numLanes", "2")
        for lane in x.findall("lane"):
            x.remove(lane)
        nodes[x.get("from")].set("type", "zipper")
        con = c.getroot()
        into = sorted({k.get("from") for k in con.findall("connection") if k.get("to") == x.get("id")})
        outs = [(k.get("to"), int(k.get("fromLane")), int(k.get("toLane"))) for k in con.findall("connection")
                if k.get("from") == x.get("id") and k.get("to")]
        print(x.get("id"), "fed by", into, "leads to", outs)
        assert len(into) == 1 and len({o[0] for o in outs}) == 1
        for k in [k for k in con.findall("connection") if x.get("id") in (k.get("to"), k.get("from"))]:
            con.remove(k)
        for a, b in ((0, 0), (1, 0), (2, 1)):
            ET.SubElement(con, "connection", {"from": into[0], "to": x.get("id"), "fromLane": str(a), "toLane": str(b)})
        for _, a, b in outs:                              # old lanes 1 and 2 are the lanes that stay
            ET.SubElement(con, "connection", {"from": x.get("id"), "to": outs[0][0], "fromLane": str(max(0, a - 1)),
                                              "toLane": str(b)})
    for t, x in ((e, "edg"), (n, "nod"), (c, "con")):
        t.write(f"{stem}.{x}.xml", encoding="utf-8", xml_declaration=True)
    target = f"{ND}/corridor_drop.net.xml"
    subprocess.run(["netconvert", "-n", stem + ".nod.xml", "-e", stem + ".edg.xml", "-x", stem + ".con.xml", "-t",
                    stem + ".typ.xml", "-o", target, "--offset.disable-normalization", "true", "--no-turnarounds", "true",
                    "--no-warnings", "true", "--junctions.limit-turn-speed", "-1"], check=True)
    cor, net = json.load(open(f"{ND}/corridor.json")), sumolib.net.readNet(target)
    for s in cor["segments"]:
        new = [net.getEdge(x).getLaneNumber() for x in s["edges"]]
        if new != s["lanes"]:
            print(s["segment_id"], s["lanes"], "->", new)
        s["lanes"] = new
    cor["network"] = "corridor_drop"
    cor["lane_drop"] = [{"edge": x, "direction": s["direction"], "start_m": a, "length_m": L} for s in cor["segments"]
                        for x, a, L in zip(s["edges"], s["edge_start_m"], s["edge_len_m"]) if x in DROP]
    common.write_json(f"{ND}/corridor_drop.json", cor)


if __name__ == "__main__":
    main()
