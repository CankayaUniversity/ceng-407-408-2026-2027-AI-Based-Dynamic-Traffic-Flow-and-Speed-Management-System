# Tools, Models, Data and Method — SUMO Eskişehir Road Project

*Last update: 29 November 2026 · Scope: Category 1 (1.1–1.7, main road only) and the chaos sweep.
This phase is simulation only; no speed control (VSL/MARL) was applied (all runs are "uncontrolled").*

---

## 1. Software

| What | Version / note | Purpose |
|---|---|---|
| SUMO (Eclipse) | 1.28.0, Flatpak `org.eclipse.sumo` | traffic simulation |
| TraCI | comes with SUMO 1.28 | steering the simulation step by step from Python (sudden braking, measurement, trajectories) |
| sumolib | comes with SUMO 1.28 | reading the network file |
| Python (simulation) | Python 3 inside the Flatpak | `src/simulation.py` |
| Python (analysis) | system Python 3 + matplotlib + numpy | measures and figures |
| Entry point | `run.sh` | commands `sim`, `seri` (series), `coklu` (many seeds), `grafik` (figures), `karsilastir` (compare) |

## 2. Road network (Layer 1)

- Source: the Eskişehir Road map (Ümitköy–Söğütözü) of the earlier demo (based on OSM, not downloaded again).
- Category 1 = **main road only:** no ramps, side roads or junctions. Constant **3 lanes** per direction, lane width
  3.2 m, legal limit **82 km/h**.
- East (Ümitköy → Söğütözü) 9.33 km, west (Söğütözü → Ümitköy) 9.53 km.
- The road is cut into **500 m segments**, each one a SUMO edge (`dogu_S01` … `bati_S19`; 38 in total; `dogu` = east, `bati` = west).
- File: `sumo/network/mainroad_3lane_500m.net.xml`, segment table `…segments.json`.

## 3. Vehicles (Layer 2)

| Type | Share | Length × width | Top speed | Acceleration / braking (m/s²) |
|---|---|---|---|---|
| Car | 82% | 4.5 × 1.8 m | 180 km/h (the driver sets the limit) | 2.6 / 4.5 |
| Motorcycle | 4% | 2.2 × 0.8 m | 180 km/h | 4.0 / 7.0 |
| Bus | 4% | 12 × 2.55 m | 70 km/h | 1.0 / 3.5 |
| Truck | 6% | 9 × 2.5 m | 90 km/h | 1.0 / 4.0 |
| Semi-trailer | 4% | 16.5 × 2.55 m | 80 km/h | 0.6 / 3.5 |

Basis of the shares: ~135,000 motorcycles registered in Ankara / 2.78 million motor vehicles (≈5%, TÜİK 2024); KGM 2024:
buses 3.8% and heavy vehicles 21.6% of the vehicle-km on state roads (intercity) → about half of that on an urban arterial,
10% heavy (as in the "10% heavy vehicles" example of the Scenario Plan); truck:semi-trailer = 60:40. **Not calibrated with
counts of Eskişehir Road itself.**

## 4. Drivers (Layer 3)

Details: `docs/driver_definitions.md`. In short: calm / normal / aggressive (reckless) profiles, drivers distracted by a
phone (driverstate), reckless heavy vehicle drivers, motorcycles riding between lanes. **Chaos ratio** =
share of aggressive drivers.

## 5. SUMO models

| Model | Setting | What it does |
|---|---|---|
| Car following: **Krauss** | SUMO default, imperfect through `sigma` | chooses the speed from the vehicle ahead; collision-free safe speed |
| Lane changing: **SL2015** (sublane) | `--lateral-resolution 0.8` | lane changes with a lateral speed (not instant); motorcycles can ride between lanes |
| **driverstate** device | on distracted drivers | perception errors and late reactions (phone) |
| **SSM** device (safety) | on 20% of vehicles; TTC threshold 1.5 s, DRAC threshold 3 m/s², range 50 m | counts risky approaches |
| Collision check | `--collision.action warn`, `--collision-output` | records real collisions (the vehicles stay on the road) |
| Teleport | 300 s | a vehicle stuck for 300 s is removed (never happened) |
| Step | 0.5 s | |

## 6. Demand and durations

| Demand level | Vehicles/hour/direction (3 lanes) | Used in |
|---|---|---|
| low | 1800 | 1.1, 1.2 |
| medium | 3600 | 1.3, 1.4 |
| medium-high | 4400 | 1.7, half of the sweep |
| high | 5100 | 1.5, 1.6, half of the sweep |

