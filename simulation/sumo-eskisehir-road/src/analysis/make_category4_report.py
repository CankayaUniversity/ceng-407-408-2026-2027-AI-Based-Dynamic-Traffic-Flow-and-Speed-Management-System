"""Category 4 (ramps, weaving, lane drop) — results paper with every figure interpreted.
    python3 src/analysis/make_category4_report.py      -> Category4_ramps_results_paper.pdf (project root)
Needs reportlab. Values come from figures/category4/summary.csv and paired.csv."""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_style import (A4, BOX, FIG, H0, H1, H2, ROOT, SMALL, P, PageBreak, SimpleDocTemplate, Spacer, bullets, cm,  # noqa: E402
                          colors, figure, table)

OUT = ROOT / "Category4_ramps_results_paper.pdf"
F4 = FIG / "category4"
S, D = defaultdict(dict), {}
for r in csv.DictReader(open(F4 / "summary.csv")):
    S[r["scenario"]][r["measure"]] = float(r["mean"])
for r in csv.DictReader(open(F4 / "paired.csv")):
    D[r["from"], r["to"], r["measure"]] = r


def n(v, d=0):
    return f"{v:,.{d}f}"


def g(sc, k, d=0):
    return n(S[sc][k], d)


def jam(sc):
    return n(S[sc]["mean_jam_km_east"] + S[sc]["mean_jam_km_west"], 1)


def diff(a, b, k="mean_delay_s"):
    r = D[a, b, k]
    lo, hi = float(r["low"]), float(r["high"])
    sure = lo > 0 or hi < 0
    return f"{float(r['diff']):+.0f} [{lo:.0f}; {hi:.0f}]".replace("-", "−") + ("" if sure else " not certain")


def pct(a, b, k):
    r = D[a, b, k]
    sure = float(r["low"]) > 0 or float(r["high"]) < 0
    t = f"{float(r['percent']):+.0f}%".replace("-", "−")
    return (f"<b>{t}</b>" if sure else t + " (not certain)")


CORRECTION = ("<b>Correction (26 December 2026):</b> the delay in this paper is SUMO's timeLoss, which counts from the limit shown at that moment. For the runs "
              "<b>with speed control</b> it hides the slowdown caused by the lowered limits. Measured against the legal limit the control saves no time in Category 4 and "
              "costs time in 4.2, 4.3 and 4.6 (Category 5 paper, section 5). Runs without control, collisions and near misses are not affected.")
TW = {"4.1": "4.1_none", "4.2": "4.2_none", "4.3": "4.3_open", "4.4": "4.4_none", "4.5": "4.5_open", "4.6": "4.6_none"}
WHAT = {"4.1": "few vehicles from the ramp, calm", "4.2": "busy ramp, peak, mixed", "4.3": "exit ramp blocked",
        "4.4": "entry and exit within 100 m (weaving), aggressive", "4.5": "three lanes to two", "4.6": "sudden surge from the ramp"}
rows = [["Code", "Case", "Delay (s/vehicle)<br/>twin → scenario", "Difference [95%]", "Congested road (km)<br/>twin → scenario", "Near misses*<br/>twin → scenario",
         "Moving collisions<br/>twin → scenario"]]
for c, t in TW.items():
    rows.append([f"<b>{c}</b>", WHAT[c], f"{g(t, 'mean_delay_s')} → <b>{g(c, 'mean_delay_s')}</b>", diff(t, c), f"{jam(t)} → {jam(c)}",
                 f"{g(t, 'near_misses')} → {g(c, 'near_misses')}", f"{g(t, 'collisions_moving')} → {g(c, 'collisions_moving')}"])
rows.append(["4.4_mixed", "weaving, mixed drivers", f"<b>{g('4.4_mixed', 'mean_delay_s')}</b>", "", jam("4.4_mixed"), g("4.4_mixed", "near_misses"),
             g("4.4_mixed", "collisions_moving")])

