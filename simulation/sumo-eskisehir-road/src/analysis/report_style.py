"""Shared look of the Turkish result papers (reportlab, DejaVu fonts, A4)."""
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


