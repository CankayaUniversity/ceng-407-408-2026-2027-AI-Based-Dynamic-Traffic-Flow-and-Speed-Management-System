"""Read-only access to the saved SUMO runs in sumo-eskisehir-road/.

No function here starts SUMO or writes into the simulation folder. Everything is parsed from the
files each run already contains; missing files return None/empty frames so the UI can say so.
"""
from __future__ import annotations

import functools
import gzip
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import labels
import export_format
from paths import OUTPUT_ROOTS, PLAYBACK_DIR, SCENARIOS_DIR, network_files, category_of

RUN_FOLDER = re.compile(r"^(?P<control>[a-z]+)_s(?P<seed>\d+)$")


# --------------------------------------------------------------------------- run discovery
@st.cache_data(show_spinner=False)
def discover_runs() -> pd.DataFrame:
    """Every run folder outputs/<scenario>/<control>_s<seed>/ that contains a manifest.json and its results."""
    rows = []
    for category, root in OUTPUT_ROOTS.items():
        for manifest in sorted(root.rglob("manifest.json")):
            folder = manifest.parent
            m = RUN_FOLDER.match(folder.name)
            if not m:
                continue
            group = folder.parent.relative_to(root).as_posix()
            if category_of(group) != category or not (folder / "run_summary.json").is_file():      # still being simulated
                continue
            position_s = 1 if (folder / "trajectories.csv.gz").is_file() or (folder / "fcd_1s.xml.gz").is_file() else (
                10 if category >= 3 and (folder / "fcd.xml.gz").is_file() else 0)
            rows.append({
                "run_key": folder.relative_to(root).as_posix(),
                "category": category,
                "group": group,
                "control": m["control"],
                "seed": int(m["seed"]),
                "has_trajectories": bool(position_s), "position_s": position_s,
            })
    df = pd.DataFrame(rows, columns=["run_key", "group", "control", "seed", "category", "has_trajectories", "position_s"])
    if df.empty:
        return df
    df["group_title"] = df["group"].map(group_title)
    return df.sort_values(["category", "group", "control", "seed"], key=_natural_key).reset_index(drop=True)


def _natural_key(col: pd.Series) -> pd.Series:
    if pd.api.types.is_string_dtype(col):
        return col.map(lambda s: tuple(int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s)))
    return col


def group_title(group: str) -> str:
    """Plain-language name of a scenario folder ('1.7', 'sweep/c020_high'), built from its settings, e.g.
    'Busy traffic, mixed drivers (20% aggressive), sudden braking'. Chaos-sweep folders get an 'Experiment' prefix."""
    return _group_title(group)


@functools.lru_cache(maxsize=None)
def _group_title(group: str) -> str:
    manifest = next(iter(sorted(run_dir(group).glob("*/manifest.json"))), None)
    if manifest is None:
        return labels.SCENARIO_TITLE.get(group, group)
    with open(manifest, encoding="utf-8") as f:
        m = json.load(f)
    if "scenario" in m:
        name = m["scenario"]["name"]
        if group.endswith(("_pred", "_vsl")) and " + " in name:
            base, method = name.split(" + ", 1)
            if base[:1].isdigit():
                name = f"{group_title(base)} · {method}"
        return name
    s = m.get("senaryo", {})
    drivers = s.get("suruculer")
    mix = s.get("surucu_karisimlari", {}).get(drivers) if isinstance(drivers, str) else drivers
    name = labels.scenario_name(s.get("talep", {}), drivers, mix, s.get("olaylar", []))
    return f"Experiment · {name}" if group.startswith("sweep/") else name


def scenario_label(group: str) -> str:
    """Show the scenario code first, so it stays visible in the narrow sidebar."""
    return f"{group} · {group_title(group)}"


def related_groups(group: str, groups: list[str]) -> list[str]:
    family = group.split("_")[0]
    same = [g for g in groups if g.split("_")[0] == family]
    same.sort(key=lambda g: (g != family, not g.endswith(("_vsl", "_pred"))))
    category = [g for g in groups if category_of(g) == category_of(group)]
    return list(dict.fromkeys([group, *same, *category]))[:3]


