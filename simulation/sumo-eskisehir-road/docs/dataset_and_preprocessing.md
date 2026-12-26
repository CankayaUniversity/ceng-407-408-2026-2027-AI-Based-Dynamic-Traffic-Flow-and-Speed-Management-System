# Dataset Description and Preprocessing — SUMO Eskişehir Road Project (v2)

*Last update: 26 Dec 2026 · Scope: Category 1 (1.1–1.7) and Category 2 (accidents), uncontrolled; Categories 3 (junctions), 4 (ramps) and 5 (changing demand) in the
last sections.* Related: `vehicle_and_driver_model.md`, `accident_model.md`, `tools_and_methods.md`.

## 1. Summary

| Property | Value |
|---|---|
| Type | **Simulated (synthetic) traffic data.** No real sensor/detector data. |
| Generator | SUMO 1.28 microscopic traffic simulator + TraCI (Python) |
| Place | Ankara Eskişehir Road, Ümitköy–Söğütözü, both directions (east 9.33 km, west 9.53 km), main road only |
| Spatial unit | 500 m segment (38: 19 per direction) and 100 m × lane cell (~190 cells × 3 lanes) |
| Time resolution | 10 s (segments, cells, vehicle samples); 1 s (optional trajectories); event based (trips, lane changes, conflicts, collisions, crash events) |
| Run length | 600 s warm-up + 3,600 s measurement (Category 2: 4,800 s) + at most 1,200 s drain |
| Runs (v2) | Category 1: 7 × 10 = 70 · Category 2: 21 × 10 = 210 · **280 runs** |
| Vehicles per run | ~3,600 (low demand) – ~10,200 (high demand) trips in the measurement window |
| Location | `outputs/<scenario>/uncontrolled_s<seed>/` |
| Reproducibility | `manifest.json` per run: all settings + full SUMO command; the same seed gives the same result |

**Experimental factors:** demand (1,800 / 3,600 / 4,400 / 5,100 veh/h/direction), driver mix and **chaos ratio**
(0–1), sudden braking (yes/no), accident (blocked lanes, duration), seed. Fixed: network, 3 lanes, limit 82 km/h,
11-class vehicle mix (`vehicle_and_driver_model.md` §2).

## 2. Raw inputs

| Input | Source | Note |
|---|---|---|
| Road geometry | OpenStreetMap → Eskişehir Road network of the earlier demo (`~/eskisehir_demo/eskisehir.net.xml`) | UTM 36 coordinates |
| Routes of both directions | verified main-road routes | checked by hand in the demo |
| Vehicle shares | TÜİK fleet 2024, Ankara registrations, taxi and service-vehicle counts | ASSUMPTION; not an Eskişehir Road count |
| Driver behaviour | EGM 2023 fault statistics, KTK art. 46/51, EGM phone inspections, Turkish DBQ studies, Knoop et al. 2008 (rubbernecking) | direction and size; not calibrated |
| Incident durations | Atlanta / TxDOT incident studies | 35 / 45 min |
| Scenario definitions | `SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx` → `scenarios/*.json` | |

## 3. Files and fields (every run folder)

### 3.1 Time series

**`segment_metrics.csv`** — segment × 10 s: `run_id` (`<scenario>_<controller>_s<seed>`), `sim_time_s` (end of
interval), `segment_id`, `direction`, `start_km`, `mean_speed_kmh` (empty when no vehicle), `flow_veh_h`,
`density_veh_km_lane`, `occupancy_pct`, `valid`.

**`cell_metrics.csv`** — 100 m cell × 10 s (weighted mean of the 3 lanes): `sim_time_s`, `cell_id`, `segment_id`,
`direction`, `start_km`, `mean_speed_kmh`, `density_veh_km_lane`. Per-lane raw values are in `cell.xml.gz`.

**`fcd.xml.gz`** — every vehicle × 10 s: `id`, `type` (vehicle class + driver profile), `speed` (m/s), `lane`,
`leaderGap` (m), `leaderSpeed`.

**`trajectories.csv.gz`** (only `--trajectories` runs) — every vehicle × 1 s: time, vehicle, type, direction, km,
speed, lane.

**`accident_timeline.csv`** (Category 2) — every 10 s: `queue_km`, `upstream_speed_kmh` (3 km before the scene),
`scene_speed_kmh`, `opposite_scene_speed_kmh`, `opposite_queue_km`.

### 3.2 Event records

