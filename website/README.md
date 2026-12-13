# AI Traffic Flow — website + Eskişehir Road Simulation dashboard

Two apps share one origin:

| Path | App | Stack |
|---|---|---|
| `/`, `/project`, `/team`, … | Project website | React 19 + TypeScript + Vite + Tailwind (`src/`) |
| `/simulation/` | **Eskişehir Road Simulation** dashboard | Python + Streamlit + Plotly + PyDeck + Pandas/NumPy (`traffic_dashboard/`) |

The dashboard only reads the SUMO results in `sumo-eskisehir-road/` (never writes there, never starts SUMO).
Users always open it through the website URL, e.g. `http://localhost:5173/simulation/` in development. Streamlit
listens on `127.0.0.1:8503` internally and the browser never gets a redirect to that port.

## Requirements

- Node.js + npm (tested with Node 26.1.0 / npm 11.13.0)
- Python ≥ 3.10 (tested with 3.14.3; Streamlit 1.67.0, Plotly 7.2.0, PyDeck 0.9.3, pandas 3.0.6, NumPy 2.5.4)
- No internet access is needed to run it (only `npm install` / `pip install` download packages). See *Offline use* below.

## Install

From the repository root:

```bash
npm install
python -m pip install -r traffic_dashboard/requirements.txt
```

A virtual environment is optional, e.g. `python -m venv .venv`, then `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (Linux/macOS) before the pip command.

## Simulation data (Google Drive)

The raw SUMO outputs (`sumo-eskisehir-road/SUMO_outputs_full/outputs/`, about 3.1 GB, 94 runs) are too large for
GitHub and are **not in this repository**. The dashboard needs them; the website works without them.

1. Open the **[SUMO_outputs_full folder on Google Drive](https://drive.google.com/drive/folders/1tJfF_eIN7EHKHXyfps8OqQ1LhF8jT09R?usp=sharing)** and download it. For large folders, Drive may create several zip files.
2. Extract all of them into `sumo-eskisehir-road/` so that this file exists:

   ```
   sumo-eskisehir-road/SUMO_outputs_full/outputs/1.7/uncontrolled_s4/manifest.json
   ```

   Check that the folder is not nested twice (`SUMO_outputs_full/SUMO_outputs_full/…`), which some unzip tools do.

Without the data, `/simulation/` shows "No simulation runs were found in …". The folder is listed in `.gitignore`, so
it is not committed again. The files in each run folder are described in
[`sumo-eskisehir-road/SUMO_outputs_full/OUTPUTS_README.txt`](sumo-eskisehir-road/SUMO_outputs_full/OUTPUTS_README.txt).

## Start / stop on Windows (double-click)

- `start-site.bat` starts the dashboard and the website in two windows ("… keep open") and opens
  http://localhost:5173/ when it is ready. If the site is already running it only opens the browser.
- `stop-site.bat` stops both (whatever listens on ports 5173 and 8503) and closes those two windows.

They run `npm.cmd`, so PowerShell's script policy (which blocks `npm.ps1`) does not get in the way. No internet is
needed once `npm install` and `pip install` have been run.

## Run in development (two terminals, both from the repository root)

```bash
# Terminal 1 — dashboard (reads traffic_dashboard/.streamlit/config.toml: baseUrlPath "simulation", 127.0.0.1:8503)
python -m streamlit run traffic_dashboard/app.py

# Terminal 2 — website with the /simulation proxy
npm run dev
```

Open **http://localhost:5173/** and click **Simulation** (or go straight to http://localhost:5173/simulation/).

- `vite.config.ts` proxies `/simulation` and everything under it (pages, `/simulation/static/…`, `/simulation/_stcore/…`, and the WebSocket `/simulation/_stcore/stream`) to Streamlit. The path is kept and `ws: true` is set. The same proxy is used by `npm run preview`.
- If port 8503 is already taken, start Streamlit with `--server.port 8513` and set `STREAMLIT_URL=http://127.0.0.1:8513` in the environment of `npm run dev` (PowerShell: `$env:STREAMLIT_URL = 'http://127.0.0.1:8513'; npm run dev`).
- Python edits need a Streamlit restart: the config sets `fileWatcherType = "none"`, so the server does not reload on save.

