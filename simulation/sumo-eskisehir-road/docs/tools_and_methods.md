# Tools, Models, Data and Method — SUMO Eskişehir Road Project (v2)

*Last update: 13 Dec 2026 · Scope: Category 1 (1.1–1.7, main road only), Category 2 (2.1–2.6, accidents) and the
chaos sweep. Simulation only: no speed control (VSL/MARL) is applied; every run is "uncontrolled".*
Related: `vehicle_and_driver_model.md`, `accident_model.md`, `dataset_and_preprocessing.md`.

## 1. Software

| What | Version / note | Used for |
|---|---|---|
| SUMO (Eclipse) | 1.28.0, Flatpak `org.eclipse.sumo` | traffic simulation |
| TraCI | ships with SUMO 1.28 | controls the simulation step by step from Python (events, crashes, rubbernecking, measurement, trajectories) |
| sumolib | ships with SUMO 1.28 | reads the network |
| Python (simulation) | Python 3 inside the Flatpak | `src/simulation.py` |
| Python (analysis) | system Python 3 + matplotlib + numpy | metrics and figures |
| Entry point | `run.sh` | `network`, `sim`, `plots`, `compare`, `multi`, `analyse` |

## 2. Road network (layer 1)
- Source: the Eskişehir Road (Ümitköy–Söğütözü) map of the earlier demo (OSM based).
- Categories 1–2 use **the main road only**: no ramps, side roads or junctions. Fixed **3 lanes** per direction,
  3.2 m wide, legal limit **82 km/h**.
- Eastbound (Ümitköy → Söğütözü) 9.33 km, westbound (Söğütözü → Ümitköy) 9.53 km.
- Split into **500 m segments**, one SUMO edge each (`east_S01` … `west_S19`; 38 in total).
- Files: `sumo/network/mainroad_3lane_500m.net.xml`, segment table `…segments.json`.

## 3. Vehicles (layer 2)
11 classes: car, light commercial van, taxi, shuttle midibus, dolmuş, motorcycle, courier motorcycle, city bus,
articulated bus, truck, semi-trailer (ambulance defined, not in the mix). Shares, sizes and sources:
`vehicle_and_driver_model.md` §2.

## 4. Drivers (layer 3)
Calm / normal / aggressive ("crazy") / cautious profiles, phone-distracted drivers (driverstate), reckless
heavy-vehicle drivers, professional drivers with doubled aggressive share, lane-filtering motorcycles, and the
incident behaviours rubbernecking and merge timing. **Chaos ratio** = share of aggressive drivers.
Details: `vehicle_and_driver_model.md`.

## 5. SUMO models

| Model | Setting | What it does |
|---|---|---|
| Car following: **Krauss** | SUMO default, imperfect through `sigma` | chooses a collision-free safe speed behind the leader |
| Lane changing: **SL2015** (sublane) | `--lateral-resolution 0.8`; **off in Category 2** (LC2013) | lane changes with lateral speed; motorcycles filter between lanes |
| **driverstate** device | on distracted drivers | perception errors and late reactions (phone) |
| **SSM** device | 20% of vehicles; TTC threshold 1.5 s, DRAC 3 m/s², range 50 m | counts dangerous approaches |
| Collisions | `--collision.action warn`, `--collision-output` | logs real collisions (vehicles stay on the road) |
| Teleport | 300 s (Category 2: 600 s) | a vehicle stuck that long is removed; crashed vehicles are protected by a stop |
| Step | 0.5 s | |

## 6. Demand and durations

| Level | veh/h per direction (3 lanes) | Scenarios |
|---|---|---|
| low | 1,800 | 1.1, 1.2, 2.1 |
| medium | 3,600 | 1.3, 1.4, 2.2, 2.3 |
| medium-high | 4,400 | 1.7, 2.6, half of the sweep |
| high | 5,100 | 1.5, 1.6, 2.4, 2.5, half of the sweep |

Check against data: ABB counted 37–49 thousand vehicles per day on the Eskişehir Road in one week of Dec 2025, and a
peak load of 1,850–2,100 veh/h per lane is reported at Söğütözü; our "high" (1,700 veh/h per lane) is just below that.

