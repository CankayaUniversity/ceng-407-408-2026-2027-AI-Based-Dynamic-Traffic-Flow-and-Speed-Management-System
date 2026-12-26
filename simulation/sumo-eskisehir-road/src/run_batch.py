"""
Runs many corridor simulations next to each other (Windows, Linux, macOS; needs only SUMO and Python).

    python src/run_batch.py 5.* --seeds 1-10 --parallel 4 [--output-dir <folder>]
    python src/run_batch.py sweep5/* --seeds 1-3

Finished runs (run_summary.json exists) are skipped, so the same command continues after an interruption. Before each start
it waits until --min-free-gb of memory is free. Seeds are the outer loop: every scenario has seed 1 before seed 2 starts.
"""
import argparse
import ctypes
import fnmatch
import glob
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCEN = os.path.join(ROOT, "scenarios")


def free_gb():
    if os.name == "nt":
        class M(ctypes.Structure):
            _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(7)]
        m = M(n=ctypes.sizeof(M))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.x1 / 2 ** 30
    try:
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2 ** 30
    except (ValueError, OSError):
        return 99.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenarios", nargs="+", help="codes or patterns, e.g. 5.1 5.* sweep5/*")
    ap.add_argument("--seeds", default="1-10")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--min-free-gb", type=float, default=2.5)
    ap.add_argument("--output-dir", default=os.path.join(ROOT, "outputs"))
    a = ap.parse_args()
    known = sorted(os.path.relpath(p, SCEN).replace(os.sep, "/")[:-5] for p in glob.glob(SCEN + "/**/*.json", recursive=True))
    codes = [c for c in known if any(fnmatch.fnmatch(c, p) and c.count("/") == p.count("/") for p in a.scenarios)]
    lo, _, hi = a.seeds.partition("-")
    jobs, skipped = [], 0
    for seed in range(int(lo), int(hi or lo) + 1):
        for c in codes:
            with open(os.path.join(SCEN, c + ".json"), encoding="utf-8") as f:
                ctl = json.load(f).get("controller", "uncontrolled")
            if os.path.exists(os.path.join(a.output_dir, c, f"{ctl}_s{seed}", "run_summary.json")):
                skipped += 1
            else:
                jobs.append((c, seed))
    print(f"{len(codes)} scenarios, {len(jobs)} runs to do, {skipped} already done", flush=True)
    gate, done, t0 = threading.Lock(), [0, 0], time.time()

    def one(job):
        c, seed = job
        with gate:                                       # one start at a time, with room for its memory
            while free_gb() < a.min_free_gb:
                time.sleep(5)
            p = subprocess.Popen([sys.executable, os.path.join(HERE, "corridor_sim.py"), c, "--seed", str(seed),
                                  "--output-dir", a.output_dir], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8", errors="replace")
            time.sleep(4)
        t = time.time()
        out = p.communicate()[0]
        done[p.returncode != 0] += 1
        left = (time.time() - t0) / sum(done) * (len(jobs) - sum(done)) / 3600
        print(f"[{sum(done)}/{len(jobs)}, {left:.1f} h left] {c} s{seed} {time.time() - t:.0f} s "
              + (out.strip().splitlines()[-1].strip()[:330] if p.returncode == 0 else "FAILED\n" + out[-1500:]), flush=True)

    with ThreadPoolExecutor(a.parallel) as ex:
        list(ex.map(one, jobs))
    print(f"finished: {done[0]} runs, {done[1]} failed, {(time.time() - t0) / 3600:.1f} h", flush=True)
    sys.exit(done[1] > 0)


if __name__ == "__main__":
    main()