## Production build

```bash
npm run build      # tsc -b && vite build → dist/   (no Python involved)
```

`dist/` is only the website. **Uploading `dist/` to a static host does not run the dashboard.** The dashboard is a
long-running Python process that needs WebSocket support, so production needs:

1. **Streamlit running as a service** on the server: `python -m streamlit run traffic_dashboard/app.py` from the repository root (it needs `traffic_dashboard/` and `sumo-eskisehir-road/`). Example systemd unit: [`deploy/eskisehir-simulation.service`](deploy/eskisehir-simulation.service).
2. **A reverse proxy that sends `/simulation` to Streamlit before the SPA fallback.** Example: [`deploy/nginx.conf`](deploy/nginx.conf). It contains:
   - `location = /simulation` → relative 301 to `/simulation/` (stays on the same host)
   - `location ^~ /simulation/` → `proxy_pass http://127.0.0.1:8503;` (no URI, so the prefix is kept), `proxy_http_version 1.1`, `Upgrade`/`Connection` headers for the WebSocket, `Host`, `proxy_buffering off`, long read timeout
   - `location / { try_files $uri $uri/ /index.html; }` → React SPA fallback for every other path

   On other platforms, use the equivalent rule: forward `/simulation` and `/simulation/*` (with WebSocket upgrade) to the Streamlit process, and send everything else to `dist/` with an `index.html` fallback.

**Static-only hosting** (GitHub Pages, Netlify/Vercel static, plain file hosting) cannot serve the dashboard. On such a host, `/simulation/` returns the React app, which shows "Eskişehir Road Simulation is not reachable" with a short explanation instead of redirecting in a loop. The rest of the site works normally.

## How the website links to the dashboard

- `src/data/siteConfig.ts`: `simulationDashboardPath = '/simulation/'`; the "Simulation" nav item has `fullPageLoad: true`.
- `src/components/AppLink.tsx`: renders such items as a plain `<a href="/simulation/">` (full page load, not a React Router `Link`). Used by `Navbar.tsx` (desktop + mobile), `Footer.tsx`, `NotFound.tsx` and the Home hero button ("Simulation Dashboard").
- `src/router.tsx`: `simulation/*` and the old alias `dashboard` render `src/components/FullPageRedirect.tsx`. React only renders those paths when routing to Streamlit is missing. `/dashboard` then does one `window.location.replace('/simulation/')`; on `/simulation/` itself it shows the "not reachable" explanation, so it cannot loop.
- The old placeholder page `src/pages/Simulation.tsx` (+ `src/data/simulationContent.ts`) is no longer routed. It was left in place (unused) and can be deleted.
- The dashboard links back with a relative `<a href="/">` "← Back to website" in the sidebar and in every page header.
- `DashboardLayout.tsx`, `/dashboard/replay` and `/dashboard/compare` **do not exist in this repository**, so no "Simulation" link could be added next to Replay/Compare. When they are added, link with `<a href="/simulation/">` (or `AppLink` with `fullPageLoad`).

## Dashboard sections → source files

All files are under `traffic_dashboard/`.

