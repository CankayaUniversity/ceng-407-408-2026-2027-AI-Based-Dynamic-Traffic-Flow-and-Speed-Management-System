"""Category 2 (accidents) results summary as a PDF: tables from figures/category2/summary.csv and the
Category 2 figures, each with a short "what happened" explanation.

    python3 src/analysis/make_category2_report.py            -> Category2_results_summary.pdf (project root)

Needs reportlab (pip install reportlab). Fonts: DejaVu from matplotlib (Turkish characters).
"""
import csv
import os
from collections import defaultdict
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "figures"
OUT = ROOT / "Category2_results_summary.pdf"

ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(ttf / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(ttf / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB")

BASE = ParagraphStyle("base", fontName="DV", fontSize=9.5, leading=13.2, spaceAfter=5)
SMALL = ParagraphStyle("small", parent=BASE, fontSize=8, leading=10.5, textColor=colors.HexColor("#444444"))
H1 = ParagraphStyle("h1", parent=BASE, fontName="DVB", fontSize=17, leading=21, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=BASE, fontName="DVB", fontSize=12.5, leading=16, spaceBefore=8, spaceAfter=5,
                    textColor=colors.HexColor("#1f3b63"))
BUL = ParagraphStyle("bul", parent=BASE, leftIndent=12, bulletIndent=2, spaceAfter=3)
CELL = ParagraphStyle("cell", parent=BASE, fontSize=7.6, leading=9.4, spaceAfter=0)
CELLC = ParagraphStyle("cellc", parent=CELL, alignment=TA_CENTER)
CELLH = ParagraphStyle("cellh", parent=CELLC, fontName="DVB", fontSize=6.9, leading=8.6, textColor=colors.white)

W = A4[0] - 3.2 * cm


def P(t, s=BASE):
    return Paragraph(t, s)


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def fig(path, width=W, max_h=None):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(str(path)).getSize()
    h = width * ih / iw
    if max_h and h > max_h:
        width, h = max_h * iw / ih, max_h
    return Image(str(path), width=width, height=h)


# ---------------------------------------------------------------- data
S = defaultdict(dict)
for r in csv.DictReader(open(FIG / "category2" / "summary.csv")):
    try:
        m = float(r["mean"])
    except ValueError:
        m = None
    S[r["scenario"]][r["measure"]] = (m, int(r["n_not_recovered"] or 0), int(r["n_seeds"]))


def v(sc, key, fmt="{:.0f}", nr_mark=False):
    if key not in S[sc] or S[sc][key][0] is None or S[sc][key][0] != S[sc][key][0]:
        return "–"
    m, nr, n = S[sc][key]
    txt = fmt.format(m)
    if key == "acc_late_merge_share":
        txt = f"{m * 100:.0f}%"
    return txt


def dissip(sc):
    m, nr, n = S[sc].get("acc_queue_dissipation_min", (None, 0, 10))
    if m is None or m != m:
        return "not gone (10/10)"
    return f"{m:.0f}"


VARIANTS = [("2.1", "R M L"), ("2.2", "R M L"), ("2.3", "R M L"), ("2.4", "R M L"), ("2.5", "RM ML"), ("2.6", "RM ML")]
LANE = {"R": "right", "M": "middle", "L": "left", "RM": "right + middle", "ML": "middle + left"}


def opp_delay(sc):
    m = S[sc].get("extra_delay_opposite_vehh", (None,))[0]
    return "–" if m is None else ("≈ 0" if abs(m) < 3 else f"{m:.0f}")


def results_table():
    head = ["Run", "Blocked lane", "Max queue (km)", "Queue gone, min after clearing",
            "Extra delay, crash side (veh·h)", "Flow past crash before → during (veh/h)",
            "Opposite: speed drop (km/h) / queue (km)", "Extra delay, opposite (veh·h)",
            "Late<br/>merges", "Near<br/>misses", "Colli-<br/>sions, moving"]
    rows = [[P(h, CELLH) for h in head]]
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b63")),
             ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#bbbbbb")),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    shade = False
    for base, vs in VARIANTS:
        first = len(rows)
        for var in vs.split():
            sc = f"{base}_{var}"
            rows.append([P(f"<b>{base}</b>", CELLC), P(LANE[var], CELLC),
                         P(v(sc, "acc_max_queue_km", "{:.2f}"), CELLC), P(dissip(sc), CELLC),
                         P(v(sc, "extra_delay_crash_dir_vehh"), CELLC),
                         P(f"{v(sc, 'acc_flow_before_veh_h')} → {v(sc, 'acc_discharge_veh_h')}", CELLC),
                         P(f"{v(sc, 'acc_opposite_speed_drop_kmh', '{:.1f}')} / "
                           f"{v(sc, 'acc_opposite_max_queue_km', '{:.1f}')}", CELLC),
                         P(opp_delay(sc), CELLC),
                         P(v(sc, "acc_late_merge_share"), CELLC),
                         P(v(sc, "acc_near_ttc_events"), CELLC),
                         P(v(sc, "collisions_moving", "{:.1f}"), CELLC)])
        if shade:
            style.append(("BACKGROUND", (0, first), (-1, len(rows) - 1), colors.HexColor("#eef2f8")))
        shade = not shade
    cw = [1.05, 1.6, 1.45, 1.75, 1.6, 2.05, 2.0, 1.65, 1.6, 1.45, 1.65]
    k = W / (sum(cw) * cm)
    t = Table(rows, colWidths=[c * cm * k for c in cw], repeatRows=1)
    t.setStyle(TableStyle(style))
    return t


def scenario_table():
    data = [
        ["Run", "Traffic (veh/h per direction)", "Drivers", "Blocked", "Map", "Crash time"],
        ["2.1", "low (~1,800)", "calm", "one lane (R / M / L)", "original 10 km", "35 min"],
        ["2.2", "medium (~3,600)", "calm", "one lane (R / M / L)", "extended 30 km", "35 min"],
        ["2.3", "medium (~3,600)", "aggressive", "one lane (R / M / L)", "original 10 km", "35 min"],
        ["2.4", "high (~4,900–5,000)", "mixed", "one lane (R / M / L)", "extended 30 km", "35 min"],
        ["2.5", "high (~4,900–5,000)", "mixed", "two lanes (RM / ML)", "extended 30 km", "45 min"],
        ["2.6", "medium-high (~4,400)", "mixed", "two lanes (RM / ML), middle lane reopens after 20 min",
         "extended 30 km", "35 min"],
    ]
    rows = [[P(c, CELLH) for c in data[0]]] + [[P(c, CELLC) for c in r] for r in data[1:]]
    cw = [1.0, 3.2, 1.8, 4.6, 2.6, 1.8]
    k = W / (sum(cw) * cm)
    t = Table(rows, colWidths=[c * cm * k for c in cw])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b63")),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#bbbbbb")),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f8")]),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return t


