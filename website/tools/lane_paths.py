"""Rebuild the path each vehicle drove from lane samples (Categories 3-4, every 10 s or every second).

A straight line between two samples 10 s apart leaves the road on ramps and in curves. SUMO also recorded every lane
change (lanechanges.xml.gz) and each vehicle's entry and exit (tripinfo.xml.gz), and the network says which lanes
connect. Together they give the exact lane sequence, so every vehicle can be moved along its lanes:

  path   the lane centre lines driven, one after the other, with each lane change drawn as a smooth sideways move
  s      distance of the front bumper along that path at every sample time

Only the standard library is used.
"""
from __future__ import annotations

import bisect
from array import array
import gzip
import heapq
import math
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

LATERAL_COST = 60.0       # a lane change without a record is only assumed where no connection leads on
CHANGE_TIME_S = 3.0       # duration of a drawn lane change at speed
CHANGE_MIN_M, CHANGE_MAX_M = 14.0, 60.0


def _elements(path: Path, tag: str):
    with gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb") as f:
        it = ET.iterparse(f, events=("start", "end"))
        _, root = next(it)
        for ev, el in it:
            if ev == "end" and el.tag == tag:
                yield el
                root.clear()


def _thin(pts, tol=0.03):
    """Douglas-Peucker: indices of the points needed to keep the line within tol metres."""
    if len(pts) < 3:
        return list(range(len(pts)))
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = pts[a], pts[b]
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        worst, at = tol, None
        for i in range(a + 1, b):
            px, py = pts[i][0] - x0, pts[i][1] - y0
            d = abs(px * dy - py * dx) / ln if ln else math.hypot(px, py)
            if d > worst:
                worst, at = d, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return sorted(keep)


def _no_backsteps(pts):
    """Indices that remain after removing short reversals.

    Lane shapes of neighbouring edges overlap by up to a few metres at some junctions, and two lanes side by side in
    a curve do not have the same length. A vehicle following those points literally would flip around."""
    keep = []
    last = len(pts) - 1
    for i, p in enumerate(pts):
        while len(keep) >= 2:
            a, b = pts[keep[-2]], pts[keep[-1]]
            ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], p[0] - b[0], p[1] - b[1]
            lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
            if ux * vx + uy * vy > 0.26 * lu * lv or min(lu, lv) > 6.0:      # bends less than 75 degrees
                break
            if lv < lu and i != last:
                p = None
                break
            keep.pop()
        if p is not None:
            keep.append(i)
    return keep


