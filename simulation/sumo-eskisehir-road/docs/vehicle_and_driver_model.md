# Vehicles and Drivers — SUMO Eskişehir Road Project (v2)

*Last update: 13 Dec 2026 · Code: `src/vehicles.py` (vehicle classes), `src/drivers.py` (driver profiles),
`src/demand.py` (mix) · Settings: `scenarios/defaults.json`*

This document describes **how every vehicle class and driver type behaves**, **which SUMO parameters build it** and
**which data it is based on**. All numbers are **ASSUMPTIONS**: direction and size come from Turkish data, but
they are not calibrated with vehicle or driver measurements on the Eskişehir Road.

---

## 1. Basic idea: vehicle ≠ driver

Every simulated vehicle combines two layers:

- **Vehicle (physical):** length, width, top speed, acceleration, braking (`src/vehicles.py`).
- **Driver (behaviour):** following distance, speeding, lane changing, yielding, distraction, and, new in v2,
  rubbernecking and merge timing at a crash (`src/drivers.py`).

Cars, vans, taxis, dolmuş, shuttles, motorcycles and couriers take one of the driver profiles of the scenario.
Buses, trucks and semi-trailers drive with their own professional behaviour; a share of them is "reckless".

## 2. Vehicle classes and mix (v2)

Category 1 used five classes (car 82%, motorcycle 4%, bus 4%, truck 6%, semi-trailer 4%). v2 adds the classes that
are clearly part of Eskişehir Road traffic but were missing: **light commercial vans, taxis, personnel/student
shuttles (servis), dolmuş minibuses, courier motorcycles and articulated EGO buses.**

| Class (id) | Share | Size (L × W) | Top speed | Accel. | Driver | Why this share (ASSUMPTION) |
|---|---|---|---|---|---|---|
| car (`car`) | 66.5% | 4.5 × 1.8 m | 180 km/h | 2.6 m/s² | profile | Ankara fleet ~71% cars (TÜİK 2024); minus vans, taxis, shuttles |
| light commercial van (`van`) | 10% | 5.0 × 1.95 m | 144 km/h | 2.0 | profile | kamyonet = 15% of the Turkish fleet; lower on an urban arterial |
| taxi (`taxi`) | 4% | 4.6 × 1.8 m | 162 km/h | 2.8 | profile, **professional** | Ankara ~770 residents per taxi (≈7.5 k taxis); a taxi drives ~8× a private car's km |
| shuttle midibus, *servis* (`shuttle`) | 3% | 8.5 × 2.3 m | 108 km/h | 1.3 | profile, **professional** | ~7.2 k C-plate + ~1.4 k S-plate service vehicles in Ankara; the road serves ministries, universities (ODTÜ, Bilkent, Hacettepe) and commuter sites |
| dolmuş minibus (`dolmus`) | 1% | 6.5 × 2.0 m | 119 km/h | 1.6 | profile, **professional** | minibuses 1.7% of the fleet; few dolmuş lines use the main carriageway |
| motorcycle (`moto`) | 3% | 2.2 × 0.8 m | 180 km/h | 4.0 | profile | ~89 k motorcycles in Ankara (2023, ~3% of vehicles) |
| courier motorcycle (`courier`) | 1.5% | 1.9 × 0.75 m | 119 km/h | 3.5 | profile, **professional** | moto-kurye delivery traffic, time pressure |
| city bus (`bus`) | 3% | 12 × 2.55 m | 70 km/h | 1.0 | fixed (heavy) | EGO lines on Eskişehir Road |
| articulated bus (`artbus`) | 1% | 18 × 2.55 m | 70 km/h | 0.8 | fixed (heavy) | EGO articulated buses |
| truck (`truck`) | 4.5% | 9 × 2.5 m | 90 km/h | 1.0 | fixed (heavy) | kamyon 3.2% of the fleet; the road is also D200 towards Eskişehir |
| semi-trailer (`semi`) | 2.5% | 16.5 × 2.55 m | 80 km/h | 0.6 | fixed (heavy) | |

Heavy vehicles: 11% (Category 1: 14%). The mix is **not** calibrated with a classified count of the Eskişehir Road.
ABB published total counts (37–49 thousand vehicles/day in one week of Dec 2025) but no split by class; such a count
(KGM or ABB) is the most valuable missing input for the digital twin.

**Professional drivers** (taxi, dolmuş, shuttle, courier) are under time pressure. Their aggressive share is
**twice the scenario's chaos ratio** (capped at 100%); the rest shrink proportionally. In a fully calm scenario
(chaos 0) they are calm too, so the meaning of 1.1/1.3/1.5 does not change. Example: mixed traffic (20% aggressive)
→ 40% of taxi/dolmuş/shuttle/courier drivers are aggressive.

