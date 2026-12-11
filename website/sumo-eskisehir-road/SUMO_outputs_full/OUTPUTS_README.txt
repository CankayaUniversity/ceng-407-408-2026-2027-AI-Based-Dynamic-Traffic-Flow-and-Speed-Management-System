SUMO Eskisehir Road - raw simulation outputs (Category 1 + chaos sweep), 29 Nov 2026
Code, scenarios and figures: GitHub, branch sim/cat1-main-road-normal, folder simulation/sumo-eskisehir-road
(README there explains the model and the results).

outputs/<scenario>/uncontrolled_s<seed>/      scenarios 1.1-1.7, seeds 1-10 (70 runs)
outputs/sweep/c<chaos x100>_<demand>/uncontrolled_s<seed>/   chaos sweep, chaos 0-1.0, demand medium_high/high, seeds 1-2 (24 runs)
All runs: fixed 82 km/h limit (no speed control), 600 s warm-up + 3600 s measurement.

Files in each run folder:
  segment_metrics.csv   500 m segment x 10 s: speed, flow, density, occupancy   (main time series)
  cell_metrics.csv      100 m cell x 10 s (3-lane mean); cell.xml.gz = raw per-lane detector data
  cells.json            cell table (id, segment, direction, km)
  fcd.xml.gz            every vehicle every 10 s: type, speed, lane, gap/speed of leader
  trajectories.csv.gz   every vehicle every 1 s (only 6 runs: 1.3 s7, 1.5 s4, 1.6 s10, 1.7 s4, sweep c000_high s1, c020_high s1)
  tripinfo.xml          one record per trip (travel time, time loss, insertion delay, vehicle type)
  lanechanges.xml.gz    every lane change with reason
  ssm.xml.gz            surrogate safety conflicts (TTC, DRAC), 20% of vehicles equipped
  collisions.xml        SUMO collisions (who hit whom)
  events.csv            sudden-braking events
  waves.csv             detected congestion events / stop-and-go waves
  run_summary.json/csv  ~55 summary indicators of the run
  manifest.json         all settings + exact SUMO command (same seed reproduces the run)
  demand.rou.xml, measurement.add.xml, edgedata.xml, statistics.xml, control_log.csv   SUMO inputs/raw outputs
Note: run_id values and manifests still contain the old Turkish names ("kontrolsuz" = uncontrolled; old folder paths).
Vehicle type names: otomobil=car, motosiklet=motorcycle, otobus=bus, kamyon=truck, tir=semi-trailer;
driver profiles: sakin=calm, normal, agresif=aggressive, *_dikkatsiz=distracted by phone, *_deli=reckless heavy-vehicle driver.
