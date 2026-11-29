# AI-Based Dynamic Traffic Flow & Speed Management Website + Eskişehir Road Simulation Dashboard

Project website (React + TypeScript + Vite + Tailwind CSS) integrated on a single origin with the English-language **Eskişehir Road Simulation** dashboard (Python + Streamlit + Plotly + PyDeck + Pandas/NumPy) mounted at **`/simulation/`**.

All traffic data is read strictly from `./sumo-eskisehir-road/` (read-only; original simulation inputs and outputs are never overwritten and SUMO is never launched automatically when opening the site).

---

## Architecture & Repository Layout

```text
.
├── src/                        React + TypeScript + Tailwind website (/, /project, /team)
│   ├── components/layout/      Navbar & Footer (Simulation uses <a href="/simulation/">)
│   ├── pages/                  Home, Project, Team, static-host Simulation fallback
│   └── router.tsx              Client-side routes (/dashboard redirects to /simulation/)
├── vite.config.ts              Same-origin dev/preview proxy: /simulation/ -> 127.0.0.1:8503 (HTTP + WS)
├── traffic_dashboard/          Python + Streamlit simulation dashboard
│   ├── .streamlit/config.toml  server.baseUrlPath = "simulation", port = 8503
│   ├── app.py                  Streamlit shell, sidebar controls, navigation (+ disabled Forecast)
│   ├── config.py               Repo-relative path resolution, English metadata, color scales
│   ├── data_loader.py          Read-only SUMO XML/CSV/gzip adapter & UTM 36N -> WGS84 projection
│   ├── metrics.py              KPIs (planned/inserted/active/arrived), bottlenecks, comparisons
│   ├── maps.py                 PyDeck CARTO basemap + road/cell/vehicle/junction layers + local fallback
│   ├── charts.py               Plotly time-series, space-time heatmap, and comparison charts
│   ├── views/                  Overview, Replay, Traffic Heatmap, Time Analysis, Roads & Junctions, Comparison
│   ├── tests/                  Pytest unit, cross-check, and Streamlit AppTest verification suite
│   └── requirements.txt        Minimal Python dependencies (streamlit, plotly, pydeck, pandas, numpy)
├── deploy/                     Same-origin production reverse-proxy configurations
│   ├── nginx.conf              Nginx config serving dist/ + proxying /simulation/ (HTTP + WebSocket)
│   ├── Caddyfile               Caddy config serving dist/ + proxying /simulation/
│   ├── docker-compose.yml      Containerized Nginx + Streamlit same-origin deployment
│   ├── nginx.docker.conf       Nginx upstream config for Docker Compose
│   └── Dockerfile.dashboard    Python container image for traffic_dashboard/
└── sumo-eskisehir-road/        Read-only SUMO network, scenarios, docs, and 94 recorded runs
```

> **Note on existing website routes:** This repository contains `/`, `/project`, `/team`, and the integrated `/simulation/` dashboard. It does not contain a separate `src/pages/dashboard/DashboardLayout.tsx`, `/dashboard/replay`, or `/dashboard/compare` route; the `/dashboard` alias redirects via full browser navigation to `/simulation/`.

---

## Install & Run (Local Development)

### Prerequisites
- **Node.js 20+** and `npm`
- **Python 3.11+** (verified on Python 3.14.3)
- Running SUMO is **not** required to view recorded results.

### 1. Install dependencies

```bash
# React frontend (independent of Python)
npm install

# Python dashboard
python -m pip install -r traffic_dashboard/requirements.txt
```

### 2. Start both services

Option A — **Single command** (starts Streamlit on `127.0.0.1:8503` and Vite on `http://localhost:5173`):

```bash
npm run dev:all
```

Option B — **Two terminals**:

Terminal 1 (Streamlit dashboard on internal port `8503`, configured with `server.baseUrlPath = "simulation"` in `.streamlit/config.toml` and `traffic_dashboard/.streamlit/config.toml`):

```bash
npm run dev:simulation
# or directly:
python -m streamlit run traffic_dashboard/app.py --server.port 8503 --server.baseUrlPath simulation
```

Terminal 2 (Vite dev server):

```bash
npm run dev
```

### 3. Open the integrated website

- Website homepage: `http://localhost:5173/`
- **Eskişehir Road Simulation dashboard (public same-origin URL):** `http://localhost:5173/simulation/`
  - Visiting `http://localhost:5173/simulation` (without trailing slash) issues a same-origin `301` redirect to `/simulation/`.
  - Clicking **Simulation** in the top navigation bar, footer, or homepage CTA uses `<a href="/simulation/">` so the browser stays on the same origin and never redirects to `:8503`.
  - Clicking **← Back to website** inside the dashboard returns to `/` on the same origin.

### Frontend-only build & typecheck (independent of Python)

```bash
npm run typecheck
npm run build
```

---

## Production Routing & Hosting Requirements

**Important:** Static-only hosts (such as GitHub Pages, Netlify static upload, or serving `dist/` alone) **cannot** run the Python/Streamlit service. Uploading `dist/` alone will only serve the React site and display a static fallback message at `/simulation`.

