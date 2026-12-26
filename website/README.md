# AI Traffic Flow — website + Eskişehir Road Simulation dashboard

Two apps share one origin:

| Path | App | Stack |
|---|---|---|
| `/`, `/project`, `/team`, … | Project website | React 19 + TypeScript + Vite + Tailwind (`src/`) |
| `/simulation/` | **Eskişehir Road Simulation** dashboard | Python + Streamlit + Plotly + PyDeck + Pandas/NumPy (`traffic_dashboard/`) |

The dashboard reads recorded SUMO results from Categories 1–5 and leaves the raw archive unchanged.
Users always open it through the website URL, e.g. `http://localhost:5173/simulation/` in development. Streamlit
listens on `127.0.0.1:8503` internally and the browser never gets a redirect to that port.

## Quick start on Windows

Install [Python 3.11 or later](https://www.python.org/downloads/) and [Node.js 24 LTS with npm](https://nodejs.org/).
The dashboard reads precomputed results, so viewing them does not require a SUMO installation.
Allow about 75 GB of disk space for the ZIP, the extracted data, packages and all cached replays, and about 50 GB more for Category 5.

1. Clone the project from a short working directory.

   ```powershell
   git clone https://github.com/CankayaUniversity/ceng-407-408-2026-2027-AI-Based-Dynamic-Traffic-Flow-and-Speed-Management-System.git traffic
   cd traffic\website
   ```

2. [Download the SUMO archive from Google Drive](https://drive.google.com/drive/folders/1lcx9uZGRGfoAZlzso9htaSYAHnhKGu3b?usp=drive_link). Choose
   `SUMO_tum_ciktilar_hafta1-4_2026-12-21.zip` and extract it into [outputs/](outputs/README.md).
   The recommended paths are `outputs/hafta1/outputs/` through `outputs/hafta4/outputs/`.
   The original folder inside the ZIP can also stay in place. Category 5 is not in this ZIP: it was simulated on 26 Dec 2026 and
   belongs in `outputs/hafta5/outputs/`. Without that folder the dashboard shows Categories 1–4.
3. Double-click [setup.bat](setup.bat) to create a Python environment in `.venv`, install the Node.js and
   Python packages, and check the data folders. The first installation requires internet access.
4. Double-click [start-site.bat](start-site.bat). The launcher opens the [dashboard](http://localhost:5173/simulation/)
   when the two local servers are ready. The [project website](http://localhost:5173/) is served on the same port.
5. Keep the launcher open during use. [stop-site.bat](stop-site.bat) signals this project's launcher to shut down its two servers.

## Recorded SUMO categories

The dashboard first checks `website/outputs/`. Categories 1–4 have **747 runs and 113 scenarios**,
with Category 5 **983 runs and 145 scenarios**.
To reuse an existing archive elsewhere, set `ESKISEHIR_ARCHIVE_ROOT` to the folder containing the `haftaN`
directories before launch. This explicit setting takes priority. Restart the dashboard after moving data.

| Category | Scenarios | Runs | Vehicle position records |
| --- | ---: | ---: | ---: |
| 1 · Main road and driver mix | 19 | 94 | 6 at 1 s |
| 2 · Accidents and lane closures | 21 | 210 | 21 at 1 s |
| 3 · Junctions and side roads | 38 | 205 | 205 at 10 s |
| 4 · Ramps, weaving and lane drops | 35 | 238 | 238 at 10 s |
| 5 · Demand that changes over time (new road map) | 32 | 236 | 236 at 1 s |

Only `haftaN/outputs/` counts toward these runs. Separate reruns and the video export stay outside the
catalogue. Category 1 uses the original website network. Categories 2–5 use the network named by the recorded SUMO
command under `../simulation/sumo-eskisehir-road/sumo/network/`. Keep both source folders available.

The quick check reports the number of runs per category. For a full check of identifiers, network geometry
and all recorded segment intervals, run the following from `website/` after setup.

```powershell
.\.venv\Scripts\python.exe tools\check_archive.py
```

Use `--replays` only if you have generated all 706 vehicle replays. On first use, the player generates
the selected runs as needed. The other 277 runs show recorded road speeds.

Older installations can keep their separate Category 1 data in `sumo-eskisehir-road/SUMO_outputs_full/outputs/`.
If the dashboard only shows 94 runs, check the [archive layout](outputs/README.md) and restart it.
If you set `ESKISEHIR_SIM_ROOT` for a standalone installation, unset it or set `ESKISEHIR_ARCHIVE_ROOT` explicitly.

## Manual installation on macOS or Linux

From `website/`, follow the archive instructions above and run the following commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r traffic_dashboard/requirements.txt
npm ci
python tools/check_inputs.py
```

## Run in development (two terminals, both from `website/`)

Activate the virtual environment in Terminal 1 before running Streamlit.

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

1. **Streamlit running as a service** on the server: `python -m streamlit run traffic_dashboard/app.py` from the `website/` directory with the same archive and network paths. Example systemd unit: [`deploy/eskisehir-simulation.service`](deploy/eskisehir-simulation.service).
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
- The dashboard links back with a relative `<a href="/">` "← Back to website" in the sidebar and in every page header.
- `DashboardLayout.tsx`, `/dashboard/replay` and `/dashboard/compare` **do not exist in this repository**, so no "Simulation" link could be added next to Replay/Compare. When they are added, link with `<a href="/simulation/">` (or `AppLink` with `fullPageLoad`).

## Dashboard sections → source files

All files are under `traffic_dashboard/`.

| Section (URL) | File | Data sources (`outputs/haftaN/outputs/<run>/`) |
|---|---|---|
| Entry point, sidebar (run, time, dark map), navigation, disabled Forecast | `app.py` | `manifest.json`, `segment_metrics.csv` |
| 1. Overview (`/simulation/overview`, default) | `sections/overview.py` | `segment_metrics.csv`, `tripinfo.xml[.gz]`, `demand.rou.xml`, `run_summary.json`, `statistics.xml` |
| 2. Simulation Replay (`/simulation/replay`) | `sections/replay.py` | `trajectories.csv.gz`, `segment_metrics.csv`, `fcd.xml.gz` (lane positions or counts) |
| 3. Traffic Heatmap (`/simulation/heatmap`) | `sections/heatmap.py` (incl. shared road `details()`) | `segment_metrics.csv`, `cell_metrics.csv` + `cells.json` |
| 4. Time Analysis (`/simulation/time-analysis`) | `sections/time_analysis.py` | `segment_metrics.csv`, `manifest.json` |
| 5. Roads & Junctions (`/simulation/roads`) | `sections/roads.py` | `sumo/network/*.net.xml`, segment table JSON, `segment_metrics.csv` |
| 6. Scenario Comparison (`/simulation/comparison`) | `sections/comparison.py` | `run_summary.json` + `manifest.json` of every run |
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

Open `/simulation/replay` through the website. The player prepares a local copy under
`public/animations/<run>/` on first use. It reads trajectory CSV files for Categories 1–2 and converts lane
position samples in FCD to map coordinates using the matching network for Categories 3–5.
Categories 3–4 were sampled every 10 s, so `tools/lane_paths.py` rebuilds the path between samples from the network
connections, the recorded lane changes and the entry and exit times. Vehicles stay on their lanes on ramps and
in curves. Replays converted before this change are rebuilt the next time they are opened.
For smoother playback the slowest run of 32 Category 3–4 scenarios (not the full day 3.7_day) was simulated again with a position every second
(`outputs/playback_1s/`, 5 GB, only used by the replay; its results stay inside the range of the ten recorded runs).
Simulation Replay plays that run if the folder exists. Category 5 recorded every run with 1 s positions.
The 470 replays of Categories 1–4 use about 5 GB, the 1 s replays of Categories 3–4 about 2 GB and those of Category 5 about 15 GB. A 1 s replay
takes one to four minutes to prepare on first use. These files are excluded from Git.

Use **Show recorded positions only** to disable interpolation. **Compare** synchronizes two selected
runs on the same clock and map. For the 277 runs without positions, the road colors follow the recorded
segment speeds. The offline street map covers the city section of the extended Category 2 network.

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

- With Category 5 the dashboard opens at `5.1/uncontrolled_s1`, without it at `4.6_pred/predictive_s1`. Standalone Category 1 opens at `1.7/uncontrolled_s4`.
  The initial time is the lowest vehicle-weighted speed during the measurement window.
- The 10 s road intervals are labelled by end time. Category 3 includes a 16-hour working day.
- Categories 3–4 record vehicle counts directly. Their 100 m speed samples represent snapshots on a continuous
  distance grid. Occupancy and trip-based speed are absent from these exports. The dashboard keeps
  directional speeds, delay and ramp queues separate from trip-based measures.
- **Category 5 runs on another road** (map version 2: 4 lanes per direction everywhere, seven interchanges, 10.3 km), so its numbers are not
  comparable with Categories 3–4. Its mean delay is measured against the legal limits. Categories 3–4 show SUMO's time loss, which leaves out the
  time lost through lowered limits (`../simulation/sumo-eskisehir-road/docs/time_varying_demand.md`).
- **No observation ≠ 0.** An empty speed in `segment_metrics.csv` (no vehicle in the interval) is drawn gray and labelled "No observation". A measured 0 km/h is a normal value at the red end of the scale.
- **Vehicles.** Planned (demand flows), inserted, active and arrived are counted separately from `demand.rou.xml` and `tripinfo.xml`.
- Coordinates use WGS84 / UTM zone 36N, declared by the corridor networks and inferred for the main road.
  Set `ESKISEHIR_NET_CRS=local` to view local coordinates without the street map.

## Verification

The December release includes `tools/check_inputs.py` for a quick folder check and `tools/check_archive.py`
for validation of all 18,745,846 segment observations. For another extraction, restart the dashboard before comparing totals.

### Historical Category 1 checks

The following checks were performed on Windows on 30 Nov 2026.

#### Verified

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

#### Not tested

- nginx and the systemd unit in `deploy/` were written but **not run** (no nginx on the test machine). The same routing was verified only through the Vite proxy.
- HTTPS / `wss://`, a non-root deployment prefix, and hosting platforms other than nginx.
- Many concurrent users, memory use on a small server, and long-running sessions.
- Browsers other than the Chromium-based in-app browser; mobile layouts were only partly checked (narrow window).
- The local-coordinate map mode (`ESKISEHIR_NET_CRS=local`) in a real browser (headless only).
- The accuracy of the UTM 36N assumption beyond the visual check that the roads line up with Eskişehir Road on the basemap.