| File | One row = | Fields |
|---|---|---|
| `tripinfo.xml` | one trip | depart/arrival time and lane, `departDelay`, `duration`, `routeLength`, `timeLoss`, `waitingTime`, `waitingCount`, `vType`, `speedFactor`, devices |
| `lanechanges.xml.gz` | one lane change | vehicle, type, time, from/to lane, `dir` (+1 left, −1 right), `reason`, gaps to leader/follower |
| `ssm.xml.gz` | one conflict (20% of vehicles) | ego and foe, `minTTC` (value, type, position), `maxDRAC` |
| `collisions.xml` | one collision record | time, lane, position, collider/victim and types, speeds |
| `events.csv` | one event | `run_id`, `sim_time_s`, `segment_id`, `event_type`, `vehicle`, `description` (sudden braking, accident_*, lane_blocked/reopened, merge_request, rubberneck) |
| `accident_merges.csv` | one merge out of the blocked lane | time, distance before the scene, vType, driver class, reason |
| `control_log.csv` | segment × 60 s | measured speed, raw and safe limit (always 82 when uncontrolled) |

### 3.3 Derived tables

| File | Content |
|---|---|
| `waves.csv` | every congestion event: direction, start/end, duration, kind (backward wave / growing queue / stationary), km range, lowest speed, amplitude, backward speed |
| `run_summary.json/.csv` | ~70 summary measures per run (+ ~35 `acc_*` in Category 2) |
| `vtypes.json` | incident behaviour of every vType (rubberneck share, filming, merge warning distance) |
| `figures/category1/summary.csv`, `figures/category2/summary.csv` | mean, std, min, max per scenario (Category 2 also extra delay vs. twin, runs not recovered) |
| `figures/category1/worst_seeds.csv` | seeds with the most collisions / congestion / queue |

## 4. Preprocessing

### 4.1 Road network (`src/build_network.py`)
1. **Cleaning (demo stage):** footways, 0 m loops, disconnected ramps and orphan nodes removed from the OSM network.
2. **Main road extraction:** edge centre lines along the two verified routes are joined into one polyline per
   direction; alignment, curvature and length are kept.
3. **Simplification:** ramps, side roads, junctions and auxiliary lanes removed (without ramps those lanes end in
   nothing and create artificial bottlenecks). Fixed 3 lanes, 82 km/h.
4. **Segmentation:** 500 m pieces, **each a single SUMO edge**, so the measured place and the place where a limit
   would apply are identical.
5. **Segment table** (`segments.json`): id, direction, index, start/end m, length, lanes, limit, upstream/downstream.
6. Built with `netconvert`; coordinates stay in UTM 36.

### 4.2 Demand and vehicles (`src/demand.py`)
- Every vehicle class × driver profile × attentive/distracted (heavy: rule-following/reckless × attentive/distracted)
  combination is written with its probability into one `vTypeDistribution`.
- Constant hourly flow per direction; vehicles enter in the best lane at the highest speed.

### 4.3 Time window and units
- **Warm-up dropped:** first 600 s (the road starts empty; crossing it takes ~7 min). Trips are assigned to the
  window by **departure time**.
- m/s → km/h, m → km. SUMO detectors average over 10 s.

### 4.4 Cell speeds
- One 100 m E2 lane-area detector per lane. Cell speed = mean of lane speeds **weighted by vehicle-seconds**;
  stopped vehicles included. A cell without vehicles is **empty (None)** = free flow, not zero speed.
- Cell density = vehicle-seconds / (interval × cell length × lanes).

### 4.5 Cleaning and filters

| Step | Why |
|---|---|
| SSM **type 111** records removed from TTC counts | the sublane model counts vehicles sharing a lane side by side (motorcycle + car) as a collision without looking at lateral position |
| `reason="sublane"` lane changes not counted | lateral shift inside a lane, not a lane change |
| Unfinished trips counted separately | they would bias mean travel time |
| Headway only for speed > 5 m/s with a leader within 150 m | headway undefined when stopped |
| Headway clipped at 6 s in figures | scale |
| First ~300 m marked as "entry zone" | vehicles are created there |
| Collisions: `collisions_moving` (> 2 m/s) and unique pairs reported | SUMO logs a touching pair every step; most records are slow touches in queues |
| Accident queue: the scene cell itself is not counted | the standing crash vehicle makes its own cell slow |
| Merges at the crash: only within 450 m of the scene | earlier lane changes are ordinary traffic |

### 4.6 Labels and derived features
- **Driver class** from the vType id (`car_aggressive_distracted` → aggressive, distracted; `truck_reckless` →
  heavy-reckless).
- **Congestion event:** cluster of cells < 50 km/h touching in time or space (diagonals included); < 30 s dropped.
- **Event kind:** head moves upstream → backward wave; only the tail grows → growing queue; neither → stationary.
- **Trigger:** collision / sudden braking / spontaneous (see `tools_and_methods.md` §9).
- **Lane-change reason:** `speedGain` + left → overtaking; `speedGain` + right → passing on the right; `keepRight` →
  return right; others → strategic/cooperative.
- **Measured chaos:** share above limit + 10%, share of headways < 1 s, left-lane share, heavy vehicles in the left
  lane, passing on the right.

