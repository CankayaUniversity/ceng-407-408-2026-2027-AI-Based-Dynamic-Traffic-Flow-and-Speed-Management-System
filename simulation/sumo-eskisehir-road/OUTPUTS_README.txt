SUMO Eskisehir Road v2 - Week 2 (Category 2: accidents) raw simulation outputs, 14 Dec 2026
The whole v2 project is included (code, scenarios, network, figures, docs); README.md explains the model and the results.

outputs/<scenario>/uncontrolled_s<seed>/   21 scenarios x seeds 1-10 = 210 runs
  2.1_*  one-lane crash, light traffic            (short network, crash at km 5.25)
  2.2_*  one-lane crash, medium-high traffic       (extended network, crash at km 25.3)
  2.3_*  one-lane crash, light traffic, mixed      (short network)
  2.4_*  one-lane crash, heavy mixed traffic       (extended network)
  2.5_*  two lanes blocked (RM = right+middle, ML = middle+left), longer clearance (extended)
  2.6_*  two lanes blocked, one lane reopened early (extended)
  suffix L / M / R = left / middle / right lane blocked; "none" = twin run with NO crash
  (same seed and demand -> crash cost = crash run minus its twin).
  Twin of 2.5 is 2.4_none.

Networks (sumo/network/):
  mainroad_3lane_500m.net.xml          original 10 km map (Umitkoy - Sogutozu), used by 2.1 and 2.3
  mainroad_3lane_500m_up20km.net.xml   same map + 20 km of the real road (OSM, D200) before Umitkoy,
                                       real limits: 82 km/h for 6.9 km before Umitkoy, 110 km/h beyond.
                                       km 20.05 on this map = Umitkoy. Used by 2.2, 2.4, 2.5, 2.6.
  *.segments.json                      500 m segment table (edge id, start/end metres, legal limit).
Timing: extended runs: warm-up 1800 s, crash at 2400 s, cleared at 4500 s (2.5: 5100 s);
        short runs: warm-up 600 s, crash at 1200 s.

Replaying a run in sumo-gui:
  manifest.json holds the exact SUMO command; running it again with the same seed reproduces the run.
  Easiest: ./run.sh sim <scenario> --seed <n> --gui   (opens sumo-gui; note: it rewrites that run folder).
  fcd.xml.gz holds every vehicle every 10 s; trajectories.csv.gz every vehicle every 1 s (seed 1 only).

Files in each run folder:
  accident_timeline.csv  every 10 s: queue behind the crash (km), all slow road upstream (km),
                         speeds at the scene and on the opposite side, opposite-side queue
  accident_merges.csv    every lane change out of a blocked lane: time, distance to the crash, vehicle and driver type
  segment_metrics.csv    500 m segment x 10 s: speed, flow, density, occupancy
  cell_metrics.csv       100 m cell x 10 s (3-lane mean); cell.xml.gz = raw per-lane detector data; cells.json = cell table
  fcd.xml.gz             every vehicle every 10 s: type, speed, lane, position
  trajectories.csv.gz    every vehicle every 1 s (seed 1 only)
  tripinfo.xml           one record per trip (travel time, time loss, insertion delay, vehicle type)
  lanechanges.xml.gz     every lane change with reason
  ssm.xml.gz             surrogate safety conflicts (TTC, DRAC); only measured on the edges around the crash (ssm_edges.txt)
  collisions.xml         SUMO collisions
  events.csv             scripted events (crash, rubbernecking, sudden braking)
  waves.csv              detected congestion events / stop-and-go waves
  vtypes.json            vehicle/driver types with shares, rubbernecking share and merge-warning distance
  run_summary.json/csv   summary indicators of the run
  manifest.json          all settings + exact SUMO command
  demand.rou.xml, measurement.add.xml, edgedata.xml, statistics.xml, control_log.csv   SUMO inputs / raw outputs
figures/<scenario>/uncontrolled_s1/   per-run figures (seed 1), 11_accident.png = crash summary
figures/week2/                        10-seed comparison figures + summary.csv (mean of 10 seeds)
Week2_results_summary.pdf             short report of the results with the figures explained
