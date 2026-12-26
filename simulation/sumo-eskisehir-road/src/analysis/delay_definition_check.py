"""Does speed control shorten the trips of Categories 3-4, or only SUMO's "timeLoss"? (written 26 Dec 2026, reads only)

SUMO counts time loss from the limit shown at that moment. If the control lowers the limit, the time lost by that is not in timeLoss,
so mean_delay_s of runs WITH control is too small. Here the delay of the same recorded trips is counted from the legal limits.

    python src/analysis/delay_definition_check.py <folder with hafta3/outputs and hafta4/outputs>   -> figures/category5/delay_definition_check.csv
"""
import csv
import glob
import gzip
import json
import os
import statistics as st
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from corridor_metrics import free_times  # noqa: E402

PAIRS = [("3.3", "3.3_vsl"), ("3.5_open", "3.5_open_vsl"), ("4.2", "4.2_vsl"), ("4.3", "4.3_vsl"), ("4.4", "4.4_vsl"), ("4.5", "4.5_vsl"),
         ("4.6", "4.6_vsl"), ("4.6", "4.6_pred")]


def one(job):
    code, d = job
    with open(os.path.join(d, "manifest.json"), encoding="utf-8") as f:
        m = json.load(f)
    cmd, t0 = m["command"], m["scenario"]["time"]["warmup_s"]
    net = os.path.join(ROOT, "sumo", "network", cmd[cmd.index("-n") + 1].replace("\\", "/").split("/")[-1])
    free, n, legal, sumo = free_times(d, net), 0, 0.0, 0.0
    with gzip.open(os.path.join(d, "tripinfo.xml.gz")) as f:
        for _, e in ET.iterparse(f):
            if e.tag != "tripinfo":
                continue
            fr, dep, wait = free.get(e.get("id").rsplit(".", 1)[0]), float(e.get("depart")), float(e.get("departDelay"))
            if fr and dep >= 0 and dep - wait >= t0:
                n += 1
                legal += float(e.get("duration")) + wait - fr[0] * min(1, float(e.get("routeLength")) / fr[1])
                sumo += float(e.get("timeLoss")) + wait
            e.clear()
    return code, int(d.rsplit("_s", 1)[1]), sumo / n, legal / n


if __name__ == "__main__":
    jobs = [(c, d) for c in dict.fromkeys(x for p in PAIRS for x in p)
            for d in glob.glob(os.path.join(sys.argv[1], f"hafta{c[0]}", "outputs", c, "*_s*"))]
    res, tab = {}, []
    with ProcessPoolExecutor(3) as ex:
        for c, s, a, b in ex.map(one, jobs):
            res.setdefault(c, {})[s] = (a, b)
    for a, b in PAIRS:
        seeds = sorted(set(res[a]) & set(res[b]))
        for j, name in enumerate(("sumo_time_loss", "against_legal_limit")):
            d = [res[b][s][j] - res[a][s][j] for s in seeds]
            m, h, base = st.mean(d), 2.262 * st.stdev(d) / len(d) ** 0.5, st.mean(res[a][s][j] for s in seeds)
            tab.append({"without_control": a, "with_control": b, "definition": name, "delay_without_s": round(base, 1),
                        "delay_with_s": round(base + m, 1), "diff_s": round(m, 1), "low": round(m - h, 1), "high": round(m + h, 1), "seeds": len(d)})
            print(tab[-1])
    with open(os.path.join(ROOT, "figures", "category5", "delay_definition_check.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
