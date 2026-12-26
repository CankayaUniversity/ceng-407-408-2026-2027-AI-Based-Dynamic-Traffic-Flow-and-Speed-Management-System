# SUMO Simulation of the Ankara Eskişehir Road — v2 (Categories 2 to 5)

**CENG 407/408 — AI-Based Dynamic Traffic Flow and Speed Management System**

A parametric SUMO simulation of the Eskişehir Road in Ankara (Ümitköy – Söğütözü, both directions), built as a
**digital twin**. The data are synthetic, but every input should copy the real road as closely as data allow:
geometry, lanes, speed limits, traffic and drivers. Every remaining assumption is listed in
[Category 3 limitations](#category-3-limitations) and [Category 2 limitations](#limitations).

Version 2 adds **Category 4: ramps, weaving and lane drop (4.1–4.6)**, **Category 3: junctions and side roads (3.1–3.6)** and **Category 2: accidents and obstructions (scenarios 2.1–2.6)**. It also adds an **11-class vehicle
mix** and two "nobody is a perfect driver" behaviours: **rubbernecking** in both directions and **late merging**
at a blocked lane.

> **Status (26 Dec 2026): simulation phase, Categories 1–5 complete.**
> - Category 2, accidents: 210 runs. Category 3, junctions and side roads: 205 runs. Category 4, ramps: 238 runs.
> - Category 5, changing demand: 236 runs on the new road map.
> - Category 1 (normal traffic) results with the old 5-class mix are in the original project.
> - Next: revision of Categories 1–4, Categories 6–10, calibration with KGM/ABB data.
> - Status of the whole project and road map (PDF, shared separately with the result papers of the categories): `src/analysis/make_status_report.py`.

**Contents, Category 5**
- [Key findings](#category-5-key-findings)
- [Scenarios](#category-5-scenarios)
- [Results](#category-5-results)
- [Does speed control help?](#category-5-does-speed-control-help)
- [Limitations](#category-5-limitations)
- [How to run](#category-5-how-to-run)

**Contents, Category 4**
- [Key findings](#category-4-key-findings)
- [Scenarios](#category-4-scenarios)
- [Results](#category-4-results)
- [How much can one on-ramp add?](#how-much-can-one-on-ramp-add)
- [Speed control at ramps](#segment-speed-control-at-ramps)
- [Motorcycles](#motorcycles-filter-past-the-queue)
- [Limitations](#category-4-limitations)
- [How to run](#category-4-how-to-run)

**Contents, Category 3**
- [Key findings](#category-3-key-findings)
- [When does traffic jam?](#when-does-traffic-jam)
- [How did it develop?](#how-did-it-develop-in-our-simulations)
- [Results](#results)
- [The solution: segments](#what-is-the-solution-splitting-the-road-into-segments)
- [Phantom jams](#phantom-jams-the-general-thesis)
- [Limitations](#category-3-limitations)
- [How to run](#category-3-how-to-run)

**Contents, Category 2**
- [Key findings](#key-findings)
- [What is new in v2](#what-is-new-in-v2)
- [Layout](#repository-layout)
- [How to run](#how-to-run)
- [Accident design](#accident-design)
- [Results](#results-category-2-accidents)
- [Summary figures](#summary-figures-10-seeds)
- [Example run explained](#one-run-explained-24-middle-lane-seed-1)
- [All figures](#all-figures-per-scenario-seed-1)
- [Comparison with real data](#first-comparison-with-real-data)
- [Limitations](#limitations)
- [Documentation](#documentation)
- [Sources](#sources)

---

# Category 5: traffic that changes over time

Category 5 (scenarios 5.1–5.5) asks what happens when the **demand changes during the run**: a growing morning peak, a fading evening peak,
vehicles that arrive in platoons, a short interruption after which everybody comes back, and one full direction next to a quiet one. It also asks
whether the speed control reacts in time, lets go in time and stays steady. 236 runs: 20 scenarios × 10 seeds and 12 combinations of peak volume and
rise time × 3 seeds. **New road map** (version 2, `src/build_corridor_v2.py`): Ümitköy to Konya Yolu, 10.3 km, seven interchanges, four lanes per
direction everywhere. Categories 1–4 stay on the old map. Model and assumptions: [`docs/time_varying_demand.md`](docs/time_varying_demand.md).

![Road](figures/category5/0_road.png)

## Category 5 key findings

- **The same number of vehicles costs far more when it is concentrated.** Compared with a twin that spreads the same vehicles evenly, the mean delay
  rises from 15 to **35 s** in the morning (5.1), from 15 to **68 s** in the evening (5.2) and from 13 to **77 s** when one direction carries most
  of the traffic (5.5).
- **Platoons dissolve on the way (5.3).** The spread of the flow falls from about 35% to 17% of the mean within 4 km. They cost 5 s.
- **A 10-minute interruption costs 10 s per vehicle (5.4).** When the vehicles return, the jammed road is twice as long for a while.
- **The present rule-based speed control does not help on this road.** It raises the mean delay in all five scenarios (+67% to +148%, predictive
  version +95% to +188%) and reduces near misses in none. In the mixed-driver scenarios there is 21–43% less emergency braking.
- **Why:** every merge has a short slow stretch (45–55 km/h). The rule reads it as a jam and shows 60 km/h on the free road before it. With seven
  interchanges in a row the whole road slows down, and fewer vehicles leave it in the peak (7,378 → 6,950 veh/h in 5.2).
- **Directions are controlled separately, as intended:** the quiet direction of 5.5 never got a lower limit.
- **Correction for Categories 3–4:** their delay is SUMO's `timeLoss`, which counts from the limit shown at that moment, so the time lost through a lowered
  limit is missing. Against the legal limit the control saves no time in Categories 3–4 and costs time in five of eight comparisons
  ([table](docs/time_varying_demand.md#delay-is-measured-against-the-legal-limit)). The speed-control tables below show both values.
- No vehicle was removed by SUMO in any of the 236 runs, and no limit broke the safety rules.

## Category 5 scenarios

| Code | What | Entering the main road (veh/h per direction) | Drivers | Twin |
|---|---|---|---|---|
| 5.1 | morning, traffic grows | 2,100 → 5,900 within 60 min | mixed | same vehicles, evenly spread |
| 5.2 | evening, traffic falls | 5,900 → 2,100 within 60 min | mixed | same vehicles, evenly spread |
| 5.3 | platoons | 5,000 on average, one minute dense, one minute thin | mixed | evenly arriving |
| 5.4 | interruption and return | 4,000; 5% of it in min 35–45; 5,900 for the next 20 min | calm | no interruption |
| 5.5 | one direction full | east 5,900, west 2,100 | mixed | same vehicles, both directions equal |

Variants: `_vsl` segment speed control, `_pred` predictive control. The scenario plan asks for four control approaches; the learned one
(GNN forecast + MARL) does not exist yet.

![Demand](figures/category5/1_demand.png)

## Category 5 results

Mean of 10 seeds, no control; difference to the twin with 95% interval of the same seeds.

| Code | Delay, twin → scenario (s/veh) | Jammed road (km) | Near misses | Moving collisions |
|---|---|---|---|---|
| 5.1 | 15 → **35** (+19 [18, 21]) | 0.0 → 0.1 | 274 → 744 | 2 → 6 |
| 5.2 | 15 → **68** (+53 [49, 56]) | 0.0 → 0.5 | 282 → 1,648 | 2 → 12 |
| 5.3 | 34 → 39 (+5 [2, 8]) | 0.1 → 0.1 | 761 → 709, not certain | 5 → 4, not certain |
| 5.4 | 57 → 67 (+10 [7, 13]) | 0.4 → 0.4 | 608 → 622, not certain | 1 → 1 |
| 5.5 | 13 → **77** (+64 [60, 67]) | 0.0 → 0.5 | 150 → 1,094 | 1 → 8 |

Do not compare 5.1 with 5.2: 5.2 is at its peak during the warm-up too, so its peak lasts 15 minutes longer.

![Impact](figures/category5/2_impact.png)

![Time-space](figures/category5/3_time_space.png)

![Over time](figures/category5/4_over_time.png)

![Platoons](figures/category5/8_platoons.png)

![Sweep](figures/category5/9_sweep.png)

## Category 5: does speed control help?

| Same seeds, with − without control | Delay, simple rule | Delay, predictive | Near misses, simple / predictive |
|---|---|---|---|
| 5.1 morning | +23 s [21, 25] | +33 s [30, 36] | +8% not certain / +18% |
| 5.2 evening | +84 s [78, 91] | +106 s [102, 110] | +22% / +30% |
| 5.3 platoons | +54 s [49, 59] | +74 s [70, 79] | +41% / +65% |
| 5.4 interruption | +99 s [93, 106] | +99 s [92, 105] | +26% / +26% |
| 5.5 one direction | +84 s [79, 90] | +99 s [93, 104] | +5% not certain / +11% |

![Solutions](figures/category5/6_solutions.png)

![Why](figures/category5/6e_why.png)

![Limits](figures/category5/5_limits.png)

![Timing](figures/category5/7_timing.png)

- **Early (5.1):** both rules lower the first limit around minute 64, about 30 minutes before a lasting jam, but do not prevent it.
- **Letting go (5.2):** 4% of the lowered limits are shown on a free road; the last one disappears around minute 88.
- **Steady (5.4):** 359 limit changes per run, 115 of them reversed within five minutes. That is not steady enough.

This judges the two rules tested, not speed control in general. A learned controller has to tell a short slow merge from a jam, and the reference it
has to beat is the road **without** control. More figures: `6b_certainty`, `6c_solutions_time_space`, `6d_lost_time` in `figures/category5/`.

## Category 5 limitations

1. **No hourly counts exist.** The curves, side-road volumes and exit shares are assumptions.
2. **The new map is simplified:** four lanes everywhere; the position of the Türkan Saylan interchange, the acceleration lanes and the signal times are
   partly assumed.
3. **Not comparable with Categories 1–4:** other map, other definition of delay.
4. **5.4 runs at medium volume,** because calm drivers already jam at the next level without any interruption.
5. **5.1 and 5.5 end while the road is still jammed;** a longer peak would give a higher delay.
6. **Collisions** are SUMO records of vehicles touching; use them to compare scenarios. All drivers follow the limit.

## Category 5: how to run

```bash
python src/build_corridor_v2.py              # the new road
python src/check_corridor.py                 # must report no problems
python src/make_timevarying_scenarios.py     # scenario files 5.x and sweep5/
python src/run_batch.py "5.*" --seeds 1-10 --parallel 5        # 200 runs, about 4.5 hours; finished runs are skipped
python src/run_batch.py "sweep5/*" --seeds 1-3 --parallel 5    # 36 runs, about 40 minutes
python src/analysis/category5.py                 # all figures -> figures/category5/ (+ summary.csv, paired.csv, timing.csv, sweep.csv ...)
python src/analysis/run_figures.py 5.1 5.5   # detailed figures of one run -> figures/<code>/<control>_s1/
python src/export_dataset.py 5               # learning table -> outputs/dataset_category5.csv.gz
python src/analysis/make_category5_report.py  # results paper (PDF)
```

With another output folder: `--output-dir <folder>` for the runs, the environment variable `SIM_OUTPUTS=<folder>` for `category5.py` and `run_figures.py`, and the folder as second
argument of `export_dataset.py`. Every run records vehicle positions every second (`fcd_1s.xml.gz`), about 165 MB per run.

**Dataset:** `dataset_category5.csv.gz`, 876,960 rows from 236 runs, the same columns as Categories 3 and 4. 2.8% of the rows are jammed 5 minutes later.

**Figures of one run** (seed 1, all 20 scenarios): `figures/<code>/uncontrolled_s1/`, `rule_s1/` or `predictive_s1/`, the same eight figures as in
Categories 3 and 4 (list in the Category 4 section). Delay in `5_vehicle_classes.png` is measured against the legal limit.

---

# Category 4: ramps, weaving and lane drop

Category 4 (scenarios 4.1–4.6) studies **one place at a time**: one on-ramp per direction (Bilkent km 4.8 eastbound, ODTÜ km 2.7
westbound), one blocked off-ramp, one weaving section and one lane drop. The other side roads are empty or low, so the effect belongs to
the studied place. 238 runs: 19 scenarios × 10 seeds and 16 combinations of main-road and ramp volume × 3 seeds. Every run uses the
road of Category 3 and, new here, **motorcycles that filter past the queue** (see below). Details: [`docs/ramp_model.md`](docs/ramp_model.md).

## Category 4 key findings

- **Losing one lane is the most expensive thing on this road.** Three lanes becoming two over 500 m (4.5) raises the mean delay from
  85 to **245 s** and the jammed road from 0.6 to 2.5 km. The eastbound queue reaches the start of the map at Ümitköy.
- **A busy on-ramp does not wait, the main road pays.** With 1,500 veh/h from the ramp (4.2), ramp drivers enter after 0–2 s, but the
  mean delay of everybody more than doubles (52 → **117 s**) and near misses triple.
- **The jam is not always where the cause is.** Westbound the ramp joins at km 2.7, but the road jams at **km 5.5**, where the two lanes
  of the collector road come back and five lanes narrow to three. The extra vehicles pass the merge and fail at the next bottleneck.
- **One ramp plus the main road stays fluid up to about 5,700 veh/h** in total (delay ≤ 35 s); from 6,000 veh/h on the delay rises quickly.
- **Weaving costs little with aggressive drivers, a lot with mixed ones.** With joining and leaving vehicles crossing within 100 m,
  aggressive drivers lose 3.5 s; with mixed drivers (calm ones wait for larger gaps) the ODTÜ loop lets only 91% of its demand in within the hour,
  drivers there wait 138 s on average (84 s over all joining roads) and have 5 times more near misses.
  This does not mean aggressive driving is better: it means small accepted gaps keep a short weaving section moving.
- **Segment speed control saves no time at ramps:** measured against the legal limit it raises the delay by 19–32% in 4.2, 4.3 and 4.6. At the
  lane drop the delay does not change with certainty, but **moving collisions rise by 34% and near misses by 29%**. The predictive version (4.6)
  costs more time than the simple rule. (Corrected on 26 Dec 2026, [why](docs/time_varying_demand.md#delay-is-measured-against-the-legal-limit).)
- **Motorcycles filter:** inside queues they move at 16–19 km/h while cars move at 13–16 km/h.
- No vehicle was removed by SUMO in any of the 238 runs.

## Category 4 scenarios

| Code | What | Main road | Drivers | Twin |
|---|---|---|---|---|
| 4.1 | few vehicles from the on-ramp (240 veh/h) | low | calm | no ramp traffic |
| 4.2 | busy on-ramp in the peak (1,500 veh/h) | high | mixed | no ramp traffic |
| 4.3 | off-ramps at ODTÜ (east) and Bilkent (west) crawl at 5 km/h from min 25 to 45, twice the normal exit share | high | mixed | off-ramp open |
| 4.4 | weaving: cloverleaf loops at Bilkent (east, 107 m) and ODTÜ (west, 92 m), joins 900 / 1,400 veh/h, three times the exit share | medium-high | aggressive | no joining or leaving traffic |
| 4.5 | three lanes become two: east km 2.5–3.0, west km 5.0–5.35 | high | mixed | three lanes |
| 4.6 | on-ramp at 400 veh/h, +1,100 veh/h for 10 min (min 25–35) | medium-high | mixed | no wave |

Variants: `_vsl` segment speed control, `4.6_pred` predictive control, `4.4_mixed` mixed drivers. The ramp demand stops at 1,500 veh/h
because the map feeds each studied ramp from one lane of the road behind it, which carries about 1,700 veh/h at most.

## Category 4 results

Mean of 10 seeds; difference to the twin with 95% interval of the same seeds.

| Code | Delay, twin → scenario (s/veh) | Jammed road (km) | Near misses | Moving collisions |
|---|---|---|---|---|
| 4.1 | 9.0 → 8.9 (no difference) | 0.0 → 0.0 | 0.4 → 0.7 | 0 → 0 |
| 4.2 | 52 → **117** (+65 [57, 73]) | 0.2 → 0.8 | 270 → 877 | 6 → 14 |
| 4.3 | 94 → 110 (+16 [−0, +33], not certain) | 0.7 → 1.0 | 702 → 775 | 15 → 18 |
| 4.4 | 17 → 21 (+3.5 [3.0, 4.0]) | 0.0 → 0.0 | 24 → 67 | 3 → 5 |
| 4.4_mixed | – → 69 | 0.06 | 347 | 7 |
| 4.5 | 85 → **245** (+160 [146, 173]) | 0.6 → **2.5** | 634 → 981 | 17 → 20 |
| 4.6 | 28 → 45 (+17 [13, 20]) | 0.03 → 0.20 | 114 → 324 | 3 → 7 |

The twin of 4.2 already has 52 s of delay: at high volume the road slows at Ümitköy (km 0.6) and at its end (km 8.4, two lanes) even without
the ramp.

![Impact](figures/category4/1_impact.png)

![Time-space](figures/category4/2_time_space.png)

![Speed profile](figures/category4/3_speed_profile.png)

- **4.3:** a blocked off-ramp makes its drivers queue in the right lane of the main road. Eastbound (ODTÜ) the queue grows backwards to
  Bilkent and the difference stays after the exit reopens. Westbound (Bilkent) it hardly matters, because the road jams at km 5.5 anyway.
- **4.6:** ten minutes of extra ramp traffic are felt for about 15 more minutes eastbound; westbound the queue at km 5.5 has not gone when
  the hour ends.

![Over time](figures/category4/5_over_time.png)

## How much can one on-ramp add?

![Ramp limit](figures/category4/4_ramp_limit.png)

| Main road \ ramp (veh/h) | 600 | 900 | 1,200 | 1,500 |
|---|---|---|---|---|
| 3,600 | 19 s | 20 | 21 | 22 |
| 4,200 | 25 | 25 | 27 | 30 |
| 4,800 | 32 | 35 | 48 | 67 |
| 5,400 | 72 | 81 | 117 | 153 |

Mean delay per vehicle, 45 minutes, 3 seeds. Up to about 5,700 veh/h in total the delay stays low; above it rises quickly. At 5,400 veh/h
the main road slows even with a small ramp, because of its own bottlenecks.

## Weaving

![Weaving](figures/category4/7_weaving.png)

## Segment speed control at ramps

![Solutions](figures/category4/6_solutions.png)

> **Correction (26 Dec 2026):** the first delay column is measured against the legal limit and is the valid one. The second column shows the
> originally reported values from SUMO's `timeLoss`, which leaves out the time lost through a lowered limit. The figures of this section use the original values.
> [Explanation](docs/time_varying_demand.md#delay-is-measured-against-the-legal-limit).

| Same seeds, with − without control | Delay (legal limit) | Original value (`timeLoss`) | Moving collisions | Near misses |
|---|---|---|---|---|
| 4.2 busy on-ramp | **+22 s** [13, 30], +19% | −21 s [−27, −15], −18% | −2 [−5, +1], not certain | **−16%** |
| 4.3 blocked off-ramp | **+20 s** [6, 35], +19% | −24 s [−37, −11], −22% | **−25%** | −8%, not certain |
| 4.4 weaving | 0 | 0 | 0 | 0 |
| 4.5 lane drop | +4 s [−7, +15], not certain | −33 s [−44, −23], −14% | **+34% (worse)** | **+29% (worse)** |
| 4.6 sudden wave | **+14 s** [8, 19], +32% | −4 s [−8, −0.4], −10% | −20%, not certain | **−16%** |
| 4.6 predictive instead of none | **+34 s** [29, 38], +78% | −2 s, not certain | −20%, not certain | −4%, not certain |

![Certainty](figures/category4/6b_certainty.png)

**What this means.** At ramps the simple rule costs time; near misses fall in 4.2 and 4.6. At the lane drop it saves no time and safety gets worse; at the same
time more drivers force their way into the next lane (254 → 297 per run). Why exactly is not yet analysed. The predictive rule looks
at the flow at the ramp, but the westbound jam starts 2.8 km further at km 5.5, so it slows the wrong segments (eastbound speed 74 → 63 km/h
without a gain). A learned controller must see neighbouring segments together and must be rewarded for safety too, not only for delay.

![Control on the road](figures/category4/6c_solutions_time_space.png)

## Motorcycles filter past the queue

Motorcycles (3%) and couriers (1.5%) use a 1 m strip beside the leftmost lane of every main-road edge (`src/build_filter_lane.py`). When the
traffic beside it is slower than 40 km/h, the strip may be used at 15 km/h above the speed of the queue (`src/filtering.py`; both numbers
are assumptions). Cars cannot use it. SUMO's own sublane model was tested first and locked the road artificially, see
[`docs/junction_model.md`](docs/junction_model.md).

![Motorcycles](figures/category4/8_motorcycles.png)

## Category 4 limitations

1. **No ramp counts exist**, as in Category 3: ramp volumes, exit shares and the weaving volumes are assumptions.
2. **The lane drop is invented** to test the scenario: the two places have three lanes in reality. Roadworks would look like this.
3. **The weaving test uses aggressive drivers** (as in the scenario plan); the mixed-driver variant shows that the result depends on it.
4. **Filtering is a simplification:** one strip, one speed rule; no motorcycle uses the gap between the right lanes, none changes strip
   mid-queue. The two numbers (40 km/h, +15 km/h) are assumptions.
5. **Category 3 has no filtering.** Numbers of Categories 3 and 4 should not be compared directly; every scenario is compared with its own twin.
6. **The ramp demand is capped at 1,500 veh/h** by the map (one feeding lane).
7. **Queues reach the start of the map** in 4.5, so its delay is a lower bound.
8. **Collisions** are SUMO records of vehicles touching; use them to compare scenarios. **Only rule-based control** with full compliance was tested.

## Category 4: how to run

```bash
./run.sh network3 && ./run.sh network4       # Category 3 road, then the lane-drop road; both with the motorcycle strip
./run.sh check                               # must print "problems: 0"
python3 src/make_ramp_scenarios.py           # scenario files 4.x and sweep4/
./run.sh corridor 4.5 --seed 1               # one run
JOBS=6 bash src/run_category4.sh                 # all 238 runs (about 1.5 hours with 9 at a time), finished runs are skipped
python3 src/analysis/category4.py                # all figures -> figures/category4/ (+ summary.csv, paired.csv, sweep.csv)
python3 src/analysis/run_figures.py 4.5      # detailed figures of one run -> figures/4.5/uncontrolled_s1/
python3 src/export_dataset.py 4              # learning table -> outputs/dataset_category4.csv.gz
python3 src/analysis/make_category4_report.py # results paper (PDF)
```

**Dataset:** `outputs/dataset_category4.csv.gz`, 616,680 rows from 238 runs, the same columns as Category 3 (one segment, one minute).
Only 3.9% of its rows are jammed 5 minutes later, so a model for it needs class weights or resampling.

**Figures of one run** (seed 1, every scenario): `1_overview.png` speed map and ramp queues, `2_fundamental_diagram.png`,
`3_segment_speeds.png`, `4_travel_times.png`, `5_vehicle_classes.png`, `6_lane_use.png` (incl. the motorcycle strip),
`7_lane_changes_and_safety.png`, `8_trajectories.png`. The same set exists for Category 3.

---

# Category 3: junctions and side roads

Category 3 (scenarios 3.1–3.6) adds the real junctions between Ümitköy and Söğütözü: **27 joining roads and 27 exits** from
OpenStreetMap, in both directions. 205 runs: 13 scenarios × 10 seeds, a whole working day × 3 seeds, and 24 combinations of
main-road and side-road volume × 3 seeds. Details of the model: [`docs/junction_model.md`](docs/junction_model.md).

![Map](figures/category3/0_map.png)

## Category 3 key findings

- **Side roads decide whether the road jams.** With the same main-road traffic, heavy side-road inflow (3.3) raises the mean
  delay from 29 to **558 s** per vehicle and lowers the speed from 80 to **12 km/h**. Light and normal side-road traffic (3.1, 3.2)
  costs almost nothing.
- **The jam starts at the merges**, not everywhere at once: eastbound at Ümitköy (km 0.6), Bilkent (km 4.5–5.0) and before ODTÜ
  (km 5.9); westbound at Bilkent (km 4.3) and where the collector road comes back (km 5.5). From there it grows backwards.
- **It lasts longer than the rush.** In the simulated day the morning peak ends at 09:00–09:30, but eastbound traffic moves freely
  again only at about 11:15.
- **Segment speed control does not remove the jam and saves no time:** measured against the legal limit the delay does not change with certainty
  in 3.3 and rises by 9% in the peak hour. Moving collisions fall by 20% in 3.3; the 15% in the peak hour are not certain.
  (Corrected on 26 Dec 2026, [why](docs/time_varying_demand.md#delay-is-measured-against-the-legal-limit).)
- **A phantom jam needs no junction and no crash.** One car easing from 90 to 80 km/h stops on average 16 of the 120 cars behind it
  when gaps are 25 m, and none when gaps are 2 seconds.

## When does traffic jam?

![When](figures/category3/5_when.png)

**By volume.** The side roads move the limit:

| Side roads | The main road stays fluid up to | It jams from |
|---|---|---|
| low | 4,800 veh/h (50 s delay) | 5,400 (139 s) |
| medium | 4,200 (36 s) | 4,800 (111 s) |
| high | 3,600 (51 s) | 4,200 (134 s) |
| very high | – | already at 2,400 (363 s) |

Between the last fluid and the first jammed step lie only 600 veh/h: the road does not get slower gradually, it tips over.

**By time of day.** Eastbound (to the city) is below 40 km/h from about 08:15 to 11:00, lowest 18 km/h at 09:20; westbound (home)
from 17:45 to 21:00, lowest 17 km/h at 19:10. At noon both directions run at 81–82 km/h. Near misses follow the jam: fewer than 20
per 15 minutes around noon, up to 1,100 in the evening (measured on 10% of vehicles).
*The hourly shape is an assumption* built on the published peak hours (07:30–09:30 and 17:30–19:30) and scaled to ABB's
daily count, so the clock times are only as good as that shape. For comparison: TomTom gives 20.9 km/h as Ankara's rush-hour speed in 2025.

## How did it develop in our simulations?

![How it spreads](figures/category3/2_time_space.png)

1. A merge carries more vehicles than the lanes after it can take. Speed falls there first.
2. Arriving vehicles queue behind it: the red wedge grows upstream while the road after the merge is nearly empty.
3. The queue reaches the next junction upstream. Now that merge and its exits are blocked too, and two local jams become one.
4. The side roads fill. In 3.3, 19% of side-road demand could not enter within the hour, and the queue at ODTÜ was 1.3 km long.

![Where](figures/category3/3_where.png)

## Results

Mean of 10 seeds. Twin = the same seed and traffic without the thing studied.

| Code | What | Delay, twin → scenario (s/veh) | Speed, twin → scenario (km/h) | Jammed road (km) | Side-road delay (s) | Moving collisions, twin → scenario |
|---|---|---|---|---|---|---|
| 3.1 | light traffic, calm | 9 → 9 | 79 → 78 | 0.0 | 2 | 0 → 0 |
| 3.2 | normal traffic, mixed | 21 → 21 | 82 → 79 | 0.0 | 1 | 0 → 4 |
| 3.3 | heavy side inflow, mixed | 29 → **558** | 80 → **12** | 6.8 | 127 | 1 → 122 |
| 3.4 | peak, aggressive | 22 → 106 | 88 → 43 | 1.4 | 2 | 7 → 23 |
| 3.5 | peak, two exit roads jam | 353 → 417 | 17 → 15 | 6.1 | 50 | 70 → 74 |
| 3.6 | normal + sudden side wave | 21 → 33 | 79 → 70 | 0.1 | 1 | 4 → 8 |

![Impact](figures/category3/1_impact.png)

- **3.4 is a coin toss.** The same volume gave delays from about 25 to 190 s depending on the seed: at this volume the road is at its
  limit and small events decide. A mean alone hides that, so the figures show every seed.
- **3.5:** the peak hour jams even with open exits. Two blocked exits add 64 s (+18%), nearly all of it eastbound at ODTÜ.
- **3.6:** 10 minutes of extra vehicles are felt for about 20 minutes eastbound and 35 minutes westbound.

![Over time](figures/category3/6_over_time.png)

**Do the side roads empty?** Yes, until the main road itself is full. In 3.1, 3.2, 3.4 and 3.6 all side-road demand gets in, and the
mean delay before joining is 1–2 s. In 3.3 and 3.5 the ramps wait because there is no space to join.

![Ramps](figures/category3/4_ramps.png)

## What is the solution? Splitting the road into segments

The road is divided into 36 segments of about 500 m (18 per direction). Every 60 s each one can get its own speed limit: slow the
traffic **before** it reaches the jam, so fewer vehicles arrive there and brake hard.

![Solutions](figures/category3/7_solutions.png)

Difference with control, same seeds (95% confidence interval in brackets):

> **Correction (26 Dec 2026):** the first delay row is measured against the legal limit and is the valid one. The second row shows the
> originally reported values from SUMO's `timeLoss`, which leaves out the time lost through a lowered limit. The figures and the side-road delay of this section use the original values.
> [Explanation](docs/time_varying_demand.md#delay-is-measured-against-the-legal-limit).

| | 3.3 heavy side inflow | Peak hour (3.5_open) |
|---|---|---|
| Delay (legal limit) | −3 s [−26, +19], not certain | **+32 s** [21, 43], +9% (worse) |
| Original value (`timeLoss`) | −49 s [−71, −26], −9% | −18 s [−29, −7], −5% |
| Moving collisions | **−25** [−36, −13], −20% | −10 [−21, +1], −15%, not certain |
| Near misses | **−7%** | **+4%** (worse) |
| Side-road delay (`timeLoss`) | **−9 s**, −7% | **+8 s**, +22% (worse) |

**What this means.** The simple rule used here cannot create space: when more vehicles arrive than the merges can pass, the jam stays.
It also reacts only after speed has dropped. The **road without control is therefore the baseline the MARL agents have to beat**. They can
act earlier, coordinate neighbouring segments and include the side roads in their reward, which this rule does not. Widening the road
is construction work and outside the scope of the project.

![Time-space with control](figures/category3/7b_solutions_time_space.png)

## Phantom jams: the general thesis

![Phantom jam](figures/category3/8_phantom_jam.png)

Traffic can jam without any bottleneck. Each driver brakes a little harder than the one ahead, and the wave grows backwards.
Sugiyama et al. showed it on a ring with 22 cars. In our experiment (120 cars, one lane, 10 seeds) the number of cars forced to stop is:

| 25 m gaps | 5% automated | 10% automated | 20% or 30% automated | segment speed control | 2 s gaps |
|---|---|---|---|---|---|
| 16.4 | 11.3 | 2.8 | 0 | 0 | 0 |

So against a wave, segment speed control works well; against a merge that is over capacity (above) it does not. The two need
different answers. Small everyday brakes are also part of every Category 3 run (one per direction every 1–3 minutes).

## Category 3 limitations

1. **No ramp counts exist.** Volumes on side roads and the share of each exit are assumptions, and this category showed that they decide
   the result. Getting real ramp counts is the most valuable next step.
2. **The daily profile is assumed**, see above.
3. **Acceleration lanes** (180 m) and taking turns at their end are assumptions where the map has none.
4. **Motorcycles do not ride between the lanes** here; they queue like cars. Solved from Category 4 on (Category 3 is kept without it).
5. **No traffic lights, bus stops, pedestrians or crashes.** Side-road traffic arrives at random, not in groups from a signal; buses and
   dolmuş do not stop.
6. **Very long waits.** In the heaviest one-hour runs a single car can stand up to 10 minutes before a fork, in the day runs up to 14. About 2.6% of drivers in
   3.3 miss their turn. SUMO removed 0–3 vehicles per one-hour run and 7–29 of the vehicles of a whole day.
7. **Collisions** are SUMO records of vehicles touching or overlapping. Use them to compare scenarios, not as a forecast of real crashes.
8. **Queues longer than the map.** Eastbound queues reach the start at Ümitköy, so the delay in 3.3 and 3.5 is a lower bound.
9. **Phantom experiment:** one lane, cars only. With 25 m gaps speed drifts down slowly even without the first brake, and cars come to a standstill
   only around car 100.
10. **Only one control rule** was tested, with full compliance.

## Category 3: how to run

```bash
./run.sh network3                          # build the network from OpenStreetMap
./run.sh check                             # must print "problems: 0"
python3 src/make_junction_scenarios.py     # scenario files 3.x and the volume sweep
./run.sh corridor 3.3 --seed 1 [--gui]     # one run
JOBS=5 bash src/run_category3.sh               # all 205 runs (about 3 hours), finished runs are skipped
./run.sh phantom --seeds 10                # phantom jam experiment
python3 src/analysis/category3.py              # all figures -> figures/category3/
python3 src/export_dataset.py 3            # learning table -> outputs/dataset_category3.csv.gz
python3 src/analysis/make_category3_report.py   # results paper (PDF)
```

**Dataset for MARL / ANN:** `outputs/dataset_category3.csv.gz`, 610,200 rows (one segment, one minute) with speed, flow, density, neighbours,
ramp queue, speed limit, and the speed 1 and 5 minutes later. Split by seed: 1–7 training, 8 validation, 9–10 test. The sweep and the day have seeds
1–3 only and are therefore all training data.

Figures of one run per scenario: `figures/<code>/uncontrolled_s1/` (`rule_s1` for the runs with control), eight figures each (list in the Category 4 section).

**Category 3 sources:** [Sugiyama et al. 2008, ring experiment](https://doi.org/10.1088/1367-2630/10/3/033001) ·
[SPECIALIST on the A12](https://infoscience.epfl.ch/record/155496) · [TomTom Traffic Index, Ankara](https://www.tomtom.com/traffic-index/ankara-traffic/) ·
[Ankara peak hours](https://www.yeniankara.com.tr/guncel/ankarada-trafigin-en-yogun-oldugu-saatler-hangileri-iste-yola-cikmadan-once-bilmeniz-gerekenler-181156) ·
[gap acceptance, İzmir](https://gcris.okan.edu.tr/entities/publication/abffd0e6-5006-4128-a669-64ae3aec494b) · OpenStreetMap (ODbL)

---

# Category 2: accidents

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

| Topic | Category 1 | v2 |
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
    make_category2_report.py       -> Category2_results_summary.pdf (not in the repo)
    make_category2_report_extended.py -> Category2_accidents_extended_summary.pdf (longer version, not in the repo)
sumo/               network/ (generated networks, segment tables, source/ = OSM extension data), textures/, gui_settings.xml
outputs/            raw run outputs, outputs/<scenario>/uncontrolled_s<seed>/ (not in git: ~19 GB, shared as a zip)
figures/            figures/<scenario>/uncontrolled_s1/ = per-run figures; figures/category2/ = 10-seed analysis + summary.csv
docs/               vehicle and driver model, accident model, tools and methods, dataset and preprocessing
OUTPUTS_README.txt  description of every raw output file (shipped with the output zip)
```

## How to run

SUMO 1.28 (Flatpak `org.eclipse.sumo`) runs the simulation. The system Python with matplotlib and numpy draws the
figures. The two PDF reports also need `reportlab`.
Install the Python packages with `python3 -m pip install -r requirements.txt`.

```bash
python3 src/make_accident_scenarios.py                       # writes scenarios/2.x_*.json
./run.sh sim 2.4_M --seed 1 --trajectories                   # one run -> outputs/ + figures/ (incl. 11_accident.png)
./run.sh sim 2.4_M --gui                                     # watch it in sumo-gui
./run.sh multi 2.4_none 2.4_R 2.4_M 2.4_L --seeds "1 2 3"    # many seeds, sequential
./run.sh analyse category2                                       # -> figures/category2/
./run.sh plots 2.4_M --seed 1                                # redraw the figures of one run
python3 src/analysis/make_category2_report.py                    # English summary PDF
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
  open lanes. Category 1 keeps it on.
- **SSM limited** to the crash area: 2 km before to 0.5 km after it, plus the opposite side within 700 m.

## Results: Category 2 (accidents)

The table shows the mean of 10 seeds.
- **Queue:** road slower than 30 km/h before the crash.
- **Not gone:** the queue was still there when the simulation ended.
- **Extra delay:** vehicle-hours lost compared with the same seed without a crash.
- **Late merges:** share of drivers leaving the blocked lane in the last 50 m.
- **Near misses:** TTC < 1.5 s around the crash, with 20% of vehicles equipped.
- **Collisions moving:** SUMO collisions above 7 km/h on the whole road.

All measures with standard deviations, min and max are in [`figures/category2/summary.csv`](figures/category2/summary.csv).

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

![crash impact](figures/category2/1_crash_impact.png)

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

![queue over time](figures/category2/2_queue_over_time.png)

- **How to read it:** x = 0 is the moment the lane is blocked. The line is the mean of 10 seeds and the band spans
  the lowest to the highest seed.
- **Growth:** while blocked, the queue grows almost linearly: ~8 km/h in 2.2, ~13 km/h in 2.4 and ~15 km/h in 2.5.
  This is the shock wave set by demand minus the flow that can pass the crash.
- **Dissolving:** after clearance the queue detaches from the crash and dissolves from its front while new
  vehicles still join at its back. In heavy traffic this takes 40+ minutes.
- **Lanes:** the middle-lane closure (orange) gives the longest and slowest-dissolving queue in 2.2 and 2.4.
- **Note the y-axes:** the 2.1 and 2.3 queues are only 0.1–0.35 km, a few cars.

#### 3 · Does it matter which lane is blocked?

![which lane](figures/category2/3_which_lane.png)

- **How to read it:** the number in each cell is the real value. The colour compares the three lanes within one
  scenario: red = worse than that scenario's mean.
- **Dense traffic (2.2, 2.4):** the **middle lane is the worst** to lose, with the longest queue, the most delay and
  the most late merges. Its drivers merge to both sides and disturb both open lanes.
- **Light traffic (2.1):** the **middle lane is the easiest** to lose (3% late merges), because drivers split to
  both sides without conflict.
- **Right lane:** losing it is the mildest in dense traffic and keeps the highest flow past the crash. A likely
  reason is that slow heavy vehicles are the ones that must merge, while the faster lanes keep flowing.

#### 4 · Rubbernecking

![rubbernecking](figures/category2/4_rubbernecking.png)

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

![merging](figures/category2/5_merging.png)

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

![safety](figures/category2/6_safety.png)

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
Sustainable Urban Mobility Plan, then rerun Categories 1 and 2 with the calibrated model.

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
   comparable with the category-1 whole-road numbers.
10. **Teleports:** in 2.5 and 2.6 SUMO removed 1–3 vehicles per run that were stuck for 10 minutes. This is
    negligible against thousands of vehicles.
11. **Krauss car following** damps small disturbances. IDM/EIDM was not tested in v2 yet.

## Documentation

- [`docs/vehicle_and_driver_model.md`](docs/vehicle_and_driver_model.md): vehicle classes and shares, driver
  profiles, rubbernecking, merge timing, chaos ratio, sources
- [`docs/junction_model.md`](docs/junction_model.md): junctions, merging behaviour, motorcycles (Category 3)
- [`docs/time_varying_demand.md`](docs/time_varying_demand.md): road map version 2, demand curves, control measures, definition of delay (Category 5)
- [`docs/ramp_model.md`](docs/ramp_model.md): ramps, weaving, lane drop, filtering motorcycles, predictive control (Category 4)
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