## 3. Car and motorcycle driver profiles

### 3.1 Calm (rule-following)
Drives at the limit, keeps a safe gap (1.2 s), uses the right lane, returns right after overtaking, yields, changes
lanes slowly. Never passes on the right. All profile drivers of 1.1, 1.3 and 1.5 are calm.

### 3.2 Normal (typical Turkish driver)
**8% over the limit** (~89 km/h on an 82 km/h road): under the Highway Traffic Law (KTK) art. 51 nobody is fined up
to 10% over the limit, so most drivers drive "just under the fine". 1.0 s gap. Changes lanes for speed fairly often,
is reluctant to move back right, sometimes passes on the right. Half of mixed traffic.

### 3.3 Aggressive ("crazy") — the driver behind the chaos ratio

| Behaviour | What it does | Basis |
|---|---|---|
| Speeding | **20% over the limit** (~98 km/h), large spread between drivers | EGM 2023: ~37% of driver faults in fatal/injury crashes are "speed not adapted to conditions" |
| Tailgating | **0.6 s** gap, 1.5 m at standstill | typical aggressive violation (Turkish DBQ studies, Özkan & Lajunen) |
| Abrupt lane changes ("makas") | changes all the time, **dives into small gaps**, hard and fast lateral moves (2 m/s, twice the calm driver) | EGM 2023 first 5 months: 8,817 injury crashes with fault "wrong lane change" |
| Left-lane hogging | never moves back right | KTK art. 46: the left lane is for overtaking |
| Passing on the right | uses an empty right lane to pass | common violation |
| Not yielding | does not make room | — |
| Impatience | accepts ever smaller gaps while blocked | — |
| Hard acceleration / braking | +23% / +33% | — |
| Fast reflexes | updates decisions every 0.5 s (others 1.0 s) | needed to tailgate without crashing (Krauss: tau ≥ reaction time) |
| Phone | **20%** are distracted | section 4 |

### 3.4 Cautious (ready for rain, Category 6; not used yet)
15% below the limit, 1.8 s gap, rarely changes lanes.

### 3.5 Motorcycle and courier riders
Take one of the profiles. With SUMO's sublane model (0.8 m) on, they can ride anywhere in a lane and **filter between
two lanes**, keeping only 0.25 m (courier 0.2 m) lateral gap. **Not in Category 2:** the sublane model gridlocks at a
lane closure (see `docs/accident_model.md`), so crash runs use the standard lane-change model without filtering.

### Parameter table (SUMO names)

| Parameter | Meaning | Calm | Normal | Aggressive | Cautious |
|---|---|---|---|---|---|
| `speedFactor` | desired speed / limit | 1.00 | 1.08 | 1.20 | 0.85 |
| `speedDev` | spread between drivers | 0.05 | 0.06 | 0.10 | 0.05 |
| `tau` | time headway (s) | 1.2 | 1.0 | 0.6 | 1.8 |
| `minGap` | standstill gap (m) | 2.5 | 2.0 | 1.5 | 3.5 |
| `sigma` | imperfection (0–1) | 0.2 | 0.4 | 0.7 | 0.3 |
| `actionStepLength` | reaction time (s) | 1.0 | 1.0 | 0.5 | 1.0 |
| accel / decel multiplier | × vehicle value | 1.0 / 1.0 | 1.1 / 1.1 | 1.23 / 1.33 | 0.8 / 0.8 |
| `lcSpeedGain` | change lane for speed | 1 | 2 | 8 | 0.5 |
| `lcSpeedGainRight` | gain speed by moving right | 0.1 | 0.3 | 1.0 | 0.1 |
| `lcKeepRight` | return to the right lane | 1 | 0.5 | 0 | 1.5 |
| `lcAssertive` | accept small gaps | 1 | 1.5 | 3 | 0.8 |
| `lcCooperative` | make room for others | 1 | 0.7 | 0.2 | 1 |
| `lcImpatience` | growing impatience | 0 | 0.3 | 1 | 0 |
| `lcOvertakeRight` | pass on the right | 0 | 0.2 | 1 | 0 |
| `maxSpeedLat` | lateral speed (m/s) | 1.0 | 1.3 | 2.0 | 0.8 |
| distracted share | phone | 5% | 10% | 20% | 5% |
| **rubberneck share** (v2) | looks at a crash | **15%** | **30%** | **50%** | 20% |
| **merge warning** (v2) | notices a blocked lane at | **300 m** | **150 m** | **40 m** | 400 m |