st = [
    P("Ankara Eskişehir Road Digital Twin", H0),
    P("<b>Category 4: Ramps, weaving and lane drop</b><br/>Results paper, interpretation of the figures and limitations · SUMO 1.28 · "
      "238 runs · 21 December 2026, correction note 26 December 2026"),
    Spacer(1, 6), P("What did we ask in this category?", H1),
    P("On the road with real junctions from Category 3 we studied <b>one place at a time</b>: one entry ramp per direction (Bilkent km 4.8 eastbound, "
      "ODTÜ km 2.7 westbound), a blocked exit ramp, entry and exit within 100 m (weaving) and a drop from three lanes to two. The other side roads are empty "
      "or quiet, so the effect belongs to the place under study. New: <b>motorcycles filter between the vehicles in a queue.</b>"),
    Spacer(1, 4),
    P("<b>Short result:</b> Losing a lane strains the road most: the delay rises from 85 to 245 seconds. Vehicles on a busy ramp do not wait, the main road "
      "pays (52 → 117 s). Congestion is not always at its cause: westbound the ramp joins at km 2.7 and the road jams at km 5.5. In SUMO's measure segment "
      "speed control lowers the delay at the ramps by 10–22%, but see the correction below; at the lane drop it raises the collisions by 34%.", BOX),
    P(CORRECTION, BOX),
    P("Main findings", H1),
] + bullets([
    "<b>Losing a lane costs most (4.5):</b> the congested road grows from 0.6 to 2.5 km, the eastbound queue reaches the start of the map (Ümitköy).",
    "<b>Busy ramp (4.2):</b> with 1,500 vehicles per hour from the ramp, those on the ramp enter within 0–2 s; the delay of everybody more than doubles and "
    "near misses triple.",
    "<b>Cause and congestion can be in different places:</b> westbound the two lanes of the collector road rejoin at km 5.35 and 5 lanes become 3. The extra "
    "vehicles from the ramp pass the merge but get stuck there.",
    "<b>One ramp + main road flow up to ~5,700 vehicles per hour in total</b> (delay ≤ 35 s); above 6,000 the delay rises fast.",
    "<b>Weaving depends on the drivers:</b> with aggressive drivers it costs 3.5 s; with mixed drivers (calm ones wait for a larger gap) 138 s of waiting on the "
    "ODTÜ cloverleaf ramp and 5 times the near misses. This does not mean \"aggressive driving is good\": in a short weaving area accepting small gaps keeps the flow going.",
    "<b>Motorcycles filter:</b> 16–19 km/h in the queue, cars 13–16 km/h.",
    "SUMO removed no vehicle from the road in any of the 238 runs.",
])
st += [PageBreak(), P("1. Scenarios", H1),
       table([["Code", "What is studied", "Main road", "Drivers", "Twin"],
              ["4.1", "240 vehicles per hour from the entry ramp", "light", "calm", "no ramp traffic"],
              ["4.2", "1,500 vehicles per hour from the entry ramp", "heavy", "mixed", "no ramp traffic"],
              ["4.3", "ODTÜ (eastbound) and Bilkent (westbound) exits at 5 km/h in min 25–45; exit share ×2", "heavy", "mixed", "exit open"],
              ["4.4", "weaving: Bilkent cloverleaf (eastbound, 107 m) and ODTÜ cloverleaf (westbound, 92 m); entry 900 / 1,400 veh/h, exit share ×3", "medium to heavy",
               "aggressive", "no entry or exit"],
              ["4.5", "three lanes to two: eastbound km 2.5–3.0, westbound km 5.0–5.35 (assumption, e.g. road works)", "heavy", "mixed", "three lanes"],
              ["4.6", "ramp 400 vehicles per hour; +1,100 vehicles in min 25–35", "medium to heavy", "mixed", "no surge"]],
             [1.0, 7.8, 2.1, 2.0, 2.7], align_left_cols=(1,)),
       Spacer(1, 4), P("Extra runs: <b>_vsl</b> segment speed control, <b>4.6_pred</b> predictive control, <b>4.4_mixed</b> mixed drivers. "
                       "Volume sweep: main road 3,600–5,400 × ramp 600–1,500 veh/h, 45 min, 3 seeds. The ramp has at most 1,500 veh/h, because on the map a single lane of the road "
                       "behind it feeds the ramp and that lane cannot carry more than ~1,700 vehicles per hour.", SMALL),
       P("2. Results table (mean of 10 seeds)", H1), table(rows, [1.8, 3.4, 2.4, 2.6, 2.2, 2.2, 2.2], align_left_cols=(1,)),
       P("Difference = scenario − twin for the same seeds, 95% confidence interval in brackets. Congested road = hourly mean of the road below 30 km/h, both directions. "
         "*Near miss = less than 1.5 s to a collision; measured on 10% of the vehicles. Even the twin of 4.2 has 52 s of delay: in heavy traffic the road slows down without the ramp too, "
         "at Ümitköy (km 0.6) and at its end (km 8.4, two lanes).", SMALL), Spacer(1, 4)]