class LaneGraph:
    """Lanes, their connections (through the junction-internal lanes) and their neighbours."""

    def __init__(self, net_path: Path, geoms: dict):
        root = ET.parse(net_path).getroot()
        self.pts, self.cum, self.scale, self.length = {}, {}, {}, {}
        self.edge, self.index = {}, {}
        for lane, g in geoms.items():
            pts = [g.pts[i] for i in _thin(g.pts)]
            cum = [0.0]
            for a, b in zip(pts, pts[1:]):
                cum.append(cum[-1] + math.dist(a, b))
            self.pts[lane], self.cum[lane], self.length[lane] = pts, cum, cum[-1]
            self.scale[lane] = cum[-1] / g.length if g.length > 0 else 1.0
            edge, idx = lane.rsplit("_", 1)
            self.edge[lane], self.index[lane] = edge, int(idx)
        self.succ = defaultdict(list)
        for c in root.iter("connection"):
            a = f"{c.get('from')}_{c.get('fromLane')}"
            b = c.get("via") or f"{c.get('to')}_{c.get('toLane')}"
            if a in self.pts and b in self.pts and b not in self.succ[a]:
                self.succ[a].append(b)
        self._routes: dict = {}

    def metres(self, lane: str, pos: float) -> float:
        """SUMO lane position -> metres along the drawn lane shape."""
        return min(max(pos * self.scale[lane], 0.0), self.length[lane])

    def beside(self, lane: str):
        for i in (self.index[lane] - 1, self.index[lane] + 1):
            other = f"{self.edge[lane]}_{i}"
            if other in self.pts:
                yield other

    def route(self, a: str, b: str):
        """Shortest lane sequence from the end of a to b: [(lane, reached by a lane change?), ...] without a."""
        key = (a, b)
        if key in self._routes:
            return self._routes[key]
        best, back, heap, found = {a: 0.0}, {}, [(0.0, a, True)], None
        while heap:
            cost, lane, start = heapq.heappop(heap)
            if cost > best.get(lane, math.inf):
                continue
            if lane == b and not start:
                found = True
                break
            # the length of the lane being left is spent only when driving on, not when moving sideways
            for nxt in self.succ[lane]:
                c = cost + self.length[lane]
                if c < best.get(nxt, math.inf) or (nxt == a and nxt == b and start):
                    best[nxt], back[nxt] = c, (lane, False)
                    heapq.heappush(heap, (c, nxt, False))
            for nxt in self.beside(lane):
                c = cost + LATERAL_COST
                if c < best.get(nxt, math.inf):
                    best[nxt], back[nxt] = c, (lane, True)
                    heapq.heappush(heap, (c, nxt, False))
        out = None
        if found:
            out, lane = [], b
            while True:
                prev, side = back[lane]
                out.append((lane, side))
                lane = prev
                if lane == a:
                    break
            out.reverse()
        self._routes[key] = out
        return out


class Track:
    """One vehicle: its path as a polyline and (time, s, speed m/s) for entry, samples and exit."""
    __slots__ = ("pts", "xy", "cum", "times", "s", "speed")


def _pieces(g: LaneGraph, events, stats):
    """events: [(t, lane, metres, speed, lane it changes to or None, is a sample)] in time order.

    Returns stretches [[(lane, from m, to m), ...], ...] (a lane change separates two stretches) and, for every
    event, (time, stretch, distance in the stretch, speed)."""
    t, lane, pos, speed, _, _ = events[0]
    stretches = [[[lane, pos, pos]]]
    base = 0.0                     # length of the finished pieces of the current stretch
    marks, jumps = [], []

    def go_on(to):
        nonlocal base
        p = stretches[-1][-1]
        base += p[2] - p[1]
        stretches[-1].append([to, 0.0, 0.0])

    def sideways(to, v):
        nonlocal base
        p = stretches[-1][-1]
        stretches.append([[to, min(p[2] * g.length[to] / (g.length[p[0]] or 1), g.length[to])] * 1])
        stretches[-1][0].append(stretches[-1][0][1])
        jumps.append(v)
        base = 0.0

    def drive(to, m, v):
        """Extend the path from where it ends to metre m of lane `to`."""
        p = stretches[-1][-1]
        if p[0] == to and m >= p[2] - 5.0:
            p[2] = max(p[2], m)
            return
        way = g.route(p[0], to)
        if way is None:
            # a record slightly behind the previous one on an edge that cannot be reached again: stay, or move over
            if g.edge[p[0]] != g.edge[to]:
                raise ValueError(f"no lane connection from {p[0]} to {to}")
            if p[0] != to:
                sideways(to, v)
            return
        for k, (nxt, side) in enumerate(way):
            p = stretches[-1][-1]
            if side:
                stats["assumed_changes"] += 1
                last = k == len(way) - 1
                end = min(m, g.length[p[0]]) if last else g.length[p[0]]
                p[2] = max(p[2], (p[2] + end) / 2)
                sideways(nxt, v)
            else:
                p[2] = g.length[p[0]]
                go_on(nxt)
        p = stretches[-1][-1]
        p[2] = max(p[2], m)

    for t, lane, pos, speed, to, keep in events:
        drive(lane, pos, speed)
        p = stretches[-1][-1]
        if keep:
            marks.append((t, len(stretches) - 1, base + p[2] - p[1], speed))
        if to is not None:
            sideways(to, speed)
    return stretches, jumps, marks


