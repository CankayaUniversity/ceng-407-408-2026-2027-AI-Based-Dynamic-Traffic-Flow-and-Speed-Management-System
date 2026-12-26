"""Writes the Category 5 scenario files (demand that changes over time).      python src/make_timevarying_scenarios.py

First category on map version 2 (corridor_v2: four lanes per direction all the way, see build_corridor_v2.py).
Demand       "high" = 5,900 veh/h enter the main road and more join at the ramps than leave (end_flow 1.3), so about 7,700 veh/h
             would pass the end: 1,900 per lane, inside the 1,850-2,100 reported for the peak at Söğütözü. If 6,800 or more
             enter at the start, the queue stands before the map and the road itself flows (capacity test, 26 Dec 2026).
A scenario = the "high" demand times a factor that changes during the run ("demand_curve"), main road and ramps alike.
Every scenario has a twin with the SAME number of vehicles but without the change that is studied, so the difference
belongs to the change. All curves are ASSUMPTIONS: no hourly counts of the junctions exist."""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenarios")
LEVELS = {"low": 2100, "medium": 4000, "medium_high": 5000, "high": 5900}
END_FLOW = 1.3
HIGH = LEVELS["high"]
WARM = 900
MIN = 60
f = lambda q: round(q / HIGH, 4)
both = lambda x: {"east": x, "west": x}


def put(code, name, purpose, curve, drivers, minutes, side="high", **kw):
    d = {"code": code, "name": name, "purpose": purpose, "category": 5, "category_name": "Demand that changes over time",
         "corridor": "corridor_v2", "network": {"lanes": 4}, "demand_levels_veh_h": LEVELS,
         "demand": both("high"), "side_demand": both(side), "main_entry_share": both(1.0), "end_flow": both(END_FLOW),
         "demand_curve": curve, "drivers": drivers, "events": [],
         "filtering": {"enabled": True, "below_kmh": 40, "extra_kmh": 15},          # as in Category 4
         "time": {"warmup_s": WARM, "measure_s": minutes * MIN}}
    d.update(kw)
    path = os.path.join(OUT, code + ".json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def mean(points, a, b):
    """Mean of a curve made of straight lines."""
    tot = 0.0
    pts = [[-1e9, points[0][1]]] + points + [[1e9, points[-1][1]]]
    for (t0, k0), (t1, k1) in zip(pts, pts[1:]):
        x, y = max(a, t0), min(b, t1)
        if y > x:
            at = lambda t: k0 + (k1 - k0) * (t - t0) / (t1 - t0)
            tot += (at(x) + at(y)) / 2 * (y - x)
    return round(tot / (b - a), 4)


def family(code, name, purpose, curve, twin, twin_name, twin_curve, drivers, minutes, **kw):
    put(code, name, purpose, curve, drivers, minutes, **kw)
    put(f"{code}_{twin}", f"{code} {twin_name}", f"Twin of {code}: the same number of vehicles {twin_name}.", twin_curve, drivers,
        minutes, **kw)
    put(f"{code}_vsl", f"{code} + segment speed control", purpose, curve, drivers, minutes, controller="rule", **kw)
    put(f"{code}_pred", f"{code} + predictive speed control", purpose, curve, drivers, minutes, controller="predictive", **kw)


flat = lambda k: both([[0, k]])
LOW, PEAK = f(LEVELS["low"]), 1.0

# 5.1 morning: 10 min quiet, one hour of growth, 20 min at the peak
rise = [[WARM + 10 * MIN, LOW], [WARM + 70 * MIN, PEAK]]
family("5.1", "Morning traffic keeps growing", "Can the control act before the jam starts?", both(rise),
       "even", "spread evenly over the time", flat(mean(rise, WARM, WARM + 90 * MIN)), "mixed", 90)

# 5.2 evening: 20 min at the peak, one hour of decline, 10 min quiet
fall = [[WARM + 20 * MIN, PEAK], [WARM + 80 * MIN, LOW]]
family("5.2", "Evening traffic keeps falling", "Do the speed limits go back up in time, or do they stay longer than needed?",
       both(fall), "even", "spread evenly over the time", flat(mean(fall, WARM, WARM + 90 * MIN)), "mixed", 90)

# 5.3 platoons: green for half of every 2 minutes at the lights before the model; the same mean flow
MH = f(LEVELS["medium_high"])
platoon = {"cycle_s": 120, "on_s": 60, "on": 1.7, "shift_s": {"west": 45}}
family("5.3", "Vehicles arrive in platoons", "Do platoons turn into stop-and-go waves, and does control smooth the speed?",
       dict(flat(MH), pulse=platoon, slice_s=15), "even", "arriving evenly", flat(MH), "mixed", 60)

# 5.4 interruption: the main road before the model is closed for 10 min; its vehicles come back within the next 20 min,
# which lifts the demand to the "high" level. "medium", because calm drivers already jam at "medium_high" without any interruption
A, B, C = (WARM + m * MIN for m in (20, 30, 50))
CUT = 0.05
MED = f(LEVELS["medium"])
back = round(1 + (1 - CUT) * (B - A) / (C - B), 4)
gap = [[0, MED], [A, MED], [A, MED * CUT], [B, MED * CUT], [B, MED * back], [C, MED * back], [C, MED]]
gap = [[t, round(k, 4)] for t, k in gap]
family("5.4", "Traffic is cut off for 10 minutes and returns", "Does the control stay steady when the demand jumps?",
       dict(both(gap), side=[[0, MED]]), "steady", "without the interruption", flat(MED), "calm", 75)

# 5.5 one direction full, the other quiet
E, Q = PEAK, f(LEVELS["low"])
family("5.5", "Heavy towards the city, quiet the other way", "Does each direction get the control it needs?",
       {"east": [[0, E]], "west": [[0, Q]]}, "even", "divided equally between the directions", flat(round((E + Q) / 2, 4)), "mixed", 60)

# how high and how fast may the morning rise be? (3 seeds)
for q in (5100, 5500, 5900, 6300):
    for m in (15, 30, 60):
        k = [[WARM + 5 * MIN, LOW], [WARM + (5 + m) * MIN, f(q)]]
        put(f"sweep5/p{q}_r{m}", f"rise to {q} veh/h within {m} min", "How high and how fast may the demand rise?", both(k), "mixed", 5 + m + 25)
