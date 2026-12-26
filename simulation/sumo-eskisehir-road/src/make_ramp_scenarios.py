"""Writes the Category 4 scenario files (ramps, weaving, lane drop).      python3 src/make_ramp_scenarios.py
One studied ramp per direction; the other side roads are off or low, so the effect belongs to the studied ramp."""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenarios")
both = lambda x: {"east": x, "west": x}
ON_E, ON_W = "28212297#2", "279827414"                    # 2-lane on-ramps: Bilkent km 4.8 (east), ODTU km 2.7 (west)
OFF_E, OFF_W = "911620275#0", "28212300"                  # 2-lane exits: ODTU km 6.2 (east), Bilkent km 4.0 (west)
WEAVE_E = ("222382869", "208699536")                      # cloverleaf loops: join km 4.50, exit km 4.60 (107 m)
WEAVE_W = ("4617601", "234927859")                        # join km 2.52, exit km 2.61 (92 m)


def put(code, name, main, side, drivers, **kw):
    d = {"code": code, "name": name, "category": 4, "category_name": "Ramps: merging, leaving, weaving, lane drop",
         "demand": both(main), "side_demand": both(side), "drivers": drivers, "events": [],
         # off in corridor_defaults.json (Category 3 was simulated without it), on in every Category 4 scenario
         "filtering": {"enabled": True, "below_kmh": 40, "extra_kmh": 15}}
    d.update(kw)
    path = os.path.join(OUT, code + ".json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# the map feeds both ramps from ONE lane of the road behind them: about 1,700 veh/h is the most that can arrive
on = lambda q: {ON_E: q, ON_W: q}
put("4.1", "A few vehicles from the on-ramp", "low", "none", "calm", ramp_q=on(240))
put("4.1_none", "4.1 without the ramp", "low", "none", "calm")
put("4.2", "Busy on-ramp in the peak", "high", "none", "mixed", ramp_q=on(1500))
put("4.2_none", "4.2 without the ramp", "high", "none", "mixed")
put("4.2_vsl", "4.2 + segment speed control", "high", "none", "mixed", ramp_q=on(1500), controller="rule")
jam = [{"edge": e, "begin": 1500, "end": 2700, "speed_kmh": 5} for e in (OFF_E, OFF_W)]
busy = {OFF_E: 2.0, OFF_W: 2.0}
put("4.3", "Queue on the off-ramp reaches the main road", "high", "low", "mixed", exit_blocks=jam, exit_factor=busy)
put("4.3_open", "4.3 with an open off-ramp", "high", "low", "mixed", exit_factor=busy)
put("4.3_vsl", "4.3 + segment speed control", "high", "low", "mixed", exit_blocks=jam, exit_factor=busy, controller="rule")
weave = {"ramp_q": {WEAVE_E[0]: 900, WEAVE_W[0]: 1400}, "exit_factor": {WEAVE_E[1]: 3.0, WEAVE_W[1]: 3.0}}
put("4.4", "Weaving: join and leave within 100 m, aggressive", "medium_high", "none", "aggressive", **weave)
put("4.4_none", "4.4 without joining and leaving traffic", "medium_high", "none", "aggressive")
put("4.4_mixed", "4.4 with mixed drivers", "medium_high", "none", "mixed", **weave)
put("4.4_vsl", "4.4 + segment speed control", "medium_high", "none", "aggressive", controller="rule", **weave)
put("4.5", "Three lanes become two", "high", "low", "mixed", corridor="corridor_drop")
put("4.5_open", "4.5 with three lanes", "high", "low", "mixed")
put("4.5_vsl", "4.5 + segment speed control", "high", "low", "mixed", corridor="corridor_drop", controller="rule")
wave = [{"ramp": r, "begin": 1500, "end": 2100, "extra_veh_h": 1100} for r in (ON_E, ON_W)]
for s, n, kw in (("", "Sudden wave from the on-ramp", {"side_waves": wave}), ("_none", "4.6 without the wave", {}),
                 ("_vsl", "4.6 + segment speed control", {"side_waves": wave, "controller": "rule"}),
                 ("_pred", "4.6 + predictive speed control", {"side_waves": wave, "controller": "predictive"})):
    put("4.6" + s, n, "medium_high", "low", "mixed", ramp_q=on(400), **kw)

# at which volume does one on-ramp break the main road down?
for q in (3600, 4200, 4800, 5400):
    for r in (600, 900, 1200, 1500):
        put(f"sweep4/q{q}_r{r}", f"main {q} veh/h, on-ramp {r} veh/h", q, "none", "mixed", ramp_q=on(r),
            time={"measure_s": 2700})
