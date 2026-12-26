"""Map version 2 (Category 5): the generated network and its table fit together. Reads the files only, no SUMO needed."""
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import defaultdict

import pytest

from helpers import ROOT

ND = os.path.join(ROOT, "sumo", "network")


@pytest.fixture(scope="module", params=["corridor_v2", "corridor_v2_moto"])
def net(request):
    root = ET.parse(os.path.join(ND, request.param + ".net.xml")).getroot()
    edges = {e.get("id"): e.findall("lane") for e in root.iter("edge") if e.get("function") != "internal"}
    follow = defaultdict(set)
    for c in root.iter("connection"):
        if not c.get("from").startswith(":"):
            follow[c.get("from")].add((c.get("to"), int(c.get("fromLane")), int(c.get("toLane"))))
    with open(os.path.join(ND, request.param + ".json"), encoding="utf-8") as f:
        return {"edges": edges, "follow": follow, "table": json.load(f), "moto": request.param.endswith("_moto")}


def test_segments_cover_both_directions_without_gaps(net):
    for d in ("east", "west"):
        segs = [s for s in net["table"]["segments"] if s["direction"] == d]
        assert segs[0]["start_m"] == 0 and len(segs) == 21
        for a, b in zip(segs, segs[1:]):
            assert a["end_m"] == b["start_m"] and a["downstream"] == b["segment_id"] and b["upstream"] == a["segment_id"]
        assert [e for s in segs for e in s["edges"]] == net["table"]["main_edges"][d]
        assert all(300 <= s["length_m"] <= 700 for s in segs)


def test_main_road_has_four_lanes_everywhere(net):
    for s in net["table"]["segments"]:
        for e, n in zip(s["edges"], s["lanes"]):
            assert n in (4, 5)                                   # five only beside an acceleration or weaving lane
            assert len(net["edges"][e]) == n + net["moto"]


def test_every_main_lane_leads_on(net):
    for seq in net["table"]["main_edges"].values():
        for a, b in zip(seq, seq[1:]):
            used = {i for to, i, _ in net["follow"][a]}
            assert used == set(range(len(net["edges"][a]))), a
            assert any(to == b for to, _, _ in net["follow"][a])


def test_every_ramp_is_connected_to_an_open_end_and_the_main_road(net):
    reached = {to for v in net["follow"].values() for to, _, _ in v}
    for r in net["table"]["ramps"]:
        path = r["path"] + ([r["main_edge"]] if r["kind"] == "in" else [])
        for a, b in zip(path, path[1:]):
            assert any(to == b for to, _, _ in net["follow"][a]), (r["id"], a, b)
        if r["kind"] == "in":
            assert path[0] not in reached, r["id"]
        else:
            assert not net["follow"][path[-1]], r["id"]


def test_lanes_join_smoothly(net):
    """No sideways step between two connected main-road lanes (lane centres within 1 m of each other's line)."""
    pts = lambda lane: [tuple(map(float, p.split(",")[:2])) for p in lane.get("shape").split()]
    for seq in net["table"]["main_edges"].values():
        for a in seq[:-1]:
            for to, i, j in net["follow"][a]:
                if to not in seq:
                    continue
                p, q = pts(net["edges"][a][i]), pts(net["edges"][to][j])
                (x0, y0), (x1, y1), (x, y) = p[-2], p[-1], q[0]
                L = math.dist(p[-2], p[-1])
                off = abs((x - x1) * (y1 - y0) - (y - y1) * (x1 - x0)) / L
                assert off < 1.0 or len(net["edges"][a]) > len(net["edges"][to]), (a, i, to, j, off)
