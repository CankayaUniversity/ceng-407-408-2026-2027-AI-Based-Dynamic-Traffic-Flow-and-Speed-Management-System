# Dataset Description & Preprocessing

*SUMO Eskişehir Road Project · Last update: 29 November 2026 · Scope: Category 1 (1.1–1.7) and the chaos sweep,
all runs uncontrolled (fixed limit).* Related documents: `driver_definitions.md`, `tools_and_methods.md`.

---

## 1. Summary of the dataset

| Property | Value |
|---|---|
| Type | **Traffic data produced by simulation (synthetic).** No real sensor / detector data. |
| Producer | SUMO 1.28 microscopic traffic simulator + TraCI (Python) |
| Place | Ankara Eskişehir Road, Ümitköy–Söğütözü, both directions (east 9.33 km, west 9.53 km), main road only |
| Spatial unit | 500 m segment (38 segments: 19 per direction) and 100 m × lane cell (~190 cells × 3 lanes) |
| Time resolution | 10 s (segment, cell, vehicle samples); 1 s (optional trajectories); per event (trip, lane change, conflict, collision) |
| Length of a run | 600 s warm-up + 3600 s measurement + at most 1200 s to empty the road |
| Number of runs | 7 scenarios × 10 seeds = 70 · chaos sweep 12 groups × 3 seeds = 36 · **106 runs in total** |
| Vehicles per run | ~3,600 (low demand) – ~10,200 (high demand) trips (measurement window) |
| Rows per run (example: 1.4) | segment 17,800 · cell 88,000 · vehicle samples (FCD) ~1.2 million |
| Size | ~25–40 MB per run; ~3–4 GB in total |
| Location | `outputs/<scenario>/uncontrolled_s<seed>/` (sweep: `outputs/sweep/d<chaos>_<demand>/…`) |
| Reproducibility | `manifest.json` in every run: all settings + the full SUMO command; the same seed gives the same result |

**Variables (experimental factors):** demand (1800 / 3600 / 4400 / 5100 veh/h per direction), driver mix and
**chaos ratio** (0–1), sudden-braking event (yes/no), random seed. Constants: network, 3 lanes, limit 82 km/h,
vehicle mix (82% cars, 4% motorcycles, 4% buses, 6% trucks, 4% semi-trailers).

---

## 2. Raw inputs (used to produce the data)

| Input | Source | Note |
|---|---|---|
| Road geometry | OpenStreetMap → Eskişehir Road network of the earlier demo (`~/eskisehir_demo/eskisehir.net.xml`) | not downloaded again; coordinates in UTM 36 |
| Route of both directions | verified main road routes (`dogu_ana`, `bati_ana`) | checked by hand in the demo phase |
| Vehicle shares | TÜİK 2024 (motorcycles in Ankara), KGM 2024 vehicle-km | ASSUMPTION; not a count on Eskişehir Road |
| Driver behaviour | EGM 2023 fault statistics, KTK Art. 46/51, EGM phone controls, Turkish DBQ studies | direction and size only; not calibrated |
| Scenario definitions | `SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx` → `scenarios/*.json` | |

---

## 3. Files and fields of the dataset (every run folder)

Some field names are Turkish, because the recorded runs use them; the tables give their meaning.

### 3.1 Time series (main tables for machine learning / analysis)

**`segment_metrics.csv`** — segment × 10 s (fields of SRS Appendix A.1)

| Field | Unit | Description |
|---|---|---|
| `run_id` | — | `<scenario>_<control>_s<seed>` |
| `sim_time_s` | s | end of the interval |
| `segment_id`, `yon`, `bas_km` | —, —, km | segment id, direction, distance from the start of the road |
| `mean_speed_kmh` | km/h | mean speed on the segment; empty when there is no vehicle |
| `flow_veh_h` | veh/h | flow of vehicles leaving the segment |
| `density_veh_km_lane` | veh/km/lane | density |
| `occupancy_pct` | % | occupancy |
| `valid` | bool | is the measurement valid (reserved for the sensor-fault scenarios) |