st += figure("Figure 1 — What does a ramp, a weaving section or a lane cost?", F4 / "1_impact.png", [
    "<b>How to read:</b> grey twin, blue scenario; bar = mean, dot = one seed.",
    "No difference in 4.1: a ramp with few vehicles does not affect the road. 4.5 and 4.2 are the worst in all measures.",
    "In 4.3 the difference in delay is not certain (the interval contains zero), but congested road and collisions certainly rise.",
], max_h=10 * cm)
st += [PageBreak(), P("3. How did the traffic develop?", H1)]
st += figure("Figure 2 — How does congestion spread along the road?", F4 / "2_time_space.png", [
    "<b>How to read:</b> time horizontally, road vertically; dark red is standing traffic. A red wedge that slopes down to the right is a queue growing backwards.",
    "<b>4.5 eastbound:</b> the queue that grows back from the lane drop at km 2.5 reaches the start of the map in minute 30.",
    "<b>4.2 and 4.3 westbound:</b> the dark band is at km 5.5; the ramp and the exit are kilometres before it.",
], max_h=19.5 * cm)
st += [PageBreak()]
st += figure("Figure 3 — Where on the road is the speed lost?", F4 / "3_speed_profile.png", [
    "The orange band is the place under study. Grey twin, blue scenario; line = mean of 10 seeds, band = lowest to highest seed.",
    "In 4.2 westbound the blue line collapses not at the ramp (km 2.7) but at km 5.5. In 4.3 eastbound the speed is low from the ODTÜ exit (km 6.2) back to Bilkent.",
    "In 4.5 westbound the lane drop is at km 5.0; the bottleneck that is at km 5.5 in the twin now moves to the front of the lane drop.",
], max_h=18 * cm)
st += [PageBreak()]
st += figure("Figure 5 — How long does the effect of an event last?", F4 / "5_over_time.png", [
    "<b>4.3 eastbound:</b> the exit opens in minute 45, but the congested road does not shrink; it stays twice that of the twin until the end of the hour.",
    "<b>4.3 westbound:</b> blocking the Bilkent exit makes almost no difference, because the road is already congested at km 5.5.",
    "<b>4.6:</b> the effect of the 10-minute surge lasts ~15 more minutes eastbound; westbound the queue is still there when the hour ends.",
], max_h=9 * cm)
st += figure("Figure 4 — How many vehicles can one ramp add?", F4 / "4_ramp_limit.png", [
    "Main road 4,800 + ramp 900 = 5,700 veh/h: delay 35 s; 4,800 + 1,200 = 6,000: 48 s; 4,800 + 1,500: 67 s.",
    "At 5,400 the delay is 72 s even with a small ramp: the main road's own bottlenecks come into play.",
    "Near misses rise earlier than the delay (117 already at 4,800 + 600): safety gets worse before the road jams.",
], max_h=5.6 * cm)
st += [PageBreak()]
st += figure("Figure 7 — Weaving: entering and leaving vehicles cross within 100 m", F4 / "7_weaving.png", [
    "Grey: no entry or exit (drivers still aggressive). Blue: weaving, aggressive. Orange: weaving, mixed drivers.",
    "With mixed drivers the side road pays: on the ODTÜ cloverleaf ramp 91% of the arriving vehicles can enter within the hour and wait 138 s on average (mean of all side roads 84 s; 7 s on this ramp with aggressive drivers). Missed exits rise from 7 to 22.",
    "The seeds differ a lot (delay 36–103 s): the short weaving area is right at its limit.",
], max_h=5.8 * cm)
st += figure("Figure 8 — Motorcycles filter in the queue", F4 / "8_motorcycles.png", [
    "Motorcycles and couriers use a 1 m strip beside the left lane; while the lanes next to it are below 40 km/h they may ride 15 km/h faster than them "
    "(both numbers are assumptions). Cars cannot enter this strip.",
    "In the queue motorcycles ride at 16–19, cars at 13–16 km/h. The difference is 3–4 km/h, because motorcycles slow down too when the strip is full.",
], max_h=6.2 * cm)
st += [PageBreak(), P("4. Solution: does segment speed control work at the ramps?", H1), P("Delay here is SUMO's timeLoss; see the correction on page 1.", SMALL)]
st += figure("Figure 6 — The same traffic with and without control", F4 / "6_solutions.png", [], max_h=8.2 * cm)
st += [table([["Same seeds, with − without control", "Delay, SUMO timeLoss (s) [95%]", "Delay %", "Moving collisions", "Near misses"]] +
             [[l, diff(a, b), pct(a, b, "mean_delay_s"), pct(a, b, "collisions_moving"), pct(a, b, "near_misses")]
              for l, a, b in (("4.2 busy ramp", "4.2", "4.2_vsl"), ("4.3 blocked exit", "4.3", "4.3_vsl"), ("4.4 weaving", "4.4", "4.4_vsl"),
                              ("4.5 three lanes to two", "4.5", "4.5_vsl"), ("4.6 sudden surge", "4.6", "4.6_vsl"),
                              ("4.6 predictive (against no control)", "4.6", "4.6_pred"), ("4.6 predictive (against the simple rule)", "4.6_vsl", "4.6_pred"))],
             [5.2, 3.4, 2.4, 3.0, 2.6], align_left_cols=(0,)), Spacer(1, 6)]
