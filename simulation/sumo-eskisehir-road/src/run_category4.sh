#!/usr/bin/env bash
# Category 4 batch: 4 runs at a time, finished runs are skipped, waits when memory is short.   bash src/run_category4.sh
cd "$(dirname "$0")/.." || exit 1
JOBS=${JOBS:-4}; mkdir -p logs/category4
one() {
  sc=$1; seed=$2; ctl=uncontrolled; grep -q '"controller": "rule"' "scenarios/$sc.json" && ctl=rule
  grep -q '"controller": "predictive"' "scenarios/$sc.json" && ctl=predictive
  [ -s "outputs/$sc/${ctl}_s$seed/run_summary.json" ] && exit 0
  until [ "$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)" -gt 3500 ]; do sleep 10; done
  log="logs/category4/${sc//\//_}_s$seed.log"
  flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/corridor_sim.py "$sc" --seed "$seed" >"$log" 2>&1 \
    && echo "ok   $sc s$seed" || echo "FAIL $sc s$seed ($log)"
}
export -f one
{
  for s in $(seq 1 10); do
    for c in 4.1 4.1_none 4.2 4.2_none 4.2_vsl 4.3 4.3_open 4.3_vsl 4.4 4.4_none 4.4_mixed 4.4_vsl 4.5 4.5_open 4.5_vsl \
             4.6 4.6_none 4.6_vsl 4.6_pred; do echo "$c $s"; done
  done
  for s in 1 2 3; do for q in 3600 4200 4800 5400; do for r in 600 900 1200 1500; do echo "sweep4/q${q}_r$r $s"; done; done; done
} | xargs -P "$JOBS" -L 1 bash -c 'one "$0" "$1"'
echo finished
