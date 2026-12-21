"""Shared paths and helpers. Every module imports from here."""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "src")
SUMO_DIR = os.path.join(ROOT, "sumo")
SCENARIO_DIR = os.path.join(ROOT, "scenarios")
OUTPUT_DIR = os.path.join(ROOT, "outputs")
FIGURE_DIR = os.path.join(ROOT, "figures")

# Source map: the network cut from the Eskişehir Road in the earlier demo (not downloaded again).
SOURCE_NET = os.path.expanduser("~/eskisehir_demo/eskisehir.net.xml")
SOURCE_ROUTES = os.path.expanduser("~/eskisehir_demo/demo.rou.xml")

SUMO_TOOLS = os.path.join(os.environ.get("SUMO_HOME", "/app/share/sumo"), "tools")

DIRECTIONS = ("east", "west")
DIRECTION_NAME = {"east": "Eastbound (Ümitköy → Söğütözü)", "west": "Westbound (Söğütözü → Ümitköy)"}


def add_sumo_path():
    """Makes sumolib/traci importable (runs inside the Flatpak SUMO Python)."""
    if SUMO_TOOLS not in sys.path:
        sys.path.append(SUMO_TOOLS)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def deep_merge(base, top):
    out = copy.deepcopy(base)
    for k, v in top.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_scenario(code):
    """defaults.json deep-merged with scenarios/<code>.json."""
    path = os.path.join(SCENARIO_DIR, f"{code}.json")
    if not os.path.exists(path):
        raise SystemExit(f"Scenario not found: {path}")
    return deep_merge(read_json(os.path.join(SCENARIO_DIR, "defaults.json")), read_json(path))


def network_name(scenario):
    """Common name of the network files a scenario uses, e.g. 'mainroad_3lane_500m'."""
    n = scenario["network"]
    up = n.get("east_upstream_km") or 0
    return f"{n['type']}_{n['lanes']}lane_{n['segment_m']}m" + (f"_up{up:g}km" if up else "")


def run_dir_name(controller, compliance, seed):
    extra = f"_u{compliance:.2f}" if controller != "uncontrolled" and compliance is not None and compliance < 1 else ""
    return f"{controller}{extra}_s{seed}"


def driver_mix(scenario):
    """The scenario's driver mix as {profile: share}."""
    mix = scenario["drivers"]
    if isinstance(mix, str):
        mix = scenario["driver_mixes"][mix]
    return mix


def chaos_ratio(scenario):
    """Chaos ratio = share of aggressive drivers in the driver mix."""
    return float(driver_mix(scenario).get("aggressive", 0.0))