| Section (URL) | File | Data sources (`sumo-eskisehir-road/SUMO_outputs_full/outputs/<run>/`) |
|---|---|---|
| Entry point, sidebar (run, time, dark map), navigation, disabled Forecast | `app.py` | `manifest.json`, `segment_metrics.csv` |
| 1. Overview (`/simulation/overview`, default) | `sections/overview.py` | `segment_metrics.csv`, `tripinfo.xml`, `demand.rou.xml`, `run_summary.json`, `statistics.xml` |
| 2. Simulation Replay (`/simulation/replay`) | `sections/replay.py` | `trajectories.csv.gz` (vehicles), `segment_metrics.csv` (road colours), `fcd.xml.gz` (lane counts) |
| 3. Traffic Heatmap (`/simulation/heatmap`) | `sections/heatmap.py` (incl. shared road `details()`) | `segment_metrics.csv`, `cell_metrics.csv` + `cells.json` |
| 4. Time Analysis (`/simulation/time-analysis`) | `sections/time_analysis.py` | `segment_metrics.csv`, `manifest.json` |
| 5. Roads & Junctions (`/simulation/roads`) | `sections/roads.py` | `sumo/network/*.net.xml`, segment table JSON, `segment_metrics.csv` |
| 6. Scenario Comparison (`/simulation/comparison`) | `sections/comparison.py` | `run_summary.json` + `manifest.json` of every run |
| 7. Forecast — Temporarily unavailable | `app.py` (disabled button, no page, no model) | — |
| Data loading (XML via stdlib `xml.etree`, CSV, JSON) | `data_loading.py` | all of the above |
| Metrics (network speed, vehicle counts, bottlenecks, seed pairing, …) | `metrics.py` | — |
| Map layers, view fitting, vehicle positioning | `map_layers.py` | — |
| Coordinates (UTM 36N → lon/lat, local fallback) | `geo.py` | `.net.xml` `<location>` |
| Shared UI (header, notice, KPI cards, legend, charts) | `ui_common.py` | — |
| English labels / units | `labels.py` | — |
| Paths (relative to `traffic_dashboard/`) | `paths.py` | — |
| Streamlit settings + theme | `.streamlit/config.toml` | — |

Environment variables: `ESKISEHIR_SIM_ROOT` (alternative location of `sumo-eskisehir-road/`), `ESKISEHIR_NET_CRS=local`
(skip the UTM assumption and draw in local network coordinates without a basemap).

## Vehicle animation (Simulation Replay)

Runs with 1 s vehicle positions play in **2. Simulation Replay** as an in-browser animation: the offline
OpenStreetMap basemap with its surroundings, the lanes of the SUMO network drawn on top, and every vehicle as a rectangle coloured by its
speed relative to the posted limit. **Compare two runs** plays one chosen run above a second one, on one clock and
one map view, with the live difference in mean speed and stopped vehicles.

1. Convert a run once (writes `public/animations/<run>/` and updates `public/animations/index.json`):

   ```bash
   py tools/build_animation.py sumo-eskisehir-road/SUMO_outputs_full/outputs/1.7/uncontrolled_s4
   ```

   The run needs `trajectories.csv.gz` (simulation.py `--yorunge`) or an FCD file with x/y. The output folder name
   is the run path with `/` replaced by `-`; the dashboard uses the same rule to find it. Like the SUMO outputs, `public/animations/` is not committed (`.gitignore`): build it locally for each run you want to animate (about 35 MB per run).
2. Open `/simulation/replay` through the website. The player (`traffic_dashboard/vehicle_player.py`,
   `traffic_dashboard/assets/vehicle_player.js`) fetches the frames from the website's `/animations/` path, so it
   does not work when Streamlit is opened directly on port 8503. MapLibre GL 5 and deck.gl 9 load from the
   website's `public/vendor/`.
   Runs without animation files keep the older road-colour replay.

The old `/animation` page of the website redirects to `/simulation/replay`.

## Offline use

The website and the dashboard load nothing from the internet, so they look and work the same with or without a
connection (for example in a presentation room). Everything a browser needs is in `public/vendor/` and served by
the website:

| Folder | What | Source / licence |
| --- | --- | --- |
| `public/vendor/basemap/` | OpenStreetMap roads, buildings, green areas, water and place / road names around Eskişehir Road (~6.5 MB GeoJSON), used by every dashboard map | © OpenStreetMap contributors, ODbL (`ATTRIBUTION.txt`) |
| `public/vendor/maplibre-gl-5.24.1/` | MapLibre GL JS (animation player) | BSD-3-Clause (`LICENSE.txt`) |
| `public/vendor/deck.gl-9.1.14/` | deck.gl standalone bundle (animation player) | MIT (`LICENSE`) |
| `public/vendor/fonts/` | Plus Jakarta Sans and JetBrains Mono (Latin + Turkish) for the dashboard theme | OFL-1.1 (`LICENSE-*.txt`) |

