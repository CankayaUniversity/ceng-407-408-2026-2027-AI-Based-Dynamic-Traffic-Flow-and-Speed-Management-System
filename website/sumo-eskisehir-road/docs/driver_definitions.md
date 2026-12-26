# Driver Definitions — SUMO Eskişehir Road Project

*Last update: 29 November 2026 · Code: `src/drivers.py` (profiles), `src/vehicles.py` (heavy vehicles and motorcycles),
`src/demand.py` (mix) · Settings: `scenarios/defaults.json`*

This document explains **how each driver type behaves** in the simulation, **which SUMO parameters define it** and
**which data it rests on**. All numbers are **ASSUMPTIONS**: direction and size were taken from Turkish data, but they
were not calibrated with driver data measured on Eskişehir Road.

---

## 1. Basic idea: vehicle ≠ driver

Every vehicle in the simulation combines two layers:

- **Vehicle (physical):** length, width, top speed, acceleration, braking power. A semi-trailer, for example, is 16.5 m
  long and speeds up slowly (`src/vehicles.py`).
- **Driver (behaviour):** how close it follows, how far it exceeds the limit, how often it changes lanes,
  whether it gives way, whether it is distracted (`src/drivers.py`).

For cars and motorcycles the driver profile is chosen separately: the same car can be "calm" or "reckless". Bus, truck
and semi-trailer drivers have their own professional behaviour; some of them are marked as "reckless drivers"
(see Section 4).

---

## 2. Driver profiles of cars and motorcycles

### 2.1 Calm driver (follows the rules)
Drives at the limit, keeps a safe gap (1.2 s), uses the right lane, returns to the right after overtaking,
gives way, changes lanes gently and slowly. Never passes on the right. Makes no sudden moves.
In scenarios 1.1, 1.3 and 1.5 all car/motorcycle drivers are like this.

### 2.2 Normal driver (typical Turkish driver)
**Exceeds the limit by 8%** (~89 km/h on an 82 km/h road): under Art. 51 of the Highway Traffic Law (KTK), drivers up to
10% over the limit are not fined, so most drive "just below the fine". Keeps 1.0 s to the vehicle ahead.
Changes lanes moderately often to gain speed, is a little reluctant to return to the right, sometimes passes on the right.
Makes up half of the mixed traffic.

### 2.3 Aggressive / "reckless" driver (makes up the chaos ratio)
The owner of the behaviour that we call "chaos ratio" and KGM calls "chaos". Impatient:

| Behaviour | What it does | Why (basis) |
|---|---|---|
| Speed | Exceeds the limit by **20%** (~98 km/h), large differences between drivers | EGM 2023: ~37% of the driver faults in fatal and injury accidents are "not adapting speed to the conditions" |
| Tailgating | Follows at **0.6 s**, leaves 1.5 m when standing | Tailgating is a typical item of aggressive violations (Turkish DBQ studies, Özkan & Lajunen) |
| Weaving / sudden lane changes | Constantly changes lanes for speed, **dives into small gaps**, crosses the lane hard and fast (lateral speed 2 m/s, twice the calm driver) | EGM, first 5 months of 2023: "faulty lane change" was the fault in 8,817 injury accidents |
| Hogging the left lane | **Never** returns to the right, stays in the left lane | KTK Art. 46: the left lane is for overtaking |
| Passing on the right | Passes on the right if that lane is free | common violation |
| Not giving way | Does not make room for others who want to change lanes | — |
| Impatience | Accepts smaller gaps the longer it waits | — |
| Hard braking / acceleration | Accelerates (23%) and brakes (33%) harder | — |
| Quick reflexes | Updates its decisions every 0.5 s (others 1.0 s) | Needed to follow closely without crashing (in the Krauss model the time gap must be ≥ the reaction time) |
| Distraction | **20%** of these drivers are busy with a phone | see Section 3 |

### 2.4 Cautious driver (ready for Category 6 — rain, not used yet)
Drives 15% below the limit, keeps 1.8 s, rarely changes lanes.

### 2.5 Motorcycle rider
A motorcycle also gets one of the profiles above (calm/normal/aggressive). In addition it **rides between lanes:**
SUMO's sublane model (0.8 m) is on, so a motorcycle can ride anywhere inside the lane, can pass vehicles through the
gap between two lanes and keeps a smaller sideways distance to others (0.25 m).
This is common in Turkish city traffic.

### Parameter table (SUMO names)