To deploy both apps on the same origin in production, build the React frontend (`npm run build` → `dist/`), run the Streamlit process internally on port `8503`, and place a reverse proxy in front of both that routes `/simulation` and `/simulation/*` (including WebSocket upgrades on `/simulation/_stcore/stream`) to Streamlit **before** the React SPA fallback (`index.html`).

Three ready-to-use configurations are provided under `deploy/`:

1. **Nginx** (`deploy/nginx.conf`): serves `dist/` at `/`, returns `301 /simulation/` for bare `/simulation`, proxies `/simulation/` with `Upgrade`/`Connection` WebSocket headers to `127.0.0.1:8503`, and falls back to `/index.html` only for non-simulation routes.
2. **Caddy** (`deploy/Caddyfile`): canonicalizes `/simulation` → `/simulation/`, reverse-proxies `/simulation/*` to `127.0.0.1:8503` (WebSockets handled automatically), and serves `dist/` with SPA fallback.
3. **Docker Compose** (`deploy/docker-compose.yml`): run `npm run build`, then `docker compose -f deploy/docker-compose.yml up --build` to expose the combined site on port `8080`.

---

## Dashboard Sections & Source Data Mapping

All paths are resolved relative to the repository root (`traffic_dashboard/config.py`), independent of the terminal working directory. The repository currently contains **94 completed SUMO runs** across **19 scenarios** (Core Category 1 `1.1–1.7` × 10 seeds = 70 runs; Driver Chaos Sweep × 2 seeds = 24 runs; 6 worst-case runs also include 1-second vehicle trajectory recordings).

| Dashboard Section | Source Files under `sumo-eskisehir-road/` | Notes & Units |
|---|---|---|
| **Overview** | `sumo/network/mainroad_3lane_500m.net.xml`, `mainroad_3lane_500m.segments.json`, `<run>/edgedata.xml`, `<run>/statistics.xml`, `<run>/demand.rou.xml`, `<run>/run_summary.json`, `<run>/events.csv`, `<run>/collisions.xml` | Distinguishes planned demand (`demand.rou.xml`), inserted & arrived trips (`statistics.xml`), and interval entered/active vehicles (`edgedata.xml`). Every KPI card is labeled **Selected interval** or **Entire run**. |
| **Simulation Replay** | `<run>/trajectories.csv.gz` (when present, 6 runs at **1.0 s**), `<run>/edgedata.xml` & `<run>/cell_metrics.csv` (**10.0 s**), `<run>/fcd.xml.gz` metadata, `<run>/events.csv`, `<run>/waves.csv`, `<run>/collisions.xml` | Displays vehicle sampling frequency (`1.0 s`) separately from road aggregation frequency (`10.0 s`). When a run lacks `trajectories.csv.gz` (`fcd.xml.gz` omits `x`/`y`/`pos`), animates road colors honestly without inventing vehicle positions. |
| **Traffic Heatmap** | `mainroad_3lane_500m.net.xml`, `<run>/edgedata.xml`, `<run>/cell_metrics.csv`, `<run>/cells.json` | Supports Mean speed (`km/h`), Flow (`veh/h`), Lane density (`veh/km/lane`), Occupancy (`%`), Time loss (`s`), and Waiting time (`s`). Missing observations (`sampledSeconds == 0`) render in gray as **No observation**, distinct from valid `0.0 km/h`. Map click and searchable dropdown open the same road details + CSV download. |
| **Time Analysis** | `<run>/edgedata.xml`, `<run>/cell_metrics.csv`, `<run>/events.csv`, `<run>/waves.csv`, `<run>/collisions.xml`, `<run>/run_summary.json` | Labeled in elapsed simulation time (`0` to `~4,698 s`, covering `600 s` warm-up + `3,600 s` measurement + drain; not a 24-hour day). Supports Eastbound (`Ümitköy → Söğütözü`) and Westbound (`Söğütözü → Ümitköy`) direction filters derived from `segments.json`. |
| **Roads & Junctions** | `mainroad_3lane_500m.net.xml`, `mainroad_3lane_500m.segments.json`, `<run>/edgedata.xml`, `<run>/events.csv`, `<run>/collisions.xml` | Inspects actual SUMO edge IDs (`dogu_S01..S19`, `bati_S01..S19`) and junction IDs (`dogu_N00..N19`, `bati_N00..N19`), highlights selection and connected edges, and checks `<tlLogic>` dynamically (all 40 Category 1 nodes are unsignalized). |
| **Scenario Comparison** | `<run>/manifest.json`, `<run>/run_summary.json`, `<run>/edgedata.xml` across all discovered runs | Seed-aligned run comparison, 1.1–1.7 multi-seed Mean ± SD summary, and Driver Chaos Sweep (`0.0–1.0`), each with CSV export. All 94 currently recorded runs are fixed-limit `uncontrolled` baselines (82 km/h); paired VSL comparisons activate automatically if controlled runs are added. |
| **Forecast — Temporarily unavailable** | None (disabled navigation item) | Visibly disabled in sidebar; cannot open a page; no forecasting models, ML libraries, or mock predictions. |

