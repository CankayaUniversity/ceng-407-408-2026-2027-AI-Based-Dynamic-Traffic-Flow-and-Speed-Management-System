#!/usr/bin/env bash
# SUMO Eskişehir Road project — single entry point.
#
#   ./run.sh ag [--serit 3 --segment 500 --limit 82]   build the road network (sumo/network/)
#   ./run.sh sim 1.3 [--kontrol uncontrolled] [--seed 1] [--gui]
#                                                            run a scenario (outputs/), then draw its figures
#   ./run.sh grafik 1.3 [--kontrol ...] [--seed ...]    redraw the figures of a run (figures/)
#   ./run.sh karsilastir 1.1 1.3 1.5 ...                compare scenarios side by side (figures/comparison/)
#   ./run.sh seri 1.1 1.2 ... [--seed 1]                run scenarios ONE AFTER ANOTHER (not in parallel: RAM)
#   ./run.sh coklu 1.1 1.7 --seedler "2 3 4"            many seeds, simulation only (for the multi-seed analysis)
#
# The simulation runs with the Python of Flatpak SUMO (sumolib/traci), the figures with the system Python (matplotlib).
set -euo pipefail
cd "$(dirname "$0")"
SUMO_PY=(flatpak run --command=python3 --filesystem=home org.eclipse.sumo)

komut="${1:-}"; shift || true
case "$komut" in
  ag)          "${SUMO_PY[@]}" src/build_network.py "$@" ;;
  sim)         "${SUMO_PY[@]}" src/simulation.py "$@"
               python3 src/analysis/plots.py "$@" ;;
  grafik)      python3 src/analysis/plots.py "$@" ;;
  karsilastir) python3 src/analysis/compare.py "$@" ;;
  seri)
    senaryolar=(); secenek=()
    for a in "$@"; do
      if [[ "$a" =~ ^[0-9]+\.[0-9]+$ ]]; then senaryolar+=("$a"); else secenek+=("$a"); fi
    done
    for s in "${senaryolar[@]}"; do
      echo "================ $s ================"
      "${SUMO_PY[@]}" src/simulation.py "$s" "${secenek[@]}"
      python3 src/analysis/plots.py "$s" "${secenek[@]}"
    done
    python3 src/analysis/compare.py "${senaryolar[@]}" "${secenek[@]}" ;;
  coklu)
    # ./run.sh coklu 1.1 1.2 sweep/c040_high --seedler "2 3 4"   (simulation only, no figures; ONE AFTER ANOTHER)
    senaryolar=(); seedler="1"
    while [[ $# -gt 0 ]]; do
      case "$1" in --seedler) seedler="$2"; shift 2 ;; *) senaryolar+=("$1"); shift ;; esac
    done
    for sd in $seedler; do
      for s in "${senaryolar[@]}"; do
        if [[ -f "outputs/$s/uncontrolled_s$sd/run_summary.json" ]]; then echo "exists, skipped: $s s$sd"; continue; fi
        echo "================ $s  seed $sd  $(date +%H:%M:%S) ================"
        "${SUMO_PY[@]}" src/simulation.py "$s" --seed "$sd" | grep -E "finished|sikisiklik|dalga_sayisi|carpisma" \
          || echo "ERROR: $s seed $sd"
      done
    done ;;
  *) sed -n '2,13p' "$0"; exit 1 ;;
esac
