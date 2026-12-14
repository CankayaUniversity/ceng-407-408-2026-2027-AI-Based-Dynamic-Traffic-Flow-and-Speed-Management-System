"""
Demand (vehicle generation): the scenario's vehicle mix (LAYER 2) × driver mix (LAYER 3) × demand level
-> SUMO route file (vType distribution + routes + flows).

demand[direction] in a scenario can be:
    "medium"                                     level name (defaults.json -> demand_levels_veh_h)
    3600                                         vehicles per hour
    [{"begin": 0, "end": 1200, "demand": "low"}, ...]   time-varying demand (Category 5)
"""
from xml.sax.saxutils import quoteattr

import common
import drivers
import vehicles


def _level(scenario, value):
    if isinstance(value, (int, float)):
        return float(value)
    return float(scenario["demand_levels_veh_h"][value])


def _slices(scenario, direction):
    """[(begin_s, end_s, veh_per_h), ...]"""
    t = scenario["time"]
    end = t["warmup_s"] + t["measure_s"]
    d = scenario["demand"][direction]
    if isinstance(d, list):
        return [(x["begin"], x["end"], _level(scenario, x["demand"])) for x in d]
    return [(0, end, _level(scenario, d))]


def _param_xml(params):
    return "".join(f'<param key="{k}" value="{v}"/>' for k, v in params.items())


def professional_mix(mix):
    """Professional drivers (taxi, dolmuş, shuttle, courier): aggressive share = min(1, 2 × chaos ratio);
    the other profiles shrink proportionally. Chaos 0 stays unchanged."""
    agg = float(mix.get("aggressive", 0.0))
    if agg <= 0:
        return dict(mix)
    new_agg = min(1.0, 2 * agg)
    rest = 1 - agg
    out = {p: (v * (1 - new_agg) / rest if rest > 0 else 0.0) for p, v in mix.items() if p != "aggressive"}
    out["aggressive"] = new_agg
    return out


def type_mix(scenario):
    """[(vtype_id, probability, {attributes}, {params}, {incident behaviour}), ...]

    Profile-driven classes (car, taxi, van, ...): class × profile × (attentive / distracted).
    Heavy vehicles: class × (rule-following / reckless); reckless share = chaos ratio."""
    mix = common.driver_mix(scenario)
    chaos = common.chaos_ratio(scenario)
    sublane = bool(scenario.get("sublane", {}).get("enabled"))
    # optional: weaker sublane manoeuvring for classes that keep to the lane centre (not motorcycles)
    lc_sublane_other = scenario.get("sublane", {}).get("lcSublane_non_motorcycle") if sublane else None
    distraction = scenario.get("distraction", {}).get("enabled", True)
    cf = scenario.get("car_following_model", "Krauss")
    types = []
    for cls, p_cls in scenario["vehicle_mix"].items():
        if p_cls <= 0:
            continue
        phys = vehicles.physical(cls, sublane)
        if lc_sublane_other is not None and "lateral" not in vehicles.CLASSES[cls]:
            phys["lcSublane"] = lc_sublane_other
        info = vehicles.CLASSES[cls]
        if info["driver_profile"]:
            cls_mix = professional_mix(mix) if info.get("professional") else mix
            for profile, p_prof in cls_mix.items():
                if p_prof <= 0:
                    continue
                d = dict(phys)
                d.update(drivers.behaviour(profile, info["accel"], info["decel"], cf))
                pd = drivers.PROFILES[profile]["distracted_share"] if distraction else 0.0
                types.append((f"{cls}_{profile}", p_cls * p_prof * (1 - pd), d, {},
                               drivers.incident_behaviour(profile)))
                if pd > 0:
                    types.append((f"{cls}_{profile}_distracted", p_cls * p_prof * pd, dict(d),
                                  dict(drivers.DISTRACTED_PARAMS), drivers.incident_behaviour(profile, distracted=True)))
        else:
            d = dict(phys)
            d.update(info.get("behaviour", {}))
            d["color"] = info["color"]
            if cf != "Krauss":
                d["carFollowModel"] = cf
            subs = [(cls, 1.0, d, "normal")]
            if cls in vehicles.HEAVY and chaos > 0:
                dd = dict(d)
                dd.update(vehicles.HEAVY_RECKLESS)
                subs = [(cls, 1 - chaos, d, "normal"), (f"{cls}_reckless", chaos, dd, "reckless")]
            pd = vehicles.HEAVY_DISTRACTED_SHARE if distraction and cls in vehicles.HEAVY else 0.0
            for vid, p_sub, ds, kind in subs:
                if p_sub <= 0:
                    continue
                heavy_kind = kind if cls in vehicles.HEAVY else "normal"
                types.append((vid, p_cls * p_sub * (1 - pd), ds, {}, drivers.incident_behaviour(heavy=heavy_kind)))
                if pd > 0:
                    types.append((f"{vid}_distracted", p_cls * p_sub * pd, dict(ds), dict(drivers.DISTRACTED_PARAMS),
                                  drivers.incident_behaviour(heavy=heavy_kind, distracted=True)))
    return types


def write(path, scenario, segments):
    """Writes the route file. Returns {vtype_id: incident behaviour} for the event layer."""
    routes = {}
    for s in segments:
        routes.setdefault(s["direction"], []).append(s["segment_id"])

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             f'<!-- generated by demand.py: scenario {scenario["code"]} - {scenario["name"]} -->',
             "<routes>",
             '    <vTypeDistribution id="mix">']
    incident = {}
    for vid, p, d, prm, inc in type_mix(scenario):
        attr = " ".join(f"{k}={quoteattr(str(v))}" for k, v in d.items())
        if prm:
            lines.append(f'        <vType id="{vid}" probability="{p:.5f}" {attr}>{_param_xml(prm)}</vType>')
        else:
            lines.append(f'        <vType id="{vid}" probability="{p:.5f}" {attr}/>')
        incident[vid] = dict(inc, probability=round(p, 5))
    lines.append("    </vTypeDistribution>")
    for direction, edges in routes.items():
        lines.append(f'    <route id="{direction}" edges="{" ".join(edges)}"/>')

    flows = []
    for direction in routes:
        for i, (begin, end, q) in enumerate(_slices(scenario, direction)):
            if q > 0:
                flows.append((begin, f"{direction}_{i}", direction, end, q))
    for begin, fid, direction, end, q in sorted(flows):   # SUMO wants flows sorted by begin time
        lines.append(f'    <flow id="{fid}" type="mix" route="{direction}" begin="{begin}" end="{end}" '
                     f'vehsPerHour="{q:.0f}" departLane="best" departSpeed="max"/>')
    lines += ["</routes>", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return incident
