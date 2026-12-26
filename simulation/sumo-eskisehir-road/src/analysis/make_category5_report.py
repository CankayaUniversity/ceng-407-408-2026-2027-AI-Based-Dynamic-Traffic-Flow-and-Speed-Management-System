"""Category 5 (demand that changes over time) — results paper with every figure interpreted.
    python3 src/analysis/make_category5_report.py      -> Category5_changing_demand_results_paper.pdf (project root)
Needs reportlab. Values come from figures/category5/*.csv."""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_style import (A4, BOX, FIG, H0, H1, ROOT, SMALL, P, PageBreak, SimpleDocTemplate, Spacer, bullets, cm,  # noqa: E402
                          colors, figure, table)

OUT = ROOT / "Category5_changing_demand_results_paper.pdf"
F5 = FIG / "category5"


def read(name):
    with open(F5 / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


S, D = defaultdict(dict), {}
for r in read("summary.csv"):
    S[r["scenario"]][r["measure"]] = float(r["mean"])
for r in read("paired.csv"):
    D[r["from"], r["to"], r["measure"]] = r
OLD = {(r["with_control"], r["definition"]): r for r in read("delay_definition_check.csv")}
WHY = {r[""]: r for r in read("why.csv")}


def n(v, d=0):
    return f"{v:,.{d}f}"


def g(sc, k, d=0):
    return n(S[sc][k], d)


def jam(sc):
    return n(S[sc]["mean_jam_km_east"] + S[sc]["mean_jam_km_west"], 1)


def diff(a, b, k="mean_delay_s"):
    r = D[a, b, k]
    lo, hi = float(r["low"]), float(r["high"])
    return f"{float(r['diff']):+.0f} [{lo:.0f}; {hi:.0f}]".replace("-", "−") + ("" if lo > 0 or hi < 0 else " not certain")


def pct(a, b, k):
    r = D[a, b, k]
    t = f"{float(r['percent']):+.0f}%".replace("-", "−")
    return f"<b>{t}</b>" if float(r["low"]) > 0 or float(r["high"]) < 0 else t + " (not certain)"


def brakes(sc):
    return f"{100 * (S[sc]['emergency_braking'] / S[sc[:3]]['emergency_braking'] - 1):+.0f}%".replace("-", "−")


TW = {"5.1": "5.1_even", "5.2": "5.2_even", "5.3": "5.3_even", "5.4": "5.4_steady", "5.5": "5.5_even"}
WHAT = {"5.1": "morning, traffic rises", "5.2": "evening, traffic falls", "5.3": "vehicles in platoons",
        "5.4": "10 min interruption, then return", "5.5": "one direction full, the other empty"}
rows = [["Code", "Case", "Delay (s/vehicle)<br/>twin → scenario", "Difference [95%]", "Congested road (km)<br/>twin → scenario", "Near misses*<br/>twin → scenario",
         "Moving collisions<br/>twin → scenario"]]
for c, t in TW.items():
    rows.append([f"<b>{c}</b>", WHAT[c], f"{g(t, 'mean_delay_s')} → <b>{g(c, 'mean_delay_s')}</b>", diff(t, c), f"{jam(t)} → {jam(c)}",
                 f"{g(t, 'near_misses')} → {g(c, 'near_misses')}", f"{g(t, 'collisions_moving')} → {g(c, 'collisions_moving')}"])

st = [
    P("Ankara Eskişehir Road Digital Twin", H0),
    P("<b>Category 5: Traffic that changes over time</b><br/>Results paper, interpretation of the figures and limitations · SUMO 1.28 · "
      "236 runs · 26 December 2026"),
    Spacer(1, 6), P("What did we ask in this category?", H1),
    P("In the earlier categories the traffic entering the road was mostly constant. Here we studied <b>how traffic changes over time</b>: the morning rise, the "
      "evening fall, vehicles arriving in platoons, a mass return after a short interruption, and a road that is full in one direction and empty in the other. We also "
      "checked whether the speed control responds to these changes in time, without lasting too long, and stably. The runs use the <b>new map</b>: "
      "Ümitköy – Konya Yolu, seven junctions, four lanes per direction."),
    Spacer(1, 4),
    P(f"<b>Short result:</b> When the same number of vehicles is spread unevenly over time or directions, the delay rises clearly: morning {g('5.1_even', 'mean_delay_s')} → "
      f"{g('5.1', 'mean_delay_s')} s, evening {g('5.2_even', 'mean_delay_s')} → {g('5.2', 'mean_delay_s')} s, one-sided load "
      f"{g('5.5_even', 'mean_delay_s')} → {g('5.5', 'mean_delay_s')} s. <b>Today's rule-based speed control was no solution on this road:</b> it raised the delay in all "
      f"five scenarios, by {n(float(D['5.1', '5.1_vsl', 'mean_delay_s']['percent']))}% to "
      f"{n(float(D['5.3', '5.3_pred', 'mean_delay_s']['percent']))}%. The rule takes the short slowdown at the junctions for congestion and "
      "slows down the open road before it as well.", BOX),
    P("Main findings", H1),
] + bullets([
    "<b>The total number of vehicles is not enough.</b> In the twins of 5.1, 5.2 and 5.5 the same number of vehicles is spread evenly and the road hardly "
    "jams at all. The difference comes from concentrating the traffic in a few minutes or in one direction.",
    "<b>Congestion starts at the merges.</b> The speed drops where vehicles from the junctions enter the main road; most clearly at Söğütözü eastbound.",
    "<b>Platoons dissolve on the road (5.3).</b> The fluctuation of vehicles arriving one dense minute, one sparse minute falls within the first 4 km from about "
    f"35% to 17% of the mean. The cost is small: {diff('5.3_even', '5.3')} s.",
    f"<b>The interruption has a limited cost (5.4):</b> {diff('5.4_steady', '5.4')} s. When the vehicles return together, the congested road doubles for a while.",
    "<b>The directions are independent (5.5).</b> The control never lowered a limit in the empty direction. This is the wanted behaviour.",
    f"<b>The control smooths the driving but makes trips longer.</b> In the scenarios with mixed drivers hard braking changed by {brakes('5.3_vsl')} to "
    f"{brakes('5.5_vsl')} with the simple rule. Near misses did not fall in any scenario.",
    "<b>Correction of the measure:</b> the delay is now computed against the legal limit (82 km/h). This also changes the control results of Categories 3 and 4 "
    "(section 5).",
    "SUMO removed no vehicle from the road in any of the 236 runs; the 100 controlled runs contain no violation of the safety rules.",
])
st += [PageBreak(), P("1. Road and scenarios", H1)]
st += figure("Figure 0 — The new map", F5 / "0_road.png", [
    "Eastbound 10.3 km, westbound 10.3 km; four lanes per direction, limit 82 km/h. 200 m acceleration lanes at the merges, a junction with four signals at Söğütözü.",
], max_h=5 * cm)
st += [table([["Code", "What is studied", "Traffic entering the road (veh/h, per direction)", "Drivers", "Twin"],
              ["5.1", "morning rise: early reaction", "2,100 → 5,900 in 60 minutes", "mixed", "spread evenly"],
              ["5.2", "evening fall: do limits last too long?", "5,900 → 2,100 in 60 minutes", "mixed", "spread evenly"],
              ["5.3", "arrival in platoons: stop-and-go", "mean 5,000; 1 min dense, 1 min sparse", "mixed", "even spacing"],
              ["5.4", "interruption and return: stability of the control", "4,000; 5% of it in min 35–45; 5,900 in the next 20 min", "calm", "no interruption"],
              ["5.5", "unequal directions: control per direction", "eastbound 5,900, westbound 2,100", "mixed", "both directions equal"]],
             [1.2, 5.3, 5.8, 1.6, 2.5], align_left_cols=(1, 2)),
       Spacer(1, 4),
       P("Every scenario was run in three ways: without control, with the simple rule (<b>_vsl</b>) and with the predictive rule that also looks at the ramp traffic (<b>_pred</b>). "
         "Each of them and the twin with 10 seeds: 20 × 10 = 200 runs. Extra sweep: 4 peak volumes × 3 rise times × 3 seeds = 36 runs. With the vehicles that "
         "enter from the side roads the flow grows to about 1.3 times towards the end of the road.", SMALL)]
st += figure("Figure 1 — Traffic of the five scenarios", F5 / "1_demand.png", [
    "Grey is the twin, colour the scenario. The twin has the same number of vehicles without the change under study. The shaded first 15 minutes are the warm-up and are not measured.",
], max_h=5.4 * cm)
st += [PageBreak(), P("2. Results table (without control, mean of 10 seeds)", H1), table(rows, [1.1, 3.7, 2.5, 2.8, 2.3, 2.4, 2.2], align_left_cols=(1,)),
       P("Difference = scenario − twin for the same seeds, 95% confidence interval in brackets. Delay = trip time − the time the trip would take at the legal "
         "limit. Congested road = mean length of road below 30 km/h, both directions. *Near miss = less than 1.5 s to a collision; measured on 10% of the "
         "vehicles. Do not compare 5.1 with 5.2: 5.2 is at its peak during the warm-up too, so its peak is 15 minutes longer.", SMALL), Spacer(1, 4)]
st += figure("Figure 2 — What does changing traffic cost?", F5 / "2_impact.png", [
    "<b>How to read:</b> grey twin, blue scenario; bar = mean, dot = one seed.",
    "In 5.1, 5.2 and 5.5 the delays of twin and scenario do not overlap: even the best scenario run is slower than the worst twin.",
    "In 5.3 and 5.4 only the difference in delay is certain; near misses and collisions do not differ.",
], max_h=11 * cm)
st += [PageBreak(), P("3. How did the traffic develop?", H1)]
st += figure("Figure 3 — Where and when does the road jam?", F5 / "3_time_space.png", [
    "<b>How to read:</b> time horizontally, road vertically; dark red is slow traffic. Dashed lines are the junctions.",
    "The slowdowns are short bands at the merges just after the junctions. There is no single queue that grows for kilometres.",
    "<b>5.4:</b> the interruption is visible as a light band that travels along the road; after it all merges turn dark together.",
], max_h=19 * cm)
st += [PageBreak()]
st += figure("Figure 4 — When does congestion start and how long does it last?", F5 / "4_over_time.png", [
    "Dotted line: entering traffic (right axis); grey no control, blue simple rule, orange predictive rule, green twin.",
    "<b>5.2:</b> the entering traffic starts to fall in minute 35; the congested road reaches zero at about minute 70 without control and at minute 80 with control.",
], max_h=19 * cm)
st += [PageBreak()]
st += figure("Figure 8 — What happens to platoons on the road?", F5 / "8_platoons.png", [
    "Left: flow at three points; right: the fluctuation along the road. After km 4 traffic with and without platoons looks almost the same.",
], max_h=9 * cm)
st += figure("Figure 9 — How high and how fast may the morning traffic rise?", F5 / "9_sweep.png", [
    "The peak volume decides: at 5,100 the delay is about 30 s, at 6,300 it is 87–118 s.",
    "A slow rise gives more delay, because the road carries heavy traffic for longer before the peak. The near-miss column is per hour; with a fast rise "
    "the run is shorter and the peak has a larger share.",
], max_h=5.5 * cm)
st += [PageBreak(), P("4. Does the speed control work?", H1)]
st += figure("Figure 6 — The same traffic with and without control", F5 / "6_solutions.png", [], max_h=9.5 * cm)
st += [table([["With − without control, same seeds", "Delay (s) [95%]", "Delay", "Near misses", "Moving collisions", "Hard braking**"]] +
             [[f"{b} {WHAT[b]}, {l}", diff(b, b + s), pct(b, b + s, "mean_delay_s"), pct(b, b + s, "near_misses"), pct(b, b + s, "collisions_moving"),
               brakes(b + s)] for b in TW for s, l in (("_vsl", "simple"), ("_pred", "predictive"))],
             [5.3, 2.8, 1.6, 2.4, 2.8, 1.9], align_left_cols=(0,)),
       P("**Change in hard braking is a ratio of means; no confidence interval was computed. In 5.4 the number is very small (~12 per run).", SMALL), Spacer(1, 4)]
st += [PageBreak()]
st += figure("Figure 6e — Why does the control lose time?", F5 / "6e_why.png", [
    "On the grey line the speed drops only at the merges and is 70–80 km/h in between. The rule shows 60 on the previous kilometre when the speed ahead falls below 55.",
    f"Because the merges follow each other, the whole road goes down to 60: at the peak the mean speed falls from {n(float(WHY['no control']['mean_speed_kmh']))} to "
    f"{n(float(WHY['segment speed control']['mean_speed_kmh']))} km/h.",
    f"The number of vehicles leaving the road does not rise but falls: {n(float(WHY['no control']['outflow_veh_h']))} → "
    f"{n(float(WHY['segment speed control']['outflow_veh_h']))} per hour. If slowing down made the merge flow faster, this number would rise.",
], max_h=6.5 * cm)
st += figure("Figure 6d — Where is the time lost?", F5 / "6d_lost_time.png", [
    "Dark grey: time lost in the queue; coloured: time lost while moving, but slowly. Most of the loss added by the control is in the coloured part.",
], max_h=5.6 * cm)
st += figure("Figure 6b — How certain are the effects?", F5 / "6b_certainty.png", [
    "Blue: the 95% interval does not cross zero. The only certain improvement is that the predictive rule reduces moving collisions in 5.5; near misses rose in the same runs.",
], max_h=5.6 * cm)
st += [PageBreak()]
st += figure("Figure 5 — Where and when does the control lower the limit?", F5 / "5_limits.png", [
    "<b>5.1:</b> both rules lower the first limit at about minute 64, roughly half an hour before clear congestion. The reaction is early, but it does not prevent the congestion. "
    "The predictive rule did not act earlier than the simple one.",
    "<b>5.5:</b> in the full direction the limits stay low for the whole hour, in the empty direction they never fall.",
], max_h=11.5 * cm)
st += figure("Figure 7 — Does the control work only as long as needed, and is it stable?", F5 / "7_timing.png", [
    f"<b>5.2:</b> {n(100 * S['5.2_vsl']['needless_limit_segmin'] / S['5.2_vsl']['reduced_limit_segmin'])}% of the lowered limits were shown while the road was free: "
    f"{g('5.2_vsl', 'needless_limit_segmin')} segment-minutes per run. The last limit is lifted at minute 88 on average.",
    f"<b>5.4:</b> {g('5.4_vsl', 'limit_changes')} limit changes per run; {g('5.4_vsl', 'limit_reversals')} of them are reversed within 5 minutes. "
    "The control is not stable enough.",
], max_h=6.5 * cm)
st += [P("<b>Interpretation:</b> This result judges the two rules we tried, not the idea of speed control. The rule reacts to the usual slowdown at every merge and does not consider "
         "what comes after the merge. The next controller (the planned MARL) must tell a short slowdown from congestion, see neighbouring segments together and be rewarded "
         "with the total trip time. The bar it has to beat is not the simple rule but <b>the road without control</b>.", BOX)]


def old(c, k):
    r = OLD[c, k]
    a, b = float(r["delay_without_s"]), float(r["delay_with_s"])
    sure = float(r["low"]) > 0 or float(r["high"]) < 0
    return f"{n(a)} → {n(b)}" + ("" if sure else " (not certain)")


st += [PageBreak(), P("5. Correction of the measure: control results of Categories 3 and 4", H1),
       P("SUMO's delay measure (timeLoss) counts from <b>the limit shown on the sign at that moment</b>. When the control lowers the limit from 82 to 60, driving at 60 does "
         "not count as delay; the slowdown caused by the control itself is invisible. The papers of Categories 3 and 4 used this measure. We recomputed the same recorded trips "
         "against the legal limit:"), Spacer(1, 4),
       table([["Scenario", "Measure in the papers (s)", "Against the legal limit (s)"]] +
             [[l, old(c, "sumo_time_loss"), old(c, "against_legal_limit")] for c, l in (
                 ("3.3_vsl", "3.3 busy side roads"), ("3.5_open_vsl", "3.5 (open exits)"), ("4.2_vsl", "4.2 busy ramp"), ("4.3_vsl", "4.3 blocked exit"),
                 ("4.5_vsl", "4.5 three lanes to two"), ("4.6_vsl", "4.6 sudden surge"), ("4.6_pred", "4.6 predictive"))],
             [5.5, 5.0, 5.0], align_left_cols=(0,)), Spacer(1, 4),
       P("So the result \"the control reduces the delay by 4–22%\" does not hold for the trip time: none shows a certain gain, and five show a certain loss. Collisions and "
         "near misses are not affected by this correction. The papers of Categories 3 and 4 keep their original numbers and carry a correction note. 4.4 is not in the table because "
         "the control hardly acted there."),
       P("6. Example run: 5.5, seed 1", H1)]
st += figure("Overview", FIG / "5.5" / "uncontrolled_s1" / "1_overview.png", [
    "The same figure exists for the seed 1 run of every scenario: figures/&lt;scenario&gt;/&lt;control&gt;_s1/1_overview.png. The movement of the vehicles can be watched second by "
    "second in the Simulation Replay section of the website.",
], max_h=9 * cm)
st += [PageBreak(), P("7. Limitations", H1)] + bullets([
    "<b>No real hourly count.</b> The rise and fall curves, side-road volumes and exit shares are assumptions.",
    "<b>The new map is simplified:</b> four lanes everywhere. The position of the Türkan Saylan junction, the acceleration lanes and the signal times are partly assumptions.",
    "<b>Not directly comparable with Categories 1–4:</b> the map and the definition of delay changed. Every scenario is compared with its own twin.",
    "<b>The scenario plan asks for four control approaches,</b> three are here: no control, simple rule, predictive rule. GNN forecast and MARL do not exist yet.",
    "<b>All drivers follow the limit</b> by assumption.",
    "<b>5.4 was run at medium volume,</b> because with calm drivers the road jammed at a higher volume even without the interruption.",
    "<b>Congestion is still there when 5.1 and 5.5 end;</b> a longer peak would give more delay.",
    "<b>Collisions</b> are contact records of SUMO; for comparison, not absolute numbers.",
])
st += [P("8. Dataset", H1)] + bullets([
    "<b>dataset_category5.csv.gz:</b> 876,960 rows, 236 runs; one row is one minute of one segment, same columns as Categories 3 and 4. Split by seed "
    "(1–7 training, 8 validation, 9–10 test).",
    "2.8% of the rows are congested 5 minutes later: the model will need a weighted loss or sampling.",
    "Baseline (test seeds): assuming \"nothing changes\", the error of the speed 5 minutes ahead is 3.72 km/h. The forecast model must beat this.",
    "Vehicle positions were recorded once per second in all runs (fcd_1s.xml.gz).",
])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Road Digital Twin — Category 5: Traffic that changes over time")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title="Eskişehir Road — Category 5 results paper", author="SUMO Eskişehir Road project")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