**`cell_metrics.csv`** — 100 m cell × 10 s (weighted mean of the 3 lanes): `sim_time_s`, `hucre_id` (cell id),
`segment_id`, `yon` (direction), `km_bas` (start km), `mean_speed_kmh`, `density_veh_km_lane`. Raw values per lane are in
`cell.xml.gz` (E2 detector, every lane separately).

**`fcd.xml.gz`** — every vehicle × 10 s: `id`, `type` (vehicle type + driver profile), `speed` (m/s), `lane`,
`leaderGap` (distance to the vehicle ahead, m), `leaderSpeed`.

**`trajectories.csv.gz`** (only in runs with `--yorunge`) — every vehicle × 1 s: `t`, `arac` (vehicle), `tip` (type), `yon`
(direction), `km`, `hiz_kmh` (speed), `serit` (lane).

### 3.2 Event records

| File | One row = | Fields |
|---|---|---|
| `tripinfo.xml` | one trip | departure/arrival time and lane, `departDelay` (wait before entering), `duration`, `routeLength`, `timeLoss`, `waitingTime`, `waitingCount` (stops), `vType`, `speedFactor`, attached devices |
| `lanechanges.xml.gz` | one lane change | vehicle, type, time, from/to lane, direction (`dir`: +1 left, −1 right), `reason` (speedGain, keepRight, …), gaps to the vehicles ahead/behind |
| `ssm.xml.gz` | one conflict (on 20% of vehicles) | ego and other vehicle, `minTTC` (value, type, position), `maxDRAC` |
| `collisions.xml` | one collision | time, lane, position, striking/struck vehicle with type and speed |
| `events.csv` | one event | sudden braking (time, segment, vehicles, speed drop), online speed-drop warning |
| `control_log.csv` | segment × 60 s | measured speed, raw and safe limit (always 82 without control, `kontrol_yok`) |

### 3.3 Derived tables (output of the preprocessing)

| File | Content |
|---|---|
| `waves.csv` | every congestion event found: direction, start/end, duration, type (moving backwards / growing queue / stationary), km covered, lowest speed, amplitude, backward speed |
| `run_summary.json/.csv` | ~55 summary measures per run (trip, speed, throughput, speed std, queue, waves, TTC, collisions, emergency braking, lane changes, speed/time loss per vehicle type, measured chaos) |
| `figures/multi_seed/summary.csv` | mean, std, min, max and worst seed per scenario |
| `figures/multi_seed/worst_seeds.csv` | seeds with the most collisions / congestion / queue |

---

## 4. Preprocessing

### 4.1 Preparing the road network (`src/build_network.py`)
1. **Cleaning (demo phase):** footpaths, 0 m loops, unconnected ramps and orphan nodes were removed from the OSM
   network.
2. **Extracting the main road:** the centre lines of the edges along two verified routes were joined into one
   polyline per direction; route, curvature and length were kept.
3. **Simplification:** ramps, side roads, junctions and auxiliary entry/exit lanes were removed (without ramps these
   lanes end in nothing and made an artificial bottleneck at every ramp). Constant 3 lanes per direction,
   limit 82 km/h.
4. **Segments:** each direction was cut into 500 m pieces (the last one is 0.5–1.5 segments long); **every segment is
   one SUMO edge**, so the place that is measured is exactly the place where the limit applies.
5. **Segment table** (`segments.json`): id, direction, order, start/end m, length, lanes, limit,
   upstream/downstream neighbour (graph structure).
6. The network was built with `netconvert`; the coordinates stay in UTM 36 (normalisation off).

### 4.2 Demand and vehicles (`src/demand.py`)
- The combinations vehicle type × driver profile × attentive/distracted (for heavy vehicles: law-abiding/reckless ×
  attentive/distracted) were written with their probabilities into one `vTypeDistribution` (up to 25 subtypes).