def figure_block(title, path, explain, max_h=15.5 * cm):
    return [KeepTogether([P(title, H2), fig(path, max_h=max_h)]), Spacer(1, 4)] + bullets(explain)


# ---------------------------------------------------------------- story
story = [
    P("Eskişehir Road digital twin — Category 2: accidents", H1),
    P("Category 2 results summary · SUMO 1.28 · 21 scenarios × 10 random seeds = 210 runs · 14 December 2026",
      SMALL),
    Spacer(1, 8),
    P("What was simulated", H2),
    P("A crash blocks one or two lanes of the eastbound carriageway (Ümitköy → Söğütözü) <b>5.25 km after "
      "Ümitköy</b>. Every run has a twin: the same seed and the same traffic <b>without</b> the crash. "
      "Extra delay = crash run minus its twin, so it is the cost of the crash itself and not of normal congestion. "
      "Each scenario was repeated with 10 random seeds; the numbers below are the mean of the 10 seeds."),
    P("Drivers are not perfect: a share of every driver profile slows down to look at the crash "
      "(rubbernecking: calm 15%, normal 30%, aggressive 50%; drivers on the phone also film it), on both "
      "carriageways. Drivers notice the crash at different distances (calm ~300 m, normal ~150 m, aggressive ~40 m) "
      "and then try to leave the blocked lane. The vehicle mix contains cars, vans, taxis, shuttles, dolmuş, "
      "motorcycles, couriers, buses, articulated buses, trucks and semi-trailers."),
    P("To see how far the queue really reaches, the map was <b>extended 20 km west of Ümitköy</b> with the real road "
      "(OpenStreetMap, D200) and its real speed limits (82 km/h for 6.9 km before Ümitköy, 110 km/h beyond). "
      "On the original 10 km map the heavy-traffic queue hit the map edge. Light-traffic runs (2.1, 2.3) "
      "stay on the original map, because their queues are short."),
    scenario_table(),
    Spacer(1, 6),
    P("Key findings", H2),
] + bullets([
    "<b>Traffic volume decides everything.</b> With light traffic (2.1) a one-lane crash costs almost nothing: "
    "queue below 0.1 km and under 10 veh·h of extra delay. With medium traffic and calm drivers (2.2) the two open lanes "
    "can no longer carry the flow: about 4 km of queue and 400–700 veh·h. With heavy traffic (2.4) the queue "
    "reaches 7.1–7.6 km, about <b>2 km past Ümitköy</b>, costs 1,250–1,600 veh·h and needs 42–45 minutes after "
    "clearance to disappear.",
    "<b>Two lanes blocked for 45 minutes (2.5)</b> is the worst case: an 11 km queue reaching ~5.8 km past Ümitköy, "
    "~2,000 veh·h of extra delay, and the queue had still not dissolved when the simulation ended (all 10 seeds).",
    "<b>Opening one lane early helps (2.6).</b> With two lanes blocked but the middle lane reopened after 20 minutes, "
    "the queue stopped at 6.9 km and was gone about 31–32 minutes after clearance.",
    "<b>The middle lane is the worst lane to lose in dense traffic.</b> Drivers leave it to both sides, "
    "mostly at the last moment, and the flow past the crash is the lowest: 2.2 middle = 717 veh·h vs 411 for "
    "the right lane (+74%); 2.4 middle = 1,603 vs 1,250 (+28%). In light traffic it is the easiest lane to lose.",
    "<b>Aggressive drivers keep traffic moving but are much less safe.</b> 2.3 has the same traffic as 2.2 "
    "but aggressive drivers. They follow closely, so two lanes carry ~3,500 veh/h and almost no queue forms "
    "(0.15–0.35 km). But near misses are 4–10× higher (470–570 per run) and collisions while moving are 5–7 per run, "
    "compared with about 1.",
    "<b>Rubbernecking on the other carriageway is a real cost.</b> No lane is blocked there, yet speed drops "
    "3.5–7 km/h (18 km/h with aggressive, filming drivers). In heavy traffic (2.4, 2.5) this alone builds a "
    "3.5–4.2 km queue and costs 260–360 veh·h, roughly a fifth of the crash-side delay.",
    "<b>Zipper merging in queues.</b> When the queue is standing, 56–90% of drivers leave the blocked lane in the last "
    "50 m, calm drivers included, because the queue carries everyone to the front. Calm drivers' early merging "
    "only shows in light traffic.",
])

