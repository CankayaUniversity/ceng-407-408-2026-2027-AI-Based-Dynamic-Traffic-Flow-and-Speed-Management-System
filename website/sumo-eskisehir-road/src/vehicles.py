"""
LAYER 2 — VEHICLE SYSTEM

PHYSICAL properties of the vehicle types: length, width, top speed, acceleration, braking, look.
Driving behaviour (following distance, lane changes, speed relative to the limit) is in LAYER 3 (drivers.py).

Sizes come from the picture "representative vehicle sizes" in the Scenario Plan. Acceleration/braking are
starting values close to the SUMO defaults (ASSUMPTION, not calibrated).

Category 1 (since 2026-11-29) has five types: car, motorcycle, bus, truck, semi-trailer. The mix is in
defaults.json -> araclar (with its basis). The other types are ready for scenarios 6.x and 10.x.

Lateral behaviour (sublane model, defaults.json -> alt_serit): a motorcycle can ride anywhere in the lane
and pass through the gap between two lanes (lane splitting, common in Turkey). The other
types stay in the middle of the lane. Without the sublane model the lateral fields have no effect.
"""
import os

GORSEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sumo", "textures")

# surucu_etkiler: does this type get a driver profile? (buses/trucks/semi-trailers have their own fixed behaviour)
TURLER = {
    "otomobil": dict(vClass="passenger", length=4.5, width=1.8, maxSpeed=50, accel=2.6, decel=4.5,
                     emergencyDecel=9, guiShape="passenger/sedan", img="car.png",
                     color="0.85,0.85,0.9", surucu_etkiler=True),
    "taksi": dict(vClass="taxi", length=4.5, width=1.8, maxSpeed=45, accel=2.8, decel=5.0,
                  emergencyDecel=9, guiShape="taxi", img="taxi.png", color="1,0.85,0",
                  surucu_etkiler=True),
    "minibus": dict(vClass="bus", length=6.0, width=2.0, maxSpeed=30, accel=1.8, decel=4.0,
                    emergencyDecel=8, guiShape="delivery", img="car.png", color="0.1,0.7,0.65",
                    surucu_etkiler=True),
    "hafif_ticari": dict(vClass="delivery", length=5.5, width=2.0, maxSpeed=36, accel=1.8, decel=4.0,
                         emergencyDecel=8, guiShape="delivery", img="car.png",
                         color="0.6,0.65,0.75", surucu_etkiler=True),
    "otobus": dict(vClass="bus", length=12, width=2.55, maxSpeed=19.4, accel=1.0, decel=3.5,
                   emergencyDecel=7, guiShape="bus/city", img="bus.png", color="0.1,0.65,0.3",
                   surucu_etkiler=False, davranis=dict(sigma=0.4, tau=1.4, minGap=3, speedFactor=0.95,
                                                       speedDev=0.05, lcKeepRight=5, lcSpeedGain=0.3)),
    "otobus_koruklu": dict(vClass="bus", length=18, width=2.55, maxSpeed=19.4, accel=0.8, decel=3.5,
                           emergencyDecel=7, guiShape="bus/flexible", img="articulated_bus.png",
                           color="0.1,0.65,0.3", surucu_etkiler=False,
                           davranis=dict(sigma=0.4, tau=1.5, minGap=3, speedFactor=0.95, speedDev=0.05,
                                         lcKeepRight=5, lcSpeedGain=0.3)),
    "kamyon": dict(vClass="truck", length=9, width=2.5, maxSpeed=25, accel=1.0, decel=4.0,
                   emergencyDecel=7, guiShape="truck", img="truck.png", color="0.4,0.45,0.55",
                   surucu_etkiler=False, davranis=dict(sigma=0.5, tau=1.5, minGap=3, speedFactor=1.0,
                                                       speedDev=0.05, lcKeepRight=3, lcSpeedGain=0.5)),
    "tir": dict(vClass="trailer", length=16.5, width=2.55, maxSpeed=22.2, accel=0.6, decel=3.5,
                emergencyDecel=7, guiShape="truck", img="semi_trailer.png", color="0.55,0.35,0.95",
                surucu_etkiler=False, davranis=dict(sigma=0.5, tau=1.6, minGap=3.5, speedFactor=0.95,
                                                    speedDev=0.05, lcKeepRight=5, lcSpeedGain=0.3)),
    "motosiklet": dict(vClass="motorcycle", length=2.2, width=0.8, maxSpeed=50, accel=4.0, decel=7.0,
                       emergencyDecel=10, guiShape="motorcycle", img=None, color="1,0.45,0.1",
                       surucu_etkiler=True,
                       yanal=dict(latAlignment="arbitrary", minGapLat=0.25, lcSublane=3.0, lcPushy=0.5)),
    "ambulans": dict(vClass="emergency", length=6.5, width=2.2, maxSpeed=45, accel=2.5, decel=5.0,
                     emergencyDecel=9, guiShape="emergency", img=None, color="1,1,1",
                     surucu_etkiler=False, davranis=dict(sigma=0.2, tau=1.0, minGap=2.5, speedFactor=1.3,
                                                         speedDev=0.0, lcSpeedGain=5)),
}

FIZIKSEL_ALANLAR = ("vClass", "length", "width", "maxSpeed", "accel", "decel", "emergencyDecel", "guiShape")

# "Reckless" driver of a heavy vehicle (bus, truck, semi-trailer): under the KTK heavy vehicles must keep right; the
# reckless one moves to the left lanes, pushes to overtake and tailgates. Share = chaos ratio of the scenario.
# Written ON TOP of the vehicle's own behaviour. ASSUMPTION.
AGIR_DELI = dict(lcKeepRight=0.2, lcSpeedGain=2.0, lcAssertive=2.0, lcCooperative=0.3, tau=1.0, sigma=0.6,
                 speedFactor=1.08)
AGIR_TURLER = ("otobus", "otobus_koruklu", "kamyon", "tir")
AGIR_DIKKATSIZ_PAY = 0.10


def fiziksel_ozellikler(tur, alt_serit=False):
    """Physical attributes for the vType (dictionary)."""
    t = TURLER[tur]
    d = {k: t[k] for k in FIZIKSEL_ALANLAR}
    if t.get("img"):
        d["imgFile"] = os.path.join(GORSEL, t["img"])   # absolute path, because it is read from the output folder
    if alt_serit:
        d.update(t.get("yanal", {}))
    return d