## 4. Phone-distracted driver

**Basis:** in EGM special inspections **6.9% (2019; 5,457 of 78,761)** and **15.5% (2020; 18,002 of 115,805)** of the
checked drivers were using a phone while driving. In a survey of 530 bus/truck drivers, 51% said they use the phone
while driving (self-report).

**In the simulation** a share of every profile is "distracted" (`_distracted` in the vType id) and carries SUMO's
**driverstate** device: it misjudges the gap and speed difference to the leader (slowly drifting error) and notices
small changes late, so it brakes late and hard. Parameters: `initialAwareness` 0.5, `errorTimeScaleCoefficient` 100,
`errorNoiseIntensityCoefficient` 0.2, `headwayErrorCoefficient` 0.75, `speedDifferenceErrorCoefficient` 0.15.
Shares: calm 5%, normal 10%, aggressive 20%, heavy-vehicle drivers 10% (mixed traffic ≈ 10%).

## 5. Heavy-vehicle drivers (bus, articulated bus, truck, semi-trailer)

### 5.1 Rule-following
Keeps right (`lcKeepRight` 3–5), rarely overtakes, long gaps (1.4–1.6 s), `speedFactor` 0.95–1.0.

### 5.2 Reckless
By law heavy vehicles keep right. The reckless driver **moves to the left lanes**, forces overtaking, follows
closely. Share = the scenario's chaos ratio. Written on top of the vehicle's own behaviour: `lcKeepRight` 0.2,
`lcSpeedGain` 2, `lcAssertive` 2, `lcCooperative` 0.3, `tau` 1.0 s, `sigma` 0.6, `speedFactor` 1.08.
vType id ends in `_reckless` (e.g. `truck_reckless`).

## 6. Incident behaviours (new in v2, used in Category 2)

**Nobody is a perfect driver.** Both behaviours exist in every profile; the aggressive ones show them most.

### 6.1 Rubbernecking (slowing down to look at a crash)
- **Who:** every driver passing the crash scene (200 m before to 50 m after it) decides once whether to look, with the
  profile's `rubberneck_share`: calm 15%, normal 30%, aggressive 50%; heavy-vehicle drivers 20% (reckless 40%; high
  cab, good view). A **phone-distracted** driver looks 1.5× as often (at most 90%) and **films**: slows 10% more and
  looks twice as long.
- **Where:** in the crash direction **and on the opposite carriageway**, where no lane is blocked.
- **How:** the looker eases off to 55–80% of its speed (lanes next to the crash and the median-side left lane of the
  opposite direction: 10% more), at a comfortable 2 m/s², holds it for 3–6 s, then speeds up again. Never below 15 km/h.
- **Basis:** Knoop, Hoogendoorn & van Zuylen (2008, *Transportation Research Record* 2071) filmed two crashes from a
  helicopter: rubbernecking **halved the capacity of the opposite carriageway** although no lane was blocked there;
  drivers in the left (median-side) lane slowed most; trucks and cars reacted differently. In 637 incidents, 12%
  caused rubbernecking queues; ~10% of secondary crashes are linked to rubbernecking in the opposite direction
  (Karlaftis et al. 1999, via NCHRP). The shares per profile are our assumption.

### 6.2 Merge timing at a blocked lane ("son anda dalma")
- A driver in a blocked lane **notices** the obstacle at its `merge_warning_m`: calm 300 m (hazard lights seen early),
  normal 150 m, aggressive 40 m, heavy 250 m (reckless 80 m).
- From then on it approaches slowly (≤ 40 km/h, braking at 2 m/s²); the faster neighbour lane makes SUMO's own
  lane-change model move it over, with its own gap checks. An aggressive driver keeps its speed until the last 40 m and
  then **dives** into the next lane (`lcAssertive` 3, `lcImpatience` 1).
- A forced TraCI lane change was tested first and rejected: in the sublane model it ignores lateral safety and gave
  ~10× more side collisions.

## 7. Chaos ratio

**Definition:** share of aggressive drivers, 0–1; our counterpart of KGM's "chaos" metric. The same share is applied
to heavy-vehicle drivers as "reckless" and doubled for professional drivers.

| Scenarios | Driver mix | Chaos ratio |
|---|---|---|
| 1.1, 1.3, 1.5, 2.1, 2.2 | 100% calm | 0 |
| 1.4, 1.7, 2.4, 2.5, 2.6 (mixed) | 30% calm, 50% normal, 20% aggressive | 0.2 |
| 1.2, 1.6, 2.3 | 100% aggressive | 1.0 |
| chaos sweep (`scenarios/sweep/`) | aggressive = c; the rest calm:normal = 3:5 | 0 … 1.0 |

