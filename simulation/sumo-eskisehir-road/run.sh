#!/usr/bin/env bash
# SUMO Eskişehir Road project (v2) — single entry point.
#
#   ./run.sh network [--lanes 3 --segment 500 --limit 82]    build the road network (sumo/network/)
#   ./run.sh sim 2.4_M [--controller uncontrolled] [--seed 1] [--gui] [--trajectories]
#                                                         run one scenario (outputs/), then draw its figures
#   ./run.sh plots 2.4_M [--seed 1]                      redraw the figures of a run (figures/)
#   ./run.sh compare 1.1 1.3 1.5 ...                     scenarios side by side (figures/comparison/)
#   ./run.sh multi 2.1_R 2.1_M ... --seeds "1 2 3"        many seeds, simulation only, SEQUENTIAL (RAM)
#   ./run.sh network3                                    Category 3 network: real junctions and side roads
#   ./run.sh network4                                    Category 4 network with the 3 -> 2 lane drop (after network3)
#   ./run.sh check                                       every ramp and route really connects
#   ./run.sh corridor 3.3 [--seed 1] [--controller rule] [--gui]     one Category 3 run
#   ./run.sh phantom --seeds 10                          phantom jam experiment
#   ./run.sh analyse category1|category2|sweep|idm               multi-seed analysis figures
#
# The simulation runs with the Flatpak SUMO Python (sumolib/traci), figures with the system Python (matplotlib).
set -euo pipefail
cd "$(dirname "$0")"
SUMO_PY=(flatpak run --command=python3 --filesystem=home org.eclipse.sumo)

cmd="${1:-}"; shift || true
case "$cmd" in
  network)  "${SUMO_PY[@]}" src/build_network.py "$@" ;;
  sim)      "${SUMO_PY[@]}" src/simulation.py "$@"
            python3 src/analysis/plots.py "$@" ;;
  plots)    python3 src/analysis/plots.py "$@" ;;
  compare)  python3 src/analysis/compare.py "$@" ;;
  multi)
    scenarios=(); seeds="1"; extra=()
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --seeds) seeds="$2"; shift 2 ;;
        --trajectories) extra+=("--trajectories"); shift ;;
        *) scenarios+=("$1"); shift ;;
      esac
    done
    for sd in $seeds; do
      for s in "${scenarios[@]}"; do
        if [[ -f "outputs/$s/uncontrolled_s$sd/run_summary.json" ]]; then echo "exists, skipped: $s s$sd"; continue; fi
        echo "================ $s  seed $sd  $(date +%H:%M:%S) ================"
        "${SUMO_PY[@]}" src/simulation.py "$s" --seed "$sd" "${extra[@]}" \
          | grep -E "finished|congestion_events|backward_waves|collisions|acc_max_queue|acc_recovery|acc_rubberneckers " \
          || echo "ERROR: $s seed $sd"
      done
    done ;;
  network3) "${SUMO_PY[@]}" src/build_corridor.py && "${SUMO_PY[@]}" src/build_filter_lane.py ;;
  network4) "${SUMO_PY[@]}" src/build_lane_drop.py && "${SUMO_PY[@]}" src/build_filter_lane.py ;;
  check)    "${SUMO_PY[@]}" src/check_corridor.py ;;
  corridor) "${SUMO_PY[@]}" src/corridor_sim.py "$@" ;;
  phantom)  "${SUMO_PY[@]}" src/phantom.py "$@" ;;
  analyse)  python3 src/analysis/multi_run.py "$@" ;;
  *) sed -n '2,17p' "$0"; exit 1 ;;
esac
