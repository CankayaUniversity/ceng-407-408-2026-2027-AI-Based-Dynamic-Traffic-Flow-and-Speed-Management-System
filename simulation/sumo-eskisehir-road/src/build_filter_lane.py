"""Adds the space motorcycles use between the lanes of a queue: a 1 m strip for motorcycles only, beside the leftmost lane
of every main-road edge. All other lanes, connections and ids stay as they are.      (Flatpak python, see run.sh)
    corridor.net.xml -> corridor_moto.net.xml, corridor_drop.net.xml -> corridor_drop_moto.net.xml
How fast the strip is, is decided during the simulation (src/filtering.py)."""
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

common.add_sumo_path()
import sumolib  # noqa: E402

ND = os.path.join(common.SUMO_DIR, "network")


def build(name):
    stem, new = os.path.join(ND, "_raw", name + "_moto"), name + "_moto"
    subprocess.run(["netconvert", "-s", f"{ND}/{name}.net.xml", "--plain-output-prefix", stem, "--no-warnings", "true"],
                   check=True)
    cor = json.load(open(f"{ND}/{name}.json"))
    e, c = ET.parse(stem + ".edg.xml"), ET.parse(stem + ".con.xml")
    edges, n = {x.get("id"): x for x in e.getroot().findall("edge")}, {}
    for seq in cor["main_edges"].values():
        for x in seq:
            n[x] = int(edges[x].get("numLanes"))
            edges[x].set("numLanes", str(n[x] + 1))
            ET.SubElement(edges[x], "lane", index=str(n[x]), allow="motorcycle", width="1.00")
        for a, b in zip(seq, seq[1:]):
            ET.SubElement(c.getroot(), "connection", {"from": a, "to": b, "fromLane": str(n[a]), "toLane": str(n[b])})
    for t, x in ((e, "edg"), (c, "con")):
        t.write(f"{stem}.{x}.xml", encoding="utf-8", xml_declaration=True)
    subprocess.run(["netconvert", "-n", stem + ".nod.xml", "-e", stem + ".edg.xml", "-x", stem + ".con.xml", "-t",
                    stem + ".typ.xml", "-o", f"{ND}/{new}.net.xml", "--offset.disable-normalization", "true",
                    "--no-turnarounds", "true", "--no-warnings", "true", "--junctions.limit-turn-speed", "-1"], check=True)
    a, b = (sumolib.net.readNet(f"{ND}/{x}.net.xml") for x in (name, new))
    bad, con = 0, lambda net, i: {(l.getIndex(), k.getToLane().getID()) for l in net.getEdge(i).getLanes() for k in l.getOutgoing()}
    for x in a.getEdges():
        i = x.getID()
        extra = con(b, i) - con(a, i)
        ok = b.getEdge(i).getLaneNumber() == x.getLaneNumber() + (i in n) and not con(a, i) - con(b, i) \
            and all(i in n and k[0] == n[i] for k in extra) and abs(b.getEdge(i).getLength() - x.getLength()) < 3
        if not ok:
            bad += 1
            print("differs:", i, x.getLaneNumber(), b.getEdge(i).getLaneNumber(), con(a, i) ^ con(b, i))
    print(new, "strips on", len(n), "edges; unexpected differences:", bad)
    cor["network"], cor["filter_lanes"] = new, {x: k for x, k in n.items()}
    common.write_json(f"{ND}/{new}.json", cor)


for name in [n for n in ("corridor", "corridor_drop") if os.path.exists(f"{ND}/{n}.net.xml")]:
    build(name)