story += [P("Results table (mean of 10 seeds)", H2),
          P("Queue = road slower than 30 km/h before the crash. 'Not gone' = still there when the simulation ended. "
            "Extra delay = vehicle-hours lost compared with the same seed without a crash. Late merges = share "
            "of drivers leaving the blocked lane in the last 50 m. Near misses = conflicts with time to collision under 1.5 s, "
            "counted only around the crash with 20% of vehicles measured. Collisions moving = SUMO collisions above 7 km/h.", SMALL),
          results_table(), Spacer(1, 8),
          P("Where does the queue end?", H2)] + bullets([
    "On the extended map Ümitköy is 5.25 km before the crash. 2.2 (medium traffic): the queue (max 4.6 km) "
    "stops about 0.6 km before Ümitköy.",
    "2.4 (heavy traffic): 7.1–7.6 km, i.e. <b>1.9–2.3 km past Ümitköy</b> toward Eskişehir.",
    "2.6 (staged clearance): 6.9 km, ~1.6 km past Ümitköy. 2.5 (two lanes, 45 min): 11 km, "
    "<b>~5.8 km past Ümitköy</b>.",
])

category2 = FIG / "category2"
story += [PageBreak()] + figure_block(
    "Figure 1 — How much does a crash cost?", category2 / "1_crash_impact.png", [
        "Each colour is a blocked lane; each dot is one seed and the bar is the mean. The dots lie close together, so the "
        "results do not depend on luck (random seed).",
        "<b>Queue and delay (top row):</b> almost nothing at low traffic (2.1), 4 km and 400–700 veh·h at medium traffic, "
        "7 km and up to 1,600 veh·h at heavy traffic, and 11 km and 2,000 veh·h when two lanes are closed (2.5).",
        "<b>Queue gone after clearance:</b> 15–21 min at medium traffic and 42–45 min at heavy traffic. In 2.5 the queue "
        "never dissolved before the end of the simulation (✗).",
        "<b>Flow past the crash:</b> two lanes of calm drivers carry ~1,600–2,200 veh/h. Two lanes of aggressive drivers "
        "(2.3) carry ~3,500 veh/h. With one lane left (2.5, 2.6) only 800–1,000 veh/h get through.",
        "<b>Opposite side (row 3):</b> the speed drop from rubbernecking is largest with aggressive drivers (2.3, 18 km/h). "
        "It only turns into a real delay when the opposite side is near capacity (2.4, 2.5).",
        "<b>Bottom row:</b> late merging dominates in dense traffic. Near misses are highest with aggressive drivers.",
    ], max_h=17.5 * cm)

