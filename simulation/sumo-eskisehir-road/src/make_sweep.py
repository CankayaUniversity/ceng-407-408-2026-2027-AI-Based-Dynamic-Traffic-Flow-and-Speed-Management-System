"""
CHAOS SWEEP — writes scenario files: scenarios/sweep/c<chaos×100>_<demand>.json

Question: does traffic trouble (congestion, waves, crashes) come from chaos, or does it also appear with
rule-following driving?
Design: same road and same sudden-braking event as 1.7 (main road only); only chaos ratio and demand change.
    chaos c: aggressive share c; the rest (1-c) split like the mixed mix (calm 3 : normal 5).
             c = 0.2 is exactly the "mixed" mix of 1.4/1.7.
    demand:  medium_high (as 1.7), high (as 1.5/1.6)

    python3 src/make_sweep.py            # write the files, print their codes
    ./run.sh multi $(python3 src/make_sweep.py) --seeds "1 2"
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAOS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
DEMAND = ["medium_high", "high"]


def generate():
    braking = json.load(open(os.path.join(ROOT, "scenarios", "1.7.json"), encoding="utf-8"))["events"]
    target = os.path.join(ROOT, "scenarios", "sweep")
    os.makedirs(target, exist_ok=True)
    names = []
    for dem in DEMAND:
        for c in CHAOS:
            name = f"c{round(c * 100):03d}_{dem}"
            calm, normal = (1 - c) * 3 / 8, (1 - c) * 5 / 8
            mix = {k: round(v, 4) for k, v in (("calm", calm), ("normal", normal), ("aggressive", c)) if v > 0}
            sc = {"code": f"sweep/{name}", "name": f"Chaos sweep: chaos ratio {c:.1f}, demand {dem.replace('_', '-')}, sudden braking",
                  "category": "experiment", "purpose": "Effect of the chaos ratio on traffic (sweep)",
                  "demand": {"east": dem, "west": dem}, "drivers": mix, "events": braking}
            with open(os.path.join(target, f"{name}.json"), "w", encoding="utf-8") as f:
                json.dump(sc, f, ensure_ascii=False, indent=2)
            names.append(f"sweep/{name}")
    return names


if __name__ == "__main__":
    print(" ".join(generate()))