def _line(g: LaneGraph, stretch):
    """Polyline of a stretch and the cumulative distance of its points."""
    pts, cum = [], []
    d = 0.0
    for lane, a, b in stretch:
        lp, lc = g.pts[lane], g.cum[lane]
        i, j = bisect.bisect_right(lc, a), bisect.bisect_left(lc, b)
        for m in [a, *lc[i:j], b] if b > a else [a]:
            k = min(max(bisect.bisect_right(lc, m) - 1, 0), len(lp) - 2)
            f = (m - lc[k]) / ((lc[k + 1] - lc[k]) or 1.0)
            q = (lp[k][0] + (lp[k + 1][0] - lp[k][0]) * f, lp[k][1] + (lp[k + 1][1] - lp[k][1]) * f)
            at = d + m - a
            if not cum or at - cum[-1] > 0.01:
                pts.append(q)
                cum.append(at)
        d += b - a
    return pts, cum, d


def _lane_dir(g: LaneGraph, lane: str, m: float):
    lp, lc = g.pts[lane], g.cum[lane]
    k = min(max(bisect.bisect_right(lc, m) - 1, 0), len(lp) - 2)
    dx, dy = lp[k + 1][0] - lp[k][0], lp[k + 1][1] - lp[k][1]
    n = math.hypot(dx, dy) or 1.0
    f = (m - lc[k]) / ((lc[k + 1] - lc[k]) or 1.0)
    return (lp[k][0] + dx * f, lp[k][1] + dy * f), (dx / n, dy / n)


