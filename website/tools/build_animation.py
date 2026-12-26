"""Convert one SUMO run folder into the files the website's /animation page plays back.

    py tools/build_animation.py <run folder> [--net <file.net.xml>] [--out public/animations] [--id <name>]

The page draws whatever network it is given, so the output is independent of the road layout:

  network.json   lane surfaces, junction polygons and lane markings taken from the .net.xml
  meta.json      timeline, vehicle types, vehicle table, events, scenario description
  chunk_NNNN.bin vehicle positions (x, y, heading, speed) for CHUNK_FRAMES frames, gzip-compressed

Vehicle positions come from one of three sources, checked in this order:

  1. fcd.xml(.gz) that contains x/y (SUMO --fcd-output with x,y,angle; any network, incl. ramps/junctions)
  2. trajectories.csv.gz in Turkish or English, including Category 2 accident runs,
     mapped onto the lane geometry through the network's <name>.segments.json table
  3. Category 3/4 FCD samples with a lane ID and position along that lane. They are 10 s apart, so lane_paths.py
     rebuilds the path driven in between and the chunks hold paths and distances (VFR2) instead of x/y (VFR1)

Only the standard library is used. The run folder is read, never written.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import gzip
import io
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import lane_paths

CHUNK_FRAMES = 60
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / "public" / "animations"
DEFAULT_NETWORK_DIR = REPO_ROOT / "sumo-eskisehir-road" / "sumo" / "network"
DEFAULT_LANE_WIDTH = 3.2

# vClass -> drawing class used by the page
VCLASS = {
    "passenger": "car", "private": "car", "taxi": "car", "evehicle": "car", "emergency": "car",
    "motorcycle": "moto", "moped": "moto", "bicycle": "moto",
    "bus": "bus", "coach": "bus",
    "truck": "truck", "delivery": "truck",
    "trailer": "trailer",
}
NAME_HINTS = [("motosiklet", "moto"), ("moto", "moto"), ("otobus", "bus"), ("bus", "bus"), ("tir", "trailer"),
              ("trailer", "trailer"), ("kamyon", "truck"), ("truck", "truck")]
DEFAULT_DIMS = {"car": (4.5, 1.8), "moto": (2.2, 0.8), "bus": (12.0, 2.5), "truck": (9.0, 2.4),
                "trailer": (16.5, 2.55), "other": (4.5, 1.8)}


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def open_text(path: Path):
    return gzip.open(path, "rt", encoding="utf-8", newline="") if path.suffix == ".gz" else \
        open(path, encoding="utf-8", newline="")


def open_binary(path: Path):
    return gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb")


# ---------------------------------------------------------------------------------------------- geometry

def parse_shape(s: str | None) -> list[tuple[float, float]]:
    if not s:
        return []
    pts = []
    for p in s.split():
        x, y = p.split(",")[:2]
        pts.append((float(x), float(y)))
    return pts


def offset_polyline(pts, d):
    """Shift a polyline sideways by d metres (positive = left of the travel direction)."""
    n = len(pts)
    if n < 2:
        return list(pts)
    out = []
    for i in range(n):
        if i == 0:
            dx, dy = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        elif i == n - 1:
            dx, dy = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        else:
            ax, ay = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
            bx, by = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
            la, lb = math.hypot(ax, ay) or 1, math.hypot(bx, by) or 1
            dx, dy = ax / la + bx / lb, ay / la + by / lb
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        out.append((pts[i][0] + nx * d, pts[i][1] + ny * d))
    return out


class LaneGeom:
    """Cumulative lengths of a lane shape, for position -> (x, y, heading) lookups."""

    def __init__(self, pts, length_attr):
        self.pts = pts
        self.cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        geo = self.cum[-1] or 1.0
        self.scale = geo / length_attr if length_attr > 0 else 1.0
        self.length = length_attr if length_attr > 0 else geo

    def at(self, pos):
        s = min(max(pos, 0.0), self.length) * self.scale
        i = min(max(bisect.bisect_right(self.cum, s) - 1, 0), len(self.pts) - 2)
        seg = (self.cum[i + 1] - self.cum[i]) or 1.0
        f = (s - self.cum[i]) / seg
        (x0, y0), (x1, y1) = self.pts[i], self.pts[i + 1]
        # SUMO angle: degrees clockwise from north
        return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, math.degrees(math.atan2(x1 - x0, y1 - y0)) % 360


def load_network(net_path: Path):
    root = ET.parse(net_path).getroot()
    lanes, markings, junctions, geoms, speeds = [], [], [], {}, {}
    for e in root.iter("edge"):
        func = e.get("function", "")
        internal = func == "internal"
        if func in ("walkingarea", "crossing"):
            continue
        elanes = sorted(e.findall("lane"), key=lambda ln: int(ln.get("index", 0)))
        for ln in elanes:
            pts = parse_shape(ln.get("shape"))
            if len(pts) < 2:
                continue
            width = float(ln.get("width", DEFAULT_LANE_WIDTH))
            length = float(ln.get("length", 0))
            geoms[ln.get("id")] = LaneGeom(pts, length)
            if not internal:
                spd = round(float(ln.get("speed", 0)) * 3.6)
                speeds[spd] = speeds.get(spd, 0) + 1
            lanes.append({"id": ln.get("id"), "edge": e.get("id"), "internal": internal, "width": width,
                          "pts": pts})
        if internal or not elanes:
            continue
        shapes = [(parse_shape(ln.get("shape")), float(ln.get("width", DEFAULT_LANE_WIDTH))) for ln in elanes]
        shapes = [s for s in shapes if len(s[0]) >= 2]
        if not shapes:
            continue
        markings.append({"kind": "solid", "pts": offset_polyline(shapes[0][0], -shapes[0][1] / 2)})
        markings.append({"kind": "solid", "pts": offset_polyline(shapes[-1][0], shapes[-1][1] / 2)})
        for pts, w in shapes[:-1]:
            markings.append({"kind": "dashed", "pts": offset_polyline(pts, w / 2)})
    for j in root.iter("junction"):
        if j.get("type") in ("internal", "dead_end"):
            continue
        poly = parse_shape(j.get("shape"))
        if len(poly) >= 3:
            junctions.append(poly)
    if not lanes:
        fail(f"no lanes found in {net_path}")
    speed_limit = max(speeds, key=speeds.get) if speeds else 50
    return lanes, markings, junctions, geoms, speed_limit


def locate_network(run_dir: Path, manifest: dict | None, net_arg: str | None) -> Path:
    if net_arg:
        p = Path(net_arg)
        if not p.exists():
            fail(f"network file not found: {p}")
        return p
    local = sorted(run_dir.glob("*.net.xml")) + sorted(run_dir.glob("*.net.xml.gz"))
    if local:
        return local[0]
    ag = (manifest or {}).get("senaryo", {}).get("ag")
    if ag:
        kind = {"anayol": "mainroad"}.get(ag.get("tip"), ag.get("tip"))
        p = DEFAULT_NETWORK_DIR / f"{kind}_{ag.get('serit')}lane_{ag.get('segment_m')}m.net.xml"
        if p.exists():
            return p
    nets = sorted(DEFAULT_NETWORK_DIR.glob("*.net.xml"))
    if len(nets) == 1:
        return nets[0]
    fail("cannot identify the .net.xml for this run; pass --net <file>")
    raise AssertionError


# ---------------------------------------------------------------------------------------------- vehicle types

def classify(type_id: str, vclass: str | None) -> str:
    if vclass and vclass in VCLASS:
        return VCLASS[vclass]
    low = type_id.lower()
    for hint, cls in NAME_HINTS:
        if low.startswith(hint):
            return cls
    return "car" if low.startswith("otomobil") else "other"


def load_vtypes(run_dir: Path) -> dict[str, dict]:
    vtypes = {}
    for p in sorted(run_dir.glob("*.rou.xml")) + sorted(run_dir.glob("*.rou.xml.gz")):
        try:
            with open_binary(p) as f:
                for _, el in ET.iterparse(f, events=("end",)):
                    if el.tag == "vType":
                        tid = el.get("id")
                        cls = classify(tid, el.get("vClass"))
                        dl, dw = DEFAULT_DIMS[cls]
                        vtypes[tid] = {"id": tid, "cls": cls, "length": float(el.get("length", dl)),
                                       "width": float(el.get("width", dw))}
                    el.clear()
        except ET.ParseError as exc:
            print(f"warning: could not read {p.name}: {exc}", file=sys.stderr)
    return vtypes


# ---------------------------------------------------------------------------------------------- position sources

def fcd_has_xy(path: Path) -> bool:
    with open_binary(path) as f:
        head = f.read(1 << 16)
    m = re.search(rb"<vehicle [^>]*>", head)
    return bool(m and b' x="' in m.group(0))


def frames_from_fcd(path: Path):
    """Yield (time, [(vehicle id, type, x, y, angle, speed km/h), ...]) per timestep."""
    with open_binary(path) as f:
        t, rows = None, []
        for ev, el in ET.iterparse(f, events=("start", "end")):
            if ev == "start" and el.tag == "timestep":
                t, rows = float(el.get("time")), []
            elif ev == "end" and el.tag == "vehicle":
                x, y, angle = float(el.get("x")), float(el.get("y")), float(el.get("angle", 0))
                rows.append((el.get("id"), el.get("type", ""), x, y, angle, float(el.get("speed", 0)) * 3.6))
                el.clear()
            elif ev == "end" and el.tag == "timestep":
                yield t, rows
                el.clear()


def load_segments(net_path: Path) -> dict[str, list[tuple[float, str]]]:
    seg_path = net_path.with_name(net_path.name.replace(".net.xml", ".segments.json"))
    if not seg_path.exists():
        fail(f"trajectories.csv.gz needs the segment table {seg_path.name} next to the network")
    data = json.loads(seg_path.read_text(encoding="utf-8"))
    by_dir: dict[str, list[tuple[float, str]]] = {}
    for s in data if isinstance(data, list) else data.get("segmentler", data.get("segments", [])):
        direction = s.get("yon", s.get("direction"))
        by_dir.setdefault(direction, []).append((float(s.get("bas_m", s.get("start_m"))), s["segment_id"]))
    for v in by_dir.values():
        v.sort()
    return by_dir


def frames_from_trajectories(path: Path, net_path: Path, geoms: dict[str, LaneGeom]):
    segs = load_segments(net_path)
    starts = {d: [b for b, _ in v] for d, v in segs.items()}
    missing = 0
    with open_text(path) as f:
        reader = csv.reader(f)
        header = next(reader)
        if header not in (["t", "vehicle", "vtype", "direction", "km", "speed_kmh", "lane"],
                          ["t", "arac", "tip", "yon", "km", "hiz_kmh", "serit"]):
            raise ValueError(f"Unexpected trajectory columns: {header}")
        t, rows = None, []
        for timestamp, vehicle, vtype, d, km, speed, lane in reader:
            tt = float(timestamp)
            if tt != t:
                if t is not None:
                    yield t, rows
                t, rows = tt, []
            m = float(km) * 1000
            i = bisect.bisect_right(starts.get(d, []), m) - 1
            if i < 0:
                missing += 1
                continue
            bas, edge = segs[d][i]
            g = geoms.get(f"{edge}_{lane}")
            if g is None:
                missing += 1
                continue
            x, y, ang = g.at(m - bas)
            rows.append((vehicle, vtype, x, y, ang, float(speed)))
        if t is not None:
            yield t, rows
    if missing:
        print(f"warning: {missing} trajectory rows could not be placed on a lane", file=sys.stderr)


# ---------------------------------------------------------------------------------------------- output

def r2(v):
    return round(v, 2)


def flat(pts, ox, oy):
    out = []
    for x, y in pts:
        out += [r2(x - ox), r2(y - oy)]
    return out


def write_chunk(path: Path, first: int, frames: list[list[tuple]]):
    offsets, n = [0], 0
    for fr in frames:
        n += len(fr)
        offsets.append(n)
    vid = [0] * n
    xs, ys, ang, spd = [0.0] * n, [0.0] * n, [0] * n, [0] * n
    k = 0
    for fr in frames:
        for (v, x, y, a, s) in fr:
            vid[k], xs[k], ys[k] = v, x, y
            ang[k] = int(round(a / 360 * 65536)) & 0xFFFF
            spd[k] = max(0, min(255, int(round(s))))
            k += 1
    buf = io.BytesIO()
    buf.write(b"VFR1")
    buf.write(struct.pack("<II", first, len(frames)))
    buf.write(struct.pack(f"<{len(offsets)}I", *offsets))
    buf.write(struct.pack(f"<{n}I", *vid))
    buf.write(struct.pack(f"<{n}f", *xs))
    buf.write(struct.pack(f"<{n}f", *ys))
    buf.write(struct.pack(f"<{n}H", *ang))
    buf.write(struct.pack(f"<{n}B", *spd))
    path.write_bytes(gzip.compress(buf.getvalue(), compresslevel=2))


def write_path_chunks(out_dir: Path, times, tracks, ox, oy):
    """Chunks for vehicles that follow a path (format VFR2). Returns the chunk list, vehicle ids and maximum on road.

    header    "VFR2", first frame, frames, vehicles, path points
    vehicles  index, first point (+1 entry), distance of the first point, entry time, exit time
    points    x, y of the path pieces needed in this chunk
    frames    offsets, then per record: vehicle index, distance along the path (m), speed (cm/s)

    A vehicle also has a record in the frame before its entry and after its exit; those hold the position at the
    entry / exit time, so it can appear and disappear at the recorded moment instead of at the next sample."""
    t0, last = times[0], len(times) - 1
    dt = round(times[1] - times[0], 6) if last else 1.0
    if any(abs(t - (t0 + i * dt)) > 1e-3 for i, t in enumerate(times)):
        fail("samples are not evenly spaced")
    ids = [v for v, (_, tr) in tracks.items() if tr is not None and tr.times[0] < times[-1]]
    ids.sort(key=lambda v: tracks[v][1].times[0])
    frames = [[] for _ in times]
    on_road = [0] * len(times)
    for vi, vid in enumerate(ids):
        tr = tracks[vid][1]
        first = max(math.floor((tr.times[0] - t0) / dt + 1e-9), 0)
        end = min(math.ceil((tr.times[-1] - t0) / dt - 1e-9), last)
        i = 0
        for k in range(first, end + 1):
            t = min(max(times[k], tr.times[0]), tr.times[-1])
            while i < len(tr.times) - 1 and tr.times[i + 1] <= t + 1e-9:
                i += 1
            s, v = tr.s[i], tr.speed[i]
            if t > tr.times[i] + 1e-6:                       # no sample at this frame
                f = (t - tr.times[i]) / (tr.times[i + 1] - tr.times[i])
                s, v = s + (tr.s[i + 1] - s) * f, v + (tr.speed[i + 1] - v) * f
            frames[k].append((vi, s, v))
            on_road[k] += t == times[k]
    chunks = []
    for a in range(0, len(times), CHUNK_FRAMES):
        part = frames[a:a + CHUNK_FRAMES]
        span = {}                                            # vehicle -> first and last distance needed
        for fr in part + frames[a + CHUNK_FRAMES:a + CHUNK_FRAMES + 1]:
            for vi, s, _ in fr:
                lo, hi = span.get(vi, (s, s))
                span[vi] = (min(lo, s), max(hi, s))
        here = {r[0] for fr in part for r in fr}
        vehs = sorted(here)
        starts, base, t_in, t_out, xy = [0], [], [], [], []
        for vi in vehs:
            tr = tracks[ids[vi]][1]
            lo, hi = span[vi]
            i = max(bisect.bisect_right(tr.cum, lo - 25.0) - 1, 0)      # 25 m behind: the longest vehicle
            j = min(bisect.bisect_left(tr.cum, hi + 0.01), len(tr.cum) - 1)
            i = min(i, max(j - 1, 0))
            for k in range(2 * i, 2 * j + 2, 2):
                xy += (tr.xy[k] - ox, tr.xy[k + 1] - oy)
            starts.append(len(xy) // 2)
            base.append(tr.cum[i])
            t_in.append(tr.times[0])
            t_out.append(tr.times[-1])
        offsets = [0]
        for fr in part:
            offsets.append(offsets[-1] + len(fr))
        recs = [r for fr in part for r in fr]
        nv, n = len(vehs), len(recs)
        body = b"".join((
            b"VFR2", struct.pack("<4I", a, len(part), nv, len(xy) // 2),
            struct.pack(f"<{nv}I", *vehs), struct.pack(f"<{nv + 1}I", *starts),
            struct.pack(f"<{nv}f", *base), struct.pack(f"<{nv}f", *t_in), struct.pack(f"<{nv}f", *t_out),
            struct.pack(f"<{len(xy)}f", *xy), struct.pack(f"<{len(offsets)}I", *offsets),
            struct.pack(f"<{n}I", *(r[0] for r in recs)), struct.pack(f"<{n}f", *(r[1] for r in recs)),
            struct.pack(f"<{n}H", *(min(max(int(round(r[2] * 100)), 0), 65535) for r in recs))))
        name = f"chunk_{len(chunks):04d}.bin"
        (out_dir / name).write_bytes(gzip.compress(body, compresslevel=2))
        chunks.append({"file": name, "first": a, "frames": len(part)})
    return chunks, ids, max(on_road), dt


def read_events(run_dir: Path, geoms: dict[str, LaneGeom], ox, oy):
    p = run_dir / "events.csv"
    if not p.exists():
        return []
    out = []
    by_edge = {lid.rsplit("_", 1)[0]: g for lid, g in geoms.items()}
    with open(p, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            edge = r.get("segment_id", r.get("edge", ""))
            lane = by_edge.get(edge)
            if lane is None:
                continue
            x, y, _ = lane.at(lane.length / 2)
            out.append({"t": float(r["sim_time_s"]), "type": r.get("event_type", ""), "edge": edge,
                        "x": r2(x - ox), "y": r2(y - oy), "text": r.get("aciklama", r.get("description", ""))})
    return out


def scenario_info(manifest: dict | None, run_dir: Path) -> dict:
    s = (manifest or {}).get("senaryo", (manifest or {}).get("scenario", {}))
    return {
        "code": s.get("kod", s.get("code", "")),
        "name": s.get("ad", s.get("name", "")),
        "category": s.get("kategori_adi", s.get("category_name", "")),
        "purpose": s.get("test_amaci", s.get("purpose", "")),
        "runId": (manifest or {}).get("run_id", run_dir.name),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir")
    ap.add_argument("--net")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--id", help="output folder name (default: derived from the run folder path)")
    ap.add_argument("--title", help="display title (default: scenario code + name + seed)")
    ap.add_argument("--no-index", action="store_true", help="Build one independent replay for Streamlit")
    args = ap.parse_args()

    run_dir = Path(args.run_dir).resolve()
    if not run_dir.is_dir():
        fail(f"not a folder: {run_dir}")
    manifest = None
    if (run_dir / "manifest.json").exists():
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

    net_path = locate_network(run_dir, manifest, args.net)
    print(f"network: {net_path}")
    lanes, markings, junctions, geoms, speed_limit = load_network(net_path)

    xs = [x for ln in lanes for x, _ in ln["pts"]]
    ys = [y for ln in lanes for _, y in ln["pts"]]
    ox, oy = math.floor(min(xs)) - 20, math.floor(min(ys)) - 20
    width, height = math.ceil(max(xs)) + 20 - ox, math.ceil(max(ys)) + 20 - oy

    fcd = next((p for p in (run_dir / "fcd_1s.xml.gz", run_dir / "fcd.xml.gz", run_dir / "fcd.xml") if p.exists()), None)
    traj = run_dir / "trajectories.csv.gz"
    if fcd is not None and fcd_has_xy(fcd):
        source, frames = "fcd", frames_from_fcd(fcd)
    elif traj.exists():
        source, frames = "trajectories", frames_from_trajectories(traj, net_path, geoms)
    elif fcd is not None and (manifest or {}).get("scenario", {}).get("corridor"):
        source, frames = "lane_positions", ()
    else:
        fail("this run has no vehicle positions. Re-run it with simulation.py --yorunge, or with SUMO "
             "--fcd-output and --fcd-output.attributes x,y,angle,speed,lane (period 1 s or less).")
        raise AssertionError
    print(f"positions: {source}")

    run_id = args.id or re.sub(r"[^A-Za-z0-9._-]+", "-", "-".join(run_dir.parts[-2:])).strip("-")
    out_dir = Path(args.out).resolve() / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("chunk_*.bin"):
        old.unlink()

    vtypes = load_vtypes(run_dir)
    type_index: dict[str, int] = {}
    type_list: list[dict] = []
    veh_index: dict[str, int] = {}
    veh_ids: list[str] = []
    veh_type: list[int] = []

    t0 = dt = None
    prev_t = None
    frame_no = -1
    chunk: list[list[tuple]] = []
    chunk_first = 0
    chunks = []
    max_on_road = 0

    def type_of(vtype: str) -> int:
        ti = type_index.get(vtype)
        if ti is None:
            info = vtypes.get(vtype)
            if info is None:
                cls = classify(vtype, None)
                info = {"id": vtype, "cls": cls, "length": DEFAULT_DIMS[cls][0], "width": DEFAULT_DIMS[cls][1]}
            ti = type_index[vtype] = len(type_list)
            type_list.append(info)
        return ti

    def flush():
        nonlocal chunk, chunk_first
        if not chunk:
            return
        name = f"chunk_{len(chunks):04d}.bin"
        write_chunk(out_dir / name, chunk_first, chunk)
        chunks.append({"file": name, "first": chunk_first, "frames": len(chunk)})
        chunk_first += len(chunk)
        chunk = []

    for t, rows in frames:
        if t0 is None:
            t0 = t
        elif dt is None:
            dt = round(t - prev_t, 6)
            if dt <= 0:
                fail("timesteps are not increasing")
        idx = 0 if dt is None else int(round((t - t0) / dt))
        # fill gaps (no vehicles recorded) with empty frames so the timeline stays uniform
        while frame_no + 1 < idx:
            frame_no += 1
            chunk.append([])
            if len(chunk) == CHUNK_FRAMES:
                flush()
        frame_no = idx
        recs = []
        for vid, vtype, x, y, ang, spd in rows:
            vi = veh_index.get(vid)
            if vi is None:
                vi = veh_index[vid] = len(veh_ids)
                veh_ids.append(vid)
                veh_type.append(type_of(vtype))
            recs.append((vi, x - ox, y - oy, ang, spd))
        recs.sort(key=lambda r: r[0])
        max_on_road = max(max_on_road, len(recs))
        chunk.append(recs)
        if len(chunk) == CHUNK_FRAMES:
            flush()
            print(f"  t={t:,.0f} s, {len(veh_ids):,} vehicles so far", end="\r")
        prev_t = t
    flush()
    if source == "lane_positions":
        times, tracks, counts = lane_paths.build_tracks(run_dir, net_path, geoms)
        if not times:
            fail("no timesteps found")
        chunks, veh_ids, max_on_road, dt = write_path_chunks(out_dir, times, tracks, ox, oy)
        veh_type = [type_of(tracks[v][0]) for v in veh_ids]
        t0, frame_no = times[0], len(times) - 1
        print(f"paths: {len(veh_ids):,} vehicles, {counts['changes']:,} recorded lane changes, "
              f"{counts['assumed_changes']} assumed, {counts['unplaced']} vehicles without a path")
    print()
    if t0 is None:
        fail("no timesteps found")

    network = {
        "origin": [ox, oy], "size": [width, height], "speedLimit": speed_limit, "source": net_path.name,
        "lanes": [{"id": ln["id"], "edge": ln["edge"], "internal": ln["internal"], "width": ln["width"],
                   "pts": flat(ln["pts"], ox, oy)} for ln in lanes],
        "junctions": [flat(p, ox, oy) for p in junctions],
        "markings": [{"kind": m["kind"], "pts": flat(m["pts"], ox, oy)} for m in markings],
    }
    (out_dir / "network.json").write_text(json.dumps(network, separators=(",", ":")), encoding="utf-8")

    info = scenario_info(manifest, run_dir)
    m_seed = re.search(r"_s(\d+)$", run_dir.name)
    run_label = f"seed {m_seed.group(1)}" if m_seed else run_dir.name
    title = args.title or " · ".join(x for x in (info["code"], info["name"], run_label) if x)
    meta = {
        "format": 2 if source == "lane_positions" else 1, "id": run_id, "title": title, "scenario": info, "source": source,
        "t0": t0, "dt": dt or 1.0, "frames": frame_no + 1, "chunkFrames": CHUNK_FRAMES, "chunks": chunks,
        "maxOnRoad": max_on_road, "types": type_list, "vehicleIds": veh_ids, "vehicleType": veh_type,
        "events": read_events(run_dir, geoms, ox, oy),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")),
                                       encoding="utf-8")

    if args.no_index:
        return
    index_path = out_dir.parent / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    index = [e for e in index if e.get("id") != run_id]
    index.append({"id": run_id, "title": title, "scenario": info.get("code", ""),
                  "duration": (frame_no + 1) * (dt or 1.0)})
    index.sort(key=lambda e: e["id"])
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

    size = sum(p.stat().st_size for p in out_dir.iterdir())
    print(f"done: {out_dir}  ({len(chunks)} chunks, {frame_no + 1} frames, {len(veh_ids):,} vehicles, "
          f"max {max_on_road} on road, {size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
