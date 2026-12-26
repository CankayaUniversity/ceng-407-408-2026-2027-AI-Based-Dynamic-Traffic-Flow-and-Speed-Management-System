# Junctions and side roads (Category 3)

## Road

`src/build_corridor.py` cuts the corridor out of the OpenStreetMap network of Ankara: both carriageways between Ümitköy and
Söğütözü, every road of class *tertiary* or higher that joins or leaves them, and the streets the project had missed before
(2075. and 2079. Cadde, İsmail Karakaya Caddesi, the collector roads). Result: **27 joining roads and 27 exits**, with the
real lane counts, lengths and curves. At least 600 m of road stays behind every large ramp, so its queue is on the map.

| Element | Source |
|---|---|
| Geometry, lane counts, position of ramps and exits | OpenStreetMap |
| Speed limit of the main road, 82 km/h | OpenStreetMap / legal limit |
| Acceleration lane, 180 m, where the map has none | **assumption** (OSM rarely draws them) |
| End of the acceleration lane: vehicles take turns (zipper) | **assumption**, chosen because drivers here do not wait |
| Volume on every ramp, share of each exit | **assumption**: no public ramp counts exist |
| Hourly shape of the working day | **assumption**, built on published peak hours; daily total matches ABB's count |

## The second check of the junctions

In the first version the side roads locked up: a driver stood up to 810 s at a give-way line. Seven causes were found, all of them
in the map or in the driver rules, none in the traffic volume:

1. **Give-way lines.** SUMO's minor-road driver waits for a gap that never comes. → Every joining road now ends in an
   acceleration lane or takes turns with the main road.
2. **Taking turns alone is slow** (about 1,000 veh/h per lane). → Acceleration lanes first, taking turns only at their end.
3. **Two-lane ramps fed by one lane** (ODTÜ). → Both lanes are fed.
4. **Main-road lanes that led nowhere** (5 places). → They merge.
5. **Crossing streams at forks** (ODTÜ, Ümitköy and two exits): a right-hand branch was fed from the left lane, so
   turning cars cut across the straight ones and both stopped. → Lanes are ordered as on the road.
6. **Collector lanes that led nowhere** (the collector road drops from 4 to 2 lanes near Bilkent, westbound). → They merge.
7. **Wrong-lane stand-offs before the exits.** Found in the first full batch: two cars side by side, each needing the other's
   lane, stood until SUMO removed one after 5 minutes. Queues of kilometres formed behind them while the road ahead was empty
   (up to 234 removed cars per run). → Drivers now force their way in or follow their lane, see below. The whole batch was
   simulated again.

`./run.sh check` tests all of this (dead ends, give-way lines, crossing streams, broken routes) and must print `problems: 0`.

## Merging behaviour

| Driver | Smallest accepted gap (s) | Readiness to make the main road brake | Squeezes in after being blocked for (s) |
|---|---|---|---|
| calm | 0.8 | 0.4 | 15 |
| normal | 0.6 | 0.6 | 10 |
| aggressive | 0.3 | 1.0 | 4 |
| heavy vehicle | 0.8 | 0.5 | 15 |

A driver in the wrong lane before a fork or a merge (`ImpatientDrivers` in `src/corridor_sim.py`):

1. after the time in the last column, standing: noses into the next lane as soon as the car physically fits;
2. after twice that time: gives up and follows the lane, so takes the exit by mistake or misses it and drives on.

Both are written to `events.csv` (`forced_lane_change`, `missed_turn`) and counted in `run_summary.json`. Drivers who missed a
turn are left out of the origin–destination travel times.

These values are assumptions (`MERGE` in `src/drivers.py`). SUMO's default is a gap of 1 s and no impatience at all.

## Motorcycles

Motorcycles (3%) and couriers (1.5%) are in the traffic, but in Category 3 they queue like cars: they do not ride between the lanes.
SUMO's sublane model would allow it but locks this road artificially (tested on the peak hour, 30 min, seed 1: delay 193 →
380–679 s, moving collisions 27 → 193–4,389). A working solution (a 1 m strip only motorcycles may use: `src/filtering.py`,
`src/build_filter_lane.py`) is ready but switched off here (`"filtering"` in `scenarios/corridor_defaults.json`); it is used from
Category 4 on. In six test runs it made motorcycles 3–7 km/h faster than cars inside the queue.

## Scenarios

| Code | Main road | Side roads | Drivers | Twin |
|---|---|---|---|---|
| 3.1 | low | low | calm | no side roads |
| 3.2 | medium | medium | mixed | no side roads |
| 3.3 | medium-high | very high | mixed | no side roads |
| 3.4 | high | high | aggressive | no side roads |
| 3.5 | high | high | mixed; exit roads at ODTÜ (east) and Bilkent (west) crawl at 5 km/h from min 25 to 45 | exits open |
| 3.6 | medium | medium | mixed; +1,200 veh/h from Bilkent (east) and ODTÜ (west) from min 25 to 35 | 3.2 |
| 3.7_day | 06:00–22:00 profile | same profile | mixed | – |

Main road per direction: low 1,800, medium 3,600, medium-high 4,400, high 5,100 veh/h. Large ramp per lane: low 120,
medium 280, high 420, very high 650 veh/h. Everyday braking events ("phantom brakes") happen every 1–3 minutes per direction.

## Solution tested

`_vsl`: rule-based speed limits per 500 m segment, updated every 60 s, at most 10 km/h per step and 20 km/h between
neighbours. Widening the road (the "3 + 2 = 5 lanes" idea of the videos) is left out on purpose: it is construction work,
not something a speed-control agent can decide.

## Phantom jam experiment

`src/phantom.py`: 120 cars in one lane at 90 km/h; the first brakes to 80 km/h for 3 s. Car following is IDM with a 0.9 s action step.
The setting was chosen so that (1) nothing happens without the brake, (2) the wave grows with it, (3) two-second gaps
damp it. The wave grows **more slowly** than in the video (there car 26 stopped; here cars come to a standstill only around car 100).
With very short gaps some cars touch in the standstill; the runs count them.