### Coordinate Reference Note
`mainroad_3lane_500m.net.xml` was generated by `sumo-eskisehir-road/src/build_network.py` with `--offset.disable-normalization true`, preserving the original **WGS84 UTM Zone 36N (EPSG:32636)** coordinates of Ankara's Eskişehir Yolu (`convBoundary="475006.37,4417302.65,484454.87,4418188.99"`), as documented in `sumo-eskisehir-road/src/build_network.py` (line 129) and `sumo-eskisehir-road/docs/dataset_and_preprocessing_TR.md` (lines 35 and 106). `data_loader.py` converts these UTM 36N coordinates to WGS84 longitude/latitude for CARTO basemap rendering, and automatically falls back to a local-coordinate view without a geographic basemap if a non-georeferenced network is loaded.

### Recording Additional SUMO Outputs (Optional)
If you want to record additional runs or 1-second vehicle trajectories for another scenario without overwriting existing archived runs in `SUMO_outputs_full/`, run SUMO from `sumo-eskisehir-road/` (which writes to `sumo-eskisehir-road/outputs/`):

```bash
cd sumo-eskisehir-road
./run.sh sim 1.7 --seed 4 --yorunge   # records edgedata.xml, statistics.xml, trajectories.csv.gz, etc.
```

---

## Verification Summary

### Verified
- **React typecheck & independent production build:** `npm run typecheck` and `npm run build` succeeded cleanly (`tsc -b && vite build`, no Python dependency required).
- **Automated Python test suite (`pytest -v traffic_dashboard/tests/`):** 6/6 tests passed:
  - Repo-relative path resolution independent of terminal CWD (`38` edges, `40` junctions, `0` traffic lights, valid Ankara WGS84 bounds `39.905°–39.914° N, 32.708°–32.818° E`).
  - Discovery of all `94` recorded runs (`6` with 1 s trajectories, `fcd_has_positions=False`, `road_agg_period_s=10.0`).
  - Distinct handling of missing observations (`No observation`, gray `#94A3B8`) vs valid measured `0.0 km/h` (deep congested red `#CC3311`).
  - **Source record cross-check (`1.7/uncontrolled_s4`, road `bati_S08`, interval `2270–2280 s`):** Raw `edgedata.xml` (`speed = 14.19 m/s → 51.08 km/h`, `occupancy = 10.50%`, `timeLoss = 123.31 s`, `flow = 3,960.0 veh/h`), raw `segment_metrics.csv`, PyDeck tooltip (`51.1 km/h`), Plotly road time-series trace (`51.08 km/h`), bottleneck table Rank #1 (`51.1 km/h`), and CSV export all match. Vehicle lifecycle counts cross-checked against `demand.rou.xml` (`10,267` planned) and `statistics.xml` (`10,270` loaded/inserted/completed, `0` waiting).
  - Headless Streamlit `AppTest` rendering all 6 active sections, verifying `"Forecast — Temporarily unavailable"` is disabled, and confirming sidebar selections (`selected_run_key`, `selected_time_s`, `map_theme="Dark"`) persist across section switches.
- **End-to-end same-origin proxy & live browser verification (`http://127.0.0.1:5173/simulation/`):**
  - Verified `GET /`, `/project`, `/team` (`200`), `GET /simulation` (`301 → /simulation/`, no `:8503` redirect), `GET /simulation/` direct visit and hard refresh (`200`), `/simulation/_stcore/health`, and live WebSocket interaction on `ws://127.0.0.1:5173/simulation/_stcore/stream`.
  - Verified live in a browser at `http://127.0.0.1:5173/`: clicked **Simulation** in the top navigation bar, confirmed same-origin URL `/simulation/`, verified CARTO basemap + road/vehicle layers, KPIs, bottleneck table (`bati_S08` at `51.1 km/h`), hard refresh, Traffic Heatmap road details + CSV download (`1.7_s4_dogu_S01_metrics.csv`), Simulation Replay Play/Pause preserving elapsed time (`2280 s → 2385 s`), Time Analysis, Roads & Junctions, Scenario Comparison, disabled Forecast button, and **← Back to website** returning to `/`.

### Not Tested in This Environment
- **Production reverse-proxy deployment (Nginx / Caddy / Docker Compose):** Configuration files (`deploy/nginx.conf`, `deploy/Caddyfile`, `deploy/docker-compose.yml`) were authored and reviewed against the same proxy/WebSocket rules verified through Vite, but Nginx, Caddy, and Docker daemons were not executed on this Windows machine.
- **Paired baseline vs VSL-controlled comparison:** All `94` recorded runs in `sumo-eskisehir-road/` are fixed-limit `uncontrolled` runs, so live paired VSL-controller runs could not be tested against real controlled outputs yet.
- **React unit test runner:** The existing repository `package.json` defines `typecheck` and `build` (no Jest/Vitest test suite is configured); frontend verification covered `npm run typecheck`, `npm run build`, and live browser navigation checks.