st += figure("Figure 6b — How certain are the effects?", F4 / "6b_certainty.png", [
    "Blue: the 95% interval does not cross zero. Grey: may be chance.",
], max_h=5.4 * cm)
st += [PageBreak()]
st += figure("Figure 6c — What does the control change on the road?", F4 / "6c_solutions_time_space.png", [
    "With control there is a light orange slow area in front of the queue: vehicles arrive at the queue already slowing down. The dark red area shrinks a little but does not disappear.",
], max_h=12 * cm)
st += [P("<b>Interpretation:</b> In SUMO's measure the simple rule brings a small gain in delay at the ramps; against the legal limit this gain disappears. At the lane drop safety gets worse: "
         "with control more drivers force their lane change (254 → 297 per run); the reason has not been studied separately yet. "
         "The predictive rule looks at the ramp flow, but the westbound congestion starts 2.8 km further on; so it slows down the wrong segments "
         "(eastbound speed 74 → 63 km/h, no gain). The MARL agents of the next stage must see neighbouring segments together and be rewarded not only for delay "
         "but also for safety.", BOX)]
st += [PageBreak(), P("5. Example run: 4.5, seed 1", H1)]
st += figure("Overview", FIG / "4.5" / "uncontrolled_s1" / "1_overview.png", [
    "Speed map on top, the four longest side-road queues below. Eastbound the red area grows backwards from km 2.5.",
], max_h=8.5 * cm)
st += [PageBreak()]
st += figure("Where do drivers change lanes, where is it dangerous?", FIG / "4.5" / "uncontrolled_s1" / "7_lane_changes_and_safety.png", [
    "Every column is 500 m of the main road. Near misses and collisions gather at the junctions with many lane changes and in front of the lane drop.",
    "There are eight figures for the seed 1 run of every scenario: figures/&lt;scenario&gt;/&lt;control&gt;_s1/.",
], max_h=10 * cm)
st += [P("6. Limitations", H1)] + bullets([
    "<b>No ramp count.</b> Ramp and weaving volumes and exit shares are assumptions (as in Category 3).",
    "<b>The lane drop is invented:</b> in reality both places have three lanes; road works would look like this.",
    "<b>Weaving was tested with aggressive drivers</b> (as in the scenario plan); the run with mixed drivers shows that the result depends on it.",
    "<b>Filtering is simplified:</b> one strip, one speed rule; no filtering between the right lanes. 40 and +15 km/h are assumptions.",
    "<b>Category 3 has no filtering,</b> so the numbers of Categories 3 and 4 should not be compared directly; every scenario is compared with its own twin.",
    "<b>The ramp has at most 1,500 veh/h</b> (a single feeding lane on the map).",
    "<b>The queue reaches the start of the map</b> (4.5); its delay is a lower bound.",
    "<b>Collisions</b> are contact records of SUMO; for comparison. Only rule-based control was tried and all drivers follow the limit.",
])
st += [P("7. Dataset", H1)] + bullets([
    "<b>dataset_category4.csv.gz:</b> 616,680 rows, 238 runs; one row is one minute of one segment, same columns as Category 3. Split by seed "
    "(1–7 training, 8 validation, 9–10 test).",
    "Only 3.9% of the rows are congested 5 minutes later (17% in Category 3): the model will need a weighted loss or sampling.",
    "Baseline (test seeds): assuming nothing changes, the error of the speed 5 minutes ahead is 3.28 km/h. The model must beat this.",
])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Road Digital Twin — Category 4: Ramps, weaving, lane drop")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title="Eskişehir Road — Category 4 results paper", author="SUMO Eskişehir Road project")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
