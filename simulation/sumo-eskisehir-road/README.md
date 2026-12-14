# SUMO Simulation of the Ankara Eskişehir Road — v2 (Week 2: Accidents)

**CENG 407/408 — AI-Based Dynamic Traffic Flow and Speed Management System**

A parametric SUMO simulation of the Eskişehir Road in Ankara (Ümitköy – Söğütözü, both directions), built as a
**digital twin**. The data are synthetic, but every input should copy the real road as closely as data allow:
geometry, lanes, speed limits, traffic and drivers. Every remaining assumption is listed in
[Limitations](#limitations).

Version 2 adds **Category 2: accidents and obstructions (scenarios 2.1–2.6)**. It also adds an **11-class vehicle
mix** and two "nobody is a perfect driver" behaviours: **rubbernecking** in both directions and **late merging**
at a blocked lane.

> **Status (14 Dec 2026): simulation phase, week 2 complete.**
> - 210 runs: 21 scenarios × 10 seeds.
> - All runs use fixed speed limits, with no speed control.
> - Week 1 (Category 1, normal traffic) results with the old 5-class mix are in the original project.
> - Next steps: calibration with KGM/ABB data, the week-1 rerun with the v2 mix, and week 3 (Category 3: junctions
>   and aggressive merging from side roads).

**Contents**
- [Key findings](#key-findings)
- [What is new in v2](#what-is-new-in-v2)
- [Layout](#repository-layout)
- [How to run](#how-to-run)
- [Accident design](#accident-design)
- [Results](#results-week-2-accidents)
- [Summary figures](#summary-figures-10-seeds)
- [Example run explained](#one-run-explained-24-middle-lane-seed-1)
- [All figures](#all-figures-per-scenario-seed-1)
- [Comparison with real data](#first-comparison-with-real-data)
- [Limitations](#limitations)
- [Documentation](#documentation)
- [Sources](#sources)

---

## Key findings

A crash blocks one or two eastbound lanes 5.25 km after Ümitköy. Every crash run is compared with a **twin**: the
same seed and the same traffic without the crash. The difference is the crash's own cost.

- **Traffic volume decides everything.**
  - Light traffic (2.1): a one-lane crash costs almost nothing. The queue stays under 0.1 km and the extra delay
    under 10 veh·h.
  - Medium traffic with calm drivers (2.2): ~4 km queue and 400–700 veh·h.
  - Heavy traffic (2.4): 7.1–7.6 km queue, which reaches **~2 km past Ümitköy**, and 1,250–1,600 veh·h. The queue
    needs 42–45 min after clearance to disappear.
- **Two lanes blocked for 45 min (2.5)** is the worst case. The queue reaches 11 km, ~5.8 km past Ümitköy, with
  ~2,000 veh·h of extra delay. In none of the 10 seeds had the queue dissolved by the end of the simulation.
- **Opening one lane early helps (2.6).** When the middle lane reopens after 20 min, the queue stops at 6.9 km and is
  gone ~31 min after clearance.
- **The middle lane is the worst lane to lose in dense traffic.** Its drivers leave to both sides, mostly at the
  last moment, and the flow past the crash is the lowest.
  - 2.2: 717 veh·h vs 411 for the right lane (+74%).
  - 2.4: 1,603 vs 1,250 (+28%).
  - In light traffic it is the easiest lane to lose.
- **Aggressive drivers keep traffic moving but are much less safe.** 2.3 has the same traffic as 2.2 but aggressive
  drivers.
  - With short headways, two lanes carry ~3,500 veh/h and almost no queue forms (0.15–0.35 km).
  - Near misses are 4–10× higher, and there are 5–7 collisions while moving per run compared with about 1.
- **Rubbernecking on the opposite carriageway is a real cost.** No lane is blocked there, yet speed drops 3.5–7 km/h,
  or 18 km/h with aggressive, filming drivers. In heavy traffic this alone builds a 3.5–4.2 km queue and costs
  260–360 veh·h, about a fifth of the crash-side delay.
- **Zipper merging in queues.** In a standing queue 56–90% of drivers leave the blocked lane in the last 50 m,
  calm drivers included, because the queue carries everyone to the front.

---

## What is new in v2

| Topic | Week 1 | v2 |
|---|---|---|
| Vehicle classes | car 82%, motorcycle 4%, bus 4%, truck 6%, semi-trailer 4% | **11 classes:** car 66.5%, light commercial van 10%, taxi 4%, shuttle (servis) 3%, dolmuş 1%, motorcycle 3%, courier motorcycle 1.5%, city bus 3%, articulated bus 1%, truck 4.5%, semi-trailer 2.5% |
| Professional drivers | – | Taxi, dolmuş, shuttle and courier drivers are aggressive twice as often as the scenario's chaos ratio. |
| Rubbernecking | – | Drivers slow down to look at a crash, **also on the opposite carriageway**: calm 15%, normal 30%, aggressive 50%, heavy vehicles 20% (reckless 40%). Phone users look 1.5× as often and film it, which means slower and longer. |
| Merge timing | – | A driver notices a blocked lane at calm 300 m, normal 150 m, aggressive 40 m. Calm drivers leave the lane early; aggressive ones dive in at the last moment. |
| Accidents | – | 16 crash variants (right / middle / left lane, two-lane closures, staged clearance) and 5 no-crash twins, 10 seeds each |
| Road | Ümitköy – Söğütözü (~9.3 km) | For 2.2, 2.4, 2.5 and 2.6 the eastbound road is **extended 20 km beyond Ümitköy** with the real D200 geometry (OpenStreetMap) and **real speed limits** (82 km/h for 6.9 km, then 110 km/h) |
| Measures | speed, flow, density, waves, safety | Adds: queue length and growth, dissipation, recovery, discharge flow, opposite-side speed drop and queue, rubberneckers, merge distance, **extra delay vs. the twin** |
| Safety measurement (SSM) | whole road | Only around the crash. In long queues SUMO's SSM kept every encounter in memory and passed 4 GB per run. |
| Figures | – | Every figure states its question, how to read it and which direction is better (↑/↓). There are 6 ten-seed summary figures and 9 figures per run. |
| Code and outputs | partly Turkish | **All English** |

Details and sources: [`docs/vehicle_and_driver_model.md`](docs/vehicle_and_driver_model.md),
[`docs/accident_model.md`](docs/accident_model.md).

## Repository layout

```
run.sh              single entry point (see below)
scenarios/          defaults.json + one JSON file per scenario (1.x, 2.x); sweep/ = chaos sweep
src/
  build_network.py    layer 1  road network (main road, 500 m segments; optional 20 km OSM extension beyond Ümitköy)
  vehicles.py         layer 2  11 vehicle classes
  drivers.py          layer 3  driver profiles, distraction, rubbernecking share, merge warning distance
  demand.py                    vehicle class × driver profile × demand -> SUMO route file
  events.py           layer 4  sudden braking, accident (lane blocking, merging, rubbernecking, clearance)
  control/            layer 5  speed controllers (not used in this phase)
  simulation.py                runs one scenario with SUMO + TraCI
  make_accident_scenarios.py   writes the Category 2 scenario files
  make_sweep.py                writes the chaos-sweep scenarios
  analysis/           metrics, wave detection, per-run figures, multi-seed analysis, reports
    make_week2_report.py       -> Week2_results_summary.pdf (English, not in the repo)
sumo/               network/ (generated networks, segment tables, source/ = OSM extension data), textures/, gui_settings.xml
outputs/            raw run outputs, outputs/<scenario>/uncontrolled_s<seed>/ (not in git: ~19 GB, shared as a zip)
figures/            figures/<scenario>/uncontrolled_s1/ = per-run figures; figures/week2/ = 10-seed analysis + summary.csv
docs/               vehicle and driver model, accident model, tools and methods, dataset and preprocessing
OUTPUTS_README.txt  description of every raw output file (shipped with the output zip)
```

## How to run

SUMO 1.28 (Flatpak `org.eclipse.sumo`) runs the simulation. The system Python with matplotlib and numpy draws the
figures. The two PDF reports also need `reportlab`.

```bash
python3 src/make_accident_scenarios.py                       # writes scenarios/2.x_*.json
./run.sh sim 2.4_M --seed 1 --trajectories                   # one run -> outputs/ + figures/ (incl. 11_accident.png)
./run.sh sim 2.4_M --gui                                     # watch it in sumo-gui
./run.sh multi 2.4_none 2.4_R 2.4_M 2.4_L --seeds "1 2 3"    # many seeds, sequential
./run.sh analyse week2                                       # -> figures/week2/
./run.sh plots 2.4_M --seed 1                                # redraw the figures of one run
python3 src/analysis/make_week2_report.py                    # English summary PDF
```

Runs are deterministic: the same scenario and seed give the same result. Every run folder stores `manifest.json`
with all settings and the exact SUMO command. One Category 2 run needs about 1 GB of memory and 2–14 minutes. The
210 runs took ~5 hours with 4 parallel workers.

## Accident design

| Code | Situation | Demand (veh/h per direction) | Drivers | Variants | Map | Blocked |
|---|---|---|---|---|---|---|
| 2.1 | one-lane crash, calm traffic | 1,800 | calm | R · M · L | 10 km | 35 min |
| 2.2 | one-lane crash, medium demand | 3,600 | calm | R · M · L | 30 km | 35 min |
| 2.3 | one-lane crash, aggressive drivers | 3,600 | aggressive | R · M · L | 10 km | 35 min |
| 2.4 | one-lane crash, heavy mixed traffic | 5,100 | mixed (30/50/20) | R · M · L | 30 km | 35 min |
| 2.5 | major crash, two lanes | 5,100 | mixed | RM · ML | 30 km | 45 min |
| 2.6 | staged clearance and recovery | 4,400 | mixed | RM · ML | 30 km | 2 lanes 20 min → 1 lane 15 min → open |

R = right lane, M = middle, L = left. RM = right + middle (left stays open); ML = middle + left (right stays open).
Mixed drivers = 30% calm, 50% normal, 20% aggressive.

- **Place:** eastbound (towards Söğütözü), 5.25 km after Ümitköy. The westbound carriageway passes the same point
  across the median. No lane is blocked there; only rubbernecking acts.
- **Crash mechanics:**
  - The first vehicle(s) in the chosen lane(s) brake at 7.5 m/s² and stop, which blocks the lane until clearance.
  - Drivers in the blocked lane notice it at their own warning distance. They slow to ≤ 40 km/h at a comfortable
    2 m/s² and merge when SUMO's lane-change model finds a gap; no lane change is forced.
  - Rubbernecking drivers slow to 55–80% of their speed for 3–6 s, but never below 15 km/h.
- **Durations** follow incident statistics:
  - One-lane crashes: 35 min (Atlanta mean 39 / median 35 min; TxDOT 34.6 min).
  - Two-lane crashes: 45 min (Atlanta 46 min).
- **Twins:** every scenario has a no-crash twin with the same demand, drivers and seeds. The same seed creates the
  same vehicles, so "crash run − twin run" isolates the crash's own cost. The twin of 2.5 is 2.4_none.
- **Road extension:** in seed-1 tests the queues of 2.2 (4.5 km) and 2.4 (5.2 km) reached the start of the map at
  Ümitköy. For 2.2, 2.4, 2.5 and 2.6 (and their twins) the eastbound road therefore continues 20 km further west
  along the real D200 (Dumlupınar Bulvarı) from OpenStreetMap.
  - Real speed limits: 82 km/h for the first 6.9 km before Ümitköy, 110 km/h beyond.
  - The main road keeps 3 lanes. The 4–5 lanes OSM shows at interchanges are auxiliary lanes and are dropped.
  - The crash sits at km 25.3 of that map. Warm-up is 30 min and the crash starts at minute 40.
  - 2.1 and 2.3 have short queues and stay on the original 10 km map, where the crash starts at minute 20.
- **Sublane model off** in Category 2. SUMO's SL2015 gridlocked at a lane closure: waiting vehicles half-blocked the
  open lanes. Week 1 keeps it on.
- **SSM limited** to the crash area: 2 km before to 0.5 km after it, plus the opposite side within 700 m.

## Results: week 2 (accidents)

The table shows the mean of 10 seeds.
- **Queue:** road slower than 30 km/h before the crash.
- **Not gone:** the queue was still there when the simulation ended.
- **Extra delay:** vehicle-hours lost compared with the same seed without a crash.
- **Late merges:** share of drivers leaving the blocked lane in the last 50 m.
- **Near misses:** TTC < 1.5 s around the crash, with 20% of vehicles equipped.
- **Collisions moving:** SUMO collisions above 7 km/h on the whole road.

All measures with standard deviations, min and max are in [`figures/week2/summary.csv`](figures/week2/summary.csv).

| Run | Blocked | Max queue (km) | Queue gone after clearance (min) | Extra delay, crash side (veh·h) | Flow past crash before → during (veh/h) | Opposite: speed drop (km/h) / queue (km) | Extra delay, opposite (veh·h) | Late merges | Near misses | Collisions moving |
|---|---|---|---|---|---|---|---|---|---|---|
| 2.1 | right | 0.09 | 0 | 8 | 1,812 → 1,778 | 3.7 / 0.0 | ≈ 0 | 13% | 64 | 0.2 |
| 2.1 | middle | 0.01 | 0 | 2 | 1,815 → 1,799 | 3.5 / 0.0 | ≈ 0 | 3% | 2 | 0.0 |
| 2.1 | left | 0.08 | 0 | 9 | 1,815 → 1,774 | 3.6 / 0.0 | ≈ 0 | 24% | 88 | 0.5 |
| 2.2 | right | 4.07 | 16 | 411 | 3,617 → 2,158 | 6.8 / 0.0 | ≈ 0 | 56% | 51 | 0.5 |
| 2.2 | middle | 4.62 | 21 | 717 | 3,622 → 1,589 | 6.6 / 0.0 | ≈ 0 | 89% | 134 | 0.5 |
| 2.2 | left | 3.85 | 16 | 491 | 3,612 → 2,006 | 6.6 / 0.1 | ≈ 0 | 57% | 52 | 1.1 |
| 2.3 | right | 0.35 | 0 | 33 | 3,602 → 3,488 | 17.9 / 0.1 | ≈ 0 | 14% | 553 | 4.8 |
| 2.3 | middle | 0.15 | 0 | 16 | 3,602 → 3,563 | 17.9 / 0.1 | ≈ 0 | 20% | 467 | 7.1 |
| 2.3 | left | 0.35 | 1 | 36 | 3,597 → 3,480 | 17.9 / 0.0 | ≈ 0 | 16% | 570 | 5.6 |
| 2.4 | right | 7.27 | 41 | 1,250 | 5,049 → 2,541 | 6.8 / 3.6 | 269 | 59% | 140 | 5.7 |
| 2.4 | middle | 7.57 | 45 | 1,603 | 4,907 → 1,893 | 7.0 / 3.5 | 260 | 86% | 208 | 1.3 |
| 2.4 | left | 7.14 | 42 | 1,418 | 4,910 → 2,318 | 7.1 / 3.5 | 260 | 56% | 209 | 5.3 |
| 2.5 | right + middle | 10.99 | not gone | 1,956 | 5,049 → 1,063 | 6.9 / 4.2 | 363 | 86% | 183 | 2.8 |
| 2.5 | middle + left | 10.88 | not gone | 2,060 | 4,907 → 773 | 7.0 / 4.2 | 358 | 90% | 144 | 3.1 |
| 2.6 | right + middle | 6.87 | 31 | 1,198 | 4,403 → 1,019 | 9.5 / 0.6 | 20 | 45% | 158 | 3.9 |
| 2.6 | middle + left | 6.85 | 32 | 1,350 | 4,403 → 800 | 9.5 / 0.6 | 20 | 52% | 179 | 4.2 |

**How far does the queue reach?** On the extended map Ümitköy lies 5.25 km before the crash (map km 20.05; crash at
km 25.3).

| Scenario | Longest queue | End of the queue |
|---|---|---|
| 2.2 medium traffic | 3.9–4.6 km | stops ~0.6 km before Ümitköy |
| 2.4 heavy traffic | 7.1–7.6 km | **1.9–2.3 km past Ümitköy** (towards Eskişehir) |
| 2.6 staged clearance | 6.9 km | ~1.6 km past Ümitköy |
| 2.5 two lanes, 45 min | 10.9–11.0 km | **~5.8 km past Ümitköy** |

On the original 10 km map, the queues of 2.4 and 2.5 would have been cut at the map edge.

### Summary figures (10 seeds)

#### 1 · How much does a crash cost?

![crash impact](figures/week2/1_crash_impact.png)

- **How to read it:** one colour per blocked lane; each dot is a seed and the bar is the mean. The dots lie close
  together, so the results are reproducible and do not depend on luck.
- **Queue and delay (top row):**
  - Light traffic (2.1): almost nothing.
  - Medium traffic: 4 km and 400–700 veh·h.
  - Heavy traffic: 7 km and up to 1,600 veh·h.
  - Two lanes blocked (2.5): 11 km and 2,000 veh·h.
  - Demand grows ~2.8× (1,800 → 5,000 veh/h), but delay grows by a factor of hundreds. Once the open lanes are over
    capacity, the queue grows every minute.
- **Queue gone after clearance:** 15–21 min at medium traffic and 42–45 min at heavy traffic. A 35-minute crash
  therefore affects the road for ~80 minutes. In 2.5 (✗) the queue never dissolved.
- **Flow past the crash:** the same two open lanes carry ~1,600–2,200 veh/h with calm drivers but ~3,500 veh/h with
  aggressive drivers (2.3). Driver behaviour changes the remaining capacity by ~1.7×. With one lane left (2.5, 2.6),
  only 800–1,000 veh/h get through.
- **Opposite side:** the rubbernecking speed drop is largest with aggressive drivers (2.3, 18 km/h). It turns into
  real delay only when the opposite side is near capacity (2.4, 2.5).

#### 2 · How does the queue grow and dissolve?

![queue over time](figures/week2/2_queue_over_time.png)

- **How to read it:** x = 0 is the moment the lane is blocked. The line is the mean of 10 seeds and the band spans
  the lowest to the highest seed.
- **Growth:** while blocked, the queue grows almost linearly: ~8 km/h in 2.2, ~13 km/h in 2.4 and ~15 km/h in 2.5.
  This is the shock wave set by demand minus the flow that can pass the crash.
- **Dissolving:** after clearance the queue detaches from the crash and dissolves from its front while new
  vehicles still join at its back. In heavy traffic this takes 40+ minutes.
- **Lanes:** the middle-lane closure (orange) gives the longest and slowest-dissolving queue in 2.2 and 2.4.
- **Note the y-axes:** the 2.1 and 2.3 queues are only 0.1–0.35 km, a few cars.

#### 3 · Does it matter which lane is blocked?

![which lane](figures/week2/3_which_lane.png)

- **How to read it:** the number in each cell is the real value. The colour compares the three lanes within one
  scenario: red = worse than that scenario's mean.
- **Dense traffic (2.2, 2.4):** the **middle lane is the worst** to lose, with the longest queue, the most delay and
  the most late merges. Its drivers merge to both sides and disturb both open lanes.
- **Light traffic (2.1):** the **middle lane is the easiest** to lose (3% late merges), because drivers split to
  both sides without conflict.
- **Right lane:** losing it is the mildest in dense traffic and keeps the highest flow past the crash. A likely
  reason is that slow heavy vehicles are the ones that must merge, while the faster lanes keep flowing.

#### 4 · Rubbernecking

![rubbernecking](figures/week2/4_rubbernecking.png)

- **Left: speed on the opposite carriageway at the crash location.**
  - No lane is blocked there, yet speed drops as soon as the crash happens and stays lower until clearance.
  - In 2.4 and 2.5 it drops again after clearance (~57 km/h). The queue built by rubbernecking drains past the
    scene in dense traffic, and speed recovers after ~20 minutes.
- **Middle: drivers who slowed down to look.**
  - In the crash direction few drivers look in dense traffic, because they are already crawling below 15 km/h.
  - On the opposite side 170–1,100 drivers per run look. The most look in 2.3, where aggressive drivers look and
    film more often.
- **Right: extra delay on the opposite side.** It is ~0 at low and medium traffic but 260–360 veh·h in heavy
  traffic: a second, invisible queue caused only by curiosity.
- **Compared with the literature:** Knoop et al. (2008) measured a ~50% capacity loss on the opposite carriageway.
  Our effect is milder; their crashes were on faster motorways with very visible scenes.

#### 5 · Where do drivers leave the blocked lane?

![merging](figures/week2/5_merging.png)

- **Left: distance at which each driver class leaves the blocked lane, pooled over all runs.**
  - This panel mixes scenarios. Most aggressive-driver merges come from 2.3, where there is no queue and they change
    lanes early to overtake.
  - Use the right panel for a fair comparison.
- **Right: share of "diving in" within the last 50 m, per scenario.**
  - Light traffic: few late merges.
  - Standing queues (2.2, 2.4, 2.5): 60–98% of most classes merge in the last 50 m, calm drivers included.
  - Aggressive drivers are the exception (35–65%): they force their way out earlier.
- **Conclusion:** in a queue, late merging comes from the traffic state, not the driver's character. Driver
  differences only show while traffic flows freely.

#### 6 · Safety around the crash

![safety](figures/week2/6_safety.png)

- **Left: near misses (TTC < 1.5 s) within ~1 km before the crash.** Aggressive drivers (2.3) have by far the
  most, although their queue is the shortest: traffic keeps flowing fast with short gaps.
- **Middle: SUMO collision records near the crash.** They grow with the queue. Most are slow rear-end touches
  while merging, often by phone-distracted drivers.
- **Right: collisions while moving (> 7 km/h) on the whole road.** The dashed line is the no-crash twin. The crash
  adds secondary collisions: 1–6 per run in dense traffic and 5–7 with aggressive drivers.

### One run explained (2.4, middle lane, seed 1)

![2.4_M accident](figures/2.4_M/uncontrolled_s1/11_accident.png)

- **A:** time–space map; red = standing vehicles. The queue grows back from the crash at km 25.3 and passes
  Ümitköy (dotted line). After clearance it detaches and travels backwards while it dissolves.
- **B:** the queue reached 6.5 km and was gone 44 min after clearance. The flow past the crash fell from 5,424 to
  1,957 veh/h. Upstream speed was not back to 90% of normal by the end of demand.
- **C:** on the opposite side 484 drivers looked and speed dropped ~6 km/h.
- **D:** 86% of the 236 drivers leaving the blocked lane did so in the last 50 m.

![2.4_M time-space](figures/2.4_M/uncontrolled_s1/1_time_space.png)

- **Eastbound:** the colour change at km ~13 is the real speed-limit change (110 → 82 km/h).
- **Westbound:** the red wedge behind the point opposite the crash (km 4.2) is a **queue caused only by
  rubbernecking**. It reaches the start of the westbound map, so the real opposite queue may be longer than measured.

![2.4_M lanes](figures/2.4_M/uncontrolled_s1/7_lane_time_space.png)

- **Crash direction:** all three lanes stop, not only the blocked one, because merging vehicles cut into the open
  lanes.
- **Opposite direction:** the left (median-side) lane slows most, as observed by Knoop et al. (2008).

![2.4_M travel times](figures/2.4_M/uncontrolled_s1/4_travel_times.png)

- **Eastbound** (30 km): the mean travel time is 39.3 min. Vehicles that started just after the crash needed ~44 min
  instead of ~21 min.
- **Westbound:** rubbernecking raises the travel time from ~7.5 to ~13 min.

### All figures per scenario (seed 1)

Every run produces the same set of figures, listed below. Click a scenario to open its figures. The no-crash twins
have the same figures except the crash summary.

| File | What it shows |
|---|---|
| `11_accident.png` | crash summary: A queue map, B queue length and upstream speed, C opposite-side rubbernecking, D where drivers merge |
| `1_time_space.png` | time–space speed map of both directions (red = slow) |
| `7_lane_time_space.png` | the same per lane |
| `3_segment_speeds.png` | speed of every 500 m segment over time |
| `2_fundamental_diagram.png` | flow–density and speed–density; top of the curve = capacity |
| `4_travel_times.png` | travel time distribution and travel time by departure time |
| `6_vehicle_classes.png` | lane use, speed and time headway per vehicle class |
| `8_lane_changes.png` | where and why vehicles change lanes; lane changes per driver class |
| `10_trajectories.png` | vehicle trajectories around the crash (first 10 minutes), by speed and by driver class |


### 2.1 — one-lane crash, light traffic, calm drivers

<details>
<summary><b>2.1_none</b> — no-crash twin (seed 1)</summary>

**Time–space speed map of both directions** (`1_time_space.png`)

![2.1_none 1_time_space.png](figures/2.1_none/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.1_none 7_lane_time_space.png](figures/2.1_none/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.1_none 3_segment_speeds.png](figures/2.1_none/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.1_none 2_fundamental_diagram.png](figures/2.1_none/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.1_none 4_travel_times.png](figures/2.1_none/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.1_none 6_vehicle_classes.png](figures/2.1_none/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.1_none 8_lane_changes.png](figures/2.1_none/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.1_none 10_trajectories.png](figures/2.1_none/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.1_R</b> — right lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.1_R 11_accident.png](figures/2.1_R/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.1_R 1_time_space.png](figures/2.1_R/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.1_R 7_lane_time_space.png](figures/2.1_R/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.1_R 3_segment_speeds.png](figures/2.1_R/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.1_R 2_fundamental_diagram.png](figures/2.1_R/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.1_R 4_travel_times.png](figures/2.1_R/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.1_R 6_vehicle_classes.png](figures/2.1_R/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.1_R 8_lane_changes.png](figures/2.1_R/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.1_R 10_trajectories.png](figures/2.1_R/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.1_M</b> — middle lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.1_M 11_accident.png](figures/2.1_M/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.1_M 1_time_space.png](figures/2.1_M/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.1_M 7_lane_time_space.png](figures/2.1_M/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.1_M 3_segment_speeds.png](figures/2.1_M/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.1_M 2_fundamental_diagram.png](figures/2.1_M/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.1_M 4_travel_times.png](figures/2.1_M/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.1_M 6_vehicle_classes.png](figures/2.1_M/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.1_M 8_lane_changes.png](figures/2.1_M/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.1_M 10_trajectories.png](figures/2.1_M/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.1_L</b> — left lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.1_L 11_accident.png](figures/2.1_L/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.1_L 1_time_space.png](figures/2.1_L/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.1_L 7_lane_time_space.png](figures/2.1_L/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.1_L 3_segment_speeds.png](figures/2.1_L/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.1_L 2_fundamental_diagram.png](figures/2.1_L/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.1_L 4_travel_times.png](figures/2.1_L/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.1_L 6_vehicle_classes.png](figures/2.1_L/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.1_L 8_lane_changes.png](figures/2.1_L/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.1_L 10_trajectories.png](figures/2.1_L/uncontrolled_s1/10_trajectories.png)

</details>

### 2.2 — one-lane crash, medium traffic, calm drivers

<details>
<summary><b>2.2_none</b> — no-crash twin (seed 1)</summary>

**Time–space speed map of both directions** (`1_time_space.png`)

![2.2_none 1_time_space.png](figures/2.2_none/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.2_none 7_lane_time_space.png](figures/2.2_none/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.2_none 3_segment_speeds.png](figures/2.2_none/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.2_none 2_fundamental_diagram.png](figures/2.2_none/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.2_none 4_travel_times.png](figures/2.2_none/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.2_none 6_vehicle_classes.png](figures/2.2_none/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.2_none 8_lane_changes.png](figures/2.2_none/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.2_none 10_trajectories.png](figures/2.2_none/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.2_R</b> — right lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.2_R 11_accident.png](figures/2.2_R/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.2_R 1_time_space.png](figures/2.2_R/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.2_R 7_lane_time_space.png](figures/2.2_R/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.2_R 3_segment_speeds.png](figures/2.2_R/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.2_R 2_fundamental_diagram.png](figures/2.2_R/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.2_R 4_travel_times.png](figures/2.2_R/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.2_R 6_vehicle_classes.png](figures/2.2_R/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.2_R 8_lane_changes.png](figures/2.2_R/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.2_R 10_trajectories.png](figures/2.2_R/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.2_M</b> — middle lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.2_M 11_accident.png](figures/2.2_M/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.2_M 1_time_space.png](figures/2.2_M/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.2_M 7_lane_time_space.png](figures/2.2_M/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.2_M 3_segment_speeds.png](figures/2.2_M/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.2_M 2_fundamental_diagram.png](figures/2.2_M/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.2_M 4_travel_times.png](figures/2.2_M/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.2_M 6_vehicle_classes.png](figures/2.2_M/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.2_M 8_lane_changes.png](figures/2.2_M/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.2_M 10_trajectories.png](figures/2.2_M/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.2_L</b> — left lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.2_L 11_accident.png](figures/2.2_L/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.2_L 1_time_space.png](figures/2.2_L/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.2_L 7_lane_time_space.png](figures/2.2_L/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.2_L 3_segment_speeds.png](figures/2.2_L/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.2_L 2_fundamental_diagram.png](figures/2.2_L/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.2_L 4_travel_times.png](figures/2.2_L/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.2_L 6_vehicle_classes.png](figures/2.2_L/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.2_L 8_lane_changes.png](figures/2.2_L/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.2_L 10_trajectories.png](figures/2.2_L/uncontrolled_s1/10_trajectories.png)

</details>

### 2.3 — one-lane crash, medium traffic, aggressive drivers

<details>
<summary><b>2.3_none</b> — no-crash twin (seed 1)</summary>

**Time–space speed map of both directions** (`1_time_space.png`)

![2.3_none 1_time_space.png](figures/2.3_none/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.3_none 7_lane_time_space.png](figures/2.3_none/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.3_none 3_segment_speeds.png](figures/2.3_none/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.3_none 2_fundamental_diagram.png](figures/2.3_none/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.3_none 4_travel_times.png](figures/2.3_none/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.3_none 6_vehicle_classes.png](figures/2.3_none/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.3_none 8_lane_changes.png](figures/2.3_none/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.3_none 10_trajectories.png](figures/2.3_none/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.3_R</b> — right lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.3_R 11_accident.png](figures/2.3_R/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.3_R 1_time_space.png](figures/2.3_R/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.3_R 7_lane_time_space.png](figures/2.3_R/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.3_R 3_segment_speeds.png](figures/2.3_R/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.3_R 2_fundamental_diagram.png](figures/2.3_R/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.3_R 4_travel_times.png](figures/2.3_R/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.3_R 6_vehicle_classes.png](figures/2.3_R/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.3_R 8_lane_changes.png](figures/2.3_R/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.3_R 10_trajectories.png](figures/2.3_R/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.3_M</b> — middle lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.3_M 11_accident.png](figures/2.3_M/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.3_M 1_time_space.png](figures/2.3_M/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.3_M 7_lane_time_space.png](figures/2.3_M/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.3_M 3_segment_speeds.png](figures/2.3_M/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.3_M 2_fundamental_diagram.png](figures/2.3_M/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.3_M 4_travel_times.png](figures/2.3_M/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.3_M 6_vehicle_classes.png](figures/2.3_M/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.3_M 8_lane_changes.png](figures/2.3_M/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.3_M 10_trajectories.png](figures/2.3_M/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.3_L</b> — left lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.3_L 11_accident.png](figures/2.3_L/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.3_L 1_time_space.png](figures/2.3_L/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.3_L 7_lane_time_space.png](figures/2.3_L/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.3_L 3_segment_speeds.png](figures/2.3_L/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.3_L 2_fundamental_diagram.png](figures/2.3_L/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.3_L 4_travel_times.png](figures/2.3_L/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.3_L 6_vehicle_classes.png](figures/2.3_L/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.3_L 8_lane_changes.png](figures/2.3_L/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.3_L 10_trajectories.png](figures/2.3_L/uncontrolled_s1/10_trajectories.png)

</details>

### 2.4 — one-lane crash, heavy mixed traffic

<details>
<summary><b>2.4_none</b> — no-crash twin (also the twin of 2.5) (seed 1)</summary>

**Time–space speed map of both directions** (`1_time_space.png`)

![2.4_none 1_time_space.png](figures/2.4_none/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.4_none 7_lane_time_space.png](figures/2.4_none/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.4_none 3_segment_speeds.png](figures/2.4_none/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.4_none 2_fundamental_diagram.png](figures/2.4_none/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.4_none 4_travel_times.png](figures/2.4_none/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.4_none 6_vehicle_classes.png](figures/2.4_none/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.4_none 8_lane_changes.png](figures/2.4_none/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.4_none 10_trajectories.png](figures/2.4_none/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.4_R</b> — right lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.4_R 11_accident.png](figures/2.4_R/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.4_R 1_time_space.png](figures/2.4_R/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.4_R 7_lane_time_space.png](figures/2.4_R/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.4_R 3_segment_speeds.png](figures/2.4_R/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.4_R 2_fundamental_diagram.png](figures/2.4_R/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.4_R 4_travel_times.png](figures/2.4_R/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.4_R 6_vehicle_classes.png](figures/2.4_R/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.4_R 8_lane_changes.png](figures/2.4_R/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.4_R 10_trajectories.png](figures/2.4_R/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.4_M</b> — middle lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.4_M 11_accident.png](figures/2.4_M/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.4_M 1_time_space.png](figures/2.4_M/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.4_M 7_lane_time_space.png](figures/2.4_M/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.4_M 3_segment_speeds.png](figures/2.4_M/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.4_M 2_fundamental_diagram.png](figures/2.4_M/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.4_M 4_travel_times.png](figures/2.4_M/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.4_M 6_vehicle_classes.png](figures/2.4_M/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.4_M 8_lane_changes.png](figures/2.4_M/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.4_M 10_trajectories.png](figures/2.4_M/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.4_L</b> — left lane blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.4_L 11_accident.png](figures/2.4_L/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.4_L 1_time_space.png](figures/2.4_L/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.4_L 7_lane_time_space.png](figures/2.4_L/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.4_L 3_segment_speeds.png](figures/2.4_L/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.4_L 2_fundamental_diagram.png](figures/2.4_L/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.4_L 4_travel_times.png](figures/2.4_L/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.4_L 6_vehicle_classes.png](figures/2.4_L/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.4_L 8_lane_changes.png](figures/2.4_L/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.4_L 10_trajectories.png](figures/2.4_L/uncontrolled_s1/10_trajectories.png)

</details>

### 2.5 — major crash, two lanes blocked for 45 min

<details>
<summary><b>2.5_RM</b> — right + middle lanes blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.5_RM 11_accident.png](figures/2.5_RM/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.5_RM 1_time_space.png](figures/2.5_RM/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.5_RM 7_lane_time_space.png](figures/2.5_RM/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.5_RM 3_segment_speeds.png](figures/2.5_RM/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.5_RM 2_fundamental_diagram.png](figures/2.5_RM/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.5_RM 4_travel_times.png](figures/2.5_RM/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.5_RM 6_vehicle_classes.png](figures/2.5_RM/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.5_RM 8_lane_changes.png](figures/2.5_RM/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.5_RM 10_trajectories.png](figures/2.5_RM/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.5_ML</b> — middle + left lanes blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.5_ML 11_accident.png](figures/2.5_ML/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.5_ML 1_time_space.png](figures/2.5_ML/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.5_ML 7_lane_time_space.png](figures/2.5_ML/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.5_ML 3_segment_speeds.png](figures/2.5_ML/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.5_ML 2_fundamental_diagram.png](figures/2.5_ML/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.5_ML 4_travel_times.png](figures/2.5_ML/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.5_ML 6_vehicle_classes.png](figures/2.5_ML/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.5_ML 8_lane_changes.png](figures/2.5_ML/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.5_ML 10_trajectories.png](figures/2.5_ML/uncontrolled_s1/10_trajectories.png)

</details>

### 2.6 — two lanes blocked, staged clearance

<details>
<summary><b>2.6_none</b> — no-crash twin (seed 1)</summary>

**Time–space speed map of both directions** (`1_time_space.png`)

![2.6_none 1_time_space.png](figures/2.6_none/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.6_none 7_lane_time_space.png](figures/2.6_none/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.6_none 3_segment_speeds.png](figures/2.6_none/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.6_none 2_fundamental_diagram.png](figures/2.6_none/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.6_none 4_travel_times.png](figures/2.6_none/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.6_none 6_vehicle_classes.png](figures/2.6_none/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.6_none 8_lane_changes.png](figures/2.6_none/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.6_none 10_trajectories.png](figures/2.6_none/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.6_RM</b> — right + middle lanes blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.6_RM 11_accident.png](figures/2.6_RM/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.6_RM 1_time_space.png](figures/2.6_RM/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.6_RM 7_lane_time_space.png](figures/2.6_RM/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.6_RM 3_segment_speeds.png](figures/2.6_RM/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.6_RM 2_fundamental_diagram.png](figures/2.6_RM/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.6_RM 4_travel_times.png](figures/2.6_RM/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.6_RM 6_vehicle_classes.png](figures/2.6_RM/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.6_RM 8_lane_changes.png](figures/2.6_RM/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.6_RM 10_trajectories.png](figures/2.6_RM/uncontrolled_s1/10_trajectories.png)

</details>

<details>
<summary><b>2.6_ML</b> — middle + left lanes blocked (seed 1)</summary>

**Crash summary: queue map, queue length and speed, opposite-side rubbernecking, where drivers merge** (`11_accident.png`)

![2.6_ML 11_accident.png](figures/2.6_ML/uncontrolled_s1/11_accident.png)

**Time–space speed map of both directions** (`1_time_space.png`)

![2.6_ML 1_time_space.png](figures/2.6_ML/uncontrolled_s1/1_time_space.png)

**Time–space speed map per lane** (`7_lane_time_space.png`)

![2.6_ML 7_lane_time_space.png](figures/2.6_ML/uncontrolled_s1/7_lane_time_space.png)

**Speed of every 500 m segment over time** (`3_segment_speeds.png`)

![2.6_ML 3_segment_speeds.png](figures/2.6_ML/uncontrolled_s1/3_segment_speeds.png)

**Flow–density and speed–density (fundamental diagram)** (`2_fundamental_diagram.png`)

![2.6_ML 2_fundamental_diagram.png](figures/2.6_ML/uncontrolled_s1/2_fundamental_diagram.png)

**Travel times: distribution and by departure time** (`4_travel_times.png`)

![2.6_ML 4_travel_times.png](figures/2.6_ML/uncontrolled_s1/4_travel_times.png)

**Lane use, speed and time headway by vehicle class** (`6_vehicle_classes.png`)

![2.6_ML 6_vehicle_classes.png](figures/2.6_ML/uncontrolled_s1/6_vehicle_classes.png)

**Where and why vehicles change lanes; lane changes by driver class** (`8_lane_changes.png`)

![2.6_ML 8_lane_changes.png](figures/2.6_ML/uncontrolled_s1/8_lane_changes.png)

**Vehicle trajectories around the crash (first 10 minutes), by speed and by driver class** (`10_trajectories.png`)

![2.6_ML 10_trajectories.png](figures/2.6_ML/uncontrolled_s1/10_trajectories.png)

</details>

## First comparison with real data

The calibration sources found so far:

- **KGM, *2024 Trafik ve Ulaşım Bilgileri*, pp. 67–70.** This official, classified count gives annual average daily
  traffic, 5 vehicle classes and mean / 85th-percentile speeds for the D200 sections in Ankara province (200-11,
  200-12, 200-13).
  - Section 200-13, nearest to Ankara: 33,900–40,900 vehicles/day; bus 1.9%, truck 3.3%, **semi-trailer 8.0%**,
    heavy vehicles 11%.
  - Our mix has ~2.5% semi-trailers and ~7% trucks + semi-trailers.
  - KGM counts at the city entry. The Ümitköy – Söğütözü stretch is a municipal road and is not counted by KGM.
- **ABB report (2026).** Licence-plate counts on the Eskişehir Road during 24–30 Dec 2025 show 37,300–48,670
  vehicles/day. The location and direction are not given, and it was a holiday week.
- **Peak flow, news source.** Söğütözü carries 1,850–2,100 veh/h per lane at the peak, ~5,550–6,300 veh/h on 3 lanes.
  Our "high" demand is ~4,900–5,000 veh/h.

Real peak demand and the heavy-vehicle share look somewhat higher than ours. Both lower capacity, so the queues and
delays above are probably **underestimates**, and the results err on the conservative side. The relative results
(which lane is worst, the rubbernecking effect, the safety cost of aggressive drivers) do not change with this
difference.

**Next step:** calibrate the vehicle mix and speed distributions to KGM 2024, request ABB's junction counts from the
Sustainable Urban Mobility Plan, then rerun weeks 1 and 2 with the calibrated model.

## Limitations

1. **Synthetic, not yet calibrated.** Demand, vehicle shares and driver parameters are assumptions based on national
   statistics and literature (see the comparison above).
2. **Main road only.** There are no ramps or side roads. In reality part of the queue would leave at the junctions
   before the crash, and drivers would reroute, so real queues may be somewhat shorter.
3. **Extended road without junctions.** The 20 km beyond Ümitköy follow the real alignment and speed limits
   (82 / 110 km/h), but without interchanges and auxiliary lanes.
4. **Short opposite-side map.** The westbound road extends only ~4.2 km upstream of the point opposite the crash. In
   heavy traffic the rubbernecking queue reaches this edge, so the opposite-side queue and delay are lower bounds.
5. **No emergency services or traffic police** at the scene, and no warning signs upstream.
6. **No lane filtering by motorcycles** in Category 2, because the sublane model is off.
7. **Rubbernecking** shares and slow-downs are assumptions. Only the direction and size of the effect come from
   Knoop et al. (2008).
8. **Collision records** in SUMO repeat while two vehicles touch, and most are slow rear-end touches in the queue.
   We therefore report collisions while moving (> 7 km/h).
9. **Near misses** are measured on 20% of vehicles and only around the crash, to keep memory in check. They are not
   comparable with the week-1 whole-road numbers.
10. **Teleports:** in 2.5 and 2.6 SUMO removed 1–3 vehicles per run that were stuck for 10 minutes. This is
    negligible against thousands of vehicles.
11. **Krauss car following** damps small disturbances. IDM/EIDM was not tested in v2 yet.

## Documentation

- [`docs/vehicle_and_driver_model.md`](docs/vehicle_and_driver_model.md): vehicle classes and shares, driver
  profiles, rubbernecking, merge timing, chaos ratio, sources
- [`docs/accident_model.md`](docs/accident_model.md): accident scenarios, mechanics, measures, limits
- [`docs/tools_and_methods.md`](docs/tools_and_methods.md): software, SUMO models, measurement, measure
  definitions, experiment design
- [`docs/dataset_and_preprocessing.md`](docs/dataset_and_preprocessing.md): every output file and field,
  preprocessing
- [`OUTPUTS_README.txt`](OUTPUTS_README.txt): the raw output files of each run (shared separately as a zip)

## Sources

- KGM, *2024 Trafik ve Ulaşım Bilgileri*:
  <https://www.kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Istatistikler/TrafikveUlasimBilgileri/24TrafikUlasimBilgileri.pdf>
- ABB Eskişehir Road traffic counts (Dec 2025):
  <https://s.ankara.bel.tr/s3/abb/2026/06/17/e7e9befc-6eaa-49af-bb9c-c63f319075b5.pdf>
- TÜİK motor-vehicle statistics 2024
- Ankara taxi and service-vehicle counts
- EGM traffic statistics 2023
- KGM accident summary 2023
- Highway Traffic Law, art. 46 and 51
- EGM phone-use inspections 2019 and 2020
- Özkan & Lajunen (Turkish DBQ)
- Knoop, Hoogendoorn & van Zuylen (2008), *Capacity Reduction at Incidents: Empirical Data Collected from a
  Helicopter*, TRR 2071
- FHWA / Atlanta / TxDOT incident-duration studies
- OpenStreetMap (D200 geometry, ODbL)
- SUMO documentation (sumo.dlr.de)

Further links are in [`docs/vehicle_and_driver_model.md`](docs/vehicle_and_driver_model.md) and
[`docs/accident_model.md`](docs/accident_model.md).
