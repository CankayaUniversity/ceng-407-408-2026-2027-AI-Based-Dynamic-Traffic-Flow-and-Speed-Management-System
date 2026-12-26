"""
LAYER 3 — DRIVER SYSTEM

Driver profiles: parameters of car following (Krauss) and lane changing (LC2013 / SL2015 when the sublane model is on).
The profile does not depend on the physical properties (vehicles.py); a car and a motorcycle can both be "agresif".
Buses/trucks/semi-trailers have their own fixed behaviour; their "reckless" share comes from AGIR_DELI in vehicles.py.

CHAOS RATIO (our definition for what KGM calls the "chaos" metric)
    Share of rule-breaking/impatient drivers in the traffic (0-1). It is the "agresif" share of the scenario's driver mix;
    the same share of heavy vehicles is applied as "heavy vehicles hogging the left lane".
    1.1/1.3/1.5 = 0 · 1.4/1.7 (mixed) = 0.2 · 1.2/1.6 = 1.0
    Measured counterparts (metrics.py -> run_summary.json, "delilik_*" fields): share faster than limit+10%,
    share with a time gap below 1 s, left-lane share, share of heavy vehicles in the left lane, passing on the right.

Behaviours added to the reckless profile and their basis (Turkish data; the numbers do not translate one to one
into parameters, they give direction and size — ASSUMPTION):
  1. Using up the speed tolerance — KTK Art. 51: up to 10% over the limit is not fined. Most drivers therefore
     drive at "limit + 10%": normal profile speedFactor 1.08 (just below the fine), aggressive 1.20.
     EGM 2023: ~37% of the driver faults in fatal and injury accidents are "not adapting speed to the conditions".
  2. Faulty / sudden lane changes ("weaving") — EGM, first 5 months of 2023: fault in 8,817 injury accidents was a
     "faulty lane change". Aggressive: diving into small gaps (lcAssertive 3), not giving way (lcCooperative 0.2),
     fast lateral move (maxSpeedLat 2.0 m/s; calm 1.0), passing on the right (lcOvertakeRight 1,
     lcSpeedGainRight 1 — SUMO default 0.1).
  3. Hogging the left lane — KTK Art. 46: the left lane is for overtaking. Aggressive lcKeepRight 0.
  4. Tailgating — aggressive tau 0.6 s (in Krauss tau must be >= the reaction time, which is 0.5 s).
  5. Distraction (phone) — special EGM controls: 6.9% (2019) and 15.5% (2020) of the drivers checked
     were caught using a phone while driving. Distracted share per profile
     (calm 5%, normal 10%, aggressive 20%; ~10% on average in the mix). A distracted driver gets SUMO's
     driverstate device: misjudges distance/speed of the vehicle ahead and reacts late.
  6. Motorcycles riding between lanes — vehicles.py (sublane model, motorcycles only).
  7. Heavy vehicles using the left lane — vehicles.py AGIR_DELI.

Meaning of the parameters:
    sigma          driver imperfection / speed fluctuation (0-1)
    tau            time gap to the vehicle ahead (s); small = tailgating
    minGap         gap when standing (m)
    speedFactor    desired speed relative to the limit (1.20 = 20% above); speedDev = difference between drivers
    decel/accel    factor for the hardest normal braking / acceleration (multiplied with the vehicle's value)
    lcSpeedGain    wish to change lanes to gain speed (large = changes all the time)
    lcSpeedGainRight wish to gain speed on the right (how often it passes on the right)
    lcKeepRight    wish to return to the right lane (0 = stays in the left lane)
    lcAssertive    courage to enter small gaps
    lcCooperative  willingness to make room for others (1 = very helpful)
    lcImpatience   growing impatience while waiting
    lcOvertakeRight passing on the right (0 = follows the rule)
    maxSpeedLat    lateral speed (m/s); only with the sublane model (how hard a lane change is)
    actionStepLength REACTION TIME (s). Real drivers ~0.7-1.5 s; this is what makes phantom jams grow.
    dikkatsiz_pay  share of drivers of this profile who are distracted (phone)
"""