story += [PageBreak()] + figure_block(
    "Figure 2 — How does the queue grow and dissolve?", category2 / "2_queue_over_time.png", [
        "x = 0 is the moment the lane is blocked. The shaded part is the time the crash is on the road. The line is the mean of 10 "
        "seeds and the band is the lowest–highest seed.",
        "The queue grows almost linearly while the lane is blocked: about 8 km/h in 2.2, 13 km/h in 2.4 and 15 km/h in 2.5. After clearance "
        "it does not disappear at once. It leaves the crash as a block and dissolves from its front, so in "
        "heavy traffic it is still there 40+ minutes later.",
        "Note the y-axis of 2.1 and 2.3: these queues are only 0.1–0.35 km (a few cars). 2.5 is still 1.5 km "
        "long when the simulation ends.",
        "The middle-lane closure (orange) gives the longest and slowest-dissolving queue in 2.2 and 2.4.",
    ], max_h=10 * cm)

story += figure_block(
    "Figure 3 — Does it matter which lane is blocked?", category2 / "3_which_lane.png", [
        "The number in each cell is the real value. The colour compares the three lanes within one scenario "
        "(red = worse than that scenario's average, blue = better).",
        "In dense traffic (2.2, 2.4) the <b>middle lane is the worst</b>: longest queue, most delay and most late merges. "
        "In light traffic (2.1) it is the best: drivers can simply move to either side without a conflict.",
        "Losing the right lane is the mildest in dense traffic and keeps the highest flow past the crash. A likely reason "
        "is that the slow heavy vehicles are the ones that have to merge, while the faster left and middle lanes keep flowing.",
    ], max_h=6 * cm)

story += [PageBreak()] + figure_block(
    "Figure 4 — Rubbernecking", category2 / "4_rubbernecking.png", [
        "<b>Left:</b> speed on the opposite carriageway at the crash location. No lane is blocked there, yet speed drops "
        "right after the crash (looking drivers) and stays lower until clearance. In 2.4 and 2.5 it drops further "
        "after clearance (~57 km/h). The queue built by rubbernecking now drives off past the scene in dense traffic "
        "until it has drained, after about 20 minutes.",
        "<b>Middle:</b> how many drivers slowed down to look. In the crash direction few drivers look in dense traffic, "
        "because they are already crawling in the queue. On the opposite side 170–1,100 drivers per run look, and the most "
        "in 2.3 (aggressive drivers look and film more often).",
        "<b>Right:</b> the extra delay caused on the opposite side. It is near zero at low and medium traffic, but 260–360 veh·h "
        "at heavy traffic. That is a second, invisible queue created only by curiosity.",
    ], max_h=7 * cm)

