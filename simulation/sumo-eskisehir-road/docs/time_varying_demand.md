# Demand that changes over time (Category 5)

Categories 1–4 kept the traffic constant during a run. Category 5 asks what happens when it grows, falls, comes in platoons, stops and
returns, or is different in the two directions. It is also the first category on **map version 2**.

## The road: map version 2

Categories 1–4 stay on their own networks; their results are not touched. From Category 5 on every run uses `corridor_v2`:

| | Categories 3–4 (`corridor`) | From Category 5 (`corridor_v2`) |
|---|---|---|
| Lanes per direction | 2–7, as tagged in OpenStreetMap | 4 everywhere, plus acceleration and weaving lanes |
| Length | 8.8–8.9 km | 10.33 km, both directions start and end at the same cross-section |
| Interchanges | all junctions and side streets | seven: Ümitköy, Beytepe–Hacettepe, Türkan Saylan, Bilkent, ODTÜ, Söğütözü, Konya Yolu |
| Side roads | 1–2 km, as mapped | cut about 320 m from the main road |
| Traffic lights | none | 4, where the Söğütözü ramps cross the side road at the same level |
| Control segments | 18 + 18 | 21 + 21, about 500 m each |

`sumo/network/source/corridor_v2_map.json` holds the drawing (OpenStreetMap geometry, simplified). `src/build_corridor_v2.py` turns it into
the SUMO network and adds what a drawing does not show:

- **Acceleration lane:** every ramp joins on its own lane, 200 m long; it ends in a zipper node (drivers take turns). Eastbound at Konya Yolu the map ends after 91 m of it.
- **Weaving lane:** if the next exit is closer than 330 m, that lane runs on to the exit (eight places, 96–194 m long).
- **Speed limits:** main road 82 km/h, side roads 50, ramps 30–60 km/h from their tightest curve. **Assumption.**
- **Traffic lights:** SUMO's actuated program. **Assumption**, no signal plans are available.
- **Motorcycle strip:** as in Category 4 (`corridor_v2_moto`).

`python src/check_corridor.py` and `tests/test_corridor_v2.py` check that every lane leads on, every ramp reaches the main road and no two
streams cross at a fork.

**The four lanes are a simplification.** They match the lane tags of OpenStreetMap on about half of the length. The position of the
Türkan Saylan interchange was taken from the bridge junction of Şehit Mehmet Bayraktar Caddesi. Because the road is different, **numbers of
Category 5 must not be compared with those of Categories 3–4**; every scenario is compared with its own twin.

## Demand

`src/corridor_demand.py` reads three new fields of a scenario:

| Field | Meaning |
|---|---|
| `demand_curve.east` / `.west` | `[[second, factor], …]`: the flows of that direction times this factor; straight lines between the points, two points at the same second make a jump |
| `demand_curve.side` | optional own curve for the ramps; without it they follow the main road |
| `demand_curve.pulse` | platoons on the main road: during the first `on_s` of every `cycle_s` seconds the flow is `on` times the mean, otherwise what keeps the mean unchanged |

The curve is cut into slices of one minute (15 s for platoons). Inside a slice vehicles arrive at random (Poisson), as in all other categories.

**How much traffic is "high"?** In a capacity test on the new road 6,800 veh/h or more at the start of the map made the queue stand *before* the
map while the road itself flowed; nothing could be controlled. So 5,900 veh/h enter at the start and more vehicles join at the ramps than
leave (`end_flow` 1.3): about 7,700 veh/h would pass the end, 1,900 per lane, inside the 1,850–2,100 veh/h per lane reported for the peak at
Söğütözü. The jam then starts where it does in reality, at the places where ramps join.

| Level | Entering the main road (veh/h per direction) |
|---|---|
| low | 2,100 |
| medium | 4,000 |
| medium-high | 5,000 |
| high | 5,900 |

## Scenarios

Written by `src/make_timevarying_scenarios.py`. Each has a warm-up of 15 minutes. A twin has the **same number of vehicles** without the change.

