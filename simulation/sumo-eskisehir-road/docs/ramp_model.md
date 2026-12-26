# Ramps, weaving and lane drop (Category 4)

Category 4 uses the road of Category 3 (`docs/junction_model.md`) and switches on one place at a time. Everything not listed here
(vehicles, drivers, merging behaviour, measurement) is the same as in Category 3.

## Studied places

| Element | Eastbound | Westbound | Source |
|---|---|---|---|
| On-ramp (4.1, 4.2, 4.6) | Bilkent, edge `28212297#2`, km 4.81, 2 lanes | ODTÜ, edge `279827414`, km 2.69, 2 lanes | OpenStreetMap |
| Off-ramp (4.3) | ODTÜ, edge `911620275#0`, km 6.2, 2 lanes | Bilkent, edge `28212300`, km 4.0, 2 lanes | OpenStreetMap |
| Weaving (4.4) | cloverleaf loops at Bilkent: join km 4.50, exit km 4.60 (107 m) | loops at ODTÜ: join km 2.52, exit km 2.61 (92 m) | OpenStreetMap |
| Lane drop (4.5) | edge `1073556129.s1`, km 2.5–3.0, 3 → 2 lanes | edge `1456471582.s1`, km 5.0–5.35, 3 → 2 lanes | **assumption** (roadworks) |

`src/make_ramp_scenarios.py` writes the scenario files. In each scenario the studied ramps get a fixed volume (`ramp_q`, veh/h), the other
side roads are empty (4.1, 4.2, 4.4) or low (4.3, 4.5, 4.6). `exit_factor` multiplies the share of vehicles that take an exit
(4.3: ×2, 4.4: ×3). `exit_blocks` makes an exit road crawl at 5 km/h for a time window (4.3: minutes 25–45). `side_waves` adds vehicles
to a ramp for a time window (4.6: +1,100 veh/h, minutes 25–35).

**Ramp volume limit.** The map feeds each studied ramp from one lane of the road behind it. That lane carries about 1,700–1,750 veh/h at
most, so ramp volumes stop at 1,500 veh/h. Putting vehicles on random lanes instead put cars on lanes that do not lead to the ramp, so it
was not used.

## Lane drop network

`src/build_lane_drop.py` copies `corridor.net.xml`, removes the right lane of the two edges above and makes their start a zipper node
(drivers take turns). Result: `corridor_drop.net.xml` / `.json`. `./run.sh check` tests it with the other networks.

## Motorcycles filter past the queue

From Category 4 on, motorcycles (3% of the traffic) and couriers (1.5%) can ride past a queue.

- **Road:** `src/build_filter_lane.py` adds a 1 m strip beside the leftmost lane of every main-road edge, open to motorcycles only
  (`corridor_moto.net.xml`, `corridor_drop_moto.net.xml`). All other lanes, connections and edge ids stay the same.
- **Speed:** every 5 s `src/filtering.py` sets the speed of each strip: if the lanes beside it are slower than 40 km/h, the strip allows
  their speed + 15 km/h; otherwise it is closed to faster riding. Both numbers are **assumptions** (`"filtering"` in each 4.x scenario).
- **Switch:** off in `scenarios/corridor_defaults.json` (Category 3 was simulated without it), on in every Category 4 scenario. A rerun of
  4.1 seed 1 after moving the switch gave the identical `run_summary.json`.
- **Why not SUMO's sublane model:** tested on the peak hour, it locked the road (delay 193 → 380–679 s). Moving motorcycles between
  gaps with TraCI crashed SUMO across edges and caused many collisions. The strip was tested in six runs before the batch.
- **Measured:** `queue_speed_moto_kmh` and `queue_speed_car_kmh` in `run_summary.json`: mean speed of each kind at places and minutes
  slower than 20 km/h where both are present (empty when there is no queue).

## Predictive speed control (4.6_pred)

`Predictive` in `src/control/controllers.py` extends the rule-based controller. Every 60 s, for each studied on-ramp:
expected flow = flow on the main road before the merge + vehicles on the ramp. If expected flow / (1,850 veh/h × lanes after the merge) is
≥ 0.9, 1.0 or 1.1, the three segments before the merge get 70, 60 or 50 km/h, even if speed is still high. The 1,850 veh/h per lane is an
**assumption**. Like every limit, the result passes the safety filter (steps of at most 10 km/h, at most 20 km/h between neighbours).

In 4.6 it was not better than the simple rule, because the westbound jam starts at km 5.5, 2.8 km after the ramp.

## Scenarios

| Code | Main road | Side roads | Drivers | Studied | Twin |
|---|---|---|---|---|---|
| 4.1 | low | none | calm | on-ramps 240 veh/h | 4.1_none |
| 4.2 | high | none | mixed | on-ramps 1,500 veh/h | 4.2_none |
| 4.3 | high | low | mixed | off-ramps blocked min 25–45, exit share ×2 | 4.3_open |
| 4.4 | medium-high | none | aggressive | weaving: joins 900 (E) / 1,400 (W), exit share ×3 | 4.4_none |
| 4.5 | high | low | mixed | 3 → 2 lanes | 4.5_open |
| 4.6 | medium-high | low | mixed | on-ramps 400 veh/h + 1,100 for min 25–35 | 4.6_none |
| sweep4 | 3,600–5,400 | none | mixed | on-ramps 600–1,500 veh/h, 45 min, 3 seeds | – |

Variants: `_vsl` (rule-based control), `4.6_pred` (predictive), `4.4_mixed` (mixed drivers). Main-road levels as in Category 3.
