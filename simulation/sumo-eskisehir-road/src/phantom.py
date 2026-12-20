"""
PHANTOM JAM experiment: one gentle brake (90 -> 80 km/h) at the head of a line of cars, no crash, no junction.
How deep does the slow-down get further back, and what makes it fade out?

    flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/phantom.py --seeds 10
One lane, N cars at 90 km/h. Variants:
    nobrake    control: the same line of cars without the brake (must stay smooth)
    close      25 m gaps (1.0 s)
    distance   52 m gaps (2.1 s; the "two-second" rule), same drivers
    av05..av50 5-50% automated cars (reaction 0.1 s), random positions; av100 = all
    vsl        as "close", plus a 500 m segment speed control: segments upstream of a slow one show 70 / 60 km/h
Output: outputs/phantom/<variant>_s<seed>.csv (minimum speed per car), outputs/phantom/trajectories_<variant>.csv (seed 1)
"""
import argparse
import csv
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
common.add_sumo_path()
import traci  # noqa: E402

N, V0, V1, HOLD, CAR = 120, 90 / 3.6, 80 / 3.6, 3.0, 4.5
ROAD, SEG = 14000, 500
# Car-following of the human drivers: IDM, 0.9 s action step. Chosen by a calibration sweep (~45 settings, 6 models) with
# three conditions: (1) WITHOUT the brake the line stays smooth, (2) WITH it the wave grows and nobody collides, (3) a
# two-second gap damps the wave (well established in the literature). Wiedemann-99 came closest to the numbers in the
# video but also jammed without any brake, so it was rejected.
HUMAN = dict(carFollowModel="IDM", accel=0.8, decel=4, actionStepLength=0.9, minGap=2)
WISH = 1.4                     # desired speed 40% above the platoon speed: the car is held back by its leader
VARIANTS = {"nobrake": dict(gap=25, tau=0.8, nobrake=True), "close": dict(gap=25, tau=0.8),
            "distance": dict(gap=52, tau=1.8),
            **{f"av{p:02d}": dict(gap=25, tau=0.8, av=p / 100) for p in (5, 10, 20, 30, 50, 100)},
            "vsl": dict(gap=25, tau=0.8, vsl=True)}


def build(d):
    open(f"{d}/l.nod.xml", "w").write(f'<nodes><node id="a" x="0" y="0"/><node id="b" x="{ROAD}" y="0"/></nodes>')
    open(f"{d}/l.edg.xml", "w").write('<edges><edge id="r" from="a" to="b" numLanes="1" speed="25"/></edges>')
    subprocess.run(["netconvert", "-n", f"{d}/l.nod.xml", "-e", f"{d}/l.edg.xml", "-o", f"{d}/line.net.xml",
                    "--no-warnings", "true"], check=True, stdout=subprocess.DEVNULL)


