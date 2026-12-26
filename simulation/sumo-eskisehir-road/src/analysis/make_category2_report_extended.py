"""Category 2 (accidents) — extended report with every summary figure interpreted.

    python3 src/analysis/make_category2_report_extended.py      -> Category2_accidents_extended_summary.pdf (project root)

make_category2_report.py writes the short version. Needs reportlab. Tables come from figures/category2/summary.csv.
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
OUT = ROOT / "Category2_accidents_extended_summary.pdf"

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
S = defaultdict(dict)
for r in csv.DictReader(open(FIG / "category2" / "summary.csv")):
    try:
        m = float(r["mean"])
    except ValueError:
        m = None
    S[r["scenario"]][r["measure"]] = m


def g(sc, key, fmt="{:.0f}"):
    """Number with thousands separators; 'not gone' for a queue still there at the end."""
    m = S[sc].get(key)
    if m is None or m != m:
        return "not gone"
    txt = fmt.format(m)
    return txt if "." in txt else f"{int(round(m)):,}"


def opp(sc):
    m = S[sc].get("extra_delay_opposite_vehh")
    return "–" if m is None else ("≈ 0" if abs(m) < 3 else f"{m:.0f}")


LANE = {"R": "right", "M": "middle", "L": "left", "RM": "right + middle", "ML": "middle + left"}
VARIANTS = [("2.1", "R M L"), ("2.2", "R M L"), ("2.3", "R M L"), ("2.4", "R M L"), ("2.5", "RM ML"), ("2.6", "RM ML")]


def results_table():
    data = [["Code", "Closed<br/>lane", "Longest<br/>queue<br/>(km)", "Queue gone<br/>after<br/>(min)",
             "Extra delay<br/>crash dir.<br/>(veh·h)", "Flow past the<br/>crash before →<br/>during<br/>(veh/h)",
             "Opposite dir.<br/>speed drop<br/>(km/h) /<br/>queue (km)", "Extra delay<br/>opposite dir.<br/>(veh·h)",
             "Merges in<br/>last 50 m", "Near<br/>misses", "Colli-<br/>sions*"]]
    for base, vs in VARIANTS:
        for v in vs.split():
            sc = f"{base}_{v}"
            late = S[sc].get("acc_late_merge_share")
            data.append([f"<b>{base}</b>", LANE[v], g(sc, "acc_max_queue_km", "{:.2f}"),
                         g(sc, "acc_queue_dissipation_min"), g(sc, "extra_delay_crash_dir_vehh"),
                         f"{g(sc, 'acc_flow_before_veh_h')} → {g(sc, 'acc_discharge_veh_h')}",
                         f"{g(sc, 'acc_opposite_speed_drop_kmh', '{:.1f}')} / {g(sc, 'acc_opposite_max_queue_km', '{:.1f}')}",
                         opp(sc), f"{late * 100:.0f}%" if late is not None else "–",
                         g(sc, "acc_near_ttc_events"), g(sc, "collisions_moving", "{:.1f}")])
    return table(data, [1.2, 1.7, 1.6, 1.6, 1.75, 2.25, 2.1, 1.75, 1.75, 1.45, 1.45], hstyle=CELLH2)


# ---------------------------------------------------------------- story
st = []

# --- cover / summary
st += [
    P("Ankara Eskişehir Road Digital Twin", H0),
    P("<b>Category 2: Accidents and lane closures</b><br/>Extended summary of the results and interpretation of the figures · "
      "SUMO 1.28 · 21 scenarios × 10 seeds = 210 runs · 14 December 2026", BASE),
    Spacer(1, 6),
    P("What is this document about?", H1),
    P("In the eastbound direction (Ümitköy → Söğütözü), <b>5.25 km after Ümitköy</b>, a crash closes one or two "
      "lanes. The question: <b>what does this crash cost the road, how far does the queue reach, when does the road return to normal after the "
      "crash is cleared, what happens in the opposite direction while drivers look at the crash, and "
      "where and how do the drivers in the closed lane merge?</b>"),
    P("Every crash run has a <b>twin</b>: same seed, same traffic, same drivers but <b>no crash</b>. "
      "Because the same seed sends the same vehicles at the same moments, the difference of the two runs is directly the <b>cost of the crash "
      "itself</b>; normal congestion does not enter it. Every scenario was run with 10 different seeds; the values in the tables "
      "are means of 10 seeds."),
    P("<b>Short result:</b> In light traffic the closure of one lane is hardly noticed. As traffic gets "
      "heavier, the same crash turns into a queue of 7–11 km, thousands of vehicle-hours of delay and a recovery of more than 40 minutes after the "
      "crash is cleared. Which lane is closed, how aggressive the drivers are "
      "and the curiosity in the opposite direction change the result measurably.", BOX),
    P("Main findings", H1),
] + bullets([
    "<b>The traffic volume decides everything.</b> In light traffic (2.1) closing one lane costs almost nothing: queue "
    "below 0.1 km, extra delay below 10 vehicle-hours. In medium traffic with calm drivers (2.2) the two open lanes "
    "cannot carry the flow: ~4 km of queue, 400–700 veh·h. In heavy traffic (2.4) the queue is 7.1–7.6 km, i.e. it "
    "<b>passes Ümitköy by ~2 km</b>; the delay is 1,250–1,600 veh·h and the queue takes 42–45 min to dissolve after the clearance.",
    "<b>The worst case is closing two lanes for 45 min (2.5):</b> 11 km of queue (~5.8 km behind Ümitköy), "
    "~2,000 veh·h of extra delay; in none of the 10 seeds was the queue gone when the simulation ended.",
    "<b>Opening one lane early helps (2.6).</b> When two lanes are closed and the middle lane opens after 20 min, "
    "the queue stops at 6.9 km and is completely gone ~31 min after the clearance.",
    "<b>In heavy traffic the middle lane is the worst one to lose.</b> Drivers leaving a closed middle lane push into both sides "
    "at once; the flow past the crash is lowest and the delay highest: in 2.2 middle 717 veh·h, right 411 (+74%); "
    "in 2.4 middle 1,603, right 1,250 (+28%). In light traffic it is the opposite: the middle lane is the easiest one to lose.",
    "<b>Aggressive drivers keep the flow going but are far more dangerous.</b> 2.3 has the same traffic as 2.2 but all "
    "drivers are aggressive: with their short gaps two lanes carry ~3,500 vehicles per hour and the queue is only 0.15–0.35 km. "
    "In return near misses are 4–10 times higher (470–570) and there are 5–7 moving collisions per run (~1 in the others).",
    "<b>Curiosity in the opposite direction is a real cost.</b> No lane is closed there, yet the speed "
    "falls by 3.5–7 km/h (18 km/h with aggressive drivers and drivers filming with a phone). In heavy traffic (2.4, 2.5) this alone "
    "creates a queue of 3.5–4.2 km and 260–360 veh·h of delay: about one fifth of the delay in the crash direction.",
    "<b>Zip merging in the queue.</b> Once the queue stands, 56–90% of the exits from the closed lane happen in the last 50 metres; "
    "calm drivers included, because the queue carries everybody to the front. The early merge of calm drivers is visible only "
    "in light traffic.",
])

# --- what is new
st += [PageBreak(), P("1. What was added in this category?", H1),
       P("Category 1 had only normal traffic: 5 vehicle classes, no accidents, a 10 km map. "
         "For Category 2 the model was extended in a separate copy (v2); the results of Category 1 were not touched."),
       table([
           ["Topic", "Category 1", "Category 2 (v2)"],
           ["Vehicle classes", "5 classes: car 82%, motorcycle 4%, bus 4%, truck 6%, semi-trailer 4%",
            "<b>11 classes:</b> car, light commercial van, taxi, shuttle, dolmuş, motorcycle, courier, "
            "EGO bus, articulated bus, truck, semi-trailer (shares below)"],
           ["Professional drivers", "–", "Taxi, dolmuş, shuttle and courier drivers are aggressive twice as often as the scenario's "
            "share (time pressure)"],
           ["Looking at the crash", "–", "<b>A share of every profile:</b> calm 15%, normal 30%, aggressive 50%; heavy vehicles "
            "20% (reckless heavy vehicles 40%). A driver on the phone looks 1.5 times as often and <b>films</b> (slower, "
            "longer). Drivers look <b>in the opposite direction too</b>."],
           ["Timing of the merge", "–", "Distance at which the closed lane is noticed: calm 300 m, normal 150 m, aggressive "
            "40 m, heavy vehicles 250 m, reckless heavy vehicles 80 m. Calm drivers leave early and orderly, aggressive ones dive in at the last moment."],
           ["Accident scenarios", "–", "6 scenarios × lane options = <b>16 crash variants</b> (right / middle / left, "
            "two lanes, staged opening) + <b>5 twins without a crash</b>, 10 seeds each"],
           ["Road", "Ümitköy – Söğütözü (~9.3 km)", "Because the queue reached the start of the map, the eastbound direction was extended "
            "<b>20 km back beyond Ümitköy</b>: geometry of the real D200 (Dumlupınar Bulvarı) "
            "(OpenStreetMap) and <b>real speed limits</b> (82 for the first 6.9 km back from Ümitköy, 110 km/h beyond)"],
           ["Measures", "Speed, flow, density, waves, safety", "+ queue length and growth speed, dissolving of the "
            "queue, recovery time, flow past the crash, speed drop and queue in the opposite direction, number of drivers looking / "
            "filming, merging distance, <b>extra delay against the twin</b>"],
           ["Safety measurement (SSM)", "Whole road", "Only the crash zone (2 km before to 0.5 km after the crash and the "
            "same place in the opposite direction): in a long queue SSM keeps every encounter in memory and exceeded 4 GB per run"],
           ["Sublane model", "On", "Off in Category 2: it created an artificial gridlock at the lane closure "
            "(see limitations)"],
           ["Figures", "–", "Every figure states which question it answers, how to read it and which direction is good "
            "(↑/↓); 6 summary figures over 10 seeds + 9 figures per run"],
           ["Code and outputs", "Partly Turkish", "All English"],
       ], [2.6, 4.2, 9.4], align_left_cols=(1, 2)),
       Spacer(1, 6),
       P("Vehicle mix (v2)", H2),
       P("The shares are <b>assumptions</b> based on statistics for Turkey and Ankara (TÜİK 2024 vehicle statistics, "
         "numbers of taxis and shuttles in Ankara); they are not yet calibrated with a classified count of Eskişehir Road "
         "(see section 6).", SMALL),
       table([
           ["Class", "Share", "Length", "Top speed", "Driver"],
           ["Car", "66.5%", "4.5 m", "180 km/h", "profile of the scenario"],
           ["Light commercial van", "10%", "5.0 m", "144 km/h", "profile"],
           ["Taxi", "4%", "4.6 m", "162 km/h", "profile, professional"],
           ["Shuttle (midibus)", "3%", "8.5 m", "108 km/h", "profile, professional"],
           ["Dolmuş", "1%", "6.5 m", "119 km/h", "profile, professional"],
           ["Motorcycle", "3%", "2.2 m", "180 km/h", "profile"],
           ["Courier motorcycle", "1.5%", "1.9 m", "119 km/h", "profile, professional"],
           ["EGO bus", "3%", "12 m", "70 km/h", "heavy vehicle (law-abiding / reckless)"],
           ["Articulated bus", "1%", "18 m", "70 km/h", "heavy vehicle"],
           ["Truck", "4.5%", "9 m", "90 km/h", "heavy vehicle"],
           ["Semi-trailer", "2.5%", "16.5 m", "80 km/h", "heavy vehicle"],
       ], [4.0, 1.4, 1.4, 2.0, 5.0]),
       Spacer(1, 6),
       P("Driver profiles (summary)", H2),
       table([
           ["", "Calm", "Normal", "Aggressive"],
           ["Desired speed / limit", "1.00", "1.08 (just below the fine)", "1.20"],
           ["Time gap", "1.2 s", "1.0 s", "0.6 s"],
           ["Distracted by a phone", "5%", "10%", "20%"],
           ["Share looking at the crash (new)", "15%", "30%", "50%"],
           ["Notices the closed lane (new)", "300 m", "150 m", "40 m"],
           ["Passing on the right / hogging the left", "no", "sometimes", "always"],
       ], [5.0, 3.0, 4.6, 3.0], align_left_cols=(0,)),
       ]

# --- design
st += [Spacer(1, 8), P("2. How was the crash modelled?", H1)] + bullets([
    "<b>Crash:</b> At the set time the first vehicle(s) in the lane to be closed brake at 7.5 m/s², stop and close the "
    "lane. The lane stays closed until the clearance; SUMO cannot remove these vehicles from the road "
    "(teleport).",
    "<b>Merging:</b> A driver in the closed lane sees the obstacle at their own noticing distance, slows down with a comfortable braking "
    "(2 m/s²) to at most 40 km/h and changes when there is a gap in the open lane. The vehicle keeps SUMO's own safety "
    "checks; the lane change is not forced (forcing raised side collisions ~10 times).",
    "<b>Looking at the crash:</b> From 200 m before to 50 m after the crash every driver decides once. "
    "A driver who looks lowers their speed with a comfortable braking to 55–80% and stays there for 3–6 s; one filming with a phone is 10% slower "
    "and takes twice as long. The speed never falls below 15 km/h. Direction and size of the effect are based on the helicopter measurements of "
    "Knoop et al. (2008); the shares are our assumption.",
    "<b>Clearance:</b> The durations come from accident statistics: one lane 35 min (Atlanta mean 39, median 35 min), "
    "two lanes 45 min (Atlanta 46 min). In 2.6 two lanes are closed for 20 min, then the middle lane opens (the tow truck is still "
    "there), and 15 min later the road opens completely.",
])
st += [P("Scenarios", H2),
       table([
           ["Code", "Case", "Demand (veh/h, per direction)", "Drivers", "Closed", "Map", "Closed for"],
           ["2.1", "one lane, light traffic", "low, ~1,800", "calm", "right / middle / left", "short (10 km)", "35 min"],
           ["2.2", "one lane, medium demand", "medium, ~3,600", "calm", "right / middle / left", "long (30 km)", "35 min"],
           ["2.3", "one lane, aggressive drivers", "medium, ~3,600", "aggressive", "right / middle / left", "short", "35 min"],
           ["2.4", "one lane, heavy mixed traffic", "high, ~4,900–5,000", "mixed", "right / middle / left",
            "long", "35 min"],
           ["2.5", "major crash, two lanes", "high", "mixed", "right+middle / middle+left", "long", "45 min"],
           ["2.6", "staged clearance", "medium-high, ~4,400", "mixed", "right+middle / middle+left", "long",
            "20 min two lanes → 15 min one lane"],
       ], [1.2, 3.5, 2.8, 1.9, 2.6, 1.7, 2.6]),
       Spacer(1, 4),
       P("Mixed drivers = 30% calm, 50% normal, 20% aggressive. The crash starts in minute 20 in the short runs and in minute "
         "40 in the long ones (30 min warm-up on the long map). 2.1 and 2.3 have short queues, so they stayed on the original "
         "10 km map.", SMALL),
       P("Measures", H2),
       table([
           ["Measure", "Meaning"],
           ["Queue", "Road upstream of the crash with a speed below 30 km/h (100 m cells)"],
           ["Queue gone", "Time from the clearance until the slow road before the crash has disappeared "
            "completely (also counts if the queue detaches from the crash and dissolves further back)"],
           ["Recovery", "Speed of the 3 km before the crash returns to 90% of its value before the crash and stays there for 3 min"],
           ["Extra delay (veh·h)", "Total time loss of the crash run − total time loss of the twin with the same seed and no "
            "crash. 1,000 veh·h means that a thousand vehicles lost one hour each."],
           ["Flow past the crash", "Vehicles per hour passing the crash point before and during the closure"],
           ["Opposite direction", "Speed drop, queue and extra delay in the opposite direction at the same place"],
           ["Merges in the last 50 m", "Share of the vehicles leaving the closed lane less than 50 m before the crash"],
           ["Near misses", "Events with a time to collision (TTC) below 1.5 s, in the crash zone, measured on 20% of the "
            "vehicles"],
           ["Moving collision", "SUMO collisions above 7 km/h (whole road)"],
       ], [4.0, 12.2], align_left_cols=(0, 1)),
       ]

# --- results
st += [Spacer(1, 8), P("3. Results table (mean of 10 seeds)", H1),
       P("Queue gone = minutes after the clearance until the queue has disappeared completely; \"not gone\" = still there when the simulation ended. Near misses = TTC < 1.5 s. *Collisions = moving (> 7 km/h), whole road. The queue in the opposite direction is "
         "limited to this value because its map reaches only ~4.2 km upstream of the crash (see limitations).",
         SMALL),
       results_table(), Spacer(1, 8),
       P("How far does the queue reach?", H2),
       P("On the long map Ümitköy is 5.25 km upstream of the crash (km 20.05 on the map; crash at km 25.3). "
         "On the original 10 km map the queues of 2.4 and 2.5 were cut off at the edge, so the road had to be extended."),
       table([
           ["Scenario", "Longest queue", "End of the queue"],
           ["2.2 (medium traffic)", "3.9–4.6 km", "stops ~0.6 km before Ümitköy"],
           ["2.4 (heavy traffic)", "7.1–7.6 km", "<b>passes Ümitköy by 1.9–2.3 km</b> (towards Eskişehir)"],
           ["2.6 (staged clearance)", "6.9 km", "passes Ümitköy by ~1.6 km"],
           ["2.5 (two lanes, 45 min)", "10.9–11.0 km", "<b>passes Ümitköy by ~5.8 km</b>"],
       ], [4.0, 3.5, 8.7], align_left_cols=(2,)),
       ]

# --- figures
W2 = FIG / "category2"
st += [PageBreak(), P("4. Summary figures and their interpretation", H1)]
st += figure("Figure 1 — What does a crash cost?", W2 / "1_crash_impact.png", [
    "<b>How to read:</b> Every colour is a closed lane; every dot one seed, the bar the mean of 10 seeds. "
    "The dots are very close together; the results do not depend on chance (the random seed) and are repeatable.",
    "<b>Queue and delay (top row):</b> Almost zero in light traffic (2.1). 4 km and "
    "400–700 veh·h in medium traffic, 7 km and up to 1,600 veh·h in heavy traffic, 11 km and 2,000 veh·h with two lanes closed (2.5). "
    "Demand and loss are not proportional: while the demand rises ~2.8 times (1,800 → 5,000 veh/h) the delay "
    "rises hundreds of times. The reason is that the queue grows every minute once the capacity of the open lanes is exceeded.",
    "<b>Queue gone (second row, left):</b> 15–21 min in medium, 42–45 min in heavy traffic. The crash lasts "
    "35 min but its effect about 80 min. In 2.5 (✗) the queue was not gone when the simulation ended.",
    "<b>Flow past the crash (second row, right):</b> With calm drivers two open lanes pass ~1,600–2,200 vehicles per "
    "hour; with aggressive drivers (2.3) ~3,500. With one lane left (2.5, 2.6) only 800–1,000 veh/h. "
    "The capacity of the same two lanes changes ~1.7 times with driver behaviour; this shows how much the driver profile "
    "decides in the model.",
    "<b>Opposite direction (third row):</b> The speed drop caused by looking is largest with aggressive drivers (2.3, 18 km/h). "
    "But it becomes a real delay only when the opposite direction is close to capacity (2.4, 2.5): 260–360 veh·h. "
    "In 2.6 the demand is slightly lower, so the same curiosity costs only ~20 veh·h.",
    "<b>Bottom row:</b> In heavy traffic last-moment merging dominates (56–90%). Near misses are highest with aggressive "
    "drivers (2.3) although their queue is the shortest.",
], max_h=16 * cm)
st += figure("Figure 2 — How does the queue grow and dissolve?", W2 / "2_queue_over_time.png", [
    "<b>How to read:</b> x = 0 is the moment the lane closes; the orange area is the time the crash is on the road; the line is the mean of 10 seeds, "
    "the light band the lowest to highest seed. Dashed line: 70 min after the crash no new vehicles enter.",
    "<b>Growth:</b> While the lane is closed the queue grows almost linearly: ~8 km/h in 2.2, ~13 km/h in 2.4, "
    "~15 km/h in 2.5. This speed comes from the difference between the arriving demand and the flow that can pass the crash (shock wave).",
    "<b>Dissolving:</b> The queue does not vanish at once after the clearance. It first detaches from the crash, then dissolves from its front "
    "backwards. In heavy traffic this takes more than 40 minutes, because new vehicles still join its end.",
    "Mind the vertical axis of 2.1 and 2.3: these queues are only 0.1–0.35 km (a few vehicles). 2.5 still has ~1.5 km when the "
    "simulation ends.",
    "Closing the middle lane (orange) gives the longest and slowest-dissolving queue in 2.2 and 2.4.",
], max_h=10 * cm)
st += figure("Figure 3 — Does it matter which lane is closed?", W2 / "3_which_lane.png", [
    "<b>How to read:</b> The number in the cell is the real value; the colour compares the three lanes of the same scenario "
    "(red = worse than the mean of that scenario, blue = better).",
    "In heavier traffic (2.2, 2.4) <b>the middle lane is worst</b>: longest queue, most delay, most last-moment "
    "merges. Vehicles leaving the middle lane push into both sides at once, so both open lanes are disturbed.",
    "In light traffic (2.1) <b>the middle lane is the easiest</b>: drivers can leave to both sides without conflict "
    "(only 3% merge in the last 50 m).",
    "Closing the right lane is the mildest case in heavy traffic and passes the highest flow. Possible reason: "
    "the vehicles forced to merge are slow heavy vehicles, while the fast left and middle lanes keep flowing.",
], max_h=6 * cm)
st += figure("Figure 4 — Looking at the crash", W2 / "4_rubbernecking.png", [
    "<b>Left:</b> Speed in the opposite direction right across from the crash. No lane is closed there, yet the speed falls at the "
    "moment of the crash and stays low until the clearance. In 2.4 and 2.5 it falls once more after the clearance "
    "(~57 km/h): the queue built up by curiosity passes the place in dense traffic after the looking has ended; "
    "~20 min later the speed is back to normal.",
    "<b>Middle:</b> Number of drivers who slow down to look. In the crash direction very few look in heavy traffic, because "
    "they are crawling in the queue anyway (a vehicle below 15 km/h does not slow down to look). In the opposite direction "
    "170–1,100 drivers per run look; most in 2.3 (aggressive drivers look and film more often).",
    "<b>Right:</b> Extra delay in the opposite direction. Near zero in low and medium traffic; 260–360 veh·h in heavy traffic. "
    "This is a second, invisible queue created by curiosity alone.",
    "Comparison with the literature: Knoop et al. (2008) measured that the capacity of the opposite direction halved. Our effect "
    "is milder; their crashes were on faster motorways and very visible scenes.",
], max_h=7 * cm)
st += figure("Figure 5 — Where do drivers leave the closed lane?", W2 / "5_merging.png", [
    "<b>Left:</b> Distance at which every driver class leaves the closed lane (all runs). This panel mixes the "
    "scenarios: most merges of aggressive drivers come from 2.3, which has no queue and where they change lanes early to gain "
    "speed. Use the right panel for a fair comparison.",
    "<b>Right:</b> Share of \"diving in\" within the last 50 m by scenario and driver class. In light traffic (2.1) few merge at the last "
    "moment. When the queue stands (2.2, 2.4, 2.5) 60–98% of most classes, calm drivers included, merge in the last 50 m: "
    "the queue carries everybody to the front, where the lanes merge like a zip. Aggressive drivers are the exception (35–65%): "
    "they force their way out of the closed lane earlier.",
    "Important result: in a queue \"diving in at the last moment\" comes from the traffic itself rather than from the driver's character. "
    "The difference between drivers is visible only in free flow.",
], max_h=7 * cm)
st += figure("Figure 6 — Safety around the crash", W2 / "6_safety.png", [
    "<b>Left:</b> Near misses (TTC < 1.5 s) in the ~1 km before the crash. Aggressive drivers (2.3) have by far the "
    "most although their queue is the shortest: the flow continues at high speed and short gaps.",
    "<b>Middle:</b> SUMO collision records around the crash. They rise with the queue; most are low-speed rear-end "
    "contacts while merging in the queue (usually drivers distracted by a phone).",
    "<b>Right:</b> Moving collisions (> 7 km/h) on the whole road. The dashed line is the twin of the same scenario without a crash. "
    "The crash causes secondary collisions: 1–6 per run in heavy traffic, 5–7 with aggressive drivers; almost "
    "zero in the twins.",
], max_h=7 * cm)

# --- example runs
st += [PageBreak(), P("5. Example runs (seed 1) and their interpretation", H1),
       P("The figures below come from a single run (seed 1). All figures of every scenario are in "
         "<i>figures/&lt;scenario&gt;/uncontrolled_s1/</i>.", SMALL)]
one = lambda sc, f: FIG / sc / "uncontrolled_s1" / f
st += figure("2.4 middle lane — summary of the crash", one("2.4_M", "11_accident.png"), [
    "<b>A (time–space map):</b> Red areas are standing vehicles. The queue grows backwards from the crash at km 25.3 and "
    "passes Ümitköy (dotted line). After the clearance it detaches from the crash and moves backwards while it "
    "dissolves (red band sloping to the right).",
    "<b>B:</b> The queue reached 6.5 km and was completely gone 44 min after the clearance. The flow past the crash fell from "
    "5,424 to 1,957 vehicles per hour. The speed of the 3 km before the crash did not return to 90% of normal until the demand ended.",
    "<b>C:</b> In the opposite direction 484 drivers looked and the speed fell by ~6 km/h. <b>D:</b> 86% of the 236 drivers who left the closed lane "
    "did so in the last 50 m.",
], max_h=10 * cm)
st += figure("2.4 middle lane — time–space map of both directions", one("2.4_M", "1_time_space.png"), [
    "Top, eastbound (crash direction): the queue starts at km 25.3 in minute 40 and reaches back to km ~10 when the crash is "
    "cleared. The change of colour at km ~13 is the real change of the speed limit (110 → 82 km/h).",
    "Bottom, westbound (opposite direction): a red queue grows backwards from the place across from the crash (km 4.2). No "
    "lane is closed; drivers looking at the crash create this queue alone. It reaches the start of the map (km 0, "
    "Söğütözü side), so the real queue in the opposite direction may be longer than we measured.",
], max_h=11 * cm)
st += figure("2.4 middle lane — time–space map per lane", one("2.4_M", "7_lane_time_space.png"), [
    "In the crash direction all three lanes stop together; behind the closed middle lane it is dark red. The open lanes join the queue "
    "too, because vehicles from the closed lane cut into their flow.",
    "In the opposite direction the left lane slows down most: it is next to the median and sees the crash from closest (in line with "
    "the observation of Knoop et al. 2008).",
], max_h=11 * cm)
st += figure("2.4 middle lane — travel times", one("2.4_M", "4_travel_times.png"), [
    "The mean travel time is 39.3 min eastbound (30 km of road) and 10 min westbound. Eastbound it is ~21 min before the crash and "
    "rises to ~44 min for those departing in the minutes after it: the travel time doubles.",
    "Westbound the curiosity raises it as well, from ~7.5 to ~13 min.",
], max_h=6.5 * cm)
st += figure("2.5 right + middle lane — the worst case", one("2.5_RM", "11_accident.png"), [
    "With one lane left only ~1,080 vehicles per hour pass the crash (5,424 before). The queue exceeds 10 km, "
    "detaches after the clearance and dissolves backwards; it is still on the road when the simulation ends.",
    "83% of the merges are in the last 50 m; everybody, calm drivers included, is carried to the front by the queue and merges there.",
], max_h=10 * cm)
st += figure("2.6 right + middle lane — staged clearance", one("2.6_RM", "11_accident.png"), [
    "The dark orange part of panel B is the \"partly open\" period: when the middle lane opens the queue grows more slowly but does "
    "not stop, because the demand is still above the capacity of two lanes. At the full opening the queue is 6.5 km and it is gone in 29 min.",
    "In panel D the merges are more spread out than in 2.5 (44% in the last 50 m): the queue is shorter and moving, "
    "so drivers find gaps and can leave earlier.",
], max_h=10 * cm)
st += figure("2.3 right lane — aggressive drivers", one("2.3_R", "11_accident.png"), [
    "With aggressive drivers the queue is only 0.2 km and the flow past the crash hardly falls (3,570 → 3,550 veh/h).",
    "But panel D has 1,214 merges and 539 near misses: from 450 m on drivers keep changing lanes "
    "and squeeze in. The price of the good flow is safety.",
    "In the opposite direction 1,133 drivers looked and 594 filmed with a phone; the speed fell by 16.7 km/h.",
], max_h=10 * cm)

# --- calibration
st += [PageBreak(), P("6. First comparison with real data", H1),
       P("The project is built as a digital twin: the data is synthetic but every input should copy the real road. At the end of this "
         "week we looked for official sources for the calibration:"),
       ] + bullets([
    "<b>KGM 2024 Traffic and Transport Information</b> (p. 67–70): annual average daily traffic, 5 vehicle classes, mean and 85th-percentile speed "
    "for the D200 sections in Ankara province (200-11, 200-12, 200-13). Section closest to Ankara (200-13): "
    "33,900–40,900 vehicles per day; bus 1.9%, truck 3.3%, <b>semi-trailer 8.0%</b>, heavy vehicles 11% in total. In our mix semi-trailers are "
    "~2.5% and heavy vehicles (truck + semi-trailer) ~7%. But the KGM count is at the entrance of the city; Ümitköy–Söğütözü is a municipal road, "
    "so KGM does not count there.",
    "<b>ABB 2026 report:</b> 37,300–48,670 vehicles per day on Eskişehir Road by number-plate reading on 24–30 December 2025 "
    "(measuring point and direction not given, New Year week).",
    "<b>Peak hour (news source):</b> 1,850–2,100 veh/h/lane at Söğütözü, ~5,550–6,300 veh/h on 3 lanes. "
    "Our \"high\" demand is ~4,900–5,000 veh/h, i.e. a little below reality.",
]) + [P("<b>What does this mean?</b> The real peak demand and share of heavy vehicles seem slightly higher than ours. Both "
        "lower the capacity and lengthen the queue. The queue and delay values of this category are therefore most likely "
        "<b>below</b> reality: the results are on the cautious side. The relative results (which lane is worst, effect of curiosity, "
        "safety price of aggressive drivers) do not change direction because of this.", BOX)]

# --- limitations / next
st += [P("7. Limitations", H1)] + bullets([
    "<b>Not calibrated:</b> Demand levels, vehicle shares and driver parameters are assumptions (section 6).",
    "<b>Main road only:</b> No ramps or junctions. In reality part of the queue would leave at the exits before the crash; "
    "the real queue may be a little shorter. The added 20 km has no junctions either.",
    "<b>The map of the opposite direction is short:</b> It reaches only ~4.2 km upstream of the crash. In heavy traffic "
    "the curiosity queue reaches this edge, so its length and delay are lower bounds.",
    "<b>Sublane model off:</b> SUMO's sublane model (SL2015) created an artificial gridlock at the lane "
    "closure (all lanes at 0 km/h for 10+ min). Without it motorcycles cannot pass between the lanes.",
    "<b>No emergency services:</b> Ambulance, police and upstream warning signs are not modelled.",
    "<b>Collision records:</b> SUMO writes a record in every step while two vehicles touch; moving collisions were therefore "
    "reported separately.",
    "<b>Near misses were measured</b> on 20% of the vehicles and only in the crash zone (memory limit); they cannot be compared directly "
    "with the whole-road values of Category 1.",
    "<b>Teleporting:</b> In 2.5 and 2.6 SUMO removed 1–3 vehicles per run from the road because they were stuck for 10 min; negligible "
    "next to thousands of vehicles.",
    "<b>Car-following model Krauss:</b> It damps small disturbances; IDM/EIDM have not been tried in v2 yet.",
])
st += [P("8. Next steps", H1)] + bullets([
    "Calibration of the model with the vehicle-class shares and speed distributions of KGM 2024; official request to ABB for the junction counts of the "
    "Sustainable Urban Mobility Plan.",
    "Repeat Category 1 with the new vehicle mix; after the calibration rerun Categories 1 and 2 with the same model in one "
    "night (everything is automatic; Category 2 took ~5 hours with 4 parallel runs).",
    "Category 3 (waiting for approval): aggressive merging from junctions and side roads into the main artery. The driver on the side road does not wait "
    "politely but dives onto the main road at the first gap.",
])
st += [P("Sources", H2), P(
    "KGM, 2024 Traffic and Transport Information · ABB, Ankara transport report (2026) · TÜİK motor vehicles 2024 · "
    "EGM traffic statistics 2023 · KTK art. 46 and 51 · Knoop, Hoogendoorn & van Zuylen (2008), Capacity Reduction "
    "at Incidents, TRR 2071 · FHWA / Atlanta / TxDOT studies of incident duration · OpenStreetMap (D200 geometry, ODbL) · "
    "SUMO documentation (sumo.dlr.de). Detailed links: docs/vehicle_and_driver_model.md, docs/accident_model.md.",
    SMALL)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Road Digital Twin — Category 2: Accidents")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm,
                        bottomMargin=1.6 * cm, title="Eskişehir Road — Category 2 accident scenarios, extended summary",
                        author="SUMO Eskişehir Road project")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