def run_label(run_key: str, with_scenario: bool = True) -> str:
    """'Heavy traffic, aggressive drivers (1.6) — run 10' ; control is added when it is not the fixed limit."""
    group, folder = run_key.rsplit("/", 1)
    m = RUN_FOLDER.match(folder)
    seed, control = (m["seed"], m["control"]) if m else (folder, "")
    tail = f"run {seed}" + ("" if with_scenario or control in ("", "uncontrolled", "kontrolsuz") else f" · {control}")
    return f"{scenario_label(group)} — {tail}" if with_scenario else "R" + tail[1:]


def run_dir(run_key: str) -> Path:
    return OUTPUT_ROOTS[category_of(run_key)] / run_key


def playback_run(group: str) -> str | None:
    """Run key of the scenario's 1 s playback run (outputs/playback_1s/), written completely; None without one."""
    done = sorted((PLAYBACK_DIR / group).glob("*/run_summary.json"))
    return f"{group}/{done[0].parent.name}" if done else None


def run_files(run_key: str) -> dict[str, bool]:
    d = run_dir(run_key)
    names = ["manifest.json", "run_summary.json", "segment_metrics.csv", "edgedata.xml", "cell_metrics.csv",
             "cells.json", "fcd.xml.gz", "trajectories.csv.gz", "tripinfo.xml", "statistics.xml",
             "demand.rou.xml", "events.csv", "waves.csv", "collisions.xml"]
    return {n: (d / n).exists() or (n.endswith(".xml") and (d / (n + ".gz")).exists()) for n in names}


# --------------------------------------------------------------------------- run configuration
@st.cache_data(show_spinner=False)
def load_manifest(run_key: str) -> dict:
    with open(run_dir(run_key) / "manifest.json", encoding="utf-8") as f:
        return export_format.normalize_manifest(json.load(f))


@st.cache_data(show_spinner=False)
def load_run_summary(run_key: str) -> dict | None:
    p = run_dir(run_key) / "run_summary.json"
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return export_format.normalize_summary(json.load(f))


@st.cache_data(show_spinner=False)
def load_scenario_defaults() -> dict:
    p = SCENARIOS_DIR / "defaults.json"
    if not p.exists():
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


@dataclass
class RunConfig:
    """The few settings the UI needs, taken from the run's manifest (manifest['senaryo'])."""
    run_id: str
    scenario_code: str
    scenario_name_tr: str
    control: str
    seed: int
    warmup_s: float
    measure_s: float
    drain_s: float
    step_s: float
    sumo_end_s: float | None
    measure_interval_s: float
    cell_m: float
    congestion_threshold_kmh: float
    min_event_duration_s: float
    demand: dict
    demand_levels: dict
    drivers: object
    chaos_ratio: float | None
    vehicle_mix: dict
    demand_curve: dict
    events: list
    car_following: str
    sublane: bool
    speed_limit_kmh: float
    lanes: int
    segment_m: float
    network_settings: dict = field(default_factory=dict)
    fcd_period_s: float | None = None

    @property
    def measure_start(self) -> float:
        return self.warmup_s

    @property
    def measure_end(self) -> float:
        return self.warmup_s + self.measure_s