| Parameter | Meaning | Calm | Normal | Aggressive | Cautious |
|---|---|---|---|---|---|
| `speedFactor` | desired speed relative to the limit | 1.00 | 1.08 | 1.20 | 0.85 |
| `speedDev` | speed difference between drivers | 0.05 | 0.06 | 0.10 | 0.05 |
| `tau` | time gap (s) | 1.2 | 1.0 | 0.6 | 1.8 |
| `minGap` | gap when standing (m) | 2.5 | 2.0 | 1.5 | 3.5 |
| `sigma` | driver imperfection / speed fluctuation (0–1) | 0.2 | 0.4 | 0.7 | 0.3 |
| `actionStepLength` | reaction time (s) | 1.0 | 1.0 | 0.5 | 1.0 |
| acceleration / braking factor | multiplied with the vehicle's value | 1.0 / 1.0 | 1.1 / 1.1 | 1.23 / 1.33 | 0.8 / 0.8 |
| `lcSpeedGain` | wish to change lanes for speed | 1 | 2 | 8 | 0.5 |
| `lcSpeedGainRight` | wish to speed up on the right | 0.1 | 0.3 | 1.0 | 0.1 |
| `lcKeepRight` | wish to return to the right lane | 1 | 0.5 | 0 | 1.5 |
| `lcAssertive` | courage to enter small gaps | 1 | 1.5 | 3 | 0.8 |
| `lcCooperative` | willingness to give way | 1 | 0.7 | 0.2 | 1 |
| `lcImpatience` | growing impatience while waiting | 0 | 0.3 | 1 | 0 |
| `lcOvertakeRight` | passing on the right | 0 | 0.2 | 1 | 0 |
| `maxSpeedLat` | lateral speed of a lane change (m/s) | 1.0 | 1.3 | 2.0 | 0.8 |
| distracted share | share busy with a phone | 5% | 10% | 20% | 5% |

---

## 3. Driver distracted by a phone

**Basis:** in special controls by the EGM, **6.9% (2019; 5,457 of 78,761)** and **15.5% (2020; 18,002 of 115,805)** of the
drivers checked were caught using a phone while driving. In a survey of bus/truck drivers (530 drivers), 51% said that
they are in contact with their phone while driving (self-report, not observation).

**In the simulation:** part of each profile is created as "distracted" (`_dikkatsiz` in the vehicle type name). These
drivers get SUMO's **driverstate** device:

- they **misjudge the distance and speed** of the vehicle ahead (perception error); the error drifts slowly (absent-minded look);
- they **notice small changes late** (perception threshold), so they brake late and hard.

| Parameter | Value | Meaning |
|---|---|---|
| `initialAwareness` | 0.5 | level of attention (1 = full attention) |
| `errorTimeScaleCoefficient` | 100 | how slowly the error changes |
| `errorNoiseIntensityCoefficient` | 0.2 | size of the error |
| `headwayErrorCoefficient` | 0.75 | error in judging the distance |
| `speedDifferenceErrorCoefficient` | 0.15 | error in judging the speed difference |

Shares: calm 5%, normal 10%, aggressive 20%, bus/truck/semi-trailer drivers 10%. The mean in mixed traffic is ~10%, the
middle of the rates found in the controls.

---

## 4. Heavy vehicle drivers (bus, truck, semi-trailer)

### 4.1 Law-abiding driver
Stays in the right lane (strong wish to return to the right: 3–5), rarely overtakes, keeps a long gap (1.4–1.6 s).

| | Bus | Truck | Semi-trailer |
|---|---|---|---|
| Length × width | 12 × 2.55 m | 9 × 2.5 m | 16.5 × 2.55 m |
| Top speed | 70 km/h | 90 km/h | 80 km/h |
| Acceleration | 1.0 m/s² | 1.0 m/s² | 0.6 m/s² |
| `speedFactor` | 0.95 | 1.00 | 0.95 |
| `tau` (time gap, s) | 1.4 | 1.5 | 1.6 |
| `minGap` (m) | 3.0 | 3.0 | 3.5 |
| `sigma` | 0.4 | 0.5 | 0.5 |
| `lcKeepRight` | 5 | 3 | 5 |
| `lcSpeedGain` | 0.3 | 0.5 | 0.3 |

