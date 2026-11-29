"""Configuration, path resolution, English metadata, and visual constants."""

from __future__ import annotations

from pathlib import Path
from typing import Any

# Paths resolved strictly relative to this package's repository location (never CWD).
PACKAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PACKAGE_DIR.parent
SUMO_PROJECT_DIR = REPO_ROOT / "sumo-eskisehir-road"
NETWORK_DIR = SUMO_PROJECT_DIR / "sumo" / "network"
SCENARIOS_DIR = SUMO_PROJECT_DIR / "scenarios"

# Candidate output roots inside sumo-eskisehir-road/ (read-only inputs).
OUTPUT_ROOT_CANDIDATES = (
    SUMO_PROJECT_DIR / "SUMO_outputs_full" / "outputs",
    SUMO_PROJECT_DIR / "outputs",
)

DEFAULT_NET_FILE = NETWORK_DIR / "mainroad_3lane_500m.net.xml"
DEFAULT_SEGMENTS_FILE = NETWORK_DIR / "mainroad_3lane_500m.segments.json"

# Website branding tokens (matching src/index.css)
BRAND_COLORS = {
    "canvas": "#f8fafc",
    "surface": "#ffffff",
    "line": "#e2e8f0",
    "ink": "#0f172a",
    "muted": "#475569",
    "subtle": "#64748b",
    "panel": "#0b1220",
    "panel_raised": "#111a2c",
    "brand": "#0072b2",
    "brand_strong": "#005a8c",
    "brand_soft": "#e6f1f8",
    "flow_free": "#0072b2",
    "flow_unstable": "#e69f00",
    "flow_congested": "#cc3311",
    "no_observation": "#94a3b8",
}

NO_OBSERVATION_RGBA = [148, 163, 184, 195]

CARTO_MAP_STYLES = {
    "Light": "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
    "Dark": "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
}

# Direction normalization (Turkish internal IDs -> clear English labels preserving proper names)
DIRECTION_LABELS = {
    "dogu": "Eastbound (Ümitköy → Söğütözü)",
    "bati": "Westbound (Söğütözü → Ümitköy)",
}

DIRECTION_SHORT = {
    "dogu": "Eastbound",
    "bati": "Westbound",
}

# Legacy Turkish scenario codes inside older run_summary.json -> canonical scenario codes
LEGACY_SCENARIO_MAP = {
    "deney/d000_orta_yuksek": "sweep/c000_medium_high",
    "deney/d000_yuksek": "sweep/c000_high",
    "deney/d020_orta_yuksek": "sweep/c020_medium_high",
    "deney/d020_yuksek": "sweep/c020_high",
    "deney/d040_orta_yuksek": "sweep/c040_medium_high",
    "deney/d040_yuksek": "sweep/c040_high",
    "deney/d060_orta_yuksek": "sweep/c060_medium_high",
    "deney/d060_yuksek": "sweep/c060_high",
    "deney/d080_orta_yuksek": "sweep/c080_medium_high",
    "deney/d080_yuksek": "sweep/c080_high",
    "deney/d100_orta_yuksek": "sweep/c100_medium_high",
    "deney/d100_yuksek": "sweep/c100_high",
}

CONTROLLER_LABELS = {
    "kontrolsuz": "Uncontrolled (fixed 82 km/h)",
    "uncontrolled": "Uncontrolled (fixed 82 km/h)",
    "kural": "Rule-based VSL",
    "rule": "Rule-based VSL",
}

# English scenario titles & descriptions matching sumo-eskisehir-road/README.md
SCENARIO_ENGLISH_META: dict[str, dict[str, Any]] = {
    "1.1": {
        "title": "1.1 — Calm, rule-following drivers",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "1,800 veh/h/dir (Low)",
        "drivers_label": "Calm (100%)",
        "event_label": "None",
    },
    "1.2": {
        "title": "1.2 — Aggressive drivers, frequent lane changes",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "1,800 veh/h/dir (Low)",
        "drivers_label": "Aggressive (100%)",
        "event_label": "None",
    },
    "1.3": {
        "title": "1.3 — Normal daily traffic",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "3,600 veh/h/dir (Medium)",
        "drivers_label": "Calm (100%)",
        "event_label": "None",
    },
    "1.4": {
        "title": "1.4 — Normal traffic, mixed drivers",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "3,600 veh/h/dir (Medium)",
        "drivers_label": "Mixed (30% calm · 50% normal · 20% aggressive)",
        "event_label": "None",
    },
    "1.5": {
        "title": "1.5 — Heavy main-road traffic",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "5,100 veh/h/dir (High)",
        "drivers_label": "Calm (100%)",
        "event_label": "None",
    },
    "1.6": {
        "title": "1.6 — Heavy traffic, aggressive drivers",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "5,100 veh/h/dir (High)",
        "drivers_label": "Aggressive (100%)",
        "event_label": "None",
    },
    "1.7": {
        "title": "1.7 — Sudden braking and traffic waves",
        "group": "Core Scenarios (1.1–1.7)",
        "demand_label": "4,400 veh/h/dir (Medium-high)",
        "drivers_label": "Mixed (30% calm · 50% normal · 20% aggressive)",
        "event_label": "Sudden braking (mid-corridor)",
    },
}

DEMAND_LEVEL_LABELS = {
    "dusuk": ("Low", 1800),
    "orta": ("Medium", 3600),
    "orta_yuksek": ("Medium-high", 4400),
    "yuksek": ("High", 5100),
}

VEHICLE_CLASS_LABELS = {
    "otomobil": "Car",
    "motosiklet": "Motorcycle",
    "otobus": "Bus",
    "kamyon": "Truck",
    "tir": "Semi-trailer",
}