**Measured chaos** (behaviour that appears on the road; `run_summary.json`, samples of all vehicles every 10 s):
`chaos_above_tolerance_share` (faster than limit + 10%), `chaos_short_headway_share` (time gap < 1 s),
`chaos_left_lane_share`, `chaos_heavy_left_lane_share`, `chaos_right_pass_share` (lane changes to the right to gain speed).

## 8. Limits and open points
- Driver parameters are **not calibrated**: no Turkish observation data were found that map directly to following
  distance, lane-change frequency or left-lane use. We use crash-fault statistics, inspection results and legal thresholds.
- Vehicle shares come from registration statistics, not from a classified count on the road.
- Rubbernecking shares and slow-down sizes are assumptions; only the direction and the size of the effect
  (Knoop et al.) come from literature. Our simulated opposite-direction effect is smaller than the 50% capacity
  loss they measured (see README).
- Forcing in from side roads and ramps ("burnunu sokma") comes with Categories 3–4.

## Sources
- TÜİK Motor Land Vehicles, Dec 2024 (fleet by class, Türkiye) — via <https://www.alomaliye.com/2025/01/22/2024-yilinda-2-milyon-598-bin-816-adet-tasitin-trafige-kaydi-yapildi/>
- Ankara fleet 2024 (2.78 M vehicles, 1.98 M cars): <https://www.birgun.net/haber/ankarada-dikkat-ceken-nufus-artisi-su-tuketimi-gercek-tabloyu-gosterdi-606031>, <https://www.dunya.com/sektorler/otomotiv/otomobil-sahipliginde-ankara-ilk-sirada-haberi-301119>
- Motorcycles by province 2023: <https://statista.com/statistics/1424291/number-of-registered-motorcycles-turkey-provinces>
- Taxis per resident (Ankara 770): <https://www.sozcu.com.tr/istanbullulara-kotu-haber-8inci-defa-reddedildi-wp6614957>
- Ankara service vehicles (C/S plates): <https://www.hurriyet.com.tr/yerel-haberler/ankara/abbye-c-plaka-cagrisi-42144095>
- ABB Eskişehir Road counts, Dec 2025: <https://s.ankara.bel.tr/s3/abb/2026/06/17/e7e9befc-6eaa-49af-bb9c-c63f319075b5.pdf>
- Söğütözü peak load (1,850–2,100 veh/h/lane): <https://www.ekonomiankara.com/sogutozu-eskisehir-yolu-aksinda-trafik-yuku-kapasiteyi-asiyor/14706>
- Knoop, Hoogendoorn, van Zuylen (2008), Capacity Reduction at Incidents: Empirical Data Collected from a Helicopter, TRR 2071: <https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_35311174>; rubbernecking statistics: <https://rosap.ntl.bts.gov/view/dot/29634>, <https://www.nap.edu/read/26486/chapter/8>
- EGM monthly statistics 2023: <https://www.trafik.gov.tr/kurumlar/trafik.gov.tr/04-Istatistik/Aylik/202309/ekim23.pdf>
- EGM first 5 months 2023 (wrong lane change): <https://haber.sol.org.tr/haber/egm-yilin-ilk-5-ayinda-207-bin-675-kaza-gerceklesti-1056-kisi-oldu-377214>
- Speed tolerance (KTK art. 51): <https://e-yasamrehberi.com/oto-rehberi/karayolu-hiz-sinirlari.html>
- EGM phone inspections 2020 / 2019: <https://www.trthaber.com/haber/turkiye/turkiye-genelinde-18-bin-surucuye-cep-telefonu-cezasi-492190.html>, <https://www.turkiyegazetesi.com.tr/yasam/cep-telefonu-kullanan-5-bin-surucuye-ceza-648725>
- Driver survey: <https://www.tgrthaber.com/yasam/iki-soforden-biri-seyir-halindeyken-telefonla-temas-halinde-2668638>
- Özkan & Lajunen, Turkish DBQ: <https://avesis.metu.edu.tr/yayin/47a180ad-79a9-412d-b109-3a2a34bcb1c4/a-new-addition-to-dbq-positive-driver-behaviours-scale>
- SUMO driverstate: <https://sumo.dlr.de/docs/Driver_State.html> · vehicle/driver parameters: <https://sumo.dlr.de/docs/Definition_of_Vehicles%2C_Vehicle_Types%2C_and_Routes.html>