story += figure_block(
    "Figure 5 — Where do drivers leave the blocked lane?", category2 / "5_merging.png", [
        "<b>Left:</b> distance before the crash at which each driver class left the blocked lane (all runs). "
        "This panel mixes scenarios: most aggressive-driver merges come from 2.3, where there is no queue and they "
        "change lanes early to overtake. For a fair comparison use the right panel.",
        "<b>Right:</b> share of 'diving in' within the last 50 m, per scenario. In light traffic (2.1) few drivers merge late. "
        "When a queue stands (2.2, 2.4, 2.5) 60–98% of most classes, calm drivers included, merge in the last 50 m. "
        "The queue carries everyone to the front, where the lanes zip together. Aggressive drivers are the exception "
        "(35–65%): they push out of the blocked lane earlier.",
    ], max_h=7 * cm)

story += [PageBreak()] + figure_block(
    "Figure 6 — Safety around the crash", category2 / "6_safety.png", [
        "<b>Left:</b> near misses (time to collision under 1.5 s) within about 1 km before the crash. Aggressive drivers "
        "(2.3) have by far the most, even though their queue is the shortest.",
        "<b>Middle:</b> SUMO collision records near the crash. They grow with the queue, and most are slow rear-end "
        "touches while merging in the queue.",
        "<b>Right:</b> collisions while moving faster than 7 km/h on the whole road. The dashed line is the same scenario "
        "without a crash. The crash adds secondary collisions: 1–6 per run in dense traffic and 5–7 with aggressive drivers.",
    ], max_h=7 * cm)

one = FIG / "2.4_M" / "uncontrolled_s1" / "11_accident.png"
if one.exists():
    story += figure_block(
        "Example: one run in detail (2.4, middle lane, seed 1)", one, [
            "<b>A:</b> time-space map, with red = vehicles stuck. The queue grows back from the crash at km 25.3, passes "
            "Ümitköy (dotted line) and, after clearance, leaves the crash and travels backwards while it dissolves.",
            "<b>B:</b> the queue reached 6.5 km and was gone 44 minutes after clearance. The flow past the crash dropped from "
            "5,424 to 1,957 veh/h. Speed before the crash had not returned to 90% of normal by the end of demand.",
            "<b>C:</b> opposite side: 484 drivers looked and speed dropped ~6 km/h. <b>D:</b> 86% of the 236 drivers "
            "leaving the blocked lane did it in the last 50 m.",
        ], max_h=10 * cm)

lim = bullets([
    "The model has no ramps or junctions. In reality part of the queue leaves at the exits before the crash, so "
    "the real queue can be somewhat shorter. Junction merging is the topic of Category 3.",
    "Traffic volumes and driver shares are the project's assumptions (low / medium / high demand levels). They are not yet "
    "calibrated against loop-detector or KGM/ABB counts. That is the next step toward a full digital twin.",
    "The westbound map extends only ~4.2 km upstream of the point opposite the crash. In heavy traffic the "
    "rubbernecking queue reaches this edge, so opposite-side queues and delays are lower bounds.",
    "Car-following is SUMO Krauss with LC2013 lane changing. The sublane model was switched off because it "
    "gridlocks at a lane closure.",
    "Near misses are measured on 20% of vehicles and only around the crash, to keep memory use under control.",
    "In 2.5 and 2.6 SUMO removed 1–3 vehicles per run that were stuck for 10 minutes (teleports). This is "
    "negligible next to thousands of vehicles.",
])
story += [Spacer(1, 6), KeepTogether([P("Limitations", H2)] + lim[:2])] + lim[2:]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "SUMO Eskişehir Road v2 — Category 2 (accidents)")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm,
                        bottomMargin=1.6 * cm, title="Eskişehir Road — Category 2 accident results",
                        author="SUMO Eskişehir Road project")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