### 4.7 Normalisation

| Measure | Normalised by |
|---|---|
| TTC, DRAC events | 100 SSM vehicles (SSM on 20%) |
| Emergency braking | 100 vehicles |
| Lane changes | 100 vehicle·km |
| Risk matrix | SSM vehicles of the row's driver class |
| Accident cost | the no-accident twin of the same seed |
| Multi-seed figures | mean per seed (± std) |

## 5. Limits
1. **Synthetic:** depends on the model (Krauss + SL2015/LC2013) and assumed parameters; not validated against real
   Eskişehir Road measurements.
2. **No bottleneck in Category 1:** most data is free/dense flow; Category 2 adds crash queues; ramps come in 3–4.
3. **Class imbalance:** collisions and waves are rare; zero in many runs.
4. **SSM ignores lateral position.**
5. **Entry effect** at high demand.

## Category 3 (junctions and side roads)

| Property | Value |
|---|---|
| Runs | 13 scenarios × 10 seeds + 1 working day × 3 + 24 volume combinations × 3 = **205** |
| Network | `sumo/network/corridor.net.xml`: 8.8 km east, 8.9 km west, 36 segments, 27 joining roads, 27 exits, real lane changes |
| Run length | 900 s warm-up + 3,600 s (sweep 2,700 s, day 56,700 s); vehicles still on the road at the end are counted with their delay so far |
| Extra files | `ramp_timeline.csv`, `ramp_metrics.csv`, `od_travel_times.csv`, `flows.json` (fields in `OUTPUTS_README.txt`) |
| Extra events | `phantom_brake`, `exit_road_jam_start/end`, `forced_lane_change`, `missed_turn` |
| Near misses | 10% of vehicles, whole road, every run |
| Empty `waves.csv` | no congestion event in that run (free-flowing scenarios), not missing data |

**Learning table** `outputs/dataset_category3.csv.gz` (`src/export_dataset.py`): 610,200 rows, one row = one segment and one minute. State: speed,
flow, density here, upstream and downstream, number of joins and exits, ramp queue. Action: speed limit. Targets: speed after 1 and 5 minutes,
jam (< 40 km/h) after 5 minutes. Split by seed (1–7 training, 8 validation, 9–10 test), never by row, because rows of one run are not independent.

## Category 4 (ramps, weaving, lane drop)

| Property | Value |
|---|---|
| Runs | 19 scenarios × 10 seeds + 16 volume combinations × 3 seeds = **238**, none with removed vehicles |
| Networks | `corridor_moto` (Category 3 road + motorcycle strip), `corridor_drop_moto` (4.5) |
| Run length | as Category 3 (sweep4: 2,700 s) |
| New in `run_summary.json` | `queue_speed_moto_kmh`, `queue_speed_car_kmh` (empty without a queue) |
| Lanes | the 1 m motorcycle strip is not counted in `mean_lanes`; in `fcd.xml.gz` it is the highest lane index of an edge |
| Controllers | `uncontrolled`, `rule`, `predictive` (folder name `<controller>_s<seed>`) |

**Learning table** `outputs/dataset_category4.csv.gz` (`python3 src/export_dataset.py 4`): 616,680 rows, same columns and split as
Category 3. 3.9% of the rows are jammed 5 minutes later (Category 3: 17%).

**Baselines on the test seeds (9–10)**, mean absolute error of the speed: persistence 2.40 km/h after 1 minute and 3.28 after 5 minutes;
damped trend 3.00 and 3.91 (Category 3: persistence 2.46 / 3.70, damped trend 3.03 / 4.27). A forecaster has to beat persistence.

## Category 5 (demand that changes over time)

Runs in `<outputs>/5.*` and `<outputs>/sweep5/*` (236). Same files as Categories 3–4, plus:

- `fcd_1s.xml.gz`: position of every vehicle every second (`fcd.xml.gz` keeps the 10 s samples with speed and gap)
- `trip_timeline.csv`: trips by start minute with their mean delay
- in `run_summary.json`: `sumo_time_loss_s`, `limit_changes`, `limit_reversals`, `reduced_limit_segmin`, `needless_limit_segmin`,
  `first_limit_min_east/west`. **`mean_delay_s` counts from the legal limit** (Categories 3–4: from the limit shown), see `time_varying_demand.md`.

The segments belong to road map version 2 (`sumo/network/corridor_v2.json`, 21 per direction), so segment ids do not match Categories 3–4.

**Learning table** `dataset_category5.csv.gz` (`python src/export_dataset.py 5`): 876,960 rows, same columns and split. 2.79% of the rows are jammed
5 minutes later. **Baseline on the test seeds (9–10):** persistence has a mean absolute error of 3.72 km/h after 5 minutes.