- The website bundles the same fonts from npm (`@fontsource/*`, imported in `src/main.tsx`).
- The dashboard's road maps (`traffic_dashboard/map_layers.py`) draw the basemap as deck.gl layers and tell
  Streamlit not to use its own online CARTO basemap (`map_style="__MAP_STYLE__"`); the animation player gets the
  same colours as a MapLibre style. Both come from `traffic_dashboard/basemap.py`.
- Those road maps cannot hide overlapping text, so they show only the names that fit at their opening zoom;
  `tools/build_basemap.py` works that out once and writes `labels-*-overview.json`.
- To refresh the basemap data (needs internet once): `py tools/build_basemap.py`.

## Data notes and assumptions

- **Runs.** Every `outputs/**/uncontrolled_s<seed>/manifest.json` is one run (94 found). The run ID shown is its folder path, e.g. `1.7/uncontrolled_s4`. There is no `.sumocfg`; run parameters come from `manifest.json` (`senaryo`, `komut`). The default run is `1.7/uncontrolled_s4`, and the default time is the interval with the lowest network speed in the measurement window.
- **Time** is elapsed simulation time in seconds (runs cover about 0–4,700 s, i.e. ~1.3 h, not a day). The page is therefore titled "Time Analysis", not "24-Hour Analysis", and no peak-hour comparison is shown. Road values are 10 s interval averages labelled by interval end.
- **No observation ≠ 0.** An empty speed in `segment_metrics.csv` (no vehicle in the interval) is drawn gray and labelled "No observation". A measured 0 km/h is a normal value at the red end of the scale.
- **Vehicles.** Planned (demand flows), inserted, active and arrived are counted separately from `demand.rou.xml` and `tripinfo.xml`.
- **Coordinates (assumption).** The `.net.xml` has no projection string (`projParameter="!"`). `sumo-eskisehir-road/src/build_network.py` builds it in UTM zone 36N, so coordinates are converted with EPSG:32636 (pure-Python inverse, after a check that the result lies in Türkiye). If that check fails, or with `ESKISEHIR_NET_CRS=local`, maps use local coordinates without a basemap. The map starts fitted to the network bounds.
- **Replay.** Vehicle positions exist only where `trajectories.csv.gz` was recorded: 1.3/s7, 1.5/s4, 1.6/s10, 1.7/s4, sweep c000_high/s1 and c020_high/s1 (1 s, 600–4,200 s). Positions are interpolated along the lane shape from km + lane. Other runs replay road colours only, and their `fcd.xml.gz` has no x/y, so only per-lane vehicle counts are shown. Loading a trajectory file takes about 4–5 s the first time.
  - Playback updates the map every 0.5 s and adds playback speed × 0.5 s of simulated time per update (×10 = 5 s per update). The map keeps the user's zoom and pan while playing and is not dimmed while the next frame is built.
  - On runs with trajectories, road bands follow each carriageway (its median-side edge, lane count × lane spacing from the lane shapes, about 9.6 m), so vehicle dots stay on their band at every zoom level. Other maps keep a fixed-width band beside the centre line.
  - Vehicle tooltips are only sent while paused. While playing, each update carries positions and vehicle classes only (about 0.1 MB instead of 0.5 MB at 1,590 s).
  - The Run list marks the 6 runs that have positions with "with vehicles", and the sidebar says under the list whether the selected run has them. On a run without positions, Replay shows a warning and "Show vehicles: …" buttons for the runs of the same scenario that have positions (or for all 6 when the scenario has none).
  - Switching runs while on the Replay page keeps the replay time, so the same moment can be compared across seeds. Switching on another page starts the replay at the sidebar's selected time.
- **Traffic lights.** The network has no `<tlLogic>` (all junctions are `priority` or `dead_end`), so no signal information is shown.

