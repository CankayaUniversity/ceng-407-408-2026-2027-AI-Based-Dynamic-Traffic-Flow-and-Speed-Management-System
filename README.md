
# AI-Based Dynamic Traffic Flow and Speed Management System

**CENG 407–408 Graduation Project | 2026–2027**  
**Çankaya University — Department of Computer Engineering**

## Project Description

Traffic congestion on signal-free arterial roads is intensified by repeated acceleration and braking, which generate backward-propagating stop-and-go waves and reduce traffic flow stability.

This project investigates an AI-based dynamic traffic management system that combines short-term traffic forecasting with segment-level variable speed recommendations.

The system aims to detect emerging congestion, predict future traffic conditions, and generate coordinated speed recommendations to improve traffic stability, efficiency, and safety.

The proposed system is developed and evaluated in a microscopic traffic simulation environment. No real-world speed control is performed within the current project scope.

## Study Area

Ankara Eskişehir Road — Ümitköy–Söğütözü corridor.

The simulation environment is based on OpenStreetMap road geometry and developed using Eclipse SUMO and TraCI.

| Parameter | Current Primary Dataset (D3) |
|---|---|
| Road directions | Eastbound and westbound |
| Total directional length | Approximately 18.85 km (9,327.4 m east + 9,526.1 m west) |
| Number of segments | 38 |
| Nominal segment length | 500 m |
| Nominal measurement cell length | 100 m |
| Lanes | 3 per direction |
| Simulation speed limit | 82 km/h |
| Data logging interval | 10 seconds |
| Simulator | Eclipse SUMO 1.28.0 |

Categories 3 and 4 use a network of the same corridor with 27 entries, 27 exits and 36 segments. Category 5 uses a new road map from Ümitköy to Konya Yolu: 10.3 km per direction, seven interchanges and four lanes per direction.

The original 14-segment eastbound prototype described in the SRS is retained as a separate development configuration.

## Project Objectives

- Investigate the formation and propagation of stop-and-go traffic waves.
- Develop a realistic and reproducible microscopic traffic simulation environment.
- Generate synthetic traffic datasets under different traffic conditions.
- Predict short-term traffic speed, flow, and congestion risk.
- Investigate Graph Neural Networks (GNNs) for traffic forecasting.
- Develop Multi-Agent Reinforcement Learning (MARL) based speed control strategies.
- Compare learning-based approaches against conventional traffic control methods.
- Evaluate traffic efficiency, stability, safety, and environmental indicators.
- Develop a web-based traffic monitoring and visualization dashboard.

## System Architecture

```mermaid
flowchart TD
    A[SUMO Traffic Simulation] --> B[TraCI Data Collection]
    B --> C[Data Preprocessing]
    C --> D[Feature Engineering]
    D --> E[Traffic Forecasting - GNN]
    E --> F[Congestion and Shock Wave Detection]
    F --> G[Speed Control - MARL]
    G --> H[Safety Filter]
    H --> I[Dynamic Speed Recommendations]
    I --> A
    C --> J[Web Dashboard]
    E --> J
    H --> J
```

The architecture represents the intended system. Forecasting, learning-based control, and live dashboard integration remain under development.

## Dataset Development

The project follows a simulation-first data strategy.

| Dataset | Description | Current Status |
|---|---|---|
| D1 | Accident and rule-based speed control prototype | Initial experiments conducted |
| D2 | Detailed corridor including ramps and public transport | Exploratory simulation |
| D3 | Bidirectional main-road traffic scenario dataset | Primary dataset; 94 supported run configurations (historical 106-run claim pending raw-archive verification) |
| Categories 2–5 | Accidents, junctions and side roads, ramps, and demand that changes over time; 11 vehicle classes | 889 runs; learning tables of Categories 3–5 with 2.1 million rows (one segment, one minute) |

The D3 dataset includes:

- Seven main-road traffic scenarios.
- Multiple traffic demand levels.
- Different driver behaviour profiles.
- Five vehicle classes.
- Random seed variations.
- Aggressive-driver ratio experiments.
- Sudden-braking events.
- Segment-level traffic measurements.
- Vehicle-level and event-based simulation outputs.

