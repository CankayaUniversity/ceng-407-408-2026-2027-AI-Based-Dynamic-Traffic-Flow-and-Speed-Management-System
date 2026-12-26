# Accident Model — Category 2

*Code: `src/events.py` (class `Accident`), `src/make_accident_scenarios.py` (scenario files),
`src/analysis/metrics.py` (`accident_metrics`), `src/analysis/plots.py` (`11_accident.png`),
`src/analysis/multi_run.py category2` (10-seed figures)*

All numbers are **ASSUMPTIONS** unless a source is given.

## 1. Scenarios

Each scenario of the plan is run once for **every blocked-lane variant**, and each variant is its own scenario:

| Code | Situation | Demand | Drivers | Variants | Lanes blocked |
|---|---|---|---|---|---|
| 2.1 | one-lane crash, calm traffic | low (1,800 veh/h) | calm | `_R` `_M` `_L` | 35 min |
| 2.2 | one-lane crash, medium demand | medium (3,600) | calm | `_R` `_M` `_L` | 35 min |
| 2.3 | one-lane crash, aggressive drivers | medium | aggressive | `_R` `_M` `_L` | 35 min |
| 2.4 | one-lane crash, heavy mixed traffic | high (5,100) | mixed | `_R` `_M` `_L` | 35 min |
| 2.5 | major crash, two lanes | high | mixed | `_RM` `_ML` | 45 min |
| 2.6 | staged clearance and recovery | medium-high (4,400) | mixed | `_RM` `_ML` | 2 lanes 20 min → 1 lane 15 min → open |

R = right (shoulder side), M = middle, L = left (median side). In `_RM` the left lane stays open, in `_ML` the right.

**No-accident twins** `2.1_none`, `2.2_none`, `2.3_none`, `2.4_none` (also for 2.5), `2.6_none` have the same demand,
drivers and seeds but no crash. Because the seed fixes the random numbers (common random numbers), the same seed
creates the same vehicles at the same times; the **difference** "crash run − twin run" is the crash's own cost and
is much less noisy than comparing two independent averages.

## 2. Common design
- **Place:** eastbound (Ümitköy → Söğütözü), km 5.25, middle of a 500 m segment and of the corridor. The
  westbound carriageway passes the same point on the other side of the median: no lane is blocked there.
- **Time:** warm-up 10 min; crash at t = 20 min (so 10 min "before" are measured too); 80 min measurement; drain.
- **Duration:** one lane 35 min — Atlanta freeway crashes blocking one lane: mean 38.9, median 34.7 min; TxDOT
  model 34.6 min. Two lanes 45 min — Atlanta two-lane mean 46.3 min, TxDOT 53.6 min. 2.6: both lanes 20 min, then one
  lane reopens (tow truck still there) for 15 min, then all open.
- **Road extension** (2.2, 2.4, 2.5, 2.6 and twins): the eastbound road continues 20 km beyond Ümitköy along the
  real D200 (Dumlupınar Bulvarı) from OpenStreetMap, with the real limits (82 km/h for 6.9 km, then 110 km/h) and
  3 lanes; crash at km 25.30 of that road (= 5.25 km after Ümitköy); warm-up 30 min, all event times +20 min.
  Reason: in seed-1 tests the queue reached the map start at Ümitköy (2.2: 4.5 km, 2.4: 5.2 km).
- **Safety measurement** (SSM) only around the crash (2 km before to 0.5 km after it, opposite side within 700 m):
  in a long queue SUMO's SSM device keeps every open encounter in memory (> 4 GB per run, still growing).
- **Sublane model OFF** in Category 2 (see 6).

## 3. What happens at the crash (`src/events.py`)
1. **Crash:** at `start_s` the first vehicle(s) found 25–350 m before km 5.25 in each blocked lane brake at
   7.5 m/s² and stop; they are marked as crashed (red, no lane changes) and stay with a stop that lasts until the
   lane is cleared, so SUMO never teleports them away.
2. **Lane blocked:** the crashed vehicles block their lane. Every following vehicle must leave the lane.
3. **Merging** (section 4) and **rubbernecking** (section 5) run every second for vehicles within 520 m of the scene.
4. **Reopening:** at `reopen` / `clear_s` the crashed vehicles get their stop removed, drive off slowly (orange) and
   leave the road; the lane is free again.
5. Everything is logged in `events.csv`: `accident_planned`, `accident_vehicle`, `lane_blocked`, `merge_request`,
   `rubberneck`, `lane_reopened`, `accident_cleared`.

## 4. Merging out of the blocked lane
A driver in a blocked lane notices the obstacle at its own distance (`merge_warning_m`): calm 300 m, normal 150 m,
aggressive 40 m, cautious 400 m, heavy 250 m, reckless heavy 80 m. From then on it slows to ≤ 40 km/h at a comfortable
2 m/s² and SUMO's lane-change model moves it into the open lane when there is a gap (it keeps all its own safety
checks). Calm drivers therefore leave the lane early and in an orderly way; aggressive drivers stay at speed and
"dive in" at the last moment, using their `lcAssertive` and `lcImpatience`.