VEHICLE_CLASS_COLORS = {
    "Car": [0, 114, 178, 225],
    "Motorcycle": [230, 159, 0, 235],
    "Bus": [0, 158, 115, 235],
    "Truck": [213, 94, 0, 235],
    "Semi-trailer": [204, 121, 167, 235],
    "Other": [100, 116, 139, 220],
}

WAVE_TYPE_LABELS = {
    "sabit": "Stationary congestion",
    "geri_yayilan": "Backward-propagating wave",
    "buyuyen_kuyruk": "Growing queue",
}

EVENT_TYPE_LABELS = {
    "ani_fren": "Sudden braking",
    "hiz_dususu_basladi": "Adjacent speed drop started",
    "hiz_dususu_bitti": "Adjacent speed drop ended",
}

# Available road-segment metrics and display metadata
HEATMAP_METRICS: dict[str, dict[str, Any]] = {
    "mean_speed_kmh": {
        "label": "Mean speed",
        "unit": "km/h",
        "higher_is_worse": False,
        "vmin": 15.0,
        "vmax": 90.0,
        "fmt": "{:.1f} km/h",
        "supports_cells": True,
        "description": "Vehicle-time weighted mean speed on the road segment during the 10 s interval.",
    },
    "flow_veh_h": {
        "label": "Flow",
        "unit": "veh/h",
        "higher_is_worse": False,
        "vmin": 0.0,
        "vmax": 6000.0,
        "fmt": "{:.0f} veh/h",
        "supports_cells": False,
        "description": "Traffic flow rate exiting the segment (left + arrived) scaled to vehicles per hour.",
    },
    "density_veh_km_lane": {
        "label": "Lane density",
        "unit": "veh/km/lane",
        "higher_is_worse": True,
        "vmin": 0.0,
        "vmax": 45.0,
        "fmt": "{:.1f} veh/km/lane",
        "supports_cells": True,
        "description": "Average vehicles per kilometer per lane during the 10 s interval.",
    },
    "occupancy_pct": {
        "label": "Occupancy",
        "unit": "%",
        "higher_is_worse": True,
        "vmin": 0.0,
        "vmax": 35.0,
        "fmt": "{:.1f}%",
        "supports_cells": False,
        "description": "Percentage of road length occupied by vehicles during the 10 s interval.",
    },
    "time_loss_s": {
        "label": "Time loss",
        "unit": "s",
        "higher_is_worse": True,
        "vmin": 0.0,
        "vmax": 120.0,
        "fmt": "{:.1f} s",
        "supports_cells": False,
        "description": "Total time lost due to driving below desired speed across vehicles in the interval (from edgedata.xml).",
    },
    "waiting_time_s": {
        "label": "Waiting time",
        "unit": "s",
        "higher_is_worse": True,
        "vmin": 0.0,
        "vmax": 5.0,
        "fmt": "{:.2f} s",
        "supports_cells": False,
        "description": "Total time vehicles spent stopped (< 0.1 m/s) in the interval (from edgedata.xml).",
    },
}

DEFAULT_RUN_PREFERRED = "1.7/uncontrolled_s4"


def normalize_scenario_code(raw_code: str, fallback_rel_dir: str = "") -> str:
    """Return canonical English scenario code (e.g., '1.7' or 'sweep/c020_high')."""
    if raw_code in LEGACY_SCENARIO_MAP:
        return LEGACY_SCENARIO_MAP[raw_code]
    if raw_code and raw_code.startswith("deney/"):
        # Fallback if a new sweep code uses legacy prefix
        if fallback_rel_dir:
            return fallback_rel_dir
    return raw_code or fallback_rel_dir


def scenario_display_meta(scenario_code: str, manifest_scenario: dict[str, Any] | None = None) -> dict[str, str]:
    """Build consistent English labels for both Core (1.1-1.7) and Chaos Sweep scenarios."""
    if scenario_code in SCENARIO_ENGLISH_META:
        return dict(SCENARIO_ENGLISH_META[scenario_code])

    if scenario_code.startswith("sweep/"):
        slug = scenario_code.split("/", 1)[1]
        parts = slug.split("_", 1)
        chaos_str = parts[0]
        demand_slug = parts[1] if len(parts) > 1 else ""
        try:
            chaos_val = int(chaos_str.lstrip("c")) / 100.0
        except ValueError:
            chaos_val = 0.0
        demand_map = {
            "medium_high": "4,400 veh/h/dir (Medium-high)",
            "high": "5,100 veh/h/dir (High)",
        }
        demand_label = demand_map.get(demand_slug, demand_slug.replace("_", " ").title())
        return {
            "title": f"Sweep — Chaos {chaos_val:.1f}, {demand_slug.replace('_', '-')} demand",
            "group": "Driver Chaos Sweep (0.0–1.0)",
            "demand_label": demand_label,
            "drivers_label": f"Chaos ratio {chaos_val:.1f} ({int(round(chaos_val * 100))}% aggressive)",
            "event_label": "Sudden braking (mid-corridor)",
        }

    # Generic fallback from manifest JSON if a brand-new scenario is added later
    demand_label = "Unknown"
    if manifest_scenario and isinstance(manifest_scenario.get("talep"), dict):
        d_east = manifest_scenario["talep"].get("dogu", "")
        if d_east in DEMAND_LEVEL_LABELS:
            lbl, vph = DEMAND_LEVEL_LABELS[d_east]
            demand_label = f"{vph:,} veh/h/dir ({lbl})"
    return {
        "title": f"Scenario {scenario_code}",
        "group": "Recorded Scenarios",
        "demand_label": demand_label,
        "drivers_label": str((manifest_scenario or {}).get("suruculer", "Recorded mix")),
        "event_label": "Sudden braking" if (manifest_scenario or {}).get("olaylar") else "None",
    }
