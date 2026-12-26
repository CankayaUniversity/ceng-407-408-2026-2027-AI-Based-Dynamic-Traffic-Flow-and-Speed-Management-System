"""Project status and road map (for the demo / presentation).
    python3 src/analysis/status_figures.py && python3 src/analysis/make_status_report.py
-> Project_status_and_road_map.pdf (project root). Needs reportlab."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_style import (A4, BOX, CELL, FIG, H0, H1, H2, ROOT, SMALL, BUL, P, PageBreak, Paragraph, SimpleDocTemplate,  # noqa: E402
                          Spacer, bullets, cm, colors, figure, table)
from reportlab.lib.styles import ParagraphStyle  # noqa: E402

OUT = ROOT / "Project_status_and_road_map.pdf"
ST = FIG / "status"
CODE = ParagraphStyle("code", parent=SMALL, fontName="DV", fontSize=7.6, leading=10, backColor=colors.HexColor("#f4f4f2"),
                      borderPadding=5, spaceBefore=3, spaceAfter=8)


def code(t):
    return Paragraph(t.replace(" ", "&nbsp;").replace("\n", "<br/>"), CODE)


st = [
    P("Eskişehir Road AI-Based Traffic Management", H0),
    P("<b>Project status, the data we created and the next steps</b><br/>CENG 407/408 · Simulation team · 21 December 2026, corrected 26 December 2026"),
    Spacer(1, 6),
    P("<b>In short:</b> We built a digital twin of Eskişehir Road (Ümitköy – Söğütözü, both directions) in SUMO and ran the first four "
      "categories of the scenario catalogue: <b>747 runs</b>, and a learning table of <b>1.2 million rows</b> for Categories 3–4. The data is ready for the "
      "forecast model (ANN/GNN) and the speed control (RL/MARL). The rule-based speed control does not shorten the trips: measured against the legal "
      "limit it saves no time in Categories 3–4 and often costs time. The bar for the MARL agents is therefore the road without control. "
      "Next: revision of Categories 1–4, Categories 5–10, the forecast model, the MARL environment and connecting the dashboard to the new data.", BOX),
    P("<b>Update, 26 December 2026:</b> Category 5 (demand that changes over time, 236 runs, new road map) is finished and has its own paper. This "
      "document describes the state after Category 4; only the results of the speed control were corrected (sections 2 and 5).", SMALL),
    P("Aim of the project (from the SRS)", H1),
] + bullets([
    "Notice <b>stop-and-go waves</b> on an urban arterial without signals before they form.",
    "Divide the road into <b>segments</b> of 500 m and <b>forecast with a GNN</b> the speed of every segment 5–15 minutes ahead.",
    "Propose a separate speed limit for every segment with a <b>MARL agent</b> ({50, 60, 70, 82} km/h) and pass every proposal through a <b>safety filter</b>.",
    "<b>Compare</b> no control, rule-based control, MTFC and MARL on the same scenarios; show the results in a <b>web dashboard</b>.",
    "No speed sign is changed in real life; the evaluation is done only in simulation (SRS, Mode A).",
])
st += figure("The whole system: blue boxes are ready, orange ones are next", ST / "pipeline.png", [
    "Loop: SUMO plays the road → measurements are written to the segment table → the model forecasts 5–15 minutes ahead → MARL proposes a limit for every "
    "segment → the safety filter smooths it → SUMO applies it. While MARL is not ready, rule-based control works in its place.",
], max_h=7.4 * cm)

st += [PageBreak(), P("1. What have we done so far?", H1),
       table([["No.", "Category", "Runs", "What was added to the road?", "Main result"],
              ["1", "1 · Main road, normal traffic (1.1–1.7)", "94", "main road, 5 vehicle classes, calm / normal / aggressive drivers, sudden braking",
               "The road does not jam without a trigger; sudden braking creates a stop-and-go wave (backwards at 18 km/h)"],
              ["2", "2 · Accidents and obstacles (2.1–2.6)", "210", "11 vehicle classes, lane closure, rubbernecking, late merging",
               "In heavy traffic a one-lane crash gives a 7 km queue; closing the middle lane is worst"],
              ["3", "3 · Junctions and side roads (3.1–3.6)", "205", "27 entries + 27 exits from OSM, whole-day profile, phantom-braking experiment",
               "Busy side roads raise the delay from 29 to 558 s; congestion starts at the merges"],
              ["4", "4 · Ramps, weaving, lane drop (4.1–4.6)", "238", "motorcycle filtering, 3→2 lanes, predictive control",
               "One ramp + main road flows up to ≈ 5,700 veh/h; 3→2 lanes raise the delay from 85 to 245 s"],
              ["", "<b>Total</b>", "<b>747</b>", "", "every scenario has 10 seeds, each compared with its own “twin”"]],
             [1.35, 3.7, 1.1, 4.9, 5.6], align_left_cols=(1, 3, 4)),
       Spacer(1, 6)]
st += bullets([
    "<b>Digital twin principle:</b> every parameter comes from a source (OSM geometry, TÜİK vehicle shares, EGM fault statistics, the ABB count, KGM). "
    "Every value without a source is marked as an <b>assumption</b> in the documents.",
    "<b>Twin method:</b> every scenario has a partner run with the same seed but without the event under study. The difference is the cost of that event.",
    "<b>Everything measured:</b> segments and 100 m cells × 10 s, every vehicle × 10 s, trip times, lane changes, near misses "
    "(< 1.5 s to a collision), collisions, event log, ramp queues, applied speed limits.",
    "Every category has a README section, a results paper and figures; code and documents are in English.",
])
st += figure("Category 1 — how does the road jam?", ST / "category1_how_it_builds_up.png", [
    "Congestion forms only in the sudden-braking scenario (1.7), never in 1.1–1.4. The waves move backwards at a median of 18 km/h, in line with the literature (15–20).",
], max_h=7.5 * cm)
st += [PageBreak()]
st += figure("Category 2 — how does the queue grow and dissolve?", FIG / "category2" / "2_queue_over_time.png", [
    "In heavy traffic the crash queue exceeds 7 km and lasts another 42–45 minutes after the clearance. With two lanes closed for 45 minutes (2.5) the queue "
    "has not dissolved when the simulation ends.",
], max_h=9 * cm)
st += figure("Category 3 — what do the side roads cost the main road?", FIG / "category3" / "1_impact.png", [
    "Grey is the twin (no side-road traffic), blue the scenario. The side roads decide: in 3.3 the delay is 19 times higher with the same main-road traffic.",
], max_h=9.5 * cm)
st += [PageBreak()]
st += figure("Category 4 — what does one ramp, a weaving section or a lost lane cost?", FIG / "category4" / "1_impact.png", [
    "The lane drop (4.5) costs most: delay 85 → 245 s, congested road 0.6 → 2.5 km. A busy ramp (4.2) more than doubles the delay; "
    "the vehicle on the ramp does not wait, the main road pays.",
], max_h=9.5 * cm)
st += figure("Category 4 — when does one ramp jam the road?", FIG / "category4" / "4_ramp_limit.png", [
    "Main road + ramp flow up to ~5,700 vehicles per hour in total (delay ≤ 35 s); above 6,000 the delay rises fast. This is a concrete threshold "
    "for when the agents have to act.",
], max_h=5.6 * cm)

st += [PageBreak(), P("2. Common lessons of the four categories", H1)] + bullets([
    "<b>There are two kinds of congestion with different solutions.</b> (1) Phantom wave: without a bottleneck a single braking grows backwards; speed control "
    "removes it completely (stopped vehicles 16 → 0). (2) Overloaded merge: more vehicles arrive than can pass; the rule-based speed control brings no "
    "saving in trip time there.",
    "<b>The road does not jam slowly but at once:</b> only ~600 vehicles per hour separate free flow and congestion. Acting early therefore matters; "
    "the data supports the idea of forecast + control in the SRS.",
    "<b>Congestion can appear not at its cause but at a bottleneck further ahead:</b> in 4.2 the ramp joins at km 2.7 and the road jams at km 5.5. "
    "The agents must therefore see neighbouring segments together.",
    "<b>Safety and flow can conflict:</b> aggressive drivers keep the road flowing but near misses rise 4–10 times; at the lane drop the speed control "
    "raised the collisions by 34% without saving time. The reward function must contain both.",
])
st += figure("How certain is the effect of the speed control? (Category 4)", FIG / "category4" / "6b_certainty.png", [
    "Difference with and without control for the same seeds; blue = the 95% confidence interval does not cross zero.",
    "<b>Correction:</b> the delay in this figure is SUMO's timeLoss, which counts from the limit shown at that moment and hides the slowdown that the "
    "control itself causes. Against the legal limit the gain disappears (table in section 5). Collisions and near misses are not affected.",
], max_h=5.6 * cm)
st += figure("General thesis: phantom braking", FIG / "category3" / "8_phantom_jam.png", [
    "120 vehicles, one lane, one light braking. At a spacing of 25 m 16 vehicles stop; with 20% autonomous vehicles or segment speed control none does.",
], max_h=8.2 * cm)

st += [PageBreak(), P("3. The data we created", H1),
       P("Every run is a folder: <font face='DV'>outputs/&lt;scenario&gt;/&lt;control&gt;_s&lt;seed&gt;/</font>. Files in it:"),
       table([["File", "One row =", "What is it for?"],
              ["segment_metrics.csv", "500 m segment × 10 s", "speed, flow, density, number of lanes → input of the forecast model"],
              ["cell_metrics.csv", "100 m cell × 10 s", "time–space heat map, wave detection"],
              ["fcd.xml.gz", "every vehicle × 10 s", "vehicle animation in the dashboard, trajectories"],
              ["tripinfo.xml.gz", "one trip", "travel time, delay, vehicle and driver type"],
              ["ssm.xml.gz / collisions.xml", "one near miss / collision", "safety measures (TTC, DRAC), reward function"],
              ["lanechanges.xml.gz", "one lane change", "mandatory / for speed / back to the right; merging behaviour"],
              ["ramp_timeline.csv, ramp_metrics.csv", "ramp × 60 s / ramp", "side-road queue and waiting time"],
              ["control_log.csv", "segment × 60 s", "measured speed, proposed and safe limit"],
              ["events.csv, waves.csv", "one event / one congestion", "crash, sudden braking, missed exit; type and speed of the wave"],
              ["run_summary.json, manifest.json", "one run", "~45 summary measures; all settings and the full SUMO command (reproducible)"]],
             [4.4, 3.6, 8.0], align_left_cols=(0, 2)),
       Spacer(1, 6), P("Learning table (one file for ANN / GNN / MARL)", H2),
       P("<font face='DV'>dataset_category3.csv.gz</font> (610,200 rows, 205 runs) and <font face='DV'>dataset_category4.csv.gz</font> "
         "(616,680 rows, 238 runs). <b>One row = one minute of one segment.</b>"),
       table([["Group", "Columns"],
              ["Identity", "run_id, scenario, seed, split, minute, segment_id, direction, start_km, lanes"],
              ["State (input)", "speed_kmh, flow_veh_h, density_veh_km_lane; previous segment (up_*) and next segment (down_*); joins, exits, ramp_queue_m"],
              ["Action", "limit_kmh (limit applied in that minute)"],
              ["Target (output)", "speed_next_1min, speed_next_5min, jam_next_5min (below 40 km/h in 5 min or not)"]],
             [3, 13], align_left_cols=(0, 1)),
       Spacer(1, 4)]
st += bullets([
    "<b>Split by seed:</b> seeds 1–7 training, 8 validation, 9–10 test. Splitting by row would be wrong, because the rows of one run depend on each other (SRS FR-3.6).",
    "<b>Categories 1–2</b> use the old main-road network (38 segments); a small adaptation of <font face='DV'>export_dataset.py</font> adds them to the same table.",
    "<b>The raw output is large:</b> about 6.9 GB for Category 3 and 5.3 GB for Category 4. It goes to Drive, not GitHub; the repository has the tables, figures and code.",
])
st += figure("What the data of one run looks like (3.3, seed 1)", FIG / "3.3" / "uncontrolled_s1" / "3_segment_speeds.png", [
    "Every cell is the 5-minute mean speed of one segment. The forecast model has to fill in the next column of this table in advance.",
], max_h=6.5 * cm)

st += [PageBreak(), P("4. How will the forecast model (ANN / GNN) be connected?", H1)] + bullets([
    "<b>Input:</b> the last 10–15 minutes of every segment (speed, flow, density, ramp queue, limit) + the neighbouring segments. The neighbourhood graph for the "
    "GNN is ready in <font face='DV'>sumo/network/corridor.json</font>: upstream / downstream of every segment and which ramp joins where.",
    "<b>Output:</b> speed in 5, 10 and 15 minutes (regression) and congestion risk 0–1 (classification). The table now has 1 and 5 minutes; 10 and 15 minutes "
    "need one more line in the same code.",
    "<b>Order:</b> (1) baselines, (2) an MLP or LSTM/GRU, (3) a GNN (STGCN / DCRNN / Graph WaveNet, SRS FR-3.4).",
    "<b>Measures:</b> MAE, RMSE, MAPE; precision, recall and F1 for congestion (SRS FR-3.7).",
])
st += [P("Baselines: the bar for the model (test seeds 9–10, measured)", H2),
       table([["Data", "Method", "MAE 1 min ahead", "RMSE 1 min", "MAE 5 min ahead", "RMSE 5 min", "Congested rows"],
              ["Category 3", "persistence (speed does not change)", "2.46 km/h", "3.84", "3.70 km/h", "7.03", "17%"],
              ["", "damped trend (SRS FR-3.2)", "3.03", "4.58", "4.27", "7.52", ""],
              ["Category 4", "persistence", "2.40", "3.57", "3.28", "5.50", "3.9%"],
              ["", "damped trend", "3.00", "4.32", "3.91", "6.20", ""]],
             [2.2, 4.2, 2.3, 1.7, 2.3, 1.7, 2.2], align_left_cols=(1,)),
       Spacer(1, 4)]
st += bullets([
    "The mean error looks small because most minutes flow freely. The hard and valuable part is forecasting <b>the minutes in which congestion starts</b>. "
    "Report the F1 of the congestion class as well, not only the MAE.",
    "<b>Class imbalance:</b> only 3.9% of the rows in Category 4 are congested. A weighted loss or sampling will be needed.",
    "The damped trend is worse than persistence: extending the trend of noisy 10 s measurements makes the error larger. The model must at least beat persistence.",
])

st += [PageBreak(), P("5. How will the speed control (RL / MARL) be connected?", H1)]
st += figure("Learning loop", ST / "rl_loop.png", [], max_h=6.2 * cm)
st += bullets([
    "<b>The environment is ready:</b> every 60 seconds <font face='DV'>src/corridor_sim.py</font> gives the measurements to the controller, passes the returned "
    "limits through the safety filter and applies them in SUMO. What remains is to wrap it in a Gym / PettingZoo interface:",
])
st += [code("env = EskisehirEnv(scenario=\"4.2\", seed=3)        # SUMO runs in the background through TraCI\n"
            "obs = env.reset()                                 # {segment_id: observation vector}\n"
            "while not done:\n"
            "    actions = {s: policy[s](obs[s]) for s in obs}  # every agent chooses a limit\n"
            "    obs, reward, done, info = env.step(actions)    # 60 s of simulation, then a new observation")]
st += bullets([
    "<b>Agent:</b> one per segment (36). Central training, local execution (CTDE; e.g. MAPPO). Neighbouring agents share their observations.",
    "<b>Observation:</b> the state columns of the learning table + the GNN forecast (SRS FR-5.5).",
    "<b>Action:</b> the set of limits. <b>Proposed reward:</b> −(total delay) − a·(near misses) − b·(hard braking) − c·(limit changes); a, b, c to be tuned. "
    "The delay must be measured against the legal limit, otherwise the agent is rewarded for simply lowering the limits.",
    "<b>For fast training:</b> shorten an episode to 15 min, switch off the vehicle records (fcd, ssm only for evaluation), run many SUMOs in parallel. "
    "A one-hour run takes 1–2 minutes today.",
    "<b>Offline pre-training is limited:</b> the actions in the table come only from uncontrolled and rule-based runs, so they vary little. "
    "Behaviour cloning can be a start; the real learning must happen in the environment (online).",
])
st += [P("Rule-based control against no control (10 seeds, difference of the same seeds)", H2),
       table([["Scenario", "Delay against the legal limit", "Moving collisions", "Near misses"],
              ["3.3 heavy side-road inflow", "−1% (not certain)", "−20%", "−7%"],
              ["Peak hour (3.5_open)", "<b>+9%</b>", "−15% (not certain)", "+4%"],
              ["4.2 busy ramp", "<b>+19%</b>", "−16% (not certain)", "−16%"],
              ["4.3 exit-ramp queue", "<b>+19%</b>", "−25%", "−8% (not certain)"],
              ["4.5 three lanes to two", "+2% (not certain)", "<b>+34%</b>", "<b>+29%</b>"],
              ["4.6 sudden ramp surge", "<b>+32%</b>", "−20% (not certain)", "−16%"]],
             [6, 3, 4, 3], align_left_cols=(0,)),
       Spacer(1, 4), P("Success of MARL: shorter trips than the road <b>without control</b>, keeping the safety gains of the rule and making no scenario less safe.", BOX)]

st += [PageBreak(), P("6. Demo and website", H1), P("What we have now", H2)] + bullets([
    "<b>Project site</b> (React + Vite): problem, architecture, SRS summaries, team. The simulation page says \"dashboard on the way\".",
    "<b>Simulation dashboard</b> (Streamlit, branch <font face='DV'>feat/dashboard-vehicle-animation</font>): scenario catalogue, vehicle animation on the map, "
    "heat map, replay, comparison. Works offline; the raw output is downloaded from Drive.",
    "<b>Important:</b> today the dashboard reads only the <b>old output format of Category 1</b> (Turkish keys, main-road network with 38 segments, 94 runs). "
    "The output of Categories 2–4 has English keys, a network with 36 segments + ramps and new files (ramp_*, control_log). "
    "A reader for this format must be added before the demo.",
])
st += [P("What we suggest showing in the demo (about 8 minutes)", H2)] + bullets([
    "<b>1. Road and twin (1 min):</b> map (figures/category3/0_map.png) and junctions; \"every parameter from real data, assumptions marked\".",
    "<b>2. Live replay (2 min):</b> vehicle animation of 3.3 or 4.5; congestion starts at the merge and grows backwards. The time–space heat map next to it.",
    "<b>3. Comparison (1.5 min):</b> a scenario and its twin side by side; no control and rule-based control side by side (Compare view, SRS UI-6).",
    "<b>4. Data (1.5 min):</b> one run folder, the first rows of the learning table, the split by seed; \"1.2 million rows, 747 runs\".",
    "<b>5. How the AI will be connected (2 min):</b> system diagram and learning loop (the two diagrams in this document), baseline table and the bar to beat.",
])
st += [P("Data needed by the dashboard", H2),
       table([["View", "File to read", "Note"],
              ["Catalogue", "manifest.json, run_summary.json", "mean of every scenario; figures/category*/summary.csv is ready"],
              ["Heat map", "cell_metrics.csv / segment_metrics.csv", "36 segments, separate per direction"],
              ["Vehicle animation", "fcd.xml.gz + network file", "in Category 4 the motorcycle strip appears as a lane of its own"],
              ["Ramp panel", "ramp_timeline.csv", "new: side-road queues"],
              ["Control panel", "control_log.csv", "proposed and safe limit of every segment"]],
             [3, 5.5, 7.5], align_left_cols=(0, 1, 2))]

st += [PageBreak(), P("7. The next days", H1)]
st += figure("Proposed order", ST / "roadmap.png", [], max_h=8.8 * cm)
st += bullets([
    "<b>Now:</b> push Categories 3–4; reader for the new format in the dashboard; rehearsal of the demo.",
    "<b>Revision of Categories 1–4:</b> motorcycle filtering in all categories; bus and dolmuş stops, traffic lights, accidents at junctions; "
    "calibration with a real ramp count if possible (ABB, KGM).",
    "<b>Categories 5–10</b> (54 more scenarios in the catalogue): demand that changes with the time of day, heavy vehicles and rain, sensor failure and control delay, "
    "combined events, 18 speed-control variants (MARL included), 18 vehicle-diversity scenarios.",
    "<b>AI:</b> baselines → LSTM/GRU → GNN; then the MARL environment, reward tuning, training; finally the comparison of no control, rule, MTFC and MARL.",
    "<b>Writing:</b> update of the Dataset Description (D3 now has 747 runs and the Category 3–4 tables), results reports.",
])
st += [P("8. Points to watch", H1)] + bullets([
    "<b>The SRS and the simulation differ; one of them must be chosen:</b> the SRS has 14 segments (eastbound only), we have 36 (both directions); the control step is 30 s in the SRS, "
    "60 s here; the set of limits is {50, 60, 70, 82} in the SRS, {30, 40, 50, 60, 70, 80, 82} in the code; the SRS asks for occupancy, the network with junctions measures density.",
    "<b>Number of runs:</b> the Dataset document says 106 runs for D3, on disk there are 94 of Category 1 (70 scenario + 24 sweep). The document must be corrected.",
    "<b>The data is synthetic.</b> There is no calibration with a real count yet; ramp volumes and the hourly shape of the day are assumptions. The results are for comparison, not absolute predictions.",
    "<b>Collisions</b> are contact records of SUMO; for comparing scenarios, not a prediction of real accidents.",
    "<b>Compliance:</b> all drivers are assumed to follow the limit. Scenario 9.16 of the catalogue (compliance rates) will test this.",
])
st += [P("Documents and source code", H2), P(
    "README.md (one section per category) · results papers of Categories 2, 3, 4 and 5 · docs/ (vehicle and driver model, accident model, junction model, ramp model, dataset, "
    "tools and methods) · src/ (simulation, analysis, report code) · SRS, Literature Review, Dataset Description (repository root).", SMALL)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Road — Project status and road map")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title="Eskişehir Road — Project status and road map", author="SUMO Eskişehir Road project")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
