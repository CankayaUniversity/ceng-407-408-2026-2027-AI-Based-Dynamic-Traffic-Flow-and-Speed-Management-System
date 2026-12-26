"""
LAYER 3 — DRIVER SYSTEM

Driver profiles: car-following (Krauss by default) and lane-changing (LC2013, or SL2015 with the sublane model)
parameters, plus two incident behaviours added in v2 (rubbernecking and merge timing at a lane closure).
A profile is independent of the vehicle's physics (vehicles.py): a car and a motorcycle can both be
"aggressive". Buses/trucks/semi-trailers drive with their own fixed behaviour; their "reckless" share is
vehicles.HEAVY_RECKLESS.

CHAOS RATIO (our counterpart of KGM's "chaos" metric)
    Share of rule-breaking / impatient drivers (0-1) = the "aggressive" share of the scenario's driver mix.
    For heavy vehicles the same share becomes "reckless heavy vehicle that occupies the left lanes".
    1.1/1.3/1.5 = 0 · 1.4/1.7 (mixed) = 0.2 · 1.2/1.6 = 1.0
    Measured counterparts (analysis/metrics.py -> run_summary.json, "chaos_*" fields): share above limit + 10%,
    share of headways < 1 s, left-lane share, heavy vehicles in the left lane, share of passing on the right.

Turkish behaviours in the profiles and their basis (Turkish data; numbers cannot be mapped one-to-one to
parameters, they set direction and size — ASSUMPTION):
  1. Exploiting the speed tolerance — KTK art. 51: no fine up to 10% over the limit, so most drivers drive at
     "limit + 10%": normal speedFactor 1.08 (just under the fine), aggressive 1.20.
     EGM 2023: ~37% of driver faults in injury crashes are "speed not adapted to conditions".
  2. Abrupt lane changes ("makas") — EGM 2023 first 5 months: 8,817 injury crashes with fault "wrong lane
     change". Aggressive: diving into small gaps (lcAssertive 3), not yielding (lcCooperative 0.2), fast lateral
     moves (maxSpeedLat 2.0 m/s; calm 1.0), passing on the right (lcOvertakeRight 1, lcSpeedGainRight 1).
  3. Left-lane hogging — KTK art. 46: the left lane is for overtaking. Aggressive lcKeepRight 0.
  4. Tailgating — aggressive tau 0.6 s (in Krauss tau >= reaction time, which is 0.5 s).
  5. Phone distraction — EGM special inspections: 6.9% (2019) to 15.5% (2020) of checked drivers were using a
     phone while driving. Per-profile distracted share (calm 5%, normal 10%, aggressive 20%). A distracted
     driver gets SUMO's driverstate device: misjudges gap/speed to the leader, reacts late.
  6. Motorcycles filtering between lanes — vehicles.py (sublane model, motorcycles and couriers only).
  7. Heavy vehicles in the left lane — vehicles.HEAVY_RECKLESS.
  8. (v2) Rubbernecking — slowing down to look at a crash, in BOTH directions. Nobody is a perfect driver: every
     profile has a share, the aggressive/curious ones the largest. Knoop, Hoogendoorn & van Zuylen (2008, TRR
     2071, helicopter trajectories of two crashes): rubbernecking halved the capacity of the OPPOSITE carriageway
     although no lane was blocked there; left-lane (median-side) drivers slowed down the most; trucks and cars
     reacted differently. A phone-distracted driver who rubbernecks films the crash: looks longer, slows more.
     rubberneck_share = probability that a driver of this profile looks when passing the scene.
  9. (v2) Merge timing at a lane closure — a calm driver leaves the blocked lane as soon as the hazard lights are
     seen; an aggressive one drives up to the obstacle and dives into the next lane at the last moment
     (Turkish "son anda dalma"). merge_warning_m = distance before the obstacle at which the driver starts to
     change out of the blocked lane.

Parameter meanings:
    sigma            driver imperfection / speed fluctuation (0-1)
    tau              time headway to the leader (s); small = close following
    minGap           standstill gap (m)
    speedFactor      desired speed relative to the limit (1.20 = 20% over); speedDev = spread between drivers
    accel_mult/decel_mult  multiplier on the vehicle's acceleration / normal braking
    lcSpeedGain      wish to change lane to gain speed (large = changes all the time)
    lcSpeedGainRight wish to gain speed by moving right (frequency of passing on the right)
    lcKeepRight      wish to return to the right lane (0 = stays left)
    lcAssertive      courage to accept small gaps
    lcCooperative    willingness to make room for others (1 = very cooperative)
    lcImpatience     growing impatience while blocked
    lcOvertakeRight  passing on the right (0 = obeys the rule)
    maxSpeedLat      lateral speed (m/s); only with the sublane model (how abrupt a lane change is)
    actionStepLength REACTION TIME (s). Real reaction ~0.7-1.5 s; this is what amplifies phantom jams.
    distracted_share share of drivers in this profile who are distracted by a phone
    rubberneck_share share who slow down to look at a crash (v2)
    merge_warning_m  distance before a blocked lane at which the driver merges out (v2)
"""

