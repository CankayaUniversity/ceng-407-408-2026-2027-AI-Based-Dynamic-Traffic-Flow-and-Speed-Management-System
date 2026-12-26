"""
LAYER 2 — VEHICLE SYSTEM

PHYSICAL properties of the vehicle classes: length, width, top speed, acceleration, braking, appearance.
Driving behaviour (following distance, lane changing, speed relative to the limit) is LAYER 3 (drivers.py).

Class ids contain no underscore: vType ids are built as <class>_<profile>[_distracted|_reckless] and the
analysis reads the class back with vtype.split("_")[0].

Vehicle mix (v2, 13 Dec 2026): defaults.json -> vehicle_mix. Category 1 used five classes (car, motorcycle,
bus, truck, semi-trailer). v2 adds the classes that are clearly present on the Eskişehir Road but were
missing: light commercial vans, taxis, personnel/student shuttles (servis), dolmuş minibuses, courier
motorcycles and articulated city buses. Shares and sources: docs/vehicle_and_driver_model.md.

Sizes follow the "representative vehicle sizes" figure of the Scenario Plan and manufacturer data
(Ford Transit / Fiat Doblo vans, Isuzu Novo / Otokar Sultan midibuses, Mercedes Citaro / Conecto buses).
Acceleration and braking values are near SUMO defaults (ASSUMPTION, not calibrated).

Lateral behaviour (sublane model, defaults.json -> sublane): motorcycles and couriers can ride anywhere in
the lane and filter between two lanes (common "lane splitting" in Türkiye). Other classes keep to the lane
centre. With the sublane model off, the lateral fields have no effect.

professional: the driver is a professional under time pressure (taxi, dolmuş, shuttle, courier). In demand.py
their aggressive share is twice the scenario's chaos ratio (capped at 1). A fully calm scenario (chaos 0)
stays calm, so the meaning of 1.1/1.3/1.5 does not change.
"""
import os

TEXTURES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sumo", "textures")

# HEAVY behaviour (fixed, not profile based): bus / articulated bus / truck / semi-trailer
_BUS = dict(sigma=0.4, tau=1.4, minGap=3, speedFactor=0.95, speedDev=0.05, lcKeepRight=5, lcSpeedGain=0.3)