PROFILLER = {
    "sakin": dict(
        renk="0.85,0.85,0.9", actionStepLength=1.0, sigma=0.2, tau=1.2, minGap=2.5, ivme_carpani=1.0, fren_carpani=1.0,
        speedFactor=1.0, speedDev=0.05,
        lcSpeedGain=1.0, lcSpeedGainRight=0.1, lcKeepRight=1.0, lcAssertive=1.0, lcCooperative=1.0,
        lcImpatience=0.0, lcOvertakeRight=0.0, maxSpeedLat=1.0, dikkatsiz_pay=0.05,
    ),
    "normal": dict(
        renk="0.35,0.6,1", actionStepLength=1.0, sigma=0.4, tau=1.0, minGap=2.0, ivme_carpani=1.1, fren_carpani=1.1,
        speedFactor=1.08, speedDev=0.06,
        lcSpeedGain=2.0, lcSpeedGainRight=0.3, lcKeepRight=0.5, lcAssertive=1.5, lcCooperative=0.7,
        lcImpatience=0.3, lcOvertakeRight=0.2, maxSpeedLat=1.3, dikkatsiz_pay=0.10,
    ),
    "agresif": dict(
        renk="1,0.3,1", actionStepLength=0.5, sigma=0.7, tau=0.6, minGap=1.5, ivme_carpani=1.23, fren_carpani=1.33,
        speedFactor=1.20, speedDev=0.10,
        lcSpeedGain=8.0, lcSpeedGainRight=1.0, lcKeepRight=0.0, lcAssertive=3.0, lcCooperative=0.2,
        lcImpatience=1.0, lcOvertakeRight=1.0, maxSpeedLat=2.0, dikkatsiz_pay=0.20,
    ),
    # ready for driving as in rain, 6.3 (Category 6)
    "temkinli": dict(
        renk="0.5,0.8,0.8", actionStepLength=1.0, sigma=0.3, tau=1.8, minGap=3.5, ivme_carpani=0.8, fren_carpani=0.8,
        speedFactor=0.85, speedDev=0.05,
        lcSpeedGain=0.5, lcSpeedGainRight=0.1, lcKeepRight=1.5, lcAssertive=0.8, lcCooperative=1.0,
        lcImpatience=0.0, lcOvertakeRight=0.0, maxSpeedLat=0.8, dikkatsiz_pay=0.05,
    ),
}

DAVRANIS_ALANLARI = ("actionStepLength", "sigma", "tau", "minGap", "speedFactor", "speedDev", "lcSpeedGain",
                     "lcSpeedGainRight", "lcKeepRight", "lcAssertive", "lcCooperative", "lcImpatience",
                     "lcOvertakeRight", "maxSpeedLat")

# Perception errors of a distracted driver (phone): parameters of SUMO's driverstate device.
# initialAwareness 1 = full attention; a lower value makes the perception error larger. ASSUMPTION.
DIKKATSIZ_PARAM = {
    "has.driverstate.device": "true",
    "device.driverstate.initialAwareness": "0.5",
    "device.driverstate.minAwareness": "0.1",
    "device.driverstate.errorTimeScaleCoefficient": "100",
    "device.driverstate.errorNoiseIntensityCoefficient": "0.2",
    "device.driverstate.speedDifferenceErrorCoefficient": "0.15",
    "device.driverstate.headwayErrorCoefficient": "0.75",
}


def davranis(profil, accel, decel, takip_modeli="Krauss"):
    """Behaviour attributes of the profile for the vType; acceleration/braking are multiplied with the vehicle's value.
    takip_modeli: "Krauss" (SUMO default) | "IDM" | "EIDM" (IDM with reaction delay and perception errors).
    EIDM uses its own reaction-time model; actionStepLength is not written."""
    p = PROFILLER[profil]
    d = {k: p[k] for k in DAVRANIS_ALANLARI}
    d["carFollowModel"] = takip_modeli
    if takip_modeli == "EIDM":
        d.pop("actionStepLength")
    d["accel"] = round(accel * p["ivme_carpani"], 2)
    d["decel"] = round(decel * p["fren_carpani"], 2)
    d["color"] = p["renk"]
    return d


def delilik_orani(karisim):
    """Share of aggressive (reckless) drivers in the driver mix."""
    return float(karisim.get("agresif", 0.0))