PROFILES = {
    "calm": dict(
        color="0.85,0.85,0.9", actionStepLength=1.0, sigma=0.2, tau=1.2, minGap=2.5, accel_mult=1.0, decel_mult=1.0,
        speedFactor=1.0, speedDev=0.05,
        lcSpeedGain=1.0, lcSpeedGainRight=0.1, lcKeepRight=1.0, lcAssertive=1.0, lcCooperative=1.0,
        lcImpatience=0.0, lcOvertakeRight=0.0, maxSpeedLat=1.0, distracted_share=0.05,
        rubberneck_share=0.15, merge_warning_m=300,
    ),
    "normal": dict(
        color="0.35,0.6,1", actionStepLength=1.0, sigma=0.4, tau=1.0, minGap=2.0, accel_mult=1.1, decel_mult=1.1,
        speedFactor=1.08, speedDev=0.06,
        lcSpeedGain=2.0, lcSpeedGainRight=0.3, lcKeepRight=0.5, lcAssertive=1.5, lcCooperative=0.7,
        lcImpatience=0.3, lcOvertakeRight=0.2, maxSpeedLat=1.3, distracted_share=0.10,
        rubberneck_share=0.30, merge_warning_m=150,
    ),
    "aggressive": dict(
        color="1,0.3,1", actionStepLength=0.5, sigma=0.7, tau=0.6, minGap=1.5, accel_mult=1.23, decel_mult=1.33,
        speedFactor=1.20, speedDev=0.10,
        lcSpeedGain=8.0, lcSpeedGainRight=1.0, lcKeepRight=0.0, lcAssertive=3.0, lcCooperative=0.2,
        lcImpatience=1.0, lcOvertakeRight=1.0, maxSpeedLat=2.0, distracted_share=0.20,
        rubberneck_share=0.50, merge_warning_m=40,
    ),
    # ready for 6.3 rain-like driving (Category 6)
    "cautious": dict(
        color="0.5,0.8,0.8", actionStepLength=1.0, sigma=0.3, tau=1.8, minGap=3.5, accel_mult=0.8, decel_mult=0.8,
        speedFactor=0.85, speedDev=0.05,
        lcSpeedGain=0.5, lcSpeedGainRight=0.1, lcKeepRight=1.5, lcAssertive=0.8, lcCooperative=1.0,
        lcImpatience=0.0, lcOvertakeRight=0.0, maxSpeedLat=0.8, distracted_share=0.05,
        rubberneck_share=0.20, merge_warning_m=400,
    ),
}

# heavy-vehicle drivers (fixed behaviour) — incident behaviours. ASSUMPTION: high cab, sees the scene; the
# rule-following one merges early, the reckless one late.
HEAVY_INCIDENT = {"normal": dict(rubberneck_share=0.20, merge_warning_m=250),
                  "reckless": dict(rubberneck_share=0.40, merge_warning_m=80)}