Warm-up 600 s (not measured) → measurement 3,600 s (Category 2: 4,800 s) → drain at most 1,200 s. Vehicles enter at
the start of the map in the best lane at the highest possible speed (`departLane=best`, `departSpeed=max`).

## 7. Events (layer 4)
- **Sudden braking** (1.7 and sweep): in each direction every 1.5–2.5 min, at a random point in the middle of the road
  (segments 8–12, ~3.5–6 km), **one vehicle in every lane** brakes to 10 km/h in 2.5 s, drives slowly for 4 s, then
  speeds up again (an object on the road, a speed camera, curiosity).
- **Accident** (Category 2): see `accident_model.md`.
All events are logged in `events.csv`.

## 8. Measurement

| Record | Resolution | File | Used for |
|---|---|---|---|
| Segment data (edgeData) | 500 m × 10 s | `segment_metrics.csv` | segment speeds, fundamental diagram |
| Cell data (E2 detectors) | 100 m × every lane × 10 s | `cell.xml.gz`, `cell_metrics.csv` | time–space plots, congestion/wave detection, accident queue |
| Vehicle samples (FCD) | all vehicles, 10 s | `fcd.xml.gz` | measured chaos, vehicle-class figures |
| Trips | per vehicle | `tripinfo.xml` | travel time, speed, time loss, stops, insertion delay |
| Lane changes | every change, with reason | `lanechanges.xml.gz` | lane-change map, passing on the right, merges at the crash |
| Safety (SSM) | per conflict | `ssm.xml.gz` | TTC, DRAC, risk matrix |
| Collisions | every collision | `collisions.xml` | place, time, types |
| Events | every event | `events.csv` | sudden braking, crash, merge requests, rubbernecking |
| Accident timeline | 10 s | `accident_timeline.csv`, `accident_merges.csv` | queue, speeds, merges |
| Trajectories (`--trajectories`) | every vehicle, 1 s | `trajectories.csv.gz` | trajectory diagram |
| Settings | per run | `manifest.json`, `vtypes.json` | reproducibility (all settings + SUMO command) |

## 9. Measure definitions

| Measure | Definition |
|---|---|
| Mean travel time / speed | mean over vehicles departing in the measurement window |
| Time loss | time lost compared to free flow (SUMO `timeLoss`) |
| Speed std | standard deviation of segment speeds in time–space |
| Congestion event | cluster of touching 100 m cells with speed **< 50 km/h**, lasting **≥ 30 s** |
| Backward wave | the head of the event moves upstream over time (stop-and-go) |
| Growing queue / stationary | tail grows upstream but head stays / nothing moves |
| Amplitude | speed before the event − lowest speed in it |
| Queue | total road length with speed < 30 km/h |
| TTC < 1.5 s | approach with less than 1.5 s to collision; SSM type "111" (sublane artefact) excluded; per 100 SSM vehicles |
| DRAC > 3 m/s² | approach needing braking harder than 3 m/s² |
| Emergency braking | SUMO count of braking harder than wanted |
| Collisions / collisions while moving | SUMO collision records / those where a vehicle was faster than 2 m/s (7 km/h) |
| Insertion delay | time a vehicle waits outside the map before it can enter (`departDelay`) |
| Congestion trigger | collision → "collision", sudden braking → "sudden braking", at most 60–90 s before, from 0.5 km before to 1 km after the event; else "spontaneous" |
| Accident measures | `accident_model.md` §7 |

The wave definition and thresholds are our choice (`defaults.json → measurement`).

## 10. Experiment design

1. **Category 1 seed experiment:** 1.1–1.7 × **10 seeds** (1–10). v2 reruns it with the new 11-class vehicle mix.
2. **Category 2 accident experiment:** 16 accident variants (2.1–2.4 × R/M/L, 2.5–2.6 × RM/ML) + 5 no-accident twins,
   × 10 seeds = 210 runs; seed 1 with trajectories. The crash's own cost = crash run − twin of the same seed.
3. **Chaos sweep** (Category 1, not rerun in v2 yet): same road and sudden braking as 1.7; chaos 0–1 × demand
   medium-high/high × 3 seeds.
Runs are sequential (memory limit; never in parallel).