| Code | What | Drivers | Measured | Twin |
|---|---|---|---|---|
| 5.1 | grows from low to high in one hour, then 20 min high | mixed | 90 min | `5.1_even`, spread evenly |
| 5.2 | 20 min high, then falls to low in one hour | mixed | 90 min | `5.2_even`, spread evenly |
| 5.3 | medium-high; one minute at 1.7 times the mean, one minute at 0.3 times | mixed | 60 min | `5.3_even`, even arrivals |
| 5.4 | medium; the main road is cut to 5% for 10 min (minutes 35–45), the missing vehicles return within the next 20 min, which lifts it to the high level | calm | 75 min | `5.4_steady`, no interruption |
| 5.5 | eastbound high, westbound low | mixed | 60 min | `5.5_even`, both directions at the mean |

Every scenario runs without control, with segment speed control (`_vsl`) and with predictive control (`_pred`), 10 seeds each. `sweep5` tests how high
(5,100–6,300 veh/h) and how fast (15, 30, 60 min) the morning may rise, 3 seeds each.

The scenario plan asks for four control approaches. The two that need a trained model (GNN + MARL) do not exist yet; the scenarios are ready for them.

## New measures

In `run_summary.json` (only on map version 2):

| Measure | Meaning |
|---|---|
| `limit_changes` | how often a segment limit changed after the warm-up |
| `limit_reversals` | a limit that goes up again within 5 min after it went down, or the other way round (control stability, 5.4) |
| `reduced_limit_segmin` | segment-minutes with a limit below 82 km/h |
| `needless_limit_segmin` | … of these, with at least 70 km/h in the segment and in the next two (limits that stay too long, 5.2) |
| `first_limit_min_east` / `_west` | minute of the first lowered limit (early intervention, 5.1) |

`trip_timeline.csv` lists trips and mean delay per direction and planned departure minute. Ramp delays are measured against the speed limits of the ramp
itself (Categories 3–4: 50 km/h). Vehicle positions are saved **every second** (`fcd_1s.xml.gz`); the measurements still read the 10 s file.

## Delay is measured against the legal limit

`mean_delay_s` of Categories 1–4 is SUMO's `timeLoss` plus the wait outside the map. SUMO counts `timeLoss` from the limit that is **shown at
that moment**. When the control lowers the limit to 50 km/h, the time lost by driving 50 instead of 82 is not counted, so runs with control look
better than they are. From Category 5 on, `mean_delay_s` = travel time + wait outside the map − travel time at the legal limits. SUMO's value is
kept as `sumo_time_loss_s`.

The same recorded trips of Categories 3–4, counted both ways (`src/analysis/delay_definition_check.py`, `figures/category5/delay_definition_check.csv`,
10 seeds, 95% interval of the difference in seconds):

| With control | SUMO time loss | Against the legal limit |
|---|---|---|
| 3.3_vsl | 558 → 509 s [-71; -26] | 557 → 554 s [-26; +19] |
| 3.5_open_vsl | 353 → 335 s [-29; -7] | 351 → 383 s [+21; +43] |
| 4.2_vsl | 117 → 96 s [-27; -15] | 115 → 136 s [+13; +30] |
| 4.3_vsl | 110 → 85 s [-37; -11] | 108 → 128 s [+6; +35] |
| 4.4_vsl | 21 → 20 s [-1; +0] | -10 → -10 s [-0; +0] |
| 4.5_vsl | 245 → 212 s [-44; -23] | 244 → 248 s [-7; +15] |
| 4.6_vsl | 45 → 40 s [-8; -0] | 43 → 57 s [+8; +19] |
| 4.6_pred | 45 → 43 s [-5; +2] | 43 → 77 s [+29; +38] |

So the gains of 1–22% shown for the speed control in Categories 3–4 come from the definition: against the legal limit the control saves no
time in any of them and costs time in five. The README shows both values and the result papers of Categories 3–4 carry a correction.
