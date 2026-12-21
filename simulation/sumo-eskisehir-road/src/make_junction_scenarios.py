"""Writes the Category 3 scenario files (junctions and side roads) and the demand sweep.
    python3 src/make_junction_scenarios.py"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "scenarios")
both = lambda x: {"east": x, "west": x}
BILKENT_EAST, ODTU_WEST = "28212297#2", "279827414"          # 2-lane ramps used for the sudden wave
ODTU_EXIT_E, BILKENT_EXIT_W = "911620275#0", "28212300"      # 2-lane exits whose road jams in 3.5


def put(code, name, main, side, drivers, **kw):
    d = {"code": code, "name": name, "category": 3, "category_name": "Junctions: main road and side roads",
         "demand": both(main), "side_demand": both(side), "drivers": drivers, "events": []}
    d.update(kw)
    path = os.path.join(OUT, code + ".json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


put("3.1", "Main road and side roads, calm traffic", "low", "low", "calm")
put("3.2", "Main road and side roads, normal traffic", "medium", "medium", "mixed")
put("3.3", "Heavy inflow from the side roads", "medium_high", "very_high", "mixed")
put("3.4", "Peak traffic, aggressive drivers", "high", "high", "aggressive")
jam = [{"edge": e, "begin": 1500, "end": 2700, "speed_kmh": 5} for e in (ODTU_EXIT_E, BILKENT_EXIT_W)]
put("3.5", "Exit roads jam and the queue reaches the main road", "high", "high", "mixed", exit_blocks=jam)
wave = [{"ramp": r, "begin": 1500, "end": 2100, "extra_veh_h": 1200} for r in (BILKENT_EAST, ODTU_WEST)]
put("3.6", "Sudden wave of vehicles from a side road", "medium", "medium", "mixed", side_waves=wave)

# twins: what the main road does WITHOUT the thing that is studied
put("3.1_main", "3.1 without side-road traffic", "low", "none", "calm")
put("3.2_main", "3.2 without side-road traffic", "medium", "none", "mixed")
put("3.3_main", "3.3 without side-road traffic", "medium_high", "none", "mixed")
put("3.4_main", "3.4 without side-road traffic", "high", "none", "aggressive")
put("3.5_open", "Peak hour with open exits (twin of 3.5)", "high", "high", "mixed")
# the twin of 3.6 is 3.2: same demand and drivers, no wave

# solution (segment speed control), tested on heavy side inflow (3.3) and on the peak hour (3.5_open)
for base, name, main, side in (("3.3", "Heavy side inflow", "medium_high", "very_high"),
                               ("3.5_open", "Peak hour", "high", "high")):
    put(base + "_vsl", name + " + segment speed control", main, side, "mixed", controller="rule")

# when does it jam? main-road volume x side-road volume
for q in (2400, 3000, 3600, 4200, 4800, 5400):
    for s in ("low", "medium", "high", "very_high"):
        put(f"sweep3/q{q}_{s}", f"main {q} veh/h, side roads {s}", q, s, "mixed", time={"measure_s": 2700})

# a working day, 06:00-22:00. Shape: ASSUMPTION built from published peak hours (07:30-09:30 towards the centre,
# 17:30-19:30 outwards); 1.0 = the peak-hour demand of 3.5_open. Simulation second 0 = 06:00.
EAST = {6: .25, 6.5: .45, 7: .75, 7.5: .95, 8: 1.0, 8.5: 1.0, 9: .9, 9.5: .75, 10: .62, 11: .58, 12: .6, 13: .6, 14: .6,
        15: .62, 16: .66, 17: .72, 17.5: .78, 18: .78, 18.5: .74, 19: .66, 19.5: .55, 20: .42, 21: .32}
WEST = {6: .15, 6.5: .25, 7: .45, 7.5: .65, 8: .72, 8.5: .70, 9: .62, 9.5: .55, 10: .52, 11: .55, 12: .6, 13: .62, 14: .62,
        15: .66, 16: .75, 17: .9, 17.5: 1.0, 18: 1.0, 18.5: 1.0, 19: .9, 19.5: .72, 20: .55, 21: .42}
# off-peak hours lowered 12% so that the daily total stays inside ABB's count (37,300-48,670 vehicles/day, Dec 2025)
EAST, WEST = ({h: v if v >= .9 else round(v * .88, 3) for h, v in x.items()} for x in (EAST, WEST))
hours = sorted(EAST)
prof = [{"begin": int((h - 6) * 3600), "end": int((n - 6) * 3600), "east": EAST[h], "west": WEST[h]}
        for h, n in zip(hours, hours[1:] + [22])]
put("3.7_day", "A working day, 06:00-22:00", "high", "high", "mixed", profile=prof,
    time={"warmup_s": 900, "measure_s": 56700},
    _profile="vehicles per day and direction (main road): east %d, west %d" % tuple(
        sum((p["end"] - p["begin"]) / 3600 * p[d] * 5100 for p in prof) for d in ("east", "west")))
print("written;", json.load(open(os.path.join(OUT, "3.7_day.json")))["_profile"])