Warm-up 600 s (not in the measures) → measurement 3600 s → emptying the road at most 1200 s. Vehicles enter at the start of
the road on the best lane at the highest speed (`departLane=best`, `departSpeed=max`).

## 7. Events (Layer 4)

**Sudden braking (1.7 and the sweep):** every 1.5–2.5 minutes per direction, at a random point in the middle of the road
(segments 8–12, ~3.5–6 km), **one vehicle in every lane** drops to 10 km/h within 2.5 s, drives slowly for 4 s and then
returns to normal (object on the road, speed camera, curiosity about an accident). Record: `events.csv`.

## 8. Measurement

| Record | Resolution | File | Use |
|---|---|---|---|
| Segment measurement (edgeData) | 500 m × 10 s | `segment_metrics.csv` | segment speeds, fundamental diagram |
| Cell measurement (E2 detectors) | 100 m × every lane × 10 s | `cell.xml.gz`, `cell_metrics.csv` | time–space, finding congestion/waves, figures per lane |
| Vehicle samples (FCD) | all vehicles, 10 s | `fcd.xml.gz` | measured chaos, vehicle type figures |
| Trips | per vehicle | `tripinfo.xml` | duration, speed, time loss, stops, wait before entering |
| Lane changes | every change, with its reason | `lanechanges.xml.gz` | lane-change map, passing on the right |
| Safety (SSM) | per conflict | `ssm.xml.gz` | TTC, DRAC, risk matrix |
| Collisions | every collision | `collisions.xml` | place, time, type of striking/struck vehicle |
| Trajectories (optional `--yorunge`) | every vehicle, 1 s | `trajectories.csv.gz` | trajectory diagram |
| Settings | per run | `manifest.json` | reproducibility (all settings + SUMO command) |

## 9. Definitions of the measures

| Measure | Definition |
|---|---|
| Mean travel time / speed | mean of the vehicles that depart in the measurement window |
| Time loss | time lost compared with free flow (SUMO `timeLoss`) |
| Speed std | standard deviation of the segment speeds over time and space |
| Congestion event | group of touching 100 m cells with a speed **< 50 km/h**, lasting **≥ 30 s** |
| Backward wave | the head of the event moves upstream (backwards) over time (stop-and-go wave) |
| Growing queue / stationary | the tail grows backwards but the head stays / neither moves |
| Amplitude | speed before the event − lowest speed in the event |
| Queue | total length of road slower than 30 km/h |
| TTC < 1.5 s | approach with less than 1.5 s to a collision; SSM type "111" (sublane artefact) excluded; per 100 vehicles with SSM |
| DRAC > 3 m/s² | approach that needs braking harder than 3 m/s² to avoid a collision |
| Emergency braking | number of brakings harder than the desired one, as counted by SUMO |
| Collision | SUMO's counter of real collisions |
| Wait before entering | time a vehicle waits outside the map until it can enter the road (`departDelay`) |
| Trigger of congestion | at most 60–90 s before the event starts, between 0.5 km ahead and 1 km beyond it: a collision → "collision", a sudden braking → "sudden braking", neither → "spontaneous" (density, lane changes, heavy vehicles) |

The wave definition and the thresholds are our own choice (open issue D-13 in the SRS; `defaults.json → olcum`).

## 10. Experimental design

1. **Seed experiment per scenario:** 1.1–1.7 × **10 seeds** (1–10). Goal: which scenario produces the most accidents /
   congestion, how much the results vary with the seed, the worst seeds. Runs one after another (not parallel; memory limit).
2. **Chaos sweep:** the same main road and the same sudden-braking event as 1.7; chaos **0, 0.2, 0.4, 0.6, 0.8, 1.0** ×
   demand **medium-high, high** × **3 seeds** = 36 runs. Goal: "does traffic come from chaos, or does it also form when
   everybody follows the rules?" `src/make_sweep.py` writes the scenarios into `scenarios/sweep/`.
3. **Trajectory runs of the worst seeds:** the seeds with the most congestion / collisions are run again with `--yorunge`
   (the same seed gives the same result) and the vehicle trajectories are drawn.

Commands:
```bash
./run.sh coklu 1.1 1.2 1.3 1.4 1.5 1.6 1.7 --seedler "1 2 3 4 5 6 7 8 9 10"
./run.sh coklu $(python3 src/make_sweep.py) --seedler "1 2 3"
python3 src/analysis/multi_run.py senaryo 1.1 1.2 1.3 1.4 1.5 1.6 1.7     # figures/multi_seed/
python3 src/analysis/multi_run.py tarama                                 # figures/chaos_sweep/
flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/simulation.py 1.7 --seed N --yorunge
python3 src/analysis/plots.py 1.7 --seed N                          # figures of one run (1–10)
```