The broader simulation scenario catalogue will be implemented progressively.

The current datasets contain synthetic traffic measurements. Real traffic measurements have not yet been integrated. Dataset statistics remain subject to raw-output verification.

## Proposed AI and Control Methods

### Traffic Forecasting

- Persistence baseline
- Damped trend baseline
- LSTM / GRU
- STGCN
- DCRNN
- Graph WaveNet

### Dynamic Speed Control

- No Control
- Rule-Based Variable Speed Limits
- Feedback MTFC
- SPECIALIST-like Controller
- Multi-Agent Reinforcement Learning (MARL)

Final model selection will be refined during implementation and experimental evaluation.

## Evaluation Metrics

- Average travel time
- Average waiting time
- Traffic throughput
- Average vehicle speed
- Speed standard deviation
- Stop-and-go events
- Queue length
- Fuel consumption
- CO2 emissions
- Time-to-Collision (TTC)
- Deceleration Rate to Avoid a Crash (DRAC)

## Project Website and Simulation Dashboard

The [website](website/) and [simulation dashboard](website/README.md) share one local address.
The dashboard displays **983 recorded SUMO runs across 145 scenarios** from Categories 1–5.
The archive on Google Drive contains Categories 1–4 (747 runs, 113 scenarios). Category 5 is not on Drive yet; without its folder the dashboard shows the first four categories. It can be [simulated again](website/outputs/README.md).
Viewing the results requires Python and Node.js. SUMO is needed only to run new simulations.

### Run the dashboard on Windows