def run_config(run_key: str) -> RunConfig:
    m = load_manifest(run_key)
    s = m.get("senaryo", {})
    sure, olc, ag, kos = s.get("sure", {}), s.get("olcum", {}), s.get("ag", {}), s.get("_kosu", {})
    cmd = m.get("komut", [])

    def arg(name):
        return float(cmd[cmd.index(name) + 1]) if name in cmd and cmd.index(name) + 1 < len(cmd) else None

    drivers = s.get("suruculer")
    mix = s.get("surucu_karisimlari", {}).get(drivers) if isinstance(drivers, str) else drivers
    return RunConfig(
        run_id=m.get("run_id", run_key),
        scenario_code=s.get("kod", ""),
        scenario_name_tr=s.get("ad", ""),
        control=kos.get("kontrol", ""),
        seed=int(kos.get("seed", 0)),
        warmup_s=float(sure.get("isinma_s", 0)),
        measure_s=float(sure.get("olcum_s", 0)),
        drain_s=float(sure.get("bosalma_s", 0)),
        step_s=float(sure.get("adim_s", 0)),
        sumo_end_s=arg("--end"),
        measure_interval_s=float(olc.get("olcum_araligi_s", 10)),
        cell_m=float(olc.get("hucre_m", 100)),
        congestion_threshold_kmh=float(olc.get("dalga_hiz_esigi_kmh", 50)),
        min_event_duration_s=float(olc.get("dalga_min_sure_s", 30)),
        demand=s.get("talep", {}),
        demand_levels={k: v for k, v in s.get("talep_seviyeleri_arac_saat", {}).items() if not k.startswith("_")},
        drivers=drivers,
        chaos_ratio=float(s.get("aggressive_share", mix.get("agresif", 0.0))) if isinstance(mix, dict) else None,
        vehicle_mix=s.get("araclar", {}),
        demand_curve=(m.get("scenario") or {}).get("demand_curve") or {},
        events=s.get("olaylar", []),
        car_following=s.get("takip_modeli", ""),
        sublane=bool(s.get("alt_serit", {}).get("acik")),
        speed_limit_kmh=float(ag.get("yasal_limit_kmh", 0)),
        lanes=int(ag.get("serit", 0)),
        segment_m=float(ag.get("segment_m", 0)),
        network_settings=ag,
        fcd_period_s=arg("--device.fcd.period"),
    )


# --------------------------------------------------------------------------- network
@dataclass
class Network:
    path: str
    edges: pd.DataFrame          # id, from, to, lanes, speed_ms, length_m, shape (list[(x, y)])
    lanes: pd.DataFrame          # id, edge, index, length_m, shape
    junctions: pd.DataFrame      # id, type, x, y, inc_lanes, int_lanes
    tl_count: int
    location: dict
    connections: pd.DataFrame    # from, to (normal edges only)


def _shape(s: str | None) -> list[tuple[float, float]]:
    if not s:
        return []
    return [tuple(float(v) for v in p.split(",")[:2]) for p in s.split()]