## 11. Figures

**Every run** (`figures/<scenario>/uncontrolled_s<seed>/`): 1 time–space speed · 2 fundamental diagram · 3 segment
speeds · 4 travel times · 6 vehicle types (lane use, speed, time gap) · 7 time–space per lane ·
8 lane-change map · 9 effect of sudden braking (mean aligned to the event) · 10 trajectories (only with `--yorunge`).

**Many seeds** (`figures/multi_seed/`) and **chaos sweep** (`figures/chaos_sweep/`):
1 spread over the seeds · 2 where it builds up · 3 how it builds up (trigger, type, duration–depth, wave speed) ·
4 risk matrix (who endangers whom, effect of phones) · 5 chaos → traffic/safety curves · 6 chaos as input
→ measured behaviour · `summary.csv`, `worst_seeds.csv`.

**Comparison** (`figures/comparison/`): main measures of the scenarios for seed 1 and a chaos panel.

## 12. Data sources

| Data | Source | Used for |
|---|---|---|
| Number of motorcycles and vehicles in Ankara | TÜİK 2024 (via news): <https://www.trthaber.com/haber/ekonomi/trafikte-dengeler-degisti-5-ilde-motosiklet-zirvede-901263.html>, <https://www.cnbce.com/otomotiv/trafige-kayitli-arac-sayisi-2024te-yuzde-135-artti-h8729> | share of motorcycles |
| Vehicle-km by type | KGM Road Transport Statistics 2024: <https://www.kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Yayinlar/YayinPdf/KarayoluUlasimIstatistikleri2024.pdf> | share of buses and heavy vehicles |
| Trend of heavy vehicles | KGM heavy vehicle report 2015–2020: <https://www.kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Yayinlar/YayinPdf/KarayollarındaAgirTasitTrafigininveYukTasimacıligininOzellikleriveEğilimleri(2015-2020).pdf> | truck:semi-trailer ratio |
| Driver faults | EGM monthly bulletins 2023: <https://www.trafik.gov.tr/kurumlar/trafik.gov.tr/04-Istatistik/Aylik/202309/ekim23.pdf>; KGM accident summary 2023: <https://kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Trafik/TrafikKazalariOzeti2023.pdf> | speed and lane-change behaviour |
| Faulty lane changes | EGM, first 5 months of 2023: <https://haber.sol.org.tr/haber/egm-yilin-ilk-5-ayinda-207-bin-675-kaza-gerceklesti-1056-kisi-oldu-377214> | weaving behaviour |
| Speed tolerance | KTK Art. 51: <https://e-yasamrehberi.com/oto-rehberi/karayolu-hiz-sinirlari.html> | the normal driver's 8% over the limit |
| Phone use | EGM controls 2019/2020: <https://www.turkiyegazetesi.com.tr/yasam/cep-telefonu-kullanan-5-bin-surucuye-ceza-648725>, <https://www.trthaber.com/haber/turkiye/turkiye-genelinde-18-bin-surucuye-cep-telefonu-cezasi-492190.html> | share of distracted drivers |
| Turkish driver behaviour | Özkan & Lajunen (DBQ): <https://avesis.metu.edu.tr/yayin/47a180ad-79a9-412d-b109-3a2a34bcb1c4/a-new-addition-to-dbq-positive-driver-behaviours-scale> | direction of the aggressive profile |
| Scenario catalogue | `~/SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx` | definitions of 1.1–1.7 |

## 13. Assumptions and known limits

1. **No calibration:** demand levels, vehicle shares and driver parameters were not measured on Eskişehir Road.
2. **Entry effect:** vehicles appear at the start of the map. At high demand (1.5) the slow traffic on the first ~300 m
   is partly artificial (in reality the queue would stand on the road before the map); it is marked in the figures.
   The waiting time of vehicles that cannot enter is a separate measure (wait before entering).
3. **SSM and the sublane model:** SSM ignores the lateral position. Vehicles sharing a lane side by side (motorcycle +
   car) are counted as a "collision (type 111)"; these were removed from TTC. Still, a motorcycle riding between lanes can
   count as "following" the vehicle next to it, so the TTC/DRAC values of motorcycles may be
   too high. Real collisions come from SUMO's own record.
4. **The Krauss model is stable:** it damps small disturbances; with IDM/EIDM waves may grow more easily
   (README, "Open decision"). Krauss was used in this phase.
5. **No bottleneck in Category 1:** no ramps, junctions or lane drops; congestion can only come from sudden braking,
   collisions, density and driver behaviour.
6. **Randomness:** 10 seeds per scenario (3 in the sweep); one seed is not enough to generalise.
