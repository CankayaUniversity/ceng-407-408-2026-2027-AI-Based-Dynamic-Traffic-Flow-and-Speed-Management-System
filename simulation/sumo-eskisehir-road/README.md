# SUMO Simulation of the Ankara Eskişehir Road

**CENG 407/408 — AI-Based Dynamic Traffic Flow and Speed Management System**

This repository contains a parametric SUMO simulation of the Eskişehir Road in Ankara (Ümitköy – Söğütözü, both directions) and the results of the first scenario category: **main road only, normal traffic (scenarios 1.1–1.7)**, run with five vehicle classes and Turkish driver behaviour, plus a **driver-chaos sweep**.

> **Status (29 Nov 2026): simulation phase.** All runs use fixed speed limits (no speed control). The goal of this phase is to produce and measure the traffic problems — congestion, stop-and-go waves, risky interactions — that later phases will address.

**Contents:** [Repository layout](#repository-layout) · [How to run](#how-to-run) · [Model](#model) · [Experiments](#experiments) · [Results: scenarios 1.1–1.7](#results-scenarios-11-17-10-seeds-each) · [Results: chaos sweep](#results-chaos-sweep) · [Worst-case runs](#worst-case-runs-trajectories) · [Limitations](#limitations) · [Documentation](#documentation)

---

## Key findings

1. **Without a trigger, the main road does not congest.** In scenarios 1.1–1.4 no congestion event occurred in any of 40 runs; there is no bottleneck on the main carriageway.
2. **Sudden braking creates stop-and-go waves, even when everyone follows the rules.** With calm and normal drivers only (chaos ratio 0) and sudden braking, high demand produced 31.5 congestion events and 15 backward waves per hour. The waves travel upstream at a median of **18 km/h**, matching the 15–20 km/h reported in the literature.
3. **More "crazy" drivers mean fewer waves but far more danger.** As the share of aggressive drivers rises from 0 to 1, backward waves fall (15 → 1.5 per run at high demand), but emergency braking rises about 100-fold (2 → 197 per 100 vehicles), TTC < 1.5 s events rise 7-fold, and lane changes quadruple.
4. **A mix is the worst case for flow.** At high demand, a 20% aggressive mix produced the most congestion (54 events, 21 waves) and the largest time loss (89 s per vehicle) of all experiments: fast and slow drivers on the same road disturb each other most.
5. **Calm drivers reduce capacity.** At high demand with chaos 0, vehicles waited **216 s** on average to enter the road: longer headways carry fewer vehicles per hour.
6. **Aggressive car drivers cause most collisions.** Of 128 collisions recorded over all runs, the largest group (48) is aggressive car into aggressive car. Phone-distracted drivers have more risky encounters than attentive drivers in every class (e.g. motorcycles 15.4 → 27.7 TTC events per 100 vehicles).

---

## Repository layout

```
run.sh              single entry point (see below)
scenarios/          scenario settings (JSON): defaults.json + one file per scenario; sweep/ = chaos sweep
src/                all Python code
  build_network.py    layer 1  road network (main road, 500 m segments)
  vehicles.py         layer 2  vehicle classes (size, acceleration, lateral behaviour)
  drivers.py          layer 3  driver profiles, chaos ratio, distracted drivers
  demand.py                    vehicle class × driver profile × demand -> SUMO route file
  events.py           layer 4  events (sudden braking)
  control/            layer 5  speed controllers, safety filter, compliance (not used in this phase)
  forecast.py                  forecasters (placeholder for later phases)
  simulation.py                runs a scenario with SUMO + TraCI
  make_sweep.py                generates the chaos-sweep scenarios
  analysis/           metrics, wave detection, per-run plots, multi-run analysis, comparisons
sumo/               SUMO inputs: network/ (generated network + segment table), textures/, gui_settings.xml
outputs/            raw run outputs: outputs/<scenario>/uncontrolled_s<seed>/   (~2.9 GB, not needed in git)
figures/            all figures (this README embeds them)
docs/               driver definitions, tools and methods, dataset and preprocessing (Turkish)
```

## How to run

SUMO 1.28 (Flatpak `org.eclipse.sumo`) runs the simulation; system Python with matplotlib/numpy draws the figures.

```bash
./run.sh sim 1.7 --seed 4                          # one scenario run -> outputs/ + figures/
./run.sh sim 1.1 --gui                             # watch in sumo-gui
./run.sh coklu 1.1 1.2 1.3 1.4 1.5 1.6 1.7 --seedler "1 2 3 4 5 6 7 8 9 10"   # many seeds, sequential
./run.sh coklu $(python3 src/make_sweep.py) --seedler "1 2"                    # chaos sweep
python3 src/analysis/multi_run.py senaryo 1.1 1.2 1.3 1.4 1.5 1.6 1.7          # -> figures/multi_seed/
python3 src/analysis/multi_run.py tarama                                       # -> figures/chaos_sweep/
flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/simulation.py 1.7 --seed 4 --yorunge
python3 src/analysis/plots.py 1.7 --seed 4         # per-run figures, incl. trajectories
```

Runs are deterministic: the same scenario and seed reproduce the same result, and every run folder stores `manifest.json` with all settings and the exact SUMO command. Heavy runs should not be started in parallel on a 16 GB machine.

## Model

| Layer | Setting |
|---|---|
| Road | Eskişehir Road main carriageway, eastbound 9.33 km, westbound 9.53 km, 3 lanes, 82 km/h; no ramps or junctions (Category 1); 500 m segments, each one SUMO edge |
| Vehicles | car 82%, motorcycle 4%, bus 4%, truck 6%, semi-trailer 4% (assumed from TÜİK/KGM statistics) |
| Drivers | calm / normal / aggressive profiles (Krauss car-following, SL2015 sublane lane changing) |
| Chaos ratio | share of aggressive drivers (KGM's "chaos" metric; *delilik oranı*); the same share of heavy-vehicle drivers leave the right lane |
| Turkish behaviours | speeding up to the 10% fine threshold, tailgating, aggressive gap acceptance and fast lateral moves, left-lane hogging, passing on the right, phone distraction (5–20%, SUMO *driverstate* device), motorcycles riding between lanes |
| Events | sudden braking: every 1.5–2.5 min per direction, one vehicle in every lane brakes to 10 km/h in mid-corridor (km ~3.5–6) |
| Measurement | 600 s warm-up, 3,600 s measurement; 500 m segments and 100 m per-lane cells every 10 s; trips, lane changes, SSM conflicts (TTC, DRAC), collisions |

Parameter tables and data sources: [`docs/driver_definitions_TR.md`](docs/driver_definitions_TR.md).

## Experiments

| Experiment | Runs | Purpose |
|---|---|---|
| Scenarios 1.1–1.7 × 10 seeds | 70 | mean ± spread, worst case per scenario |
| Chaos sweep: chaos 0, 0.2, 0.4, 0.6, 0.8, 1.0 × demand medium-high, high × 2 seeds, with sudden braking | 24 | does traffic come from "crazy" drivers or also from rule-following ones? |
| Worst seeds re-run with 1 s trajectory recording | 6 | how congestion and collisions build up, vehicle by vehicle |

| Scenario | Demand (veh/h/direction) | Drivers | Chaos ratio | Event |
|---|---|---|---|---|
| 1.1 Calm, rule-following drivers | 1,800 | calm | 0 | – |
| 1.2 Aggressive drivers, frequent lane changes | 1,800 | aggressive | 1.0 | – |
| 1.3 Normal daily traffic | 3,600 | calm | 0 | – |
| 1.4 Normal traffic, mixed drivers | 3,600 | 30% calm, 50% normal, 20% aggressive | 0.2 | – |
| 1.5 Heavy main-road traffic | 5,100 | calm | 0 | – |
| 1.6 Heavy traffic, aggressive drivers | 5,100 | aggressive | 1.0 | – |
| 1.7 Sudden braking and traffic waves | 4,400 | mixed | 0.2 | sudden braking |

---

## Results: scenarios 1.1–1.7 (10 seeds each)

Mean ± standard deviation over 10 seeds; maximum in brackets.

| Scenario | Congestion events | Backward waves | Collisions | Emergency braking /100 veh | TTC<1.5 s /100 veh | Speed std (km/h) | Mean speed (km/h) | Time loss (s/veh) | Insertion delay (s) |
|---|---|---|---|---|---|---|---|---|---|
| 1.1 | 0 | 0 | 0 | 0 | 0.06 | 1.7 | 78.0 | 17.5 | 0 |
| 1.2 | 0 | 0 | 0 | 18.3 ± 1.1 | 1.0 ± 0.7 | 3.2 | 92.4 | 12.3 | 0 |
| 1.3 | 0 | 0 | 0.4 ± 1.0 [3] | 0.01 | 0.13 | 1.9 | 76.0 | 29.2 | 0 |
| 1.4 | 0 | 0 | 0.2 ± 0.4 [1] | 5.6 ± 0.4 | 1.0 ± 0.3 | 2.7 | 80.0 | 32.8 | 0 |
| 1.5 | 1.6 ± 1.1 [3] | 0 | 0.3 ± 0.5 [1] | 0.3 | 0.14 | 3.9 | 69.1 | 73.9 | 28 ± 27 [73] |
| 1.6 | 0.1 [1] | 0 | **2.4 ± 2.7 [8]** | **194 ± 5** | **12.4 ± 1.2** | 4.0 | 84.9 | 43.4 | 0.2 |
| 1.7 | **22.4 ± 3.6 [27]** | **5.3 ± 2.4 [10]** | 1.5 ± 1.3 [3] | 9.6 ± 0.6 | 2.6 ± 0.5 | 3.9 | 77.0 | 49.2 | 0.2 |

**Measured driver behaviour** (mean over seeds) — the input chaos ratio shows up on the road:

| Scenario | Above limit + 10% | Headway < 1 s | Left-lane share | Heavy vehicles in left lane | Passing on the right (share of lane changes) |
|---|---|---|---|---|---|
| 1.1 calm | 0.6% | 0.2% | 4% | 2% | 0% |
| 1.2 aggressive | 58% | 15% | 36% | 6% | 44% |
| 1.4 mixed | 8% | 9% | 30% | 7% | 27% |
| 1.6 aggressive, heavy | 31% | 43% | 36% | 13% | 48% |
| 1.7 mixed + braking | 4% | 11% | 35% | 10% | 33% |

### Spread over seeds

Single runs differ a lot for rare events (1.6 collisions range from 0 to 8), which is why every scenario was run with 10 seeds. Each dot is one seed; the label marks the worst seed.

![Distribution over seeds](figures/multi_seed/1_seed_distribution.png)

### Where traffic builds up

Congestion in 1.7 starts in the sudden-braking zone (km ~3.5–6) in both directions. In 1.5 the slowdown sits at the entry point (km 0), where vehicles are inserted into dense traffic — partly a boundary artefact (hatched).

![Where traffic builds up](figures/multi_seed/2_where_it_builds_up.png)

### How traffic builds up

Almost all congestion in 1.7 is triggered by sudden braking; 1.5's few events are spontaneous and long (the entry queue). About a quarter of the 1.7 events become backward-travelling stop-and-go waves; they move upstream at a median of 18 km/h.

![How traffic builds up](figures/multi_seed/3_how_it_builds_up.png)

The average sudden-braking event slows traffic by about 15 km/h around the braking platoon; the disturbance usually dies out within a few hundred metres upstream, and only some events grow into waves:

![Sudden braking effect, scenario 1.7](figures/1.7/uncontrolled_s1/9_sudden_braking_effect.png)

### Who endangers whom

Aggressive car drivers are involved in most risky encounters and collisions; phone-distracted drivers have more TTC events than attentive ones in every class. Motorcycle values are inflated by an SSM limitation (see [Limitations](#limitations)).

![Risk matrix](figures/multi_seed/4_risk_matrix.png)

### Vehicle classes and lane use

Buses stay in the right lane at about 69 km/h; trucks and semi-trailers run 2–16 km/h slower than cars; aggressive drivers fill the left lane.

![Vehicle classes, scenario 1.4](figures/1.4/uncontrolled_s1/6_vehicle_classes.png)

![Lane changes, scenario 1.6](figures/1.6/uncontrolled_s1/8_lane_changes.png)

### Scenario comparison (seed 1)

![Scenario comparison](figures/comparison/1.1_1.2_1.3_1.4_1.5_1.6_1.7__uncontrolled_s1.png)

![Chaos panel, seed 1](figures/comparison/1.1_1.2_1.3_1.4_1.5_1.6_1.7__uncontrolled_s1__chaos.png)

---

## Results: chaos sweep

Same road and sudden braking as 1.7; only the share of aggressive drivers and the demand change (2 seeds per point).

| Chaos ratio | Demand | Congestion events | Backward waves | Collisions | Emergency braking /100 veh | TTC<1.5 s /100 veh | Mean speed (km/h) | Time loss (s/veh) | Insertion delay (s) |
|---|---|---|---|---|---|---|---|---|---|
| 0.0 | medium-high | 24.0 | 11.0 | 2.0 | 0.6 | 1.3 | 76.2 | 45.0 | 0.2 |
| 0.2 | medium-high | 22.5 | 6.0 | 1.0 | 9.5 | 2.5 | 77.1 | 48.5 | 0.2 |
| 0.4 | medium-high | 20.5 | 4.0 | 2.0 | 28.4 | 4.2 | 78.6 | 49.3 | 0.2 |
| 0.6 | medium-high | 19.0 | 2.0 | 4.0 | 52.0 | 6.5 | 80.9 | 46.1 | 0.2 |
| 0.8 | medium-high | 17.0 | 1.5 | 2.5 | 76.3 | 8.5 | 83.3 | 42.7 | 0.2 |
| 1.0 | medium-high | 7.5 | 1.0 | 2.0 | 147 | 11.4 | 86.3 | 37.7 | 0.2 |
| 0.0 | high | 31.5 | 15.0 | 4.5 | 2.1 | 2.5 | 73.7 | 59.5 | **216** |
| 0.2 | high | **54.0** | **21.0** | 6.0 | 17.5 | 4.1 | 70.7 | **88.9** | 59 |
| 0.4 | high | 47.0 | 13.0 | 3.5 | 46.6 | 9.1 | 72.4 | 86.3 | 16 |
| 0.6 | high | 43.5 | 13.5 | 4.0 | 83.5 | 14.0 | 76.2 | 71.9 | 0.2 |
| 0.8 | high | 34.0 | 7.5 | 3.5 | 110 | 13.4 | 80.3 | 57.6 | 0.2 |
| 1.0 | high | 17.5 | 1.5 | 6.0 | **197** | **17.9** | 84.3 | 46.4 | 0.2 |

- **Rule-following traffic also congests.** At chaos 0 the sudden-braking events alone create 24–31 congestion events and 11–15 waves per run.
- **Chaos lowers waves but raises danger.** Aggressive drivers keep short headways, so the road carries more vehicles faster (mean speed +10 km/h from chaos 0 to 1) and disturbances are absorbed instead of queuing; the price is a 100-fold rise in emergency braking and 7-fold rise in risky encounters.
- **The mixed road is the worst for flow.** At high demand, 20–40% aggressive drivers produce the most congestion and time loss.
- **Collisions show no clear trend** with 2 seeds per point (1–6 per run); more seeds are needed for this rare outcome.

![Chaos effect](figures/chaos_sweep/5_chaos_effect.png)

![Measured chaos](figures/chaos_sweep/6_measured_chaos.png)

![Where traffic builds up, sweep](figures/chaos_sweep/2_where_it_builds_up.png)

![How traffic builds up, sweep](figures/chaos_sweep/3_how_it_builds_up.png)

---

## Worst-case runs (trajectories)

The runs with the most congestion or collisions were re-run with 1-second trajectory recording. In the trajectory plots, each line is a vehicle; a wave appears as a red band moving down (upstream) over time.

**Most waves of all 1.1–1.7 runs — scenario 1.7, seed 4 (26 congestion events, 10 waves).** Two sudden-braking events (▼) each start a backward-moving slowdown:

![Trajectories 1.7 seed 4](figures/1.7/uncontrolled_s4/10_trajectories.png)

![Time–space 1.7 seed 4](figures/1.7/uncontrolled_s4/1_time_space.png)

**Rule-following traffic with waves — sweep chaos 0, high demand, seed 1 (33 events, 17 waves, no aggressive drivers):**

![Trajectories chaos 0](figures/sweep/c000_high/uncontrolled_s1/10_trajectories.png)

**Most congestion of all experiments — sweep chaos 0.2, high demand, seed 1 (62 events, 27 waves):**

![Trajectories chaos 0.2](figures/sweep/c020_high/uncontrolled_s1/10_trajectories.png)

![Lane time–space chaos 0.2](figures/sweep/c020_high/uncontrolled_s1/7_lane_time_space.png)

**Most collisions — scenario 1.6, seed 10 (8 collisions, all drivers aggressive):**

![Trajectories 1.6 seed 10](figures/1.6/uncontrolled_s10/10_trajectories.png)

**Heavy calm traffic — scenario 1.5, seed 4 (3 congestion events at the entry point):**

![Lane time–space 1.5 seed 4](figures/1.5/uncontrolled_s4/7_lane_time_space.png)

Per-run figures for seed 1 of every scenario and for these worst seeds are in `figures/<scenario>/uncontrolled_s<seed>/` (time–space, fundamental diagram, segment speeds, travel times, vehicle classes, per-lane time–space, lane changes, sudden-braking effect, trajectories, `summary.txt`).

---

## Limitations

1. **Synthetic, uncalibrated.** Demand levels, vehicle shares and driver parameters are assumptions based on national statistics, not on Eskişehir Road measurements.
2. **No bottleneck in Category 1.** Without ramps or lane drops, congestion only comes from sudden braking, density and driver behaviour; accidents (2.x) and ramps (3.x–4.x) come next.
3. **Entry boundary.** Vehicles are inserted at km 0. At high demand, part of the slowdown there is artificial, and vehicles that cannot enter wait outside the map (reported as insertion delay).
4. **SSM ignores lateral position.** With the sublane model a motorcycle riding beside a car can be counted as following it, so motorcycle TTC/DRAC values are overestimated. SSM records of type 111 (false "collisions") are excluded; collisions are taken from SUMO's own collision output.
5. **Collision counts** cover the whole run including the drain phase (15 of 128 happened after the measurement window), and one run (1.3 seed 7) counts the same two motorcycles three times.
6. **Krauss is a stable car-following model** that damps small disturbances; IDM/EIDM would let waves grow more easily.
7. **Seeds.** 10 seeds per scenario, 2 per sweep point; collisions and waves are rare and noisy.
8. **Old identifiers.** Runs were made before the files were renamed to English, so `run_id` values and `manifest.json` files inside `outputs/` still contain the old Turkish controller name (`kontrolsuz`) and old paths.

## Documentation

- [`docs/driver_definitions_TR.md`](docs/driver_definitions_TR.md) — every driver type, its parameters and the Turkish data behind them (Turkish)
- [`docs/tools_and_methods_TR.md`](docs/tools_and_methods_TR.md) — software, models, metrics, experiment design, data sources (Turkish)
- [`docs/dataset_and_preprocessing_TR.md`](docs/dataset_and_preprocessing_TR.md) — dataset description and preprocessing (Turkish)
- Scenario catalogue: `SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx` (78 scenarios, 10 categories)

## Data sources

EGM monthly traffic statistics 2023 · KGM Traffic Accident Summary 2023 · KGM Road Transport Statistics 2024 · TÜİK motor-vehicle statistics 2024 · Highway Traffic Law (KTK) Art. 46 and 51 · EGM phone-use controls 2019/2020 · Özkan & Lajunen, Turkish Driver Behaviour Questionnaire. Full links in `docs/tools_and_methods_TR.md`.