1. Install [Python 3.11 or later](https://www.python.org/downloads/) and [Node.js 24 LTS](https://nodejs.org/).
2. Clone the repository into a short path such as `C:\traffic`.
3. [Download the SUMO ZIP of Categories 1–4 from Google Drive](https://drive.google.com/drive/folders/1lcx9uZGRGfoAZlzso9htaSYAHnhKGu3b?usp=drive_link) and extract it into [website/outputs/](website/outputs/README.md).
4. Open `website/setup.bat` once. Then open `website/start-site.bat` to launch the [dashboard](http://localhost:5173/simulation/).
5. Keep the launcher window open while using the site. Use `website/stop-site.bat` to stop it.

The [installation guide](website/README.md) covers other platforms, disk space and verification.

| Dashboard section | What it shows |
|---|---|
| Overview | Key figures of a run, a road map coloured by mean speed with automatic time playback, and a scenario catalogue to filter all scenarios, read what each one simulates and compare their inputs and results |
| Simulation Replay | Play recorded positions or road speeds and compare two recordings on one clock |
| Traffic Heatmap | Speed, density, occupancy and flow per segment over time |
| Time Analysis | Network-level time series and events |
| Roads & Junctions | Segment and junction details on the map |
| Scenario Comparison | Results of different scenarios and runs side by side |

- **Vehicle playback** uses 1-second trajectories in 263 runs (all 236 of Category 5) and 10-second lane positions in 443 runs. The other 277 runs show segment speeds. You can turn interpolation off to view only recorded positions.
- **Readable scenario names:** scenarios are named from their settings, e.g. *Busy traffic, mixed drivers (20% aggressive), sudden braking (1.7)*.
- **Works offline:** the map (OpenStreetMap data around Eskişehir Road), the map libraries (MapLibre GL, deck.gl) and the fonts are part of the repository, so the website and the dashboard need no internet connection when they run.
- **Storage** for the ZIP of Categories 1–4 is about 26.9 GB. Extracted files use about 36.9 GB. The locally generated vehicle replays use up to about 5 GB for this archive. Category 5 needs about 50 GB more with its replays. Git excludes both the raw data and the replay cache.

## Traffic Simulation

The [`simulation/sumo-eskisehir-road/`](simulation/sumo-eskisehir-road/) folder contains the SUMO model of the corridor, the scenario files, the analysis scripts and the result figures.

| Category | Scenarios | What it simulates | Runs |
|---|---|---|---|
| 1 | 1.1–1.7 | Normal traffic on the main road | 94 (with the chaos sweep) |
| 2 | 2.1–2.6 | Accidents and blocked lanes | 210 |
| 3 | 3.1–3.6 | Junctions and side roads | 205 |
| 4 | 4.1–4.6 | Ramps, weaving and lane drop | 238 |
| 5 | 5.1–5.5 | Demand that changes over time (new road map) | 236 |

Main findings so far:

- The same number of vehicles causes far more delay when it is concentrated in time or in one direction (Category 5: 15 → 68 s in the evening peak).
- The rule-based speed control saves no travel time when the delay is measured against the legal limit. The planned MARL controller has to beat the road without control.

Results, limitations and run instructions are in the [simulation README](simulation/sumo-eskisehir-road/README.md).

The safety filter has unit tests that run without SUMO:

```bash
pip install pytest
cd simulation/sumo-eskisehir-road
python -m pytest
```

## Technologies

| Category | Technologies |
|---|---|
| Traffic Simulation | Eclipse SUMO, TraCI, OpenStreetMap |
| Programming | Python, TypeScript |
| Data Processing | NumPy, Pandas |
| Machine Learning | PyTorch, GNN, MARL |
| Visualization | Matplotlib, Plotly, PyDeck, MapLibre GL, deck.gl |
| Web Development | React, TypeScript, Vite |
| Interactive Dashboard | Streamlit |
| Version Control | Git, GitHub |

## Project Documentation

| Document | Status | File |
|---|---|---|
| Literature & Related Work | Available | [PDF](Literature_Review.pdf) |
| Software Requirements Specification | Available — V2.2 | [PDF](SRS.pdf) |
| Software Design Description | Available — V1.0 | [PDF](Software_Design_Description.pdf) |
| Dataset Description & Preprocessing | Available — V2.1 | [PDF](Dataset_Description_and_Preprocessing.pdf) |
| Project Work Plan | Available — V1.0 | [PDF](Project_Work_Plan.pdf) |
| Methodology | Available — V1.0 | [PDF](Methodology.pdf) |
| Project Report Appendix A | Available | [PDF](Project_Report_Appendix_A.pdf) |
| CENG 407 Final Project Report | Available — V1.0 | [PDF](Final_Project_Report.pdf) |
| CENG 407 Project Presentation | Available — 24 slides | [Wiki](https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System/wiki/Project-Presentation) |
| Simulation Results, Categories 1–5 | Updated 26 December 2026 | [Wiki](https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System/wiki/Simulation-Results) |

Additional documentation will be maintained in the [Project Wiki](https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System/wiki).

## Project Team

| Name | Student ID | Role |
|---|---|---|
| Enes Kaan Çağlar | 202111074 | Team Leader / Simulation |
| Ömer Alpşahin | 202211006 | Requirements Documentation |
| Gökhan Güler | 202311039 | Simulation |
| Ege Yüce | 202311088 | Website and Dashboard |
| Şükrü Yavuz Yardımcı | 202211073 | Requirements Documentation |
| Bora Kavuncu | 202311044 | Website and Dashboard |

## Academic Advisors

- Asst. Prof. Dr. Abdülkadir GÖRÜR
- Asst. Prof. Dr. Serdar ARSLAN

## Current Project Status

**CENG 407 — Simulation, Dataset Development and System Design**

- [x] Literature review
- [x] Software requirements specification
- [x] Software Design Description (V1.0)
- [x] Initial SUMO corridor prototype
- [x] Initial rule-based speed control experiments
- [x] Initial synthetic traffic dataset generation
- [x] Dataset Description & Preprocessing (V2.1)
- [x] Project Work Plan (V1.0)
- [x] Methodology (V1.0)
- [x] Initial project website
- [x] Recorded-results simulation dashboard with vehicle animation replay (works offline)
- [x] Simulation of Categories 1–5 (30 of 78 scenarios, 983 runs)
- [x] CENG 407 project presentation
- [ ] Full simulation scenario catalogue implementation
- [ ] Dataset verification and exploratory data analysis
- [ ] Machine-learning-ready preprocessing pipeline
- [ ] Traffic forecasting model training
- [ ] MARL controller development
- [ ] Comparative baseline experiments
- [ ] Live dashboard integration

The documentation and implementation will be revised progressively throughout CENG 407 and CENG 408.