def _smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def build_track(g: LaneGraph, events, stats) -> Track:
    stretches, jumps, marks = _pieces(g, events, stats)
    # A stretch shorter than 2 m between two lane changes would force a sideways jump: join the two changes.
    k = 1
    while k < len(stretches) - 1:
        if sum(b - a for _, a, b in stretches[k]) < 2.0:
            stretches.pop(k)
            jumps.pop(k)
            marks = [(t, s - 1, 1e9, v) if s == k else (t, s - 1 if s > k else s, q, v) for t, s, q, v in marks]
        else:
            k += 1

    lines = [_line(g, s) for s in stretches]
    # sideways distance and window of every lane change
    enter, leave = {}, {}
    for k, v in enumerate(jumps):
        la, lb = stretches[k][-1], stretches[k + 1][0]
        (ax, ay), (ux, uy) = _lane_dir(g, la[0], la[2])
        (bx, by), _ = _lane_dir(g, lb[0], lb[1])
        side = (bx - ax) * -uy + (by - ay) * ux              # positive = to the left
        want = min(max(v * CHANGE_TIME_S, CHANGE_MIN_M), CHANGE_MAX_M)
        room_a = lines[k][2] / (2 if k else 1)
        room_b = lines[k + 1][2] / (2 if k + 1 < len(jumps) else 1)
        # start the move only where the new lane already exists, finish it before the old one ends if possible
        a = min(want / 2, room_a, la[2] - la[1])
        b = min(want / 2, room_b, max(g.length[la[0]] - la[2], 0.0))
        if a + b < CHANGE_MIN_M:
            b = min(CHANGE_MIN_M - a, room_b)
        if a + b < CHANGE_MIN_M:
            a = min(CHANGE_MIN_M - b, room_a)
        leave[k], enter[k + 1] = (side, a, b), (side, a, b)

    tr = Track()
    tr.pts, tr.cum = [], []
    at = []                                                  # per stretch: distances q and path distances s
    for k, (pts, cum, total) in enumerate(lines):
        qs = list(cum)
        if k in enter:
            _, a, b = enter[k]
            qs += [b * i / 4 for i in range(1, 5)]
        if k in leave:
            _, a, b = leave[k]
            qs += [total - a * i / 4 for i in range(1, 5)]
        qs = sorted(q for q in set(qs) if 0 <= q <= total)
        seg, prev = 0, None
        maps = ([], [])
        for q in qs:
            if prev is not None and q - prev < 0.01 and q != total:
                continue
            prev = q
            while seg < len(pts) - 2 and cum[seg + 1] <= q:
                seg += 1
            if len(pts) > 1:
                (x0, y0), (x1, y1) = pts[seg], pts[seg + 1]
                ln = (cum[seg + 1] - cum[seg]) or 1.0
                f = min((q - cum[seg]) / ln, 1.0)
                x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
                if q == cum[seg] and seg:                     # corner: mean direction of both sides
                    px, py = pts[seg - 1]
                    lp = (cum[seg] - cum[seg - 1]) or 1.0
                    ux, uy = ux + (x0 - px) / lp, uy + (y0 - py) / lp
                    n = math.hypot(ux, uy) or 1.0
                    ux, uy = ux / n, uy / n
            else:
                x, y = pts[0]
                _, (ux, uy) = _lane_dir(g, stretches[k][0][0], stretches[k][0][1])
            off = 0.0
            if k in enter:
                side, a, b = enter[k]
                off -= side * (1 - _smooth((a + q) / ((a + b) or 1.0)))
            if k in leave:
                side, a, b = leave[k]
                off += side * _smooth((a - (total - q)) / ((a + b) or 1.0))
            x, y = x - uy * off, y + ux * off
            if tr.pts:
                step = math.dist(tr.pts[-1], (x, y))
                if step < 0.005:
                    maps[0].append(q)
                    maps[1].append(tr.cum[-1])
                    continue
                tr.cum.append(tr.cum[-1] + step)
            else:
                tr.cum.append(0.0)
            tr.pts.append((x, y))
            maps[0].append(q)
            maps[1].append(tr.cum[-1])
        at.append(maps)

    # Dropping the points that carry no shape also removes centimetre-sized steps where two lanes join.
    keep = _no_backsteps(tr.pts)
    thin = _thin([tr.pts[i] for i in keep], 0.05)
    keep = [keep[i] for i in thin]
    old = [tr.cum[i] for i in keep]
    tr.pts = [tr.pts[i] for i in keep]
    tr.cum = [0.0]
    for a, b in zip(tr.pts, tr.pts[1:]):
        tr.cum.append(tr.cum[-1] + math.dist(a, b))

    tr.times, tr.s, tr.speed = [], [], []
    for t, k, q, v in marks:
        qs, ss = at[k]
        i = min(max(bisect.bisect_right(qs, q) - 1, 0), max(len(qs) - 2, 0))
        s = ss[-1] if q >= qs[-1] else ss[0] if q <= qs[0] else \
            ss[i] + (ss[i + 1] - ss[i]) * (q - qs[i]) / ((qs[i + 1] - qs[i]) or 1.0)
        i = min(max(bisect.bisect_right(old, s) - 1, 0), max(len(old) - 2, 0))
        if len(old) > 1:
            f = (s - old[i]) / ((old[i + 1] - old[i]) or 1.0)
            s = tr.cum[i] + (tr.cum[i + 1] - tr.cum[i]) * min(f, 1.0)
        tr.times.append(t)
        tr.s.append(max(s, tr.s[-1]) if tr.s else s)
        tr.speed.append(v)
    if len(tr.pts) == 1:                                     # never moved: keep a direction for drawing
        (x, y), (_, (ux, uy)) = tr.pts[0], _lane_dir(g, stretches[0][0][0], stretches[0][0][1])
        tr.pts.append((x + ux * 0.5, y + uy * 0.5))
        tr.cum.append(0.5)
    # compact storage: a full working day has more than 100,000 vehicles
    tr.xy = array("d", [c for p in tr.pts for c in p])
    tr.cum, tr.s, tr.times, tr.speed = (array("d", a) for a in (tr.cum, tr.s, tr.times, tr.speed))
    tr.pts = None
    return tr