def run(d, name, seed):
    c = VARIANTS[name]
    rng = random.Random(seed)
    avs = set(rng.sample(range(1, N), round(c.get("av", 0) * (N - 1))))      # random positions in the line
    h = " ".join(f'{k}="{v}"' for k, v in HUMAN.items())
    rou = f"{d}/{name}_{seed}.rou.xml"
    pitch = c["gap"] + CAR
    with open(rou, "w") as f:
        f.write("<routes>")
        for i in range(N):                              # every driver keeps a slightly different distance (+-8%)
            f.write(f'<vType id="human{i}" {h} tau="{c["tau"] * rng.gauss(1, 0.08):.3f}" speedDev="0" '
                    f'speedFactor="{WISH}"/>')
        f.write('<vType id="av" carFollowModel="Krauss" accel="2.0" decel="4.5" sigma="0" tau="1.0" minGap="2" '
                'actionStepLength="0.1" speedDev="0" speedFactor="1"/><route id="r" edges="r"/>')
        for i in range(N):
            f.write(f'<vehicle id="{i}" type="{"av" if i in avs else f"human{i}"}" route="r" depart="0" '
                    f'departPos="{N * pitch + 50 - i * pitch:.1f}" departSpeed="25"/>')
        f.write("</routes>")
    traci.start(["sumo", "-n", f"{d}/line.net.xml", "-r", rou, "--step-length", "0.05", "--seed", str(seed),
                 "--no-step-log", "true", "--no-warnings", "true", "--step-method.ballistic", "true",
                 "--collision.action", "warn", "--default.action-step-length", "0.05",
                 "--insertion-checks", "none", "--extrapolate-departpos", "false"])
    vmin, traj, t, coll = {}, [], 0.0, 0
    t_brake, limit = 20.0, {}
    import traci.constants as tc
    step = 0
    while t < 300:
        traci.simulationStep()
        step += 1
        t = step * 0.05
        coll += traci.simulation.getCollidingVehiclesNumber()
        if step == 1:
            for i in range(N):
                if str(i) in traci.vehicle.getIDList():
                    traci.vehicle.subscribe(str(i), [tc.VAR_SPEED, tc.VAR_POSITION])
        if abs(t - t_brake) < 0.01 and not c.get('nobrake'):
            traci.vehicle.slowDown("0", V1, 1.5)
        if step == 1:
            traci.vehicle.setMaxSpeed("0", V0)
        if abs(t - t_brake - 1.5 - HOLD) < 0.01:
            traci.vehicle.setSpeed("0", -1)
        if abs(t - t_brake - 1.5) < 0.01 and not c.get('nobrake'):
            traci.vehicle.setSpeed("0", V1)
        if step % 10:
            continue
        res = traci.vehicle.getAllSubscriptionResults()
        for v, r in res.items():
            s, x = r[tc.VAR_SPEED] * 3.6, r[tc.VAR_POSITION][0]
            if t >= t_brake:
                vmin[v] = min(vmin.get(v, 999), s)
            if seed == 1 and step % 20 == 0:
                traj.append((t, int(v), round(x, 1), round(s, 1)))
        if c.get("vsl") and step % 300 == 0:              # every 15 s
            seg = {}
            for v, r in res.items():
                seg.setdefault(int(r[tc.VAR_POSITION][0] // SEG), []).append(r[tc.VAR_SPEED] * 3.6)
            slow = {k for k, x in seg.items() if min(x) < 60}
            want = {}
            for k in slow:
                want[k - 1] = min(want.get(k - 1, 90), 60)
                want[k - 2] = min(want.get(k - 2, 90), 70)
            for v, r in res.items():
                lim = want.get(int(r[tc.VAR_POSITION][0] // SEG), 90)
                if limit.get(v, 90) != lim:
                    traci.vehicle.setMaxSpeed(v, lim / 3.6)
                    limit[v] = lim
    traci.close()
    with open(f"{d}/{name}_s{seed}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["car", "av", "min_speed_kmh"])
        w.writerows([(i, int(i in avs), round(vmin.get(str(i), -1), 1)) for i in range(N)])
    if traj:
        with open(f"{d}/trajectories_{name}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t", "car", "x_m", "speed_kmh"])
            w.writerows(traj)
    os.remove(rou)
    m = [vmin.get(str(i), -1) for i in range(N)]
    print(f"{name:9} s{seed} car2={m[1]:.0f} car5={m[4]:.0f} car10={m[9]:.0f} car26={m[25]:.0f} car60={m[59]:.0f} "
          f"car120={m[119]:.0f} stopped={sum(x < 5 for x in m)} collisions={coll}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--first", type=int, default=1)
    a = ap.parse_args()
    d = os.path.join(common.OUTPUT_DIR, "phantom")
    os.makedirs(d, exist_ok=True)
    if not os.path.exists(f"{d}/line.net.xml"):
        build(d)
    for s in range(a.first, a.first + a.seeds):
        for n in a.only or VARIANTS:
            run(d, n, s)
