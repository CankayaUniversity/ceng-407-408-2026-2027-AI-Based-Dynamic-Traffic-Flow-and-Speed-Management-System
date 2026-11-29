#!/usr/bin/env bash
# SUMO Eskişehir Yolu projesi — tek giriş noktası.
#
#   ./run.sh ag [--serit 3 --segment 500 --limit 82]   yol ağını üret (sumo/network/)
#   ./run.sh sim 1.3 [--kontrol uncontrolled] [--seed 1] [--gui]
#                                                            senaryoyu çalıştır (outputs/), sonra grafikleri çiz
#   ./run.sh grafik 1.3 [--kontrol ...] [--seed ...]    bir koşunun grafiklerini yeniden çiz (figures/)
#   ./run.sh karsilastir 1.1 1.3 1.5 ...                senaryoları yan yana karşılaştır (figures/karsilastirma/)
#   ./run.sh seri 1.1 1.2 ... [--seed 1]                senaryoları SIRAYLA çalıştır (paralel değil: RAM)
#   ./run.sh coklu 1.1 1.7 --seedler "2 3 4"            çok seed, yalnız simülasyon (çok seed analizi için)
#
# Simülasyon Flatpak SUMO'nun Python'uyla (sumolib/traci), grafikler sistem Python'uyla (matplotlib) çalışır.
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
    # ./run.sh coklu 1.1 1.2 sweep/c040_high --seedler "2 3 4"   (yalnız simülasyon, grafik yok; SIRAYLA)
    senaryolar=(); seedler="1"
    while [[ $# -gt 0 ]]; do
      case "$1" in --seedler) seedler="$2"; shift 2 ;; *) senaryolar+=("$1"); shift ;; esac
    done
    for sd in $seedler; do
      for s in "${senaryolar[@]}"; do
        if [[ -f "outputs/$s/uncontrolled_s$sd/run_summary.json" ]]; then echo "var, atlandı: $s s$sd"; continue; fi
        echo "================ $s  seed $sd  $(date +%H:%M:%S) ================"
        "${SUMO_PY[@]}" src/simulation.py "$s" --seed "$sd" | grep -E "bitti|sikisiklik|dalga_sayisi|carpisma" \
          || echo "HATA: $s seed $sd"
      done
    done ;;
  *) sed -n '2,13p' "$0"; exit 1 ;;
esac