## Verification

Done on Windows (PowerShell), 30 Nov 2026, with the versions listed above.

### Verified

- `npm run build` (`tsc -b && vite build`) succeeds without Python. There are no React tests in the repository, so none were run.
- The exact commands from "Run in development" (`python -m streamlit run traffic_dashboard/app.py` on the default port 8503, plain `npm run dev`) serve the dashboard at `http://localhost:5173/simulation/`. Most browser checks below were done the same way with Streamlit on port 8513 and `STREAMLIT_URL` set.
- Through the Vite dev server (`http://localhost:5173`, proxying Streamlit) and `vite preview` (`http://localhost:4173`):
  - `/`, `/project`, `/team` → React; `/simulation` → 307 to `http://localhost:5173/simulation/` (same host); `/simulation/`, `/simulation/overview`, `/simulation/heatmap` → Streamlit; `/simulation/_stcore/health` → `ok`; Streamlit JS assets under `/simulation/static/…` → 200; no `localhost:8503` in the served HTML; WebSocket `/simulation/_stcore/stream` → `101 Switching Protocols`.
  - In a browser: the Navbar "Simulation" link (`href="/simulation/"`) opens the dashboard; direct navigation and hard refresh of `/simulation/roads` work; `/dashboard` lands on `/simulation/`; "Back to website" returns to `/`.
  - Widget interaction over the proxied WebSocket: moving the sidebar time from 1,590 s to 2,910 s updates the page and persists when switching to Traffic Heatmap. Replay Play advanced 1,590 → 1,630 s and Pause kept 1,630 s. A map click on a road selects it (same details as the ID search).
  - Replay map while playing at ×10 (map 458 px wide): it redraws every 500 ± 30 ms, opacity stays at 1 throughout, a wheel-zoomed view is kept across updates and after Pause, and the whole corridor is visible at the initial zoom. When paused, hovering a vehicle shows its type, speed, direction, km and lane.
- Static-only behaviour (plain file server with SPA fallback, no proxy): "Simulation" shows the "not reachable" page; `/dashboard` redirects once and stops.
- **Metric cross-check** (run `1.7/uncontrolled_s4`, road `bati_S09`, interval 1,580–1,590 s):
  - Source `edgedata.xml`: `speed="14.83"` m/s × 3.6 = 53.388 km/h, `laneDensity="27.25"`, `occupancy="17.16"`
  - `segment_metrics.csv`: `mean_speed_kmh 53.39`, `flow_veh_h 2520.0`, `density_veh_km_lane 27.25`, `occupancy_pct 17.16`
  - Dashboard: details line "53.39 km/h · flow 2,520.0 veh/h · density 27.25 veh/km/lane · occupancy 17.16 %"; chart tooltip "1,590 s: 53.39 km/h"; map tooltip "Mean speed: 53.4 km/h"; bottleneck table 53.4; downloaded CSV row `1580.0,1590.0,…,53.39,2520.0,27.25,17.16,measured`.
- Headless Streamlit `AppTest` runs of all six sections without exceptions for `1.7/uncontrolled_s4` (trajectories), `1.1/uncontrolled_s1` (no trajectories → road colours + FCD lane counts) and `sweep/c020_high/uncontrolled_s1`. A temporary single-run copy (via `ESKISEHIR_SIM_ROOT`, original data untouched) shows "One recorded run is available; scenario comparison requires at least two."

### Not tested

- nginx and the systemd unit in `deploy/` were written but **not run** (no nginx on the test machine). The same routing was verified only through the Vite proxy.
- HTTPS / `wss://`, a non-root deployment prefix, and hosting platforms other than nginx.
- Many concurrent users, memory use on a small server, and long-running sessions.
- Browsers other than the Chromium-based in-app browser; mobile layouts were only partly checked (narrow window).
- The local-coordinate map mode (`ESKISEHIR_NET_CRS=local`) in a real browser (headless only).
- The accuracy of the UTM 36N assumption beyond the visual check that the roads line up with Eskişehir Road on the basemap.