# driver_profile: does the scenario's driver profile apply to this class? (heavy vehicles drive with their own
# fixed behaviour; their "reckless" share is HEAVY_RECKLESS below)
CLASSES = {
    "car": dict(name="car", vClass="passenger", length=4.5, width=1.8, maxSpeed=50, accel=2.6, decel=4.5,
                emergencyDecel=9, guiShape="passenger/sedan", img="car.png", color="0.85,0.85,0.9",
                driver_profile=True),
    "taxi": dict(name="taxi", vClass="taxi", length=4.6, width=1.8, maxSpeed=45, accel=2.8, decel=5.0,
                 emergencyDecel=9, guiShape="taxi", img="taxi.png", color="1,0.85,0", driver_profile=True,
                 professional=True),
    "van": dict(name="light commercial van", vClass="delivery", length=5.0, width=1.95, maxSpeed=40, accel=2.0,
                decel=4.5, emergencyDecel=8, guiShape="delivery", img="car.png", color="0.6,0.65,0.75",
                driver_profile=True),
    "dolmus": dict(name="dolmuş minibus", vClass="bus", length=6.5, width=2.0, maxSpeed=33, accel=1.6, decel=4.0,
                   emergencyDecel=8, guiShape="delivery", img="car.png", color="0.1,0.7,0.65",
                   driver_profile=True, professional=True),
    "shuttle": dict(name="shuttle midibus (servis)", vClass="bus", length=8.5, width=2.3, maxSpeed=30, accel=1.3,
                    decel=4.0, emergencyDecel=7.5, guiShape="bus", img="bus.png", color="0.95,0.95,0.6",
                    driver_profile=True, professional=True),
    "moto": dict(name="motorcycle", vClass="motorcycle", length=2.2, width=0.8, maxSpeed=50, accel=4.0, decel=7.0,
                 emergencyDecel=10, guiShape="motorcycle", img=None, color="1,0.45,0.1", driver_profile=True,
                 lateral=dict(latAlignment="arbitrary", minGapLat=0.25, lcSublane=3.0, lcPushy=0.5)),
    "courier": dict(name="courier motorcycle", vClass="motorcycle", length=1.9, width=0.75, maxSpeed=33,
                    accel=3.5, decel=7.0, emergencyDecel=10, guiShape="scooter", img=None, color="0.9,0.1,0.1",
                    driver_profile=True, professional=True,
                    lateral=dict(latAlignment="arbitrary", minGapLat=0.2, lcSublane=4.0, lcPushy=0.8)),
    "bus": dict(name="city bus", vClass="bus", length=12, width=2.55, maxSpeed=19.4, accel=1.0, decel=3.5,
                emergencyDecel=7, guiShape="bus/city", img="bus.png", color="0.1,0.65,0.3", driver_profile=False,
                behaviour=dict(_BUS)),
    "artbus": dict(name="articulated bus", vClass="bus", length=18, width=2.55, maxSpeed=19.4, accel=0.8,
                   decel=3.5, emergencyDecel=7, guiShape="bus/flexible", img="articulated_bus.png",
                   color="0.1,0.65,0.3", driver_profile=False, behaviour=dict(_BUS, tau=1.5)),
    "truck": dict(name="truck", vClass="truck", length=9, width=2.5, maxSpeed=25, accel=1.0, decel=4.0,
                  emergencyDecel=7, guiShape="truck", img="truck.png", color="0.4,0.45,0.55", driver_profile=False,
                  behaviour=dict(sigma=0.5, tau=1.5, minGap=3, speedFactor=1.0, speedDev=0.05, lcKeepRight=3,
                                 lcSpeedGain=0.5)),
    "semi": dict(name="semi-trailer", vClass="trailer", length=16.5, width=2.55, maxSpeed=22.2, accel=0.6,
                 decel=3.5, emergencyDecel=7, guiShape="truck", img="semi_trailer.png", color="0.55,0.35,0.95",
                 driver_profile=False, behaviour=dict(sigma=0.5, tau=1.6, minGap=3.5, speedFactor=0.95,
                                                      speedDev=0.05, lcKeepRight=5, lcSpeedGain=0.3)),
    "ambulance": dict(name="ambulance", vClass="emergency", length=6.5, width=2.2, maxSpeed=45, accel=2.5,
                      decel=5.0, emergencyDecel=9, guiShape="emergency", img=None, color="1,1,1",
                      driver_profile=False, behaviour=dict(sigma=0.2, tau=1.0, minGap=2.5, speedFactor=1.3,
                                                           speedDev=0.0, lcSpeedGain=5)),
}

PHYSICAL_FIELDS = ("vClass", "length", "width", "maxSpeed", "accel", "decel", "emergencyDecel", "guiShape")

# A "reckless" heavy-vehicle driver: by law (KTK) heavy vehicles keep right; a reckless one uses the left lanes,
# forces overtaking and follows closely. Share = the scenario's chaos ratio. Written ON TOP of the vehicle's own
# behaviour. ASSUMPTION.
HEAVY_RECKLESS = dict(lcKeepRight=0.2, lcSpeedGain=2.0, lcAssertive=2.0, lcCooperative=0.3, tau=1.0, sigma=0.6,
                      speedFactor=1.08)
HEAVY = ("bus", "artbus", "truck", "semi")
HEAVY_DISTRACTED_SHARE = 0.10       # phone use of heavy-vehicle drivers (EGM inspections ~7-15%) ASSUMPTION


def display_name(cls):
    return CLASSES.get(cls, {}).get("name", cls)


def physical(cls, sublane=False):
    """Physical vType attributes (dict)."""
    c = CLASSES[cls]
    d = {k: c[k] for k in PHYSICAL_FIELDS}
    if c.get("img"):
        d["imgFile"] = os.path.join(TEXTURES, c["img"])   # absolute: the route file lives in the run folder
    if sublane:
        d.update(c.get("lateral", {}))
    return d
