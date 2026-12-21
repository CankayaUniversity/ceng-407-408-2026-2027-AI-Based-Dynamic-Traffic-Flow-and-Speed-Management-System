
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

The [`website/`](website/) folder contains the project website (React, TypeScript, Vite) and the recorded-results simulation dashboard (Streamlit), served together at `/simulation/`. The dashboard shows the SUMO outputs of the D3 runs; it does not run or control SUMO live.

| Dashboard section | What it shows |
|---|---|
| Overview | Key figures of a run, a road map coloured by mean speed with automatic time playback, and a scenario catalogue to filter all scenarios, read what each one simulates and compare their inputs and results |
| Simulation Replay | Every vehicle of a run animated on its lane over the map, coloured by speed, with sudden-braking and speed-drop events marked; **Compare two runs** plays two runs on one clock and one view |
| Traffic Heatmap | Speed, density, occupancy and flow per segment over time |
| Time Analysis | Network-level time series and events |
| Roads & Junctions | Segment and junction details on the map |
| Scenario Comparison | Results of different scenarios and runs side by side |

- **Vehicle animation:** the six runs recorded with one-second vehicle trajectories (scenarios 1.3, 1.5, 1.6, 1.7 and two chaos-sweep runs) can be converted with `website/tools/build_animation.py` and replayed in the browser.
- **Readable scenario names:** scenarios are named from their settings, e.g. *Busy traffic, mixed drivers (20% aggressive), sudden braking (1.7)*.
- **Works offline:** the map (OpenStreetMap data around Eskişehir Road), the map libraries (MapLibre GL, deck.gl) and the fonts are part of the repository, so the website and the dashboard need no internet connection when they run.
- **Start / stop on Windows:** `website/start-site.bat` starts the website and the dashboard and opens http://localhost:5173/; `website/stop-site.bat` stops both.

The SUMO outputs (about 3.1 GB) and the generated animation files are not stored in Git. They are downloaded from Google Drive and built locally as described in [`website/README.md`](website/README.md).

## Traffic Simulation

The [`simulation/sumo-eskisehir-road/`](simulation/sumo-eskisehir-road/) folder contains the SUMO model of the corridor, the scenario files, the analysis scripts and the result figures.

| Category | Scenarios | What it simulates | Runs |
|---|---|---|---|
| 1 | 1.1–1.7 | Normal traffic on the main road | 94 (with the chaos sweep) |
| 2 | 2.1–2.6 | Accidents and blocked lanes | 210 |
| 3 | 3.1–3.6 | Junctions and side roads | 205 |
| 4 | 4.1–4.6 | Ramps, weaving and lane drop | 238 |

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
| Software Requirements Specification | Available | [PDF](SRS.pdf) |
| Dataset Description & Preprocessing | Available — V2.1 | [PDF](Dataset_Description_and_Preprocessing.pdf) |
| Project Work Plan | Available — V1.0 | [PDF](Project_Work_Plan.pdf) |
| Methodology | Available — V1.0 | [PDF](Methodology.pdf) |
| Project Report Appendix A | Available | [PDF](Project_Report_Appendix_A.pdf) |
| CENG 407 Final Project Report | Available — V1.0 | [PDF](Final_Project_Report.pdf) |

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
- [x] Initial SUMO corridor prototype
- [x] Initial rule-based speed control experiments
- [x] Initial synthetic traffic dataset generation
- [x] Dataset Description & Preprocessing (V2.1)
- [x] Project Work Plan (V1.0)
- [x] Methodology (V1.0)
- [x] Initial project website
- [x] Recorded-results simulation dashboard with vehicle animation replay (works offline)
- [ ] Full simulation scenario catalogue implementation
- [ ] Dataset verification and exploratory data analysis
- [ ] Machine-learning-ready preprocessing pipeline
- [ ] Traffic forecasting model training
- [ ] MARL controller development
- [ ] Comparative baseline experiments
- [ ] Live dashboard integration

The documentation and implementation will be revised progressively throughout CENG 407 and CENG 408.
