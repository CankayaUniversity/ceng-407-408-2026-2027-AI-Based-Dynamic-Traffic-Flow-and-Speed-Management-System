"""Category 3 (junctions and side roads) — results paper with every figure interpreted.

    python3 src/analysis/make_category3_report.py      -> Category3_junctions_results_paper.pdf (project root)

Needs reportlab. Table values come from figures/category3/summary.csv.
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
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "figures"
OUT = ROOT / "Category3_junctions_results_paper.pdf"

ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(ttf / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(ttf / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVI", str(ttf / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI")

NAVY = colors.HexColor("#1f3b63")
BASE = ParagraphStyle("base", fontName="DV", fontSize=9.5, leading=13.4, spaceAfter=5)
SMALL = ParagraphStyle("small", parent=BASE, fontSize=8, leading=10.6, textColor=colors.HexColor("#444444"))
H0 = ParagraphStyle("h0", parent=BASE, fontName="DVB", fontSize=20, leading=25, spaceAfter=6, textColor=NAVY)
H1 = ParagraphStyle("h1", parent=BASE, fontName="DVB", fontSize=14.5, leading=18, spaceBefore=6, spaceAfter=6,
                    textColor=NAVY)
H2 = ParagraphStyle("h2", parent=BASE, fontName="DVB", fontSize=11.5, leading=15, spaceBefore=6, spaceAfter=4,
                    textColor=NAVY)
BUL = ParagraphStyle("bul", parent=BASE, leftIndent=12, bulletIndent=2, spaceAfter=3)
BOX = ParagraphStyle("box", parent=BASE, backColor=colors.HexColor("#eef2f8"), borderPadding=6, spaceBefore=4,
                     spaceAfter=8, borderColor=colors.HexColor("#c9d4e6"), borderWidth=0.5)
CELL = ParagraphStyle("cell", parent=BASE, fontSize=7.6, leading=9.4, spaceAfter=0)
CELLC = ParagraphStyle("cellc", parent=CELL, alignment=TA_CENTER)
CELLH = ParagraphStyle("cellh", parent=CELLC, fontName="DVB", fontSize=6.9, leading=8.6, textColor=colors.white)
CELLH2 = ParagraphStyle("cellh2", parent=CELLH, fontSize=6.3, leading=7.9)
W = A4[0] - 3.2 * cm


def P(t, s=BASE):
    return Paragraph(t, s)


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def fig(path, width=W, max_h=None):
    iw, ih = ImageReader(str(path)).getSize()
    h = width * ih / iw
    if max_h and h > max_h:
        width, h = max_h * iw / ih, max_h
    return Image(str(path), width=width, height=h)


def table(data, cw, header=True, zebra=True, cell=CELLC, align_left_cols=(), hstyle=None):
    rows = []
    for i, r in enumerate(data):
        st = (hstyle or CELLH) if (header and i == 0) else cell
        rows.append([P(str(c), CELL if (j in align_left_cols and not (header and i == 0)) else st)
                     for j, c in enumerate(r)])
    k = W / (sum(cw) * cm)
    t = Table(rows, colWidths=[c * cm * k for c in cw], repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#bbbbbb")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        style.append(("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1),
                      [colors.white, colors.HexColor("#eef2f8")]))
    t.setStyle(TableStyle(style))
    return t


def figure(title, path, notes, max_h=15 * cm, lead=None):
    head = [P(title, H2)] + ([P(lead, SMALL)] if lead else []) + [fig(path, max_h=max_h)]
    return [KeepTogether(head), Spacer(1, 4)] + bullets(notes)


# ---------------------------------------------------------------- data
F3 = FIG / "category3"
S = defaultdict(dict)
for r in csv.DictReader(open(F3 / "summary.csv")):
    S[r["scenario"]][r["measure"]] = float(r["mean"])


def g(sc, key, fmt="{:.0f}"):
    txt = fmt.format(S[sc][key])
    return txt if "." in txt else f"{int(round(S[sc][key])):,}"


def results_table():
    rows = [["Code", "Case", "Twin", "Delay (s/vehicle)<br/>twin → scenario", "Main-road speed (km/h)<br/>twin → scenario",
             "Congested<br/>road (km)", "Waiting on<br/>side road (s)", "Moving<br/>collisions", "Near<br/>misses*"]]
    for c, t, what, tw in (("3.1", "3.1_main", "light traffic, calm", "no side roads"), ("3.2", "3.2_main", "normal traffic, mixed", "no side roads"),
                           ("3.3", "3.3_main", "heavy inflow from the side roads, mixed", "no side roads"),
                           ("3.4", "3.4_main", "peak, aggressive", "no side roads"),
                           ("3.5", "3.5_open", "peak, two exit roads jam", "exits open"),
                           ("3.6", "3.2", "normal + sudden surge from a side road", "no surge")):
        rows.append([f"<b>{c}</b>", what, tw, f"{g(t, 'mean_delay_s')} → <b>{g(c, 'mean_delay_s')}</b>",
                     f"{g(t, 'speed_both')} → <b>{g(c, 'speed_both')}</b>", g(c, "mean_jam_km", "{:.1f}"), g(c, "ramp_delay_s"),
                     f"{g(t, 'collisions_moving')} → {g(c, 'collisions_moving')}", g(c, "near_misses")])
    return table(rows, [1.2, 3.2, 1.8, 2.4, 2.5, 1.9, 1.7, 2.1, 1.6], align_left_cols=(1, 2))


CORRECTION = ("<b>Correction (26 December 2026):</b> the delay in this paper is SUMO's timeLoss, which counts from the limit shown at that moment. For the runs "
              "<b>with speed control</b> it hides the slowdown caused by the lowered limits. Measured against the legal limit the control saves nothing in 3.3 (557 → 554 s, "
              "not certain) and costs 32 s in the peak hour (351 → 383 s); see the Category 5 paper, section 5. Runs without control, collisions and near misses are not affected.")

# ---------------------------------------------------------------- story
st = [
    P("Ankara Eskişehir Road Digital Twin", H0),
    P("<b>Category 3: Junctions and side roads</b><br/>Results paper, interpretation of the figures and limitations · SUMO 1.28 · "
      "205 runs · 20 December 2026, correction note 26 December 2026"),
    Spacer(1, 6),
    P("What did we ask in this category?", H1),
    P("The first two categories had only the main road. In Category 3 the <b>real junctions and side roads</b> between Ümitköy and Söğütözü were added: 27 entries and "
      "27 exits in both directions together. Questions: <b>When does traffic jam? How did it develop in the simulation? What is the solution? What changes if we "
      "divide the road into segments and give every segment its own speed?</b>"),
    Spacer(1, 5),
    P("<b>Short result:</b> Even with the same number of vehicles on the main road, heavy inflow from the side roads raises the mean delay from 29 to "
      "558 seconds and lowers the speed from 80 to 12 km/h. Congestion starts at the merges of the junctions and grows backwards. "
      "Segment speed control lowers SUMO's delay measure by 5–9%, but it cannot free a road whose capacity is exceeded, and it does not shorten the trips.", BOX),
    P(CORRECTION, BOX),
    P("Main findings", H1),
] + bullets([
    "<b>The side roads decide.</b> In light and normal traffic (3.1, 3.2) they cost almost nothing. With heavy inflow (3.3) "
    "the road is congested for most of the hour.",
    "<b>The road does not jam slowly but at once.</b> Only ~600 vehicles per hour separate free flow and congestion.",
    "<b>Congestion lasts longer than the peak hour.</b> In the whole-day run the morning demand falls after 09:00, but the direction Ümitköy → Söğütözü returns to "
    "normal only at about 11:15.",
    "<b>The side roads empty,</b> until the main road is full. In 3.1, 3.2, 3.4 and 3.6 all vehicles from the side roads get in and wait 1–2 s on average.",
    "<b>Segment speed control makes 3.3 a little safer:</b> moving collisions fall by 20%, near misses by 7%. In the peak hour the vehicles on the side roads wait 8 s "
    "longer.",
    "<b>Phantom braking:</b> without a crash or junction, one vehicle slowing gently from 90 to 80 km/h brings on average 16 of 120 vehicles driving 25 m apart "
    "to a full stop. With a following time of 2 seconds nobody stops.",
])
st += [PageBreak(), P("1. Road and design of the experiment", H1)]
st += figure("Map — real junctions and side roads", F3 / "0_map.png", [
    "Number of lanes, lengths and curves are from OpenStreetMap. Black: main road, blue: joining roads, orange: exits.",
    "At least 600 m of real road was kept behind the large ramps, so the queue on the side road is visible too.",
], max_h=6 * cm)
st += bullets([
    "<b>Runs:</b> 13 scenarios × 10 seeds, a whole day from 06:00 to 22:00 × 3 seeds, 24 combinations of main-road and side-road volume × 3 seeds.",
    "<b>Twin:</b> every scenario has a partner run with the same seed but without the effect under study. The difference is the cost of that effect.",
    "<b>From the earlier categories:</b> 11 vehicle classes, calm / normal / aggressive drivers, rule-breaking heavy vehicles, drivers on the phone, "
    "measurement of near misses and collisions.",
    "<b>Drivers do not wait when merging:</b> they use the acceleration lane and take the first gap; at the end of the lane they alternate like a "
    "zip. A driver stuck in the wrong lane forces their way in after a few seconds or misses the exit and drives on.",
    "<b>Small everyday braking:</b> in every direction a driver slows down without a reason every 1–3 minutes (assumption).",
])
st += [PageBreak(), P("2. Results table (mean of 10 seeds)", H1), results_table(), Spacer(1, 5),
       P("Congested road = mean length of road below 30 km/h over the hour, both directions together. Moving collision = above 7 km/h. "
         "*Near miss = encounter with less than 1.5 seconds to a collision, measured on 10% of the vehicles.", SMALL), Spacer(1, 6)]
st += figure("Figure 1 — What do the side roads cost the main road?", F3 / "1_impact.png", [
    "<b>How to read:</b> grey twin, blue scenario; bar = mean, every dot one seed.",
    "<b>3.3:</b> the same vehicles enter the main road, only the side roads differ. The delay is about 19 times higher.",
    "<b>The dots of 3.4 are widely spread:</b> with the same traffic the delay varies between 26 and 193 s. The road is right at its limit; a small event "
    "decides whether it jams. A single run is therefore not enough for a conclusion.",
    "<b>3.5:</b> the peak hour is congested even with open exits (353 s). Two jammed exits add 64 s (18%).",
], max_h=11.5 * cm)
st += [PageBreak(), P("3. When does traffic jam?", H1)]
st += figure("Figure 5 — By volume and time of day", F3 / "5_when.png", [
    "<b>Top (volume):</b> with quiet side roads the main road flows up to 4,800 vehicles per hour (50 s delay) and jams at 5,400 (139 s). With busy side roads "
    "the limit falls to 3,600–4,200. With very busy side roads it jams even when the main road is empty (2,400).",
    "<b>Middle (time of day):</b> towards Söğütözü the speed is below 40 km/h from about 08:15 to 11:00, lowest 18 km/h (09:20). Towards Ümitköy "
    "from 17:45 to 21:00, lowest 17 km/h (19:10). At noon both directions run at 81–82 km/h.",
    "<b>Bottom (safety):</b> near misses come with congestion: fewer than 20 per 15 minutes at noon, up to 1,100 in the evening.",
    "<b>Note:</b> the hourly shape of the day is our assumption. It is based on the published peak hours (07:30–09:30, 17:30–19:30) and the daily ABB "
    "count. TomTom's peak-hour speed for Ankara in 2025 is 20.9 km/h; our values are close to it.",
], max_h=14.5 * cm)
st += [PageBreak(), P("4. How did the traffic develop in the simulations?", H1)]
st += figure("Figure 2 — How does congestion spread along the road?", F3 / "2_time_space.png", [
    "<b>How to read:</b> time horizontally, road vertically; dark red is standing traffic. Vehicles move upwards, the red area grows downwards.",
], max_h=20 * cm)
st += [PageBreak()] + bullets([
    "<b>1. Start:</b> with the joining vehicles the flow exceeds what the lanes after the merge can carry; the speed drops there first. "
    "Towards Söğütözü: Ümitköy (km 0.6), Bilkent (km 4.5–5.0) and before ODTÜ (km 5.9); towards Ümitköy: Bilkent (km 4.3) and the place where the collector "
    "road rejoins (km 5.5).",
    "<b>2. Growth:</b> vehicles from behind join the queue and it grows backwards. The road after the merge is almost empty.",
    "<b>3. Joining up:</b> when the queue reaches the previous junction it blocks its entries and exits too; two separate jams become one.",
    "<b>4. Spill-back to the side roads:</b> in 3.3 19% of the side-road demand cannot enter within the hour, the queue at ODTÜ grows to 1.3 km.",
])
st += figure("Figure 3 — Where does it jam?", F3 / "3_where.png", [
    "Every column is a 500 m segment, the number is the percentage of time in which it is congested (below 40 km/h).",
    "The worst segments are S9–S12 eastbound (collector road – Bilkent – before ODTÜ) and S9–S11 westbound. The Söğütözü end does not jam in any scenario.",
    "This table shows where the speed control and the MARL agents have to focus first.",
], max_h=7 * cm)
st += figure("Figure 4 — Do the side roads empty?", F3 / "4_ramps.png", [
    "Left: percentage of the arriving vehicles that could enter the main road. Middle: mean waiting time until entering. Right: longest queue.",
    "In 3.1, 3.2, 3.4 and 3.6 all side roads empty 100%. In 3.3 the ODTÜ ramps let only 46% of the arriving vehicles in, the collector road 52%.",
    "The reason is not that drivers wait politely: the main road is full and there is no gap to enter.",
], max_h=10.5 * cm)
st += figure("Figure 6 — How long does the effect of an event last?", F3 / "6_over_time.png", [
    "<b>3.5 (top):</b> when the ODTÜ exit is jammed for 20 min, the eastbound difference does not close after the exit opens again. Westbound the Bilkent exit has almost no effect, "
    "because that place is congested anyway.",
    "<b>3.6 (bottom):</b> the effect of the 10-minute surge lasts ~20 minutes eastbound and ~35 westbound. A short event leaves a trace 2–3 times longer than itself.",
], max_h=9 * cm)
st += [PageBreak(), P("5. Solution: dividing the road into segments", H1),
       P("The road is divided into <b>36 segments</b> of about 500 metres (18 per direction). Every 60 seconds each segment can get its own speed limit. The idea: "
         "slow the vehicle down <b>before it arrives</b> at the congestion, so that fewer vehicles reach the jammed place and hard braking falls. A limit changes by at "
         "most 10 km/h per step and neighbouring segments differ by at most 20 km/h."), P("Delay here is SUMO's timeLoss; see the correction on page 1.", SMALL)]
st += figure("Figure 7 — The same traffic with and without control", F3 / "7_solutions.png", [], max_h=6.6 * cm)
st += [table([
    ["Difference of the same seeds<br/>(brackets: 95% confidence interval)", "3.3 heavy side-road inflow", "Peak hour (3.5_open)"],
    ["Delay (SUMO timeLoss)", "<b>−49 s</b> [−71, −26] · −9%", "<b>−18 s</b> [−29, −7] · −5%"],
    ["Delay against the legal limit", "−3 s [−26, +19] · not certain", "<b>+32 s</b> [+21, +43] · +9% (worse)"],
    ["Moving collisions", "<b>−25</b> [−36, −13] · −20%", "−10 [−21, +1] · −15%, not certain"],
    ["Near misses", "−7%", "<b>+4% (worse)</b>"],
    ["Waiting on the side road", "−9 s · −7%", "<b>+8 s · +22% (worse)</b>"],
], [4.5, 5.8, 5.8], align_left_cols=(0,)), Spacer(1, 6)]
st += figure("Figure 7b — Time–space view of the peak hour", F3 / "7b_solutions_time_space.png", [
    "With control (bottom) there is a light orange area in front of the queue: vehicles arrive there already slowing down. The dark red area is almost the same.",
], max_h=5.6 * cm)
st += [Spacer(1, 5), P("<b>Interpretation:</b> A simple speed rule cannot make room. If more vehicles arrive than the merge can pass, the queue stays. The rule also reacts only after the speed "
         "has dropped. The <b>MARL agents</b> of the next stage can act earlier, manage neighbouring segments together and take the waiting on the side road into account; "
         "they have to beat the road <b>without control</b>.", BOX)]
st += [PageBreak(), P("6. General thesis: phantom braking", H1)]
st += figure("Figure 8 — A single light braking", F3 / "8_phantom_jam.png", [
    "<b>Experiment:</b> 120 cars on one lane. The first vehicle slows from 90 to 80 km/h for 3 seconds and drives on. No crash, no junction.",
    "<b>Spacing of 25 m (top left):</b> every driver brakes a little harder than the one ahead; the wave grows backwards and 16.4 vehicles stop completely on average.",
    "<b>Spacing of 52 m (2 seconds):</b> the wave dies out, no vehicle stops.",
    "<b>Solutions:</b> with 5% autonomous vehicles 11.3 vehicles stop, with 10% 2.8, with 20% none. Segment speed control also brings the stopped vehicles to zero.",
    "<b>Important distinction:</b> speed control helps a lot against a <b>wave</b>, little against an <b>overloaded junction</b>. The two kinds of traffic have different solutions.",
], max_h=11 * cm)
st += [PageBreak(), P("7. Example runs (seed 1)", H1)]
st += figure("3.3 — heavy inflow from the side roads", FIG / "3.3" / "uncontrolled_s1" / "1_overview.png", [
    "Speed map on top, the four longest side-road queues below. The side-road queues grow fast when the red area on the main road reaches their junction.",
], max_h=9 * cm)
st += figure("3.6 — sudden surge from a side road", FIG / "3.6" / "uncontrolled_s1" / "1_overview.png", [
    "The surge starts in minute 25. The congestion stays within a few hundred metres and dissolves by itself, because the rest of the road has spare capacity.",
], max_h=9 * cm)
st += [PageBreak(), P("8. Limitations", H1)] + bullets([
    "<b>No ramp count.</b> The side-road volumes and exit shares are assumptions. This category showed that they determine the result most; the most valuable "
    "next step is to find a real junction count (ABB).",
    "<b>The hourly shape of the day is an assumption.</b> The times are only as right as this assumption.",
    "<b>Acceleration lanes</b> (180 m) and the zip merge at their end are assumptions where the map has none.",
    "<b>Motorcycles do not filter.</b> They are in the traffic (3% motorcycles, 1.5% couriers) but wait like cars in the queue instead of passing between the vehicles. "
    "SUMO's built-in solution locks this road artificially. A working solution was prepared and is used from Category 4 on.",
    "<b>No traffic lights, stops, pedestrians or accidents.</b> Vehicles from the side roads arrive at random, not in groups released by a signal; buses and dolmuş do not stop.",
    "<b>A few vehicles wait very long.</b> In the busiest one-hour runs a vehicle can stand up to 10 minutes in front of a fork, up to 14 in the whole-day run. "
    "In 3.3 2.6% of the drivers miss their exit. SUMO removed 0–3 stuck vehicles in the one-hour runs and 7–29 in the whole-day runs.",
    "<b>Collision numbers</b> are contact records of SUMO; they are for comparing scenarios, not a prediction of real accidents.",
    "<b>The queue reaches the start of the map</b> (Ümitköy). The delays of 3.3 and 3.5 are therefore lower bounds.",
    "<b>The phantom-braking experiment</b> has one lane and only cars. At 25 m the speed falls slowly even without the first braking; vehicles stop only after the 100th vehicle.",
    "<b>Only one control rule was tried</b> and all drivers were assumed to follow the new limit.",
])
st += [P("9. Dataset and next step", H1)] + bullets([
    "<b>MARL / ANN dataset:</b> dataset_category3.csv.gz, 610,200 rows. Every row is one minute of one segment: speed, flow, density, neighbouring segments, ramp queue, "
    "speed limit, speed 1 and 5 minutes later. Training, validation and test are split by seed.",
    "<b>Category 4:</b> single ramps, weaving (entry and exit within a short distance), a drop from three lanes to two and predictive speed control.",
])
st += [P("Sources", H2), P(
    "OpenStreetMap (ODbL) · ABB count of Eskişehir Road, December 2025 · TomTom Traffic Index Ankara 2025 · Yeni Ankara, peak hours · "
    "Sugiyama et al. (2008), ring experiment · SPECIALIST, A12 trial (EPFL infoscience 155496) · gap-acceptance study in İzmir (Okan University) · "
    "SUMO documentation. Links are in the README; details in docs/junction_model.md.", SMALL)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Road Digital Twin — Category 3: Junctions and side roads")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm,
                        bottomMargin=1.6 * cm, title="Eskişehir Road — Category 3 results paper", author="SUMO Eskişehir Road project")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
