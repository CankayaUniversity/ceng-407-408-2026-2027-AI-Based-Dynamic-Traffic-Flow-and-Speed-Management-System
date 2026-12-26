"""Browser-side vehicle animation on the basemap (Simulation Replay).

The vehicle frames are the files tools/build_animation.py writes to public/animations/<id>/. The website serves
that folder at /animations/, and the dashboard is always opened through the website (same origin), so the player
iframe fetches the frames straight from there; nothing is streamed through Streamlit while it plays.

assets/vehicle_player.js does the drawing: MapLibre for the offline OpenStreetMap basemap (basemap.py), deck.gl for
the lanes and one rectangle per vehicle, coloured by speed relative to the posted limit.

Nothing is loaded from the internet: the map libraries, the fonts and the basemap are files of the website
(public/vendor/), so the player works the same with or without a connection.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np
import streamlit.components.v1 as components

import basemap
from labels import EVENT_TYPE
from geo import Georef, utm_to_lonlat
from paths import ASSETS_DIR, PLAYBACK_DIR, REPO_ROOT

ANIMATIONS_DIRS = [REPO_ROOT / "public" / "animations", REPO_ROOT / "dist" / "animations"]
ANIMATIONS_URL = "/animations"
PLAYBACK = "playback_1s/"      # key prefix of a run in outputs/playback_1s/

# Copies of the unpkg builds, served by the website from public/vendor/ (licences next to them).
MAPLIBRE = "/vendor/maplibre-gl-5.24.1/maplibre-gl"
DECKGL = "/vendor/deck.gl-9.1.14/dist.min.js"
CONFIG_TOML = Path(__file__).resolve().parent / ".streamlit" / "config.toml"


@lru_cache(maxsize=1)
def _font_faces() -> str:
    """@font-face rules for the bundled fonts, from the same [[theme.fontFaces]] list the dashboard theme uses."""
    import tomllib

    faces = tomllib.loads(CONFIG_TOML.read_text(encoding="utf-8")).get("theme", {}).get("fontFaces", [])
    return "".join(
        f"@font-face{{font-family:'{f['family']}';src:url('{f['url']}') format('woff2');font-weight:{f.get('weight', 400)};"
        f"font-style:{f.get('style', 'normal')};font-display:swap;unicode-range:{f.get('unicodeRange', 'U+0-10FFFF')};}}"
        for f in faces)


def animation_id(run_key: str) -> str:
    """Same rule as build_animation.py: run folder path with '/' replaced by '-'."""
    return run_key.replace("/", "-")


def _anim_dir(run_key: str) -> Path | None:
    for root in ANIMATIONS_DIRS:
        d = root / animation_id(run_key)
        if (d / "meta.json").exists() and (d / "network.json").exists() and not _outdated(d):
            return d
    return None


def _outdated(directory: Path) -> bool:
    """Category 3-4 replays built before the vehicles followed their lanes are built again."""
    with open(directory / "meta.json", encoding="utf-8") as f:
        head = f.read(4096)
    return '"source":"lane_positions"' in head and '"format":2' not in head


def has_animation(run_key: str) -> bool:
    return _anim_dir(run_key) is not None


_build_lock = threading.Lock()


def prepare(run_key: str) -> None:
    """Build into a temporary directory so a second session cannot read a partial replay."""
    import data_loading as dl
    from paths import network_files

    recorded = run_key.removeprefix(PLAYBACK)
    source = dl.run_dir(recorded) if recorded == run_key else PLAYBACK_DIR / recorded
    net, _ = network_files(dl.run_config(recorded).network_settings)
    root = ANIMATIONS_DIRS[0]
    name = animation_id(run_key)
    with _build_lock:
        if has_animation(run_key):
            return
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "tools" / "build_animation.py"), str(source),
                 "--net", str(net), "--out", tmp, "--id", name, "--no-index"],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
            if result.returncode:
                raise ValueError(result.stderr[-300:])
            if (root / name).exists():
                shutil.rmtree(root / name)
            (Path(tmp) / name).rename(root / name)


@lru_cache(maxsize=8)
def _network_info(net_json: str) -> dict:
    net = json.loads(Path(net_json).read_text(encoding="utf-8"))
    return {"origin": net["origin"], "size": net["size"]}


def _affine(run_key: str, geo: Georef) -> dict:
    """Least-squares affine map from network metres (UTM, centred) to lon/lat.

    Over the ~10 km network the UTM -> WGS84 curvature is a few centimetres, so one affine transform keeps the
    lanes and vehicles on the basemap roads while the browser only does multiply-adds per vehicle corner.
    """
    d = _anim_dir(run_key)
    info = _network_info(str(d / "network.json"))
    ox, oy = info["origin"]
    w, h = info["size"]
    cx, cy = ox + w / 2, oy + h / 2
    gx, gy = np.meshgrid(np.linspace(ox, ox + w, 9), np.linspace(oy, oy + h, 5))
    u, v = gx.ravel() - cx, gy.ravel() - cy
    if geo.mode == "geo":
        lon, lat = utm_to_lonlat(gx.ravel(), gy.ravel())
    else:
        # no geo-reference: plain metres shown on an empty background, scaled to look right at the equator
        lon, lat = u / 111_320.0, v / 110_574.0
    a = np.column_stack([u, v, np.ones_like(u)])
    cl, *_ = np.linalg.lstsq(a, lon, rcond=None)
    ca, *_ = np.linalg.lstsq(a, lat, rcond=None)
    return {"affine": [*map(float, cl), *map(float, ca)], "center": [cx, cy], "lat0": float(ca[2]),
            "geo": geo.mode == "geo"}


@lru_cache(maxsize=1)
def _script() -> str:
    return (ASSETS_DIR / "vehicle_player.js").read_text(encoding="utf-8")


_CSS = """
:root { --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; --panel:#0d1015; --panel-line:#1f2630; }
* { box-sizing: border-box; }
html, body { margin:0; height:100%; font-family:"Plus Jakarta Sans", system-ui, sans-serif; color:var(--ink); background:transparent; }
.frame { display:flex; flex-direction:column; height:100%; border:1px solid var(--line); border-radius:12px; overflow:hidden; background:#fff; }
#panes { position:relative; flex:1; display:flex; flex-direction:column; min-height:0; }
.pane { position:relative; flex:1; min-height:0; }
.divider { height:3px; background:#94a3b8; }
.map { position:absolute; inset:0; }
.chips { position:absolute; top:10px; left:10px; display:flex; gap:8px; align-items:center; pointer-events:none; z-index:2; max-width:60%; }
.title { background:rgba(15,23,42,.82); color:#fff; font-weight:700; font-size:13px; padding:5px 12px; border-radius:999px;
         white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.role { font-size:11px; font-weight:800; letter-spacing:.08em; padding:4px 9px; border-radius:6px; color:#0d1015; }
.role-0 { background:#fbbf24; } .role-1 { background:#38bdf8; }
.stats { position:absolute; top:10px; right:10px; display:grid; grid-template-columns:repeat(3,auto); gap:1px; z-index:2;
         background:rgba(255,255,255,.15); border-radius:10px; overflow:hidden; pointer-events:none; }
.stats div { background:rgba(15,23,42,.82); color:#fff; padding:4px 11px; text-align:center; }
.stats b { display:block; font:600 14px "JetBrains Mono", ui-monospace, monospace; }
.stats span { font-size:9.5px; letter-spacing:.06em; text-transform:uppercase; color:#94a3b8; }
#loading { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; pointer-events:none; z-index:3; }
#loading:not(.error)::after { content:"Loading vehicles…"; background:rgba(15,23,42,.8); color:#e2e8f0; padding:7px 16px; border-radius:999px; font-size:13px; }
#loading.error { background:#fff; color:#b91c1c; padding:24px; text-align:center; font-size:14px; pointer-events:auto; }
.views { position:absolute; left:10px; bottom:10px; display:flex; gap:6px; z-index:2; }
.views button { border:1px solid var(--line); background:#fff; border-radius:8px; padding:5px 10px; font:600 12px inherit;
                font-family:inherit; color:var(--ink); cursor:pointer; box-shadow:0 1px 2px rgba(0,0,0,.08); }
.views button:hover { background:#f1f5f9; }
#delta { display:grid; grid-template-columns:repeat(3,1fr); border-top:1px solid var(--line); background:#f8fafc; }
#delta div { display:flex; justify-content:space-between; align-items:baseline; gap:8px; padding:7px 14px; font-size:12px; color:var(--muted); }
#delta div + div { border-left:1px solid var(--line); }
#delta .num { font:13px "JetBrains Mono", ui-monospace, monospace; color:var(--ink); }
#delta .b { color:#b45309; font-weight:600; } #delta .a { color:#0369a1; font-weight:600; }
#delta .d { margin-left:6px; } #delta .good { color:#047857; } #delta .bad { color:#be123c; }
.controls { border-top:1px solid var(--line); padding:10px 14px; display:flex; flex-direction:column; gap:8px; }
.row { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
#play { width:36px; height:36px; border-radius:50%; border:0; background:#0072b2; cursor:pointer; position:relative; flex:none; }
#play::before { content:""; position:absolute; left:14px; top:11px; border-style:solid; border-width:7px 0 7px 11px; border-color:transparent transparent transparent #fff; }
#play.playing::before { left:12px; top:11px; width:4px; height:14px; border:0; background:#fff; box-shadow:8px 0 0 #fff; }
#restart { border:0; background:none; cursor:pointer; color:var(--muted); font-size:18px; padding:4px; }
#time { flex:1; min-width:120px; accent-color:#0072b2; }
#clock { font:600 13px "JetBrains Mono", ui-monospace, monospace; }
#clock span { color:#94a3b8; font-weight:400; }
#speeds { display:flex; gap:4px; }
#speeds button { border:1px solid var(--line); background:#fff; border-radius:6px; padding:3px 8px; cursor:pointer;
                 font:600 12px "JetBrains Mono", ui-monospace, monospace; color:var(--ink); }
#speeds button.on { background:#0072b2; border-color:#0072b2; color:#fff; }
#legend { display:flex; flex-wrap:wrap; gap:4px 14px; margin:0 0 0 auto; padding:0; list-style:none; font-size:12px; }
#legend li { display:flex; align-items:center; gap:5px; }
#legend i { width:16px; height:9px; border-radius:2px; display:inline-block; }
#legend em { color:#94a3b8; font-style:normal; }
.tip { font:12px "Plus Jakarta Sans", system-ui, sans-serif !important; white-space:pre; border-radius:8px; }
"""

_BODY = """
<div class="frame">
  <div id="panes">
    <div id="loading"></div>
    <div class="views"><button type="button" id="road-view">Road view</button><button type="button" id="whole-view">Whole road</button><button type="button" id="names" aria-pressed="true">Hide names</button></div>
  </div>
  <div id="delta"></div>
  <div class="controls">
    <div class="row">
      <button type="button" id="play" aria-label="Play"></button>
      <button type="button" id="restart" title="Back to start" aria-label="Back to start">&#8634;</button>
      <input type="range" id="time" aria-label="Simulation time">
      <span id="clock"></span>
    </div>
    <div class="row"><div id="speeds" role="group" aria-label="Playback speed"></div><ul id="legend"></ul></div>
  </div>
</div>
"""


def render(run_keys: list[str], geo: Georef, start_t: float, dark: bool, speed: int = 5, autoplay: bool = True,
           height: int | None = None, labels: list[str] | None = None, show_names: bool = True,
           interpolate: bool = True) -> None:
    """Player for one run, or two runs on one clock (Case 1 above, Case 2 below)."""
    cfg = {
        "base": ANIMATIONS_URL,
        "sides": [{"id": animation_id(k), "label": (labels or [None] * len(run_keys))[i]}
                  for i, k in enumerate(run_keys)],
        "startT": float(start_t),
        "dark": bool(dark),
        "speed": int(speed),
        "autoplay": bool(autoplay),
        "interpolate": interpolate,
        **_affine(run_keys[0], geo),
    }
    cfg["eventNames"] = EVENT_TYPE
    cfg["showNames"] = bool(show_names)
    if geo.mode == "geo" and basemap.available():
        cfg["basemap"] = {"style": basemap.maplibre_style(dark), "labels": basemap.label_specs(dark)}
    if height is None:
        height = 740 if len(run_keys) > 1 else 575
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{MAPLIBRE}.css">
<style>{_font_faces()}{_CSS}</style>
<script src="{MAPLIBRE}.js"></script>
<script src="{DECKGL}"></script>
</head><body>{_BODY}
<script>const CFG = {json.dumps(cfg)};</script>
<script>{_script()}</script>
</body></html>"""
    components.html(html, height=height)