### 4.2 "Reckless" heavy vehicle driver
Under the KTK heavy vehicles must drive on the right. A reckless driver **moves to the left lanes**, pushes to overtake and
tailgates. Their share equals the chaos ratio of the scenario (20% in mixed traffic). These settings overwrite the
vehicle's own values: `lcKeepRight` 0.2, `lcSpeedGain` 2, `lcAssertive` 2, `lcCooperative` 0.3, `tau` 1.0 s, `sigma` 0.6,
`speedFactor` 1.08. The vehicle type name contains `_deli` (e.g. `kamyon_deli`).

---

## 5. Chaos ratio

**Definition:** the share of aggressive ("reckless") drivers in the traffic, between 0 and 1. It is our own definition
for what KGM calls the "chaos" metric. The same share of heavy vehicles gets a "reckless driver".

| Scenario | Driver mix | Chaos ratio |
|---|---|---|
| 1.1, 1.3, 1.5 | 100% calm | 0 |
| 1.4, 1.7 (mixed) | 30% calm, 50% normal, 20% aggressive | 0.2 |
| 1.2, 1.6 | 100% aggressive | 1.0 |
| Chaos sweep (`scenarios/sweep/`) | aggressive = d; the rest (1−d) calm:normal = 3:5 | 0, 0.2, 0.4, 0.6, 0.8, 1.0 |

**Measured chaos** (not an input but the behaviour seen on the road; in `run_summary.json` of every run):

| Field | What it measures |
|---|---|
| `delilik_hiz_tolerans_asim_payi` | Share of vehicle samples faster than the legal limit + 10% (90 km/h) |
| `delilik_kisa_takip_payi` | Share following with a time gap below 1 s (speed > 18 km/h, leader within 150 m) |
| `delilik_sol_serit_payi` | Share of vehicles in the leftmost lane (even spread over 3 lanes = 0.33) |
| `delilik_sol_seritte_agir_payi` | Share of heavy vehicle samples that are in the leftmost lane |
| `delilik_sagdan_sollama_payi` | Share of lane changes that go to the RIGHT to gain speed (passing on the right included) |

Samples are taken from all vehicles every 10 s (`fcd.xml.gz`); only the measurement window (600–4200 s) counts.

---

## 6. Limits and open points

- The driver parameters are **not calibrated.** No observations were found for Turkey that translate directly into
  parameters, such as time gaps in cities, lane-change frequency or left-lane use. What we have are accident fault
  statistics, results of police controls and legal thresholds.
- We do not have the official definition of KGM's "chaos" metric; if it is found, the chaos ratio should be redefined.
- "Nosing in" at ramps/junctions (forcing a way from the side road onto the main road) does not exist in Category 1 (there is
  only the main road); it will be added in Categories 3–4.
- The profile shares (mixed = 30/50/20) are an assumption.

## Sources

- EGM monthly traffic statistics, 2023: <https://www.trafik.gov.tr/kurumlar/trafik.gov.tr/04-Istatistik/Aylik/202309/ekim23.pdf>
- EGM, first 5 months of 2023 (faulty lane changes): <https://haber.sol.org.tr/haber/egm-yilin-ilk-5-ayinda-207-bin-675-kaza-gerceklesti-1056-kisi-oldu-377214>
- KGM Traffic Accident Summary 2023: <https://kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Trafik/TrafikKazalariOzeti2023.pdf>
- Speed tolerance (KTK Art. 51): <https://e-yasamrehberi.com/oto-rehberi/karayolu-hiz-sinirlari.html>
- EGM phone controls 2020: <https://www.trthaber.com/haber/turkiye/turkiye-genelinde-18-bin-surucuye-cep-telefonu-cezasi-492190.html>
- EGM phone controls 2019: <https://www.turkiyegazetesi.com.tr/yasam/cep-telefonu-kullanan-5-bin-surucuye-ceza-648725>
- Survey of professional drivers: <https://www.tgrthaber.com/yasam/iki-soforden-biri-seyir-halindeyken-telefonla-temas-halinde-2668638>
- Özkan & Lajunen, Turkish DBQ: <https://avesis.metu.edu.tr/yayin/47a180ad-79a9-412d-b109-3a2a34bcb1c4/a-new-addition-to-dbq-positive-driver-behaviours-scale>
- SUMO driverstate: <https://sumo.dlr.de/docs/Driver_State.html> · SUMO driver/vehicle parameters: <https://sumo.dlr.de/docs/Definition_of_Vehicles%2C_Vehicle_Types%2C_and_Routes.html>
