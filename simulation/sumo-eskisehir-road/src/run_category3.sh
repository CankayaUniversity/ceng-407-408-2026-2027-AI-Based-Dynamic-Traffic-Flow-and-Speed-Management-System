#!/usr/bin/env bash
# Category 3 batch: 4 runs at a time, finished runs are skipped, waits when memory is short.   bash src/run_category3.sh
cd "$(dirname "$0")/.." || exit 1
JOBS=${JOBS:-4}; mkdir -p logs/category3
one() {
  sc=$1; seed=$2; ctl=uncontrolled; grep -q '"controller": "rule"' "scenarios/$sc.json" && ctl=rule
  [ -s "outputs/$sc/${ctl}_s$seed/run_summary.json" ] && exit 0
  until [ "$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)" -gt 3500 ]; do sleep 10; done
  log="logs/category3/${sc//\//_}_s$seed.log"
  flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/corridor_sim.py "$sc" --seed "$seed" >"$log" 2>&1 \
    && echo "ok   $sc s$seed" || echo "FAIL $sc s$seed ($log)"
}
export -f one
{
  for s in 1 2 3; do echo "3.7_day $s"; done
  for s in $(seq 1 10); do
    for c in 3.1 3.2 3.3 3.4 3.5 3.6 3.1_main 3.2_main 3.3_main 3.4_main 3.5_open; do echo "$c $s"; done
    for b in 3.3 3.5_open; do for v in vsl; do echo "${b}_$v $s"; done; done
  done
  for s in 1 2 3; do for q in 2400 3000 3600 4200 4800 5400; do for r in low medium high very_high; do
    echo "sweep3/q${q}_$r $s"; done; done; done
} | xargs -P "$JOBS" -L 1 bash -c 'one "$0" "$1"'
echo finished