def build_tracks(run_dir: Path, net_path: Path, geoms: dict):
    """-> frame times, {vehicle id: (type, Track)}, counters."""
    g = LaneGraph(net_path, geoms)
    stats = defaultdict(int)
    samples, types, times = {}, {}, []
    fcd = next(p for p in (run_dir / "fcd_1s.xml.gz", run_dir / "fcd.xml.gz", run_dir / "fcd.xml") if p.exists())
    for step in _elements(fcd, "timestep"):
        t = float(step.get("time"))
        times.append(t)
        for v in step:
            if v.tag != "vehicle":
                continue
            lane = v.get("lane")
            if lane not in g.pts or v.get("pos") is None:
                raise ValueError(f"Missing lane geometry or position for {lane} at {t}s")
            vid, lane = sys.intern(v.get("id")), sys.intern(lane)
            types.setdefault(vid, v.get("type", ""))
            if vid not in samples:
                samples[vid] = ([], array("d"))             # compact: a 1 s run has more than 10 million samples
            samples[vid][0].append(lane)
            samples[vid][1].extend((t, g.metres(lane, float(v.get("pos"))), float(v.get("speed", 0))))
    changes = defaultdict(list)
    path = run_dir / "lanechanges.xml.gz"
    if path.exists():
        for c in _elements(path, "change"):
            a, b = sys.intern(c.get("from")), sys.intern(c.get("to"))
            if a in g.pts and b in g.pts and a != b:
                changes[c.get("id")].append((float(c.get("time")), a, g.metres(a, float(c.get("pos"))),
                                             float(c.get("speed", 0)), b, False))
    trips = {}
    path = run_dir / "tripinfo.xml.gz"
    if path.exists():
        for e in _elements(path, "tripinfo"):
            vid, end = e.get("id"), float(e.get("arrival", -1))
            dep = arr = None
            if e.get("departLane") in g.pts and float(e.get("depart", -1)) >= 0:
                lane = e.get("departLane")
                dep = (float(e.get("depart")), lane, g.metres(lane, float(e.get("departPos"))),
                       float(e.get("departSpeed")), None, True)
            if e.get("arrivalLane") in g.pts and end >= 0:
                lane = e.get("arrivalLane")
                arr = (end, lane, g.metres(lane, float(e.get("arrivalPos"))), float(e.get("arrivalSpeed")), None, True)
            if dep and (arr or vid in samples):
                trips[vid] = (dep, arr)
                types.setdefault(vid, e.get("vType", ""))

    tracks = {}
    for vid in dict.fromkeys([*samples, *trips]):
        dep, arr = trips.pop(vid, (None, None))
        on, num = samples.pop(vid, ((), ()))
        ev = [(num[3 * k], lane, num[3 * k + 1], num[3 * k + 2], None, True) for k, lane in enumerate(on)]
        if dep and (not ev or dep[0] < ev[0][0]):
            ev.insert(0, dep)
        if arr and arr[0] > ev[-1][0]:
            ev.append(arr)
        # A sample and a lane change can share a time stamp: put first whichever continues the current lane.
        merged, i, j, ch = [], 0, 0, changes.pop(vid, [])
        lane = ev[0][1]
        while i < len(ev) or j < len(ch):
            if j < len(ch) and (i >= len(ev) or ch[j][0] < ev[i][0]
                                or (ch[j][0] == ev[i][0] and ev[i][1] != lane)):
                if i and i < len(ev):                        # changes before entry or after exit do not matter
                    merged.append(ch[j])
                    lane = ch[j][4]
                j += 1
            else:
                merged.append(ev[i])
                lane = ev[i][1]
                i += 1
        try:
            tracks[vid] = (types[vid], build_track(g, merged, stats))
        except ValueError:
            stats["unplaced"] += 1
            tracks[vid] = (types[vid], None)
        stats["changes"] += sum(e[4] is not None for e in merged)
    return times, tracks, stats