```bash
./run.sh multi 2.1_none 2.1_R 2.1_M 2.1_L ... --seeds "1 2 3 4 5 6 7 8 9 10"
./run.sh multi 1.1 1.2 1.3 1.4 1.5 1.6 1.7 --seeds "1 2 3 4 5 6 7 8 9 10"
./run.sh analyse category2            # figures/category2/
./run.sh analyse category1            # figures/category1/
./run.sh plots 2.4_M --seed 1     # one run (figures 1–11)
```

## 11. Figures

**Every run** (`figures/<scenario>/uncontrolled_s<seed>/`): 1 time–space speed · 2 fundamental diagram · 3 segment
speeds · 4 travel times · 6 vehicle classes · 7 time–space per lane · 8 lane-change map · 9 sudden-braking effect ·
10 trajectories (only with `--trajectories`) · **11 accident** (zoomed time–space, queue and speed with phases,
opposite-side rubbernecking, merge distances by driver class). Every figure title says what question it answers and
"how to read" it; arrows (↑/↓) say which direction is better.

**Category 1** (`figures/category1/`) and **sweep** (`figures/chaos_sweep/`): 1 seed distribution · 2 where it builds up ·
3 how it builds up · 4 risk matrix · (sweep) 5 chaos effect · 6 measured chaos · `summary.csv`, `worst_seeds.csv`.

**Category 2** (`figures/category2/`): 1 crash impact (incl. extra delay vs. twin) · 2 queue over time · 3 which lane ·
4 rubbernecking · 5 merging · 6 safety · `summary.csv`.

## 12. Data sources
See the source lists of `vehicle_and_driver_model.md` and `accident_model.md`; scenario catalogue:
`~/SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx`.

## 13. Assumptions and known limits
1. **No calibration:** demand levels, vehicle shares and driver parameters are not measured on the Eskişehir Road.
   For a real digital twin the next inputs would be classified counts and loop/camera speeds (KGM, ABB).
2. **Entry effect:** vehicles appear at the start of the map; at high demand slowing in the first ~300 m is partly
   artificial (marked in the figures); vehicles that cannot enter wait outside (insertion delay).
3. **SSM and the sublane model:** SSM ignores lateral position; type 111 is excluded, but motorcycle TTC/DRAC may
   still be too high.
4. **Krauss is stable:** it damps small disturbances; IDM/EIDM may grow waves more easily (open decision).
5. **No bottleneck in Category 1:** congestion needs sudden braking, collisions, density or driver behaviour.
6. **Category 2 without sublane model:** no lane filtering at crashes (`accident_model.md` §6).
7. **Randomness:** 10 seeds per scenario (sweep 3); one seed is not enough to generalise.

## 14. Category 3 additions

- **Programs:** `build_corridor.py` (network), `check_corridor.py` (junction test), `corridor_demand.py` (who enters and leaves where),
  `corridor_sim.py` (simulation), `analysis/corridor_metrics.py` (measures), `phantom.py` (phantom jam), `analysis/category3.py` (figures).
- **Delay** = travel time lost against the driver's own free speed + time waited before entering the map.
- **Main-road speed** = vehicle-kilometres / vehicle-hours, so slow places count with the time really spent there.
- **Jammed:** below 30 km/h in 100 m cells (length of jam), below 40 km/h in 500 m segments (share of time).
- **Control comparison:** difference per seed, mean of 10 seeds, 95% t-interval.
- **Phantom experiment:** IDM car following; everything else uses Krauss.

## 15. Category 4 additions

- **Programs:** `build_lane_drop.py` (3 → 2 lane network), `build_filter_lane.py` (motorcycle strip), `filtering.py` (strip speed every 5 s),
  `make_ramp_scenarios.py`, `run_category4.sh`, `analysis/category4.py` (summary figures), `analysis/run_figures.py` (eight figures per run, Categories 3 to 5),
  `control/controllers.py: Predictive`.
- **Certainty of a difference:** `figures/category4/paired.csv`, difference per seed, mean of 10 seeds, 95% t-interval; a difference is called
  certain when the interval does not contain zero.
- **Lane changes per reason** (`7_lane_changes_and_safety.png`): SUMO's reason field; strategic = must change (exit, merge, lane ends),
  speedGain = to drive faster, the rest = keep right or make room.
- **Near misses along the road:** the position of the minimum TTC is matched to the nearest point of the main road (within 25 m).