- A constant hourly flow (`flow`) per direction; vehicles enter on the best lane at the highest speed.

### 4.3 Time window and units
- **The warm-up is dropped:** the first 600 s (the road starts empty; crossing the corridor once takes ~7 min). Only the
  measurement window (600–4200 s) enters the measures. Trips belong to the window by their **departure time**.
- Units: m/s → km/h; length m → km.
- Aggregation: SUMO detectors average over 10 s; the controller sees 60 s means.

### 4.4 Computing the cell speeds
- A 100 m E2 area detector on every lane. Cell speed = mean of the lane speeds, **weighted by vehicle-seconds
  (sampledSeconds)**. Standing vehicles are included (a jam does not look empty).
- A cell/segment without vehicles = **empty (None)**, taken as "free flow" (not as speed zero).
- Cell density = vehicle-seconds / (interval × cell length × number of lanes).

### 4.5 Cleaning and filters
| Step | Reason |
|---|---|
| SSM records of **type 111** ("collision") were left out of the TTC count | with the sublane model, vehicles that share a lane side by side (motorcycle + car) are counted as a collision without looking at the lateral position; real collisions come from SUMO's own record |
| Lane changes with `reason="sublane"` were not counted | a sideways shift inside the lane, not a real lane change |
| Unfinished / vaporised trips were counted separately (`bitmeyen_yolculuk`) | so that they do not distort the mean travel time |
| Time gap only for speed > 5 m/s and a leader within 150 m | the time gap of a standing vehicle is undefined; a vehicle without a leader is in free flow |
| Time gaps were cut at 6 s in the figures | so that the long tail does not distort the scale |
| The first ~300 m of the road were marked as "entry zone" | vehicles appear on the map here; in dense demand part of the congestion here is artificial |

### 4.6 Labels and derived features
- **Driver class:** from the vehicle type name (`otomobil_agresif_dikkatsiz` → aggressive, distracted; `kamyon_deli` → reckless heavy vehicle).
- **Congestion event:** groups of cells with a speed < 50 km/h that touch each other in time or space (diagonals
  included); groups shorter than 30 s are dropped as noise.
- **Event type:** a backward wave if the head of the event moves backwards over time; a growing queue if only the tail
  gets longer; stationary if neither moves. Amplitude = speed before the event − lowest speed; propagation speed = backward speed of the head.
- **Trigger:** at most 60–90 s before the event, between 0.5 km ahead and 1 km beyond it: a collision →
  "collision", a sudden braking → "sudden braking", neither → "spontaneous".
- **Reason of a lane change:** `speedGain` + to the left → overtaking; `speedGain` + to the right → speeding up on the right
  (passing on the right); `keepRight` → returning to the right; others → mandatory/cooperative.
- **Measured chaos indicators:** share above limit+10%, share with a time gap below 1 s, share in the left lane, share of
  heavy vehicles in the left lane, share of passing on the right (from FCD and the lane-change record).

### 4.7 Normalisation
| Measure | Normalised by |
|---|---|
| TTC, DRAC events | 100 vehicles with SSM (SSM is on 20% of vehicles) |
| Emergency braking | 100 vehicles |
| Lane changes | 100 vehicle-km |
| Risk matrix | number of vehicles with SSM of the driver class in the row |
| Multi-seed figures | mean per seed (± std) |

---

## 5. Limits of the dataset

1. **Synthetic:** all values depend on the simulation model (Krauss + SL2015) and the assumed parameters;
   they were not validated with measurements of the real Eskişehir Road.
2. **No bottleneck in Category 1:** there is little congestion; the dataset is mostly free/dense flow and has
   few examples of heavy congestion (this grows with the accident and ramp categories).
3. **Class imbalance:** collisions and waves are rare; many runs have none.
4. **SSM ignores the lateral position:** TTC/DRAC values caused by motorcycles may be too high.
5. **Entry effect:** at high demand, vehicles that cannot enter the map wait outside (this wait is a separate measure).