*Rejected alternative:* forcing the lane change with TraCI (`changeLane`) ignores lateral safety and produced about
ten times more side collisions; it was replaced by this "slow down and let the driver find a gap" design.

## 5. Rubbernecking (both directions)
See `docs/vehicle_and_driver_model.md` §6.1. In short: drivers within 200 m before to 50 m after the scene decide
once whether to look (calm 15%, normal 30%, aggressive 50%, heavy 20%/40%; phone users ×1.5 and film). A looker slows
to 55–80% of its speed for 3–6 s (filming: −10% more, twice as long; lanes next to the crash and the opposite
left lane −10% more), never below 15 km/h. Basis: Knoop, Hoogendoorn & van Zuylen (2008).

## 6. Why the sublane model is off in Category 2
With SUMO's sublane model (SL2015) the closure **gridlocked**: vehicles waiting to leave the blocked lane shift
sideways inside the lane, half-block the open lanes, and every lane stops (0 km/h for over 10 min), even without any
merge logic of ours and with reduced lateral freedom for cars. This is a model artefact, not traffic. With the
standard lane-change model (LC2013) traffic passes the scene at 25–30 km/h, which is realistic, and runs are about
2× faster. **Price:** motorcycles and couriers cannot filter between lanes in Category 2; they behave like narrow
cars. Category-1 runs keep the sublane model on.

## 7. Measures (`run_summary.json`, `acc_*`)

| Measure | Meaning |
|---|---|
| `acc_max_queue_km`, `acc_mean_queue_km` | length of the slow stretch (< 30 km/h) that reaches back from the scene (100 m cells; the scene cell itself is not counted, one faster cell inside the queue is tolerated) |
| `acc_time_to_max_queue_min`, `acc_queue_growth_kmh` | how fast the queue grows |
| `acc_min_upstream_speed_kmh` | lowest 1-min mean speed over the 3 km before the scene |
| `acc_recovery_time_min`, `acc_recovered` | time after clearance until the 3 km before the scene is back to ≥ 90% of its pre-crash speed for 3 min |
| `acc_queue_dissipation_min` | time after clearance until the queue is gone |
| `acc_flow_before_veh_h`, `acc_discharge_veh_h`, `acc_discharge_drop_share` | flow past the scene before and while blocked |
| `acc_opposite_speed_before/during/drop/min_kmh`, `acc_opposite_max_queue_km` | the opposite carriageway at the same place (rubbernecking) |
| `acc_dir_mean_time_loss_s`, `acc_opp_mean_time_loss_s` | mean time loss per vehicle in each direction |
| `acc_rubberneckers` (`_same`, `_opposite`, `_filming`) | drivers who slowed down to look |
| `acc_merge_requests`, `acc_merges`, `acc_late_merge_share`, `acc_median_merge_dist_m` | lane changes out of the blocked lane within 450 m of the scene; late = last 50 m |
| `acc_near_ttc_events`, `acc_near_collisions` | conflicts (TTC < 1.5 s) and collision records within 1 km before the scene |

Extra delay vs. twin (in `figures/category2/summary.csv`): `east_total_time_loss_h(crash) − east_total_time_loss_h(twin)`,
the same for west = opposite direction.

Timelines: `accident_timeline.csv` (every 10 s: queue, upstream speed, scene speed, opposite scene speed, opposite
queue), `accident_merges.csv` (every merge: time, distance, vehicle type, driver class).

## 8. Limits
- One crash place and time; real crashes cluster at merges and junctions (Category 3–4).
- No emergency vehicles reaching the scene, no police managing traffic, no lane closure signage further upstream.
- Collisions in SUMO are logged every step while two vehicles touch, and most are low-speed rear-end touches of
  phone-distracted drivers in the queue; report `collisions_moving` or unique pairs, not the raw count.
- The rubbernecking effect on the opposite side is milder in our runs than the ~50% capacity loss measured by
  Knoop et al.; their crashes were on a motorway at higher speed and with a helicopter-visible scene.

## Sources
- Incident duration, Atlanta (single-lane mean 38.9 / median 34.7 min, two-lane mean 46.3 min) and TxDOT
  (one lane 34.6, two lanes 53.6 min): FHWA/state DOT incident-duration studies, e.g.
  <https://rosap.ntl.bts.gov/view/dot/29634>
- Knoop, V. L., Hoogendoorn, S. P., van Zuylen, H. J. (2008). Capacity Reduction at Incidents: Empirical Data
  Collected from a Helicopter. *Transportation Research Record* 2071, 19–25.
- Rubbernecking and secondary crashes (NCHRP): <https://www.nap.edu/read/26486/chapter/8>
- SUMO: stops <https://sumo.dlr.de/docs/Simulation/Stops.html>, sublane model
  <https://sumo.dlr.de/docs/Simulation/SublaneModel.html>, SSM <https://sumo.dlr.de/docs/Simulation/Output/SSM_Device.html>