# A distracted (phone) driver who rubbernecks is filming: probability, slow-down and duration are larger.
FILMING = dict(share_mult=1.5, share_cap=0.9, extra_slowdown=0.10, duration_mult=2.0)

BEHAVIOUR_FIELDS = ("actionStepLength", "sigma", "tau", "minGap", "speedFactor", "speedDev", "lcSpeedGain",
                    "lcSpeedGainRight", "lcKeepRight", "lcAssertive", "lcCooperative", "lcImpatience",
                    "lcOvertakeRight", "maxSpeedLat")

# Perception errors of a distracted driver: SUMO driverstate device parameters.
# initialAwareness 1 = full attention; lower values increase the perception error. ASSUMPTION.
DISTRACTED_PARAMS = {
    "has.driverstate.device": "true",
    "device.driverstate.initialAwareness": "0.5",
    "device.driverstate.minAwareness": "0.1",
    "device.driverstate.errorTimeScaleCoefficient": "100",
    "device.driverstate.errorNoiseIntensityCoefficient": "0.2",
    "device.driverstate.speedDifferenceErrorCoefficient": "0.15",
    "device.driverstate.headwayErrorCoefficient": "0.75",
}


def behaviour(profile, accel, decel, car_following="Krauss"):
    """vType behaviour attributes of a profile; acceleration/braking are multiplied with the vehicle's values.
    car_following: "Krauss" (SUMO default) | "IDM" | "EIDM" (IDM with reaction delay and perception errors).
    EIDM uses its own reaction-time model; actionStepLength is not written."""
    p = PROFILES[profile]
    d = {k: p[k] for k in BEHAVIOUR_FIELDS}
    d["carFollowModel"] = car_following
    if car_following == "EIDM":
        d.pop("actionStepLength")
    d["accel"] = round(accel * p["accel_mult"], 2)
    d["decel"] = round(decel * p["decel_mult"], 2)
    d["color"] = p["color"]
    return d


def incident_behaviour(profile=None, heavy=None, distracted=False):
    """Rubbernecking / merge parameters of a vType. profile: driver profile, or heavy: 'normal' | 'reckless'."""
    src = HEAVY_INCIDENT[heavy] if heavy else PROFILES[profile]
    share = src["rubberneck_share"]
    if distracted:
        share = min(FILMING["share_cap"], share * FILMING["share_mult"])
    return {"rubberneck_share": round(share, 3), "merge_warning_m": src["merge_warning_m"],
            "filming": bool(distracted)}

# (Category 3) MERGING FROM SIDE ROADS ("boşluk bulduğu gibi girer"). SUMO's default minor-road driver waits politely for a
# clear gap, so a ramp locks up while the main road flows past. On the Eskişehir Road nobody waits like that: every
# profile, the calm one included, takes the first usable gap, and in slow traffic pushes its nose in so that the main
# road has to let it in. ASSUMPTION (direction from field experience of the team; no Turkish gap data in seconds found).
#   jmTimegapMinor      smallest time gap (s) accepted in front of / behind a main-road vehicle (SUMO default: 1)
#   impatience          0-1, how far the driver is ready to make the main road brake (SUMO default: 0)
#   lcTimeToImpatience  seconds of being blocked until the driver squeezes into the smallest possible gap when it has to
#                       change lane (SUMO default: never); this is what empties the acceleration lanes
# Ramps have acceleration lanes that end in a zipper (build_corridor.py), so no give-way line is left on any ramp.
MERGE = {
    "calm": dict(jmTimegapMinor=0.8, impatience=0.4, lcTimeToImpatience=15),
    "normal": dict(jmTimegapMinor=0.6, impatience=0.6, lcTimeToImpatience=10),
    "aggressive": dict(jmTimegapMinor=0.3, impatience=1.0, lcTimeToImpatience=4),
    "cautious": dict(jmTimegapMinor=1.0, impatience=0.2, lcTimeToImpatience=25),
    "heavy": dict(jmTimegapMinor=0.8, impatience=0.5, lcTimeToImpatience=15),
}
