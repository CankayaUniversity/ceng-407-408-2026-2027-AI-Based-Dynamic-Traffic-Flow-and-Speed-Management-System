"""
CATEGORY 2 — writes the accident scenario files: scenarios/2.x_<lanes>.json

Every scenario of the plan is run once per blocked-lane variant (each variant is a separate scenario):
    one-lane crashes 2.1-2.4: _R (right lane), _M (middle lane), _L (left lane)
    two-lane crashes 2.5-2.6: _RM (right + middle closed, left open), _ML (middle + left closed, right open)

Common design (ASSUMPTION, see docs/accident_model.md):
    place     eastbound (Ümitköy -> Söğütözü), km 5.25 = middle of a 500 m segment, mid-corridor;
              westbound has no crash but sees it across the median (rubbernecking only)
    timing    warm-up 10 min, crash at t = 20 min (10 min into the measurement, so "before" is measured too),
              measurement 80 min, then the road drains.
    duration  one lane: 35 min (Atlanta single-lane crashes: mean 39, median 35 min; TxDOT model 34.6 min)
              two lanes (2.5): 45 min (Atlanta two-lane mean 46 min; TxDOT 53.6 min)
              2.6 staged clearance: both lanes 20 min -> one lane reopens (tow truck still on the road) 15 min more
              -> all lanes open at 35 min; recovery is then measured.
    no-accident twins: 2.1_none ... 2.6_none (2.4_none also serves 2.5)
    python3 src/make_accident_scenarios.py      # writes the files, prints their codes
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = "Main road only – accidents and obstructions"
START, KM = 1200, 5.25
# Where the queue reached the map start (2.2 medium demand: 4.5 km, 2.4 high demand: 5.2 km of 5.25 km in seed-1
# tests), the eastbound road is extended 20 km upstream of Ümitköy with the real D200 geometry (OSM). The crash stays
# at the same physical place (km 5.25 after Ümitköy = km 25.30 of the extended road). The longer road needs a longer
# warm-up (30 min instead of 10), every other time keeps its distance to the crash.
EXTENDED = {"2.2", "2.4", "2.5", "2.6"}
EXT_KM, EXT_SHIFT_S = 20.05, 1200
EXT_NET = {"east_upstream_km": 20}
LANE = {"R": 0, "M": 1, "L": 2}
LANE_NAME = {"R": "right", "M": "middle", "L": "left"}
# The sublane model (SL2015) gridlocked at a lane closure in tests: vehicles waiting to leave the blocked lane
# shift sideways, half-block the open lanes and every lane stops (speed 0 for 10+ min). Category 2 therefore uses
# SUMO's standard lane-change model (LC2013). Price: motorcycles cannot ride between lanes in these runs.
SUBLANE_OFF = {"enabled": False, "_about": "OFF in Category 2: SL2015 gridlocks at a lane closure (see make_accident_scenarios.py)"}
# 2.5 has the same demand and drivers as 2.4, so 2.4_none is its twin as well
TWINS = [("2.1", "low", "calm"), ("2.2", "medium", "calm"), ("2.3", "medium", "aggressive"), ("2.4", "high", "mixed"),
         ("2.6", "medium_high", "mixed")]

PLAN = [
    # code, name, demand, drivers, purpose, priority, lane variants, clear_s, reopen
    ("2.1", "One-lane crash, calm traffic", "low", "calm", "Onset of the queue", "P0", ["R", "M", "L"], 3300, None),
    ("2.2", "One-lane crash, medium demand", "medium", "calm", "Effect on lane changing", "P0", ["R", "M", "L"], 3300, None),
    ("2.3", "One-lane crash, aggressive drivers", "medium", "aggressive", "Risky lane changes and hard braking", "P0",
     ["R", "M", "L"], 3300, None),
    ("2.4", "One-lane crash, heavy mixed traffic", "high", "mixed", "Spread of the crash shock wave", "P0",
     ["R", "M", "L"], 3300, None),
    ("2.5", "Major crash blocking two lanes", "high", "mixed", "Severe capacity drop", "P1", ["RM", "ML"], 3900, None),
    ("2.6", "Crash clearance and recovery", "medium_high", "mixed", "Recovery time after staged clearance", "P1",
     ["RM", "ML"], 3300, 2400),
]


def generate():
    names = []
    for code, name, dem, drv, purpose, prio, variants, clear, reopen in PLAN:
        for v in variants:
            lanes = [LANE[c] for c in v]
            ext = code in EXTENDED
            sh = EXT_SHIFT_S if ext else 0
            ev = {"type": "accident", "direction": "east", "km": round(KM + (EXT_KM if ext else 0), 2), "lanes": lanes,
                  "start_s": START + sh, "clear_s": clear + sh,
                  "_about": f"{' + '.join(LANE_NAME[c] for c in v)} lane(s) blocked at km {KM} after Ümitköy, eastbound"}
            if reopen:
                # the lane farther from the shoulder side of the remaining wreck reopens first
                first = [lanes[-1]] if v == "RM" else [lanes[0]]
                ev["reopen"] = [{"t": reopen + sh, "lanes": first}]
                ev["_about"] += f"; lane {first[0]} reopens at {reopen + sh} s, all lanes at {clear + sh} s"
            sc = {"code": f"{code}_{v}", "name": f"{name} ({' + '.join(LANE_NAME[c] for c in v)} lane{'s' if len(v) > 1 else ''})",
                  "base_code": code, "lane_variant": v, "category": 2, "category_name": CAT, "priority": prio,
                  "purpose": purpose, "demand": {"east": dem, "west": dem}, "drivers": drv,
                  "time": {"measure_s": 4800, "warmup_s": 600 + sh}, "teleport_s": 600, "sublane": SUBLANE_OFF,
                  "events": [ev]}
            if ext:
                sc["network"] = EXT_NET
            with open(os.path.join(ROOT, "scenarios", f"{code}_{v}.json"), "w", encoding="utf-8") as f:
                json.dump(sc, f, ensure_ascii=False, indent=2)
            names.append(f"{code}_{v}")
    # no-accident twins: same demand, drivers, duration and seeds -> the accident's own cost (common random numbers)
    for code, dem, drv in TWINS:
        sc = {"code": f"{code}_none", "name": f"No-accident twin of {code} (same demand and drivers)", "base_code": code,
              "lane_variant": "none", "category": 2, "category_name": CAT, "priority": "-",
              "purpose": "Reference without accident for the same seeds", "demand": {"east": dem, "west": dem},
              "drivers": drv, "time": {"measure_s": 4800, "warmup_s": 600 + (EXT_SHIFT_S if code in EXTENDED else 0)},
              "teleport_s": 600, "sublane": SUBLANE_OFF, "events": []}
        if code in EXTENDED:
            sc["network"] = EXT_NET
        with open(os.path.join(ROOT, "scenarios", f"{code}_none.json"), "w", encoding="utf-8") as f:
            json.dump(sc, f, ensure_ascii=False, indent=2)
        names.append(f"{code}_none")
    return names


if __name__ == "__main__":
    print(" ".join(generate()))