@st.cache_resource(show_spinner=False)
def load_network(net_path: str) -> Network:
    root = ET.parse(net_path).getroot()
    edges, lanes, junctions, conns = [], [], [], []
    for e in root.iter("edge"):
        if e.get("function") == "internal":
            continue
        ls = e.findall("lane")
        shape = _shape(e.get("shape")) or (_shape(ls[len(ls) // 2].get("shape")) if ls else [])
        edges.append({
            "id": e.get("id"), "from": e.get("from"), "to": e.get("to"), "lanes": len(ls),
            "speed_ms": float(ls[0].get("speed")) if ls else np.nan,
            "length_m": float(ls[0].get("length")) if ls else np.nan,
            "priority": e.get("priority"), "shape": shape,
        })
        for ln in ls:
            lanes.append({"id": ln.get("id"), "edge": e.get("id"), "index": int(ln.get("index")),
                          "length_m": float(ln.get("length")), "shape": _shape(ln.get("shape"))})
    for j in root.iter("junction"):
        if j.get("type") == "internal":
            continue
        junctions.append({"id": j.get("id"), "type": j.get("type"), "x": float(j.get("x")), "y": float(j.get("y")),
                          "inc_lanes": (j.get("incLanes") or "").split(),
                          "int_lanes": (j.get("intLanes") or "").split()})
    for c in root.iter("connection"):
        f, t = c.get("from", ""), c.get("to", "")
        if not f.startswith(":") and not t.startswith(":"):
            conns.append({"from": f, "to": t})
    loc = root.find("location")
    return Network(
        path=net_path,
        edges=pd.DataFrame(edges),
        lanes=pd.DataFrame(lanes),
        junctions=pd.DataFrame(junctions),
        tl_count=len(root.findall("tlLogic")),
        location=dict(loc.attrib) if loc is not None else {},
        connections=pd.DataFrame(conns, columns=["from", "to"]).drop_duplicates(),
    )


@st.cache_data(show_spinner=False)
def load_segments(seg_path: str) -> pd.DataFrame:
    with open(seg_path, encoding="utf-8") as f:
        data = json.load(f)
    return export_format.segments(data)


def network_for_run(run_key: str) -> tuple[Network, pd.DataFrame]:
    net, seg = network_files(run_config(run_key).network_settings)
    return load_network(str(net)), load_segments(str(seg))


# --------------------------------------------------------------------------- road measurements
@st.cache_data(show_spinner=False, max_entries=6)
def load_segment_metrics(run_key: str) -> pd.DataFrame:
    """segment_metrics.csv: 500 m segment x measurement interval. sim_time_s is the interval END.
    An empty mean_speed_kmh means no vehicle was on the segment (no observation) and stays NaN."""
    df = pd.read_csv(run_dir(run_key) / "segment_metrics.csv").rename(
        columns={"direction": "yon", "start_km": "bas_km"})
    if "occupancy_pct" not in df:
        df["occupancy_pct"] = np.nan
    df["valid"] = df["valid"].astype(str).str.lower().eq("true")
    return df


def _open_xml(run_key: str, name: str):
    path = run_dir(run_key) / name
    return path.open("rb") if path.is_file() else gzip.open(str(path) + ".gz", "rb")


@st.cache_data(show_spinner=False, max_entries=2)
def load_edgedata(run_key: str) -> pd.DataFrame:
    """Raw SUMO edgeData intervals (source of segment_metrics.csv): begin, end, edge, sampledSeconds, ..."""
    rows = []
    num = ("sampledSeconds", "speed", "laneDensity", "occupancy", "departed", "arrived", "entered", "left",
           "distance", "timeLoss")
    for _, el in ET.iterparse(_open_xml(run_key, "edgedata.xml"), events=("end",)):
        if el.tag != "interval":
            continue
        b, e = float(el.get("begin")), float(el.get("end"))
        for ed in el.findall("edge"):
            r = {"begin": b, "end": e, "edge": ed.get("id")}
            for k in num:
                v = ed.get(k)
                r[k] = float(v) if v is not None else np.nan
            rows.append(r)
        el.clear()
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def load_cells(run_key: str) -> pd.DataFrame | None:
    p = run_dir(run_key) / "cells.json"
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return pd.DataFrame(json.load(f)).rename(columns={
            "cell_id": "hucre_id", "direction": "yon", "start_km": "km_bas", "length_m": "uzunluk_m"})


@st.cache_data(show_spinner=False, max_entries=3)
def load_cell_metrics(run_key: str) -> pd.DataFrame | None:
    p = run_dir(run_key) / "cell_metrics.csv"
    if not p.is_file():
        return None
    df = pd.read_csv(p).rename(columns={"cell_id": "hucre_id", "direction": "yon", "start_km": "km_bas"})
    if "hucre_id" not in df:
        df["hucre_id"] = df["yon"] + "_" + (df["km_bas"] * 10).round().astype(int).astype(str)
        df["density_veh_km_lane"] = np.nan
    return df


# --------------------------------------------------------------------------- vehicles
@st.cache_data(show_spinner=False, max_entries=4)
def load_tripinfo(run_key: str) -> pd.DataFrame:
    """One row per vehicle. depart < 0: never inserted; arrival < 0: not arrived (write-unfinished)."""
    rows = []
    for _, el in ET.iterparse(_open_xml(run_key, "tripinfo.xml"), events=("end",)):
        if el.tag != "tripinfo":
            continue
        rows.append({
            "id": el.get("id"), "depart": float(el.get("depart")), "arrival": float(el.get("arrival")),
            "duration": float(el.get("duration")), "route_length_m": float(el.get("routeLength")),
            "time_loss_s": float(el.get("timeLoss")), "depart_delay_s": float(el.get("departDelay")),
            "vtype": el.get("vType", ""), "vaporized": bool(el.get("vaporized")),
        })
        el.clear()
    df = pd.DataFrame(rows)
    if not df.empty:
        df["direction"] = df["id"].str.split("_").str[0]
    return df


@st.cache_data(show_spinner=False)
def load_statistics(run_key: str) -> dict:
    p = run_dir(run_key) / "statistics.xml"
    if not p.exists():
        return {}
    root = ET.parse(p).getroot()
    return {child.tag: dict(child.attrib) for child in root}


@st.cache_data(show_spinner=False)
def load_planned_flows(run_key: str) -> pd.DataFrame:
    """<flow> and <vehicle> definitions in demand.rou.xml (what was planned, before insertion)."""
    p = run_dir(run_key) / "demand.rou.xml"
    rows = []
    if p.exists():
        root = ET.parse(p).getroot()
        for f in root.iter("flow"):
            b, e = float(f.get("begin", 0)), float(f.get("end", 0))
            if f.get("number") is not None:
                n = float(f.get("number"))
            elif f.get("vehsPerHour") is not None:
                n = float(f.get("vehsPerHour")) * (e - b) / 3600
            elif f.get("period", "").startswith("exp("):
                n = (e - b) * float(f.get("period")[4:-1])
            elif f.get("period") is not None:
                n = (e - b) / float(f.get("period"))
            else:
                n = np.nan        # probability flows have no fixed count
            rows.append({"id": f.get("id"), "route": f.get("route"), "begin": b, "end": e,
                         "veh_per_hour": float(f.get("vehsPerHour")) if f.get("vehsPerHour") else np.nan,
                         "planned": n})
        for v in root.iter("vehicle"):
            d = float(v.get("depart", 0))
            rows.append({"id": v.get("id"), "route": v.get("route"), "begin": d, "end": d,
                         "veh_per_hour": np.nan, "planned": 1.0})
    return pd.DataFrame(rows, columns=["id", "route", "begin", "end", "veh_per_hour", "planned"])


_TS = re.compile(rb'<timestep time="([^"]+)"')
_VEH = re.compile(rb"<vehicle ([^>]*?)/?>")
_ATTR = re.compile(rb'(\w+)="([^"]*)"')


@st.cache_resource(show_spinner=False, max_entries=3)
def load_fcd(run_key: str) -> pd.DataFrame | None:
    """fcd.xml.gz: every vehicle at every FCD period (id, type, speed m/s, lane). This run's FCD has no
    x/y or lane position attribute, so it gives counts and speeds per lane, not positions."""
    p = run_dir(run_key) / "fcd.xml.gz"
    if not p.exists():
        return None
    with gzip.open(p, "rb") as f:
        raw = f.read()
    marks = [(m.start(), float(m.group(1))) for m in _TS.finditer(raw)]
    times, ids, types, speeds, lanes = [], [], [], [], []
    for i, (start, t) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(raw)
        for vm in _VEH.finditer(raw, start, end):
            a = dict(_ATTR.findall(vm.group(1)))
            times.append(t)
            ids.append(a.get(b"id", b"").decode())
            types.append(a.get(b"type", b"").decode())
            speeds.append(float(a.get(b"speed", b"nan")))
            lanes.append(a.get(b"lane", b"").decode())
    df = pd.DataFrame({"time": times, "id": ids, "vtype": types, "speed_ms": speeds, "lane": lanes})
    df["edge"] = df["lane"].str.rsplit("_", n=1).str[0]
    df["lane_index"] = pd.to_numeric(df["lane"].str.rsplit("_", n=1).str[1], errors="coerce")
    df["direction"] = df["id"].str.split("_").str[0]
    return df


@st.cache_data(show_spinner=False)
def fcd_timesteps(run_key: str) -> np.ndarray:
    """All FCD sample times, including steps with zero vehicles."""
    p = run_dir(run_key) / "fcd.xml.gz"
    if not p.exists():
        return np.array([])
    with gzip.open(p, "rb") as f:
        raw = f.read()
    return np.array([float(m.group(1)) for m in _TS.finditer(raw)])


@dataclass
class Trajectories:
    """1 s vehicle positions (km along the direction of travel) for runs recorded with --yorunge."""
    t: np.ndarray
    vehicle: np.ndarray
    vtype: np.ndarray
    direction: np.ndarray
    km: np.ndarray
    speed_kmh: np.ndarray
    lane: np.ndarray
    times: np.ndarray        # unique sample times
    starts: np.ndarray       # row index where each time begins

    def at(self, time: float) -> slice | None:
        i = int(np.searchsorted(self.times, time))
        if i >= len(self.times) or abs(self.times[i] - time) > 1e-6:
            return None
        end = self.starts[i + 1] if i + 1 < len(self.starts) else len(self.t)
        return slice(int(self.starts[i]), int(end))


@st.cache_resource(show_spinner=False, max_entries=2)
def load_trajectories(run_key: str) -> Trajectories | None:
    p = run_dir(run_key) / "trajectories.csv.gz"
    if not p.exists():
        return None
    df = pd.read_csv(p, header=0, names=["t", "arac", "tip", "yon", "km", "hiz_kmh", "serit"],
                     dtype={"t": "float64", "arac": "category", "tip": "category", "yon": "category",
                            "km": "float32", "hiz_kmh": "float32", "serit": "int8"})
    df = df.sort_values("t", kind="stable")
    t = df["t"].to_numpy()
    times, starts = np.unique(t, return_index=True)
    return Trajectories(t=t, vehicle=df["arac"].to_numpy(), vtype=df["tip"].astype(str).to_numpy(),
                        direction=df["yon"].astype(str).to_numpy(), km=df["km"].to_numpy(),
                        speed_kmh=df["hiz_kmh"].to_numpy(), lane=df["serit"].to_numpy(),
                        times=times, starts=starts)


@st.cache_data(show_spinner=False, max_entries=12)
def load_run_table(run_key: str, filename: str) -> pd.DataFrame:
    path = run_dir(run_key) / filename
    return pd.read_csv(path) if path.is_file() and path.stat().st_size > 2 else pd.DataFrame()


# --------------------------------------------------------------------------- events
@st.cache_data(show_spinner=False)
def load_events(run_key: str) -> pd.DataFrame:
    p = run_dir(run_key) / "events.csv"
    if not p.exists():
        return pd.DataFrame(columns=["sim_time_s", "segment_id", "event_type", "arac", "aciklama"])
    return pd.read_csv(p).rename(columns={"edge": "segment_id", "vehicle": "arac", "description": "aciklama"})


@st.cache_data(show_spinner=False)
def load_waves(run_key: str) -> pd.DataFrame:
    p = run_dir(run_key) / "waves.csv"
    if not p.is_file() or p.stat().st_size < 5:
        return pd.DataFrame()
    return pd.read_csv(p).rename(columns={"kind": "type", "start_km": "from_km", "end_km": "to_km",
                                         "backward_speed_kmh": "upstream_speed_kmh"})


@st.cache_data(show_spinner=False)
def load_collisions(run_key: str) -> pd.DataFrame:
    p = run_dir(run_key) / "collisions.xml"
    if not p.exists():
        return pd.DataFrame()
    rows = []
    for _, el in ET.iterparse(p, events=("end",)):
        if el.tag == "collision":
            rows.append({"time": float(el.get("time")), "type": el.get("type"), "lane": el.get("lane"),
                         "pos_m": float(el.get("pos", "nan")), "collider": el.get("collider"),
                         "victim": el.get("victim"), "collider_type": el.get("colliderType"),
                         "victim_type": el.get("victimType")})
            el.clear()
    df = pd.DataFrame(rows)
    if not df.empty:
        df["edge"] = df["lane"].str.rsplit("_", n=1).str[0]
    return df


@st.cache_data(show_spinner=False)
def load_all_summaries() -> pd.DataFrame:
    """run_summary.json of every discovered run plus its identifying parameters (for comparison)."""
    runs = discover_runs()
    rows = []
    for r in runs.itertuples():
        s = load_run_summary(r.run_key) or {}
        c = run_config(r.run_key)
        rows.append({
            "run_key": r.run_key, "category": r.category, "scenario": r.group, "scenario_title": r.group_title, "seed": r.seed,
            "control": labels.CONTROL.get(c.control, c.control),
            "demand": labels.demand_text(c.demand, c.demand_levels, c.demand_curve),
            "drivers": labels.driver_text(c.drivers),
            "chaos_ratio": c.chaos_ratio,
            "events": ", ".join(labels.EVENT_TYPE.get(e.get("tip"), e.get("tip")) for e in c.events) or "none",
            "warmup_s": c.warmup_s, "measurement_s": c.measure_s,
            **{k: v for k, v in s.items() if k in labels.SUMMARY_FIELDS},
        })
    return pd.DataFrame(rows)
