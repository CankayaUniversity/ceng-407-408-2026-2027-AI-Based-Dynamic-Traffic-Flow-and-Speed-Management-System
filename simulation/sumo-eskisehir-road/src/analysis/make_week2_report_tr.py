"""Week 2 (Category 2, accidents) — extended report in TURKISH, with every summary figure interpreted.

    python3 src/analysis/make_week2_report_tr.py      -> Hafta2_Kaza_Senaryolari_Genis_Ozet.pdf (project root)

The code is English like the rest of the project; only the report text is Turkish (requested for the presentation).
Needs reportlab. Tables come from figures/week2/summary.csv.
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
OUT = ROOT / "Hafta2_Kaza_Senaryolari_Genis_Ozet.pdf"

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
for r in csv.DictReader(open(FIG / "week2" / "summary.csv")):
    try:
        m = float(r["mean"])
    except ValueError:
        m = None
    S[r["scenario"]][r["measure"]] = m


def g(sc, key, fmt="{:.0f}"):
    """Turkish number format: 1.234 thousands, 0,25 decimals; 'dağılmadı' for a queue still there at the end."""
    m = S[sc].get(key)
    if m is None or m != m:
        return "dağılmadı"
    txt = fmt.format(m)
    if "." in txt:
        return txt.replace(".", ",")
    return f"{int(round(m)):,}".replace(",", ".")


def opp(sc):
    m = S[sc].get("extra_delay_opposite_vehh")
    return "–" if m is None else ("≈ 0" if abs(m) < 3 else f"{m:.0f}")


LANE = {"R": "sağ", "M": "orta", "L": "sol", "RM": "sağ + orta", "ML": "orta + sol"}
VARIANTS = [("2.1", "R M L"), ("2.2", "R M L"), ("2.3", "R M L"), ("2.4", "R M L"), ("2.5", "RM ML"), ("2.6", "RM ML")]


def results_table():
    data = [["Kod", "Kapalı<br/>şerit", "En uzun<br/>kuyruk<br/>(km)", "Dağılma<br/>(dk)",
             "Ek gecikme<br/>kaza yönü<br/>(araç·sa)", "Kazadan geçen<br/>akım önce →<br/>sırasında<br/>(araç/sa)",
             "Karşı yön<br/>hız düşüşü<br/>(km/sa) /<br/>kuyruk (km)", "Ek gecikme<br/>karşı yön<br/>(araç·sa)",
             "Son 50 m<br/>birleşme", "Ramak<br/>kala", "Çarpış-<br/>ma*"]]
    for base, vs in VARIANTS:
        for v in vs.split():
            sc = f"{base}_{v}"
            late = S[sc].get("acc_late_merge_share")
            data.append([f"<b>{base}</b>", LANE[v], g(sc, "acc_max_queue_km", "{:.2f}"),
                         g(sc, "acc_queue_dissipation_min"), g(sc, "extra_delay_crash_dir_vehh"),
                         f"{g(sc, 'acc_flow_before_veh_h')} → {g(sc, 'acc_discharge_veh_h')}",
                         f"{g(sc, 'acc_opposite_speed_drop_kmh', '{:.1f}')} / {g(sc, 'acc_opposite_max_queue_km', '{:.1f}')}",
                         opp(sc), f"%{late * 100:.0f}" if late is not None else "–",
                         g(sc, "acc_near_ttc_events"), g(sc, "collisions_moving", "{:.1f}")])
    return table(data, [1.0, 1.7, 1.45, 1.5, 1.75, 2.25, 2.1, 1.75, 1.75, 1.45, 1.45], hstyle=CELLH2)


# ---------------------------------------------------------------- story
st = []

# --- cover / summary
st += [
    P("Ankara Eskişehir Yolu Dijital İkizi", H0),
    P("<b>2. Hafta — Kategori 2: Kazalar ve yol kapanmaları</b><br/>Geniş sonuç özeti ve grafik yorumları · "
      "SUMO 1.28 · 21 senaryo × 10 tohum (seed) = 210 koşu · 14 Aralık 2026", BASE),
    Spacer(1, 6),
    P("Bu belge ne anlatıyor?", H1),
    P("Doğuya giden yönde (Ümitköy → Söğütözü), <b>Ümitköy'ün 5,25 km ilerisinde</b> bir kaza bir veya iki "
      "şeridi kapatıyor. Soru şu: <b>bu kaza yola ne kadara mal oluyor, kuyruk nereye kadar uzuyor, kaza "
      "kaldırıldıktan sonra yol ne zaman normale dönüyor, karşı yöndeki sürücüler kazaya bakarken ne oluyor ve "
      "kapalı şeritteki sürücüler nerede, nasıl birleşiyor?</b>"),
    P("Her kaza koşusunun bir <b>ikizi</b> var: aynı tohum, aynı trafik, aynı sürücüler ama <b>kaza yok</b>. "
      "Aynı tohum aynı araçları aynı anlarda yola çıkardığı için, iki koşunun farkı doğrudan <b>kazanın kendi "
      "maliyetidir</b>; normal yoğunluk bu farka karışmaz. Her senaryo 10 farklı tohumla koşuldu; tablolardaki "
      "değerler 10 tohumun ortalamasıdır."),
    P("<b>Kısa sonuç:</b> Trafik hafifken bir şeridin kapanması neredeyse hiç fark edilmiyor. Trafik "
      "yoğunlaştıkça aynı kaza 7–11 km'lik bir kuyruğa, binlerce araç·saatlik gecikmeye ve kaza kaldırıldıktan "
      "sonra da 40 dakikayı aşan bir toparlanma süresine dönüşüyor. Kapalı şeridin hangisi olduğu, sürücülerin "
      "ne kadar agresif olduğu ve karşı yöndeki merak, sonucu ölçülebilir biçimde değiştiriyor.", BOX),
    P("Ana bulgular", H1),
] + bullets([
    "<b>Her şeyi trafik hacmi belirliyor.</b> Hafif trafikte (2.1) tek şerit kapanması neredeyse bedelsiz: kuyruk "
    "0,1 km'nin altında, ek gecikme 10 araç·saatten az. Orta trafikte ve sakin sürücülerle (2.2) açık kalan iki şerit "
    "akımı taşıyamıyor: ~4 km kuyruk, 400–700 araç·sa. Yoğun trafikte (2.4) kuyruk 7,1–7,6 km, yani "
    "<b>Ümitköy'ü ~2 km geçiyor</b>; gecikme 1.250–1.600 araç·sa, kuyruğun dağılması temizlikten sonra 42–45 dk.",
    "<b>En kötü durum, iki şeridin 45 dk kapanması (2.5):</b> 11 km kuyruk (Ümitköy'ün ~5,8 km gerisi), "
    "~2.000 araç·sa ek gecikme; 10 tohumun hiçbirinde kuyruk simülasyon bitene kadar dağılmadı.",
    "<b>Bir şeridi erken açmak işe yarıyor (2.6).</b> İki şerit kapalıyken orta şerit 20 dk sonra açılınca "
    "kuyruk 6,9 km'de duruyor ve temizlikten ~31 dk sonra tamamen dağılıyor.",
    "<b>Yoğun trafikte kaybedilecek en kötü şerit ortadaki.</b> Kapanan orta şeritten çıkan sürücüler iki yana "
    "birden dalıyor; kazadan geçen akım en düşük, gecikme en yüksek: 2.2'de orta 717 araç·sa, sağ 411 (+%74); "
    "2.4'te orta 1.603, sağ 1.250 (+%28). Hafif trafikte ise tam tersi: orta şerit kaybedilecek en kolay şerit.",
    "<b>Agresif sürücüler akımı sürdürüyor ama çok daha tehlikeli.</b> 2.3, 2.2 ile aynı trafikte ama tüm "
    "sürücüler agresif: kısa takip mesafesiyle iki şerit saatte ~3.500 araç taşıyor, kuyruk yalnızca 0,15–0,35 km. "
    "Buna karşın ramak kala olaylar 4–10 kat (470–570), hareket hâlindeki çarpışmalar koşu başına 5–7 (diğerlerinde ~1).",
    "<b>Karşı yöndeki merak gerçek bir maliyet.</b> Karşı yönde hiçbir şerit kapalı değil, yine de hız "
    "3,5–7 km/sa düşüyor (agresif ve telefonla çeken sürücülerde 18 km/sa). Yoğun trafikte (2.4, 2.5) bu tek başına "
    "3,5–4,2 km'lik bir kuyruk ve 260–360 araç·sa gecikme yaratıyor: kaza yönündeki gecikmenin yaklaşık beşte biri.",
    "<b>Kuyrukta fermuar birleşme.</b> Kuyruk durduğunda kapalı şeritten çıkışların %56–90'ı son 50 metrede "
    "oluyor; sakin sürücüler dahil, çünkü kuyruk herkesi öne kadar taşıyor. Sakin sürücünün erken birleşmesi yalnızca "
    "hafif trafikte görünüyor.",
])

# --- what is new
st += [PageBreak(), P("1. Bu hafta neler eklendi?", H1),
       P("1. haftada (Kategori 1) yalnızca normal trafik vardı: 5 araç sınıfı, kaza yok, 10 km'lik harita. "
         "2. hafta için model ayrı bir kopyada (v2) genişletildi; 1. haftanın sonuçlarına dokunulmadı."),
       table([
           ["Konu", "1. hafta", "2. hafta (v2)"],
           ["Araç sınıfları", "5 sınıf: otomobil %82, motosiklet %4, otobüs %4, kamyon %6, tır %4",
            "<b>11 sınıf:</b> otomobil, hafif ticari (kamyonet), taksi, servis, dolmuş, motosiklet, kurye, "
            "EGO otobüsü, körüklü otobüs, kamyon, tır (oranlar aşağıda)"],
           ["Profesyonel sürücü", "–", "Taksi, dolmuş, servis ve kurye sürücüleri senaryonun agresiflik oranının "
            "iki katı sıklıkta agresif (zaman baskısı)"],
           ["Kazaya bakma", "–", "<b>Her profilde bir yüzde:</b> sakin %15, normal %30, agresif %50; ağır vasıta "
            "%20 (deli ağır vasıta %40). Telefonla oynayan sürücü 1,5 kat sık bakar ve <b>çeker</b> (daha yavaş, "
            "daha uzun). <b>Karşı yönde de</b> bakılıyor."],
           ["Birleşme zamanlaması", "–", "Kapalı şeridi fark etme mesafesi: sakin 300 m, normal 150 m, agresif "
            "40 m, ağır vasıta 250 m, deli ağır vasıta 80 m. Sakin erken ve düzenli çıkar, agresif son anda dalar."],
           ["Kaza senaryoları", "–", "6 senaryo × şerit seçenekleri = <b>16 kaza koşusu</b> (sağ / orta / sol, "
            "iki şerit, kademeli açılma) + <b>5 kazasız ikiz</b>, her biri 10 tohum"],
           ["Yol", "Ümitköy – Söğütözü (~9,3 km)", "Kuyruk haritanın başına dayandığı için doğu yönü "
            "<b>Ümitköy'ün 20 km gerisine</b> uzatıldı: gerçek D200 (Dumlupınar Bulvarı) geometrisi "
            "(OpenStreetMap) ve <b>gerçek hız sınırları</b> (Ümitköy'den geriye ilk 6,9 km 82, ötesi 110 km/sa)"],
           ["Ölçütler", "Hız, akım, yoğunluk, dalga, güvenlik", "+ kuyruk uzunluğu ve büyüme hızı, kuyruğun "
            "dağılması, toparlanma süresi, kazadan geçen akım, karşı yön hız düşüşü ve kuyruğu, bakan/çeken "
            "sürücü sayısı, birleşme mesafesi, <b>ikize göre ek gecikme</b>"],
           ["Güvenlik ölçümü (SSM)", "Bütün yol", "Yalnızca kaza bölgesi (kazadan 2 km önce – 0,5 km sonra ve "
            "karşı yönde aynı nokta): uzun kuyrukta SSM her karşılaşmayı bellekte tutup koşu başına 4 GB'ı aşıyordu"],
           ["Şerit içi (sublane) model", "Açık", "Kategori 2'de kapalı: şerit kapanmasında yapay kilitlenme "
            "yaratıyordu (bkz. sınırlılıklar)"],
           ["Grafikler", "–", "Her grafik hangi soruyu cevapladığını, nasıl okunacağını ve hangi yönün iyi olduğunu "
            "(↑/↓) üzerinde yazıyor; 10 tohumluk 6 özet grafik + koşu başına 9 grafik"],
           ["Kod ve çıktılar", "Kısmen Türkçe", "Tamamen İngilizce (bu rapor sunum için Türkçe)"],
       ], [2.6, 4.2, 9.4], align_left_cols=(1, 2)),
       Spacer(1, 6),
       P("Araç karışımı (v2)", H2),
       P("Oranlar Türkiye ve Ankara istatistiklerine dayanan <b>varsayımlardır</b> (TÜİK 2024 taşıt istatistikleri, "
         "Ankara taksi ve servis sayıları); Eskişehir Yolu'nun sınıflandırılmış sayımıyla henüz kalibre edilmedi "
         "(bkz. bölüm 7).", SMALL),
       table([
           ["Sınıf", "Pay", "Boy", "Azami hız", "Sürücü"],
           ["Otomobil", "%66,5", "4,5 m", "180 km/sa", "senaryonun profilinden"],
           ["Hafif ticari (kamyonet)", "%10", "5,0 m", "144 km/sa", "profil"],
           ["Taksi", "%4", "4,6 m", "162 km/sa", "profil, profesyonel"],
           ["Servis (midibüs)", "%3", "8,5 m", "108 km/sa", "profil, profesyonel"],
           ["Dolmuş", "%1", "6,5 m", "119 km/sa", "profil, profesyonel"],
           ["Motosiklet", "%3", "2,2 m", "180 km/sa", "profil"],
           ["Kurye motosikleti", "%1,5", "1,9 m", "119 km/sa", "profil, profesyonel"],
           ["EGO otobüsü", "%3", "12 m", "70 km/sa", "ağır vasıta (kurala uyan / deli)"],
           ["Körüklü otobüs", "%1", "18 m", "70 km/sa", "ağır vasıta"],
           ["Kamyon", "%4,5", "9 m", "90 km/sa", "ağır vasıta"],
           ["Tır", "%2,5", "16,5 m", "80 km/sa", "ağır vasıta"],
       ], [4.0, 1.4, 1.4, 2.0, 5.0]),
       Spacer(1, 6),
       P("Sürücü profilleri (özet)", H2),
       table([
           ["", "Sakin", "Normal", "Agresif"],
           ["İstenen hız / sınır", "1,00", "1,08 (ceza eşiğinin hemen altı)", "1,20"],
           ["Takip aralığı", "1,2 s", "1,0 s", "0,6 s"],
           ["Telefonla dikkati dağınık", "%5", "%10", "%20"],
           ["Kazaya bakma oranı (yeni)", "%15", "%30", "%50"],
           ["Kapalı şeridi fark etme (yeni)", "300 m", "150 m", "40 m"],
           ["Sağdan geçme / sola yapışma", "yok", "bazen", "sürekli"],
       ], [5.0, 3.0, 4.6, 3.0], align_left_cols=(0,)),
       ]

# --- design
st += [Spacer(1, 8), P("2. Kaza nasıl modellendi?", H1)] + bullets([
    "<b>Kaza:</b> Belirlenen anda kapanacak şeritteki ilk araç(lar) 7,5 m/s² ile frenleyip duruyor ve şeridi "
    "kapatıyor. Şerit, temizlik anına kadar kapalı kalıyor; SUMO bu araçları ışınlayıp (teleport) yoldan "
    "kaldıramıyor.",
    "<b>Birleşme:</b> Kapalı şeritteki sürücü engeli kendi fark etme mesafesinde görüyor, rahat bir frenle "
    "(2 m/s²) en fazla 40 km/sa'e iniyor ve açık şeritte boşluk bulunca geçiyor. Araç SUMO'nun kendi güvenlik "
    "kontrollerini koruyor; şerit değişimi zorla yaptırılmıyor (zorlamak yan çarpışmaları ~10 kat artırıyordu).",
    "<b>Kazaya bakma:</b> Kaza noktasının 200 m önünden 50 m sonrasına kadar her sürücü bir kez karar veriyor. "
    "Bakan sürücü hızını rahat bir frenle %55–80'ine indiriyor, 3–6 s öyle gidiyor; telefonla çeken %10 daha yavaş "
    "ve iki kat uzun. Hız hiçbir zaman 15 km/sa'in altına inmiyor. Etki yönü ve büyüklüğü Knoop ve ark. (2008) "
    "helikopter ölçümlerine dayanıyor; oranlar bizim varsayımımız.",
    "<b>Temizlik:</b> Süreler kaza istatistiklerinden: tek şerit 35 dk (Atlanta ortalaması 39, medyanı 35 dk), "
    "iki şerit 45 dk (Atlanta 46 dk). 2.6'da iki şerit 20 dk kapalı, sonra orta şerit açılıyor (çekici hâlâ "
    "orada), 15 dk sonra yol tamamen açılıyor.",
])
st += [P("Senaryolar", H2),
       table([
           ["Kod", "Durum", "Talep (araç/sa, yön başına)", "Sürücüler", "Kapanan", "Harita", "Kapalı kalma"],
           ["2.1", "tek şerit, sakin trafik", "düşük, ~1.800", "sakin", "sağ / orta / sol", "kısa (10 km)", "35 dk"],
           ["2.2", "tek şerit, orta talep", "orta, ~3.600", "sakin", "sağ / orta / sol", "uzun (30 km)", "35 dk"],
           ["2.3", "tek şerit, agresif sürücüler", "orta, ~3.600", "agresif", "sağ / orta / sol", "kısa", "35 dk"],
           ["2.4", "tek şerit, yoğun karışık trafik", "yüksek, ~4.900–5.000", "karışık", "sağ / orta / sol",
            "uzun", "35 dk"],
           ["2.5", "büyük kaza, iki şerit", "yüksek", "karışık", "sağ+orta / orta+sol", "uzun", "45 dk"],
           ["2.6", "kademeli temizlik", "orta-yüksek, ~4.400", "karışık", "sağ+orta / orta+sol", "uzun",
            "20 dk iki şerit → 15 dk tek şerit"],
       ], [1.0, 3.6, 2.8, 1.6, 2.6, 1.8, 2.6]),
       Spacer(1, 4),
       P("Karışık sürücü = %30 sakin, %50 normal, %20 agresif. Kısa koşularda kaza 20. dakikada, uzun koşularda "
         "40. dakikada başlıyor (uzun haritada ısınma 30 dk). Hafif trafikli 2.1 ve 2.3'ün kuyrukları kısa olduğu "
         "için orijinal 10 km'lik haritada kaldılar.", SMALL),
       P("Ölçütler", H2),
       table([
           ["Ölçüt", "Anlamı"],
           ["Kuyruk", "Kaza noktasından geriye, hızı 30 km/sa'in altında kalan yol (100 m'lik hücreler)"],
           ["Kuyruğun dağılması", "Kaza temizlendikten sonra kaza öncesindeki yavaş yolun tamamen kaybolmasına kadar "
            "geçen süre (kuyruk kazadan kopup geriye doğru da dağılsa sayılır)"],
           ["Toparlanma", "Kazadan önceki 3 km'nin hızının kaza öncesinin %90'ına dönmesi ve 3 dk öyle kalması"],
           ["Ek gecikme (araç·sa)", "Kaza koşusundaki toplam zaman kaybı − aynı tohumlu kazasız ikizdeki toplam "
            "zaman kaybı. 1.000 araç·sa = bin aracın her biri birer saat kaybetti demek."],
           ["Kazadan geçen akım", "Kapanmadan önce ve kapalıyken kaza noktasından saatte geçen araç"],
           ["Karşı yön", "Aynı noktada karşı yöndeki hız düşüşü, kuyruk ve ek gecikme"],
           ["Son 50 m birleşme", "Kapalı şeritten çıkanların kazaya 50 m'den az kala çıkanların payı"],
           ["Ramak kala", "Çarpışmaya kalan sürenin (TTC) 1,5 s'nin altına indiği olaylar, kaza bölgesinde, araçların "
            "%20'si ölçülerek"],
           ["Hareket hâlinde çarpışma", "7 km/sa'in üstündeki SUMO çarpışmaları (bütün yol)"],
       ], [4.0, 12.2], align_left_cols=(0, 1)),
       ]

# --- results
st += [PageBreak(), P("3. Sonuç tablosu (10 tohumun ortalaması)", H1),
       P("Dağılma = kaza temizlendikten kaç dakika sonra kuyruğun tamamen kaybolduğu; \"dağılmadı\" = simülasyon bitene kadar hâlâ vardı. Ramak kala = TTC < 1,5 s. *Çarpışma = hareket hâlinde (> 7 km/sa), bütün yolda. Karşı yön kuyruğu, karşı yön haritasının "
         "kaza noktasından geriye yalnızca ~4,2 km uzaması nedeniyle bu değerle sınırlı (bkz. sınırlılıklar).",
         SMALL),
       results_table(), Spacer(1, 8),
       P("Kuyruk nereye kadar uzanıyor?", H2),
       P("Uzun haritada Ümitköy, kaza noktasının 5,25 km gerisinde (haritada km 20,05; kaza km 25,3)."),
       table([
           ["Senaryo", "En uzun kuyruk", "Kuyruğun sonu"],
           ["2.2 (orta trafik)", "3,9–4,6 km", "Ümitköy'e ~0,6 km kala duruyor"],
           ["2.4 (yoğun trafik)", "7,1–7,6 km", "<b>Ümitköy'ü 1,9–2,3 km geçiyor</b> (Eskişehir yönüne doğru)"],
           ["2.6 (kademeli temizlik)", "6,9 km", "Ümitköy'ü ~1,6 km geçiyor"],
           ["2.5 (iki şerit, 45 dk)", "10,9–11,0 km", "<b>Ümitköy'ü ~5,8 km geçiyor</b>"],
       ], [4.0, 3.5, 8.7], align_left_cols=(2,)),
       Spacer(1, 4),
       P("Bu, yolun uzatılmasının neden gerekli olduğunu gösteriyor: orijinal 10 km'lik haritada 2.4 ve 2.5'in "
         "kuyruğu harita sınırında kesiliyor, araçlar simülasyonun dışında bekliyordu."),
       ]

# --- figures
W2 = FIG / "week2"
st += [PageBreak(), P("4. Özet grafikler ve yorumları", H1)]
st += figure("Grafik 1 — Bir kaza ne kadara mal oluyor?", W2 / "1_crash_impact.png", [
    "<b>Nasıl okunur:</b> Her renk bir kapanan şerit; her nokta bir tohum, çubuk 10 tohumun ortalaması. "
    "Noktalar birbirine çok yakın; yani sonuçlar şansa (rastgele tohuma) bağlı değil, tekrarlanabilir.",
    "<b>Kuyruk ve gecikme (üst sıra):</b> Hafif trafikte (2.1) neredeyse sıfır. Orta trafikte 4 km ve "
    "400–700 araç·sa, yoğun trafikte 7 km ve 1.600 araç·saate kadar, iki şerit kapanınca (2.5) 11 km ve 2.000 araç·sa. "
    "Talep ile kayıp arasındaki ilişki doğrusal değil: talep ~2,8 kat artarken (1.800 → 5.000 araç/sa) gecikme "
    "yüzlerce kat artıyor. Bunun nedeni, açık kalan şeritlerin kapasitesi aşıldığı anda kuyruğun her dakika büyümesi.",
    "<b>Kuyruğun dağılması (ikinci sıra solda):</b> Orta trafikte 15–21 dk, yoğun trafikte 42–45 dk. Yani kaza "
    "35 dk sürse de etkisi yaklaşık 80 dk sürüyor. 2.5'te (✗) kuyruk simülasyon bitene kadar dağılmadı.",
    "<b>Kazadan geçen akım (ikinci sıra sağda):</b> Sakin sürücülerle açık iki şerit saatte ~1.600–2.200 araç "
    "geçirebiliyor; agresif sürücülerle (2.3) ~3.500. Tek şerit kalınca (2.5, 2.6) yalnızca 800–1.000 araç/sa. "
    "Aynı iki şeridin kapasitesi sürücü davranışına göre ~1,7 kat değişiyor; bu, sürücü profilinin modelde ne kadar "
    "belirleyici olduğunu gösteriyor.",
    "<b>Karşı yön (üçüncü sıra):</b> Kazaya bakma kaynaklı hız düşüşü en çok agresif sürücülerde (2.3, 18 km/sa). "
    "Ama bu düşüş ancak karşı yön kapasiteye yakınsa (2.4, 2.5) gerçek bir gecikmeye dönüşüyor: 260–360 araç·sa. "
    "2.6'da talep biraz daha düşük olduğu için aynı merak yalnızca ~20 araç·sa'e mal oluyor.",
    "<b>Alt sıra:</b> Yoğun trafikte son anda birleşme baskın (%56–90). Ramak kala olaylar en çok agresif "
    "sürücülerde (2.3), kuyruk en kısa olmasına rağmen.",
], max_h=16 * cm)
st += figure("Grafik 2 — Kuyruk nasıl büyüyor ve nasıl dağılıyor?", W2 / "2_queue_over_time.png", [
    "<b>Nasıl okunur:</b> x = 0 şeridin kapandığı an; turuncu alan kazanın yolda olduğu süre; çizgi 10 tohumun "
    "ortalaması, açık bant en düşük–en yüksek tohum. Kesikli çizgi: kazadan 70 dk sonra yeni araç girişi bitiyor.",
    "<b>Büyüme:</b> Şerit kapalıyken kuyruk neredeyse doğrusal büyüyor: 2.2'de ~8 km/sa, 2.4'te ~13 km/sa, 2.5'te "
    "~15 km/sa. Bu hız, gelen talep ile kazadan geçebilen akım arasındaki farktan kaynaklanıyor (şok dalgası).",
    "<b>Dağılma:</b> Kaza kaldırılınca kuyruk bir anda kaybolmuyor. Önce kazadan kopuyor, sonra önünden çözülerek "
    "geriye doğru eriyor. Yoğun trafikte bu 40 dakikayı aşıyor, çünkü kuyruğun arkasına hâlâ yeni araç ekleniyor.",
    "2.1 ve 2.3'ün dikey eksenine dikkat: bu kuyruklar yalnızca 0,1–0,35 km (birkaç araç). 2.5 simülasyon "
    "bittiğinde hâlâ ~1,5 km.",
    "Orta şeridin kapanması (turuncu), 2.2 ve 2.4'te en uzun ve en yavaş dağılan kuyruğu veriyor.",
], max_h=10 * cm)
st += figure("Grafik 3 — Hangi şeridin kapandığı önemli mi?", W2 / "3_which_lane.png", [
    "<b>Nasıl okunur:</b> Hücredeki sayı gerçek değer; renk o senaryodaki üç şeridi kendi aralarında "
    "karşılaştırıyor (kırmızı = o senaryonun ortalamasından kötü, mavi = iyi).",
    "Yoğun trafikte (2.2, 2.4) <b>orta şerit en kötüsü</b>: en uzun kuyruk, en çok gecikme, en çok son anda "
    "birleşme. Orta şeritten çıkan araç iki yana birden dalıyor, böylece açık kalan iki şeridin ikisi de bozuluyor.",
    "Hafif trafikte (2.1) tersine <b>orta şerit en kolayı</b>: sürücüler çatışmadan iki yana ayrılabiliyor "
    "(son 50 m'de birleşme yalnızca %3).",
    "Sağ şeridin kapanması yoğun trafikte en hafif olanı ve kazadan en yüksek akımı geçiriyor. Olası neden: "
    "birleşmek zorunda kalanlar yavaş giden ağır vasıtalar, hızlı sol ve orta şeritler ise akmaya devam ediyor.",
], max_h=6 * cm)
st += figure("Grafik 4 — Kazaya bakma", W2 / "4_rubbernecking.png", [
    "<b>Sol:</b> Karşı yönde, kazanın tam karşısındaki hız. Orada hiçbir şerit kapalı değil, yine de hız kaza "
    "anında düşüyor ve temizliğe kadar düşük kalıyor. 2.4 ve 2.5'te temizlikten sonra hız bir kez daha düşüyor "
    "(~57 km/sa): merakın biriktirdiği kuyruk bakma bittikten sonra yoğun hâlde kaza noktasının önünden boşalıyor, "
    "~20 dk sonra hız normale dönüyor.",
    "<b>Orta:</b> Bakmak için yavaşlayan sürücü sayısı. Kaza yönünde yoğun trafikte çok az kişi bakıyor, çünkü "
    "zaten kuyrukta sürünüyorlar (15 km/sa'in altındaki araç bakmak için yavaşlamıyor). Karşı yönde koşu başına "
    "170–1.100 sürücü bakıyor; en çok 2.3'te (agresifler daha sık bakıyor ve çekiyor).",
    "<b>Sağ:</b> Karşı yöne yansıyan ek gecikme. Düşük ve orta trafikte sıfıra yakın; yoğun trafikte 260–360 araç·sa. "
    "Bu, yalnızca meraktan doğan ikinci, görünmez bir kuyruk.",
    "Literatürle karşılaştırma: Knoop ve ark. (2008) karşı yön kapasitesinin yarıya indiğini ölçmüştü. Bizdeki etki "
    "daha hafif; onların kazaları daha yüksek hızlı otoyollarda ve çok görünür sahnelerdeydi.",
], max_h=7 * cm)
st += figure("Grafik 5 — Sürücüler kapalı şeritten nerede çıkıyor?", W2 / "5_merging.png", [
    "<b>Sol:</b> Her sürücü sınıfının kapalı şeritten çıktığı mesafe (bütün koşular). Bu panel senaryoları "
    "karıştırıyor: agresif sürücülerin birleşmelerinin çoğu kuyruğun olmadığı 2.3'ten geliyor, orada da hız için "
    "erkenden şerit değiştiriyorlar. Adil karşılaştırma için sağ paneli kullanın.",
    "<b>Sağ:</b> Senaryo ve sürücü sınıfına göre son 50 m'de \"dalma\" payı. Hafif trafikte (2.1) son anda birleşen "
    "az. Kuyruk durduğunda (2.2, 2.4, 2.5) sakin sürücüler dahil çoğu sınıfın %60–98'i son 50 m'de birleşiyor: "
    "kuyruk herkesi öne kadar taşıyor, şeritler orada fermuar gibi birleşiyor. Agresif sürücüler istisna (%35–65): "
    "kapalı şeritten daha erken, zorlayarak çıkıyorlar.",
    "Önemli sonuç: \"son anda dalma\" kuyrukta sürücü karakterinden çok trafiğin kendisinden kaynaklanıyor. "
    "Sürücü farkı yalnızca akım serbestken görünür.",
], max_h=7 * cm)
st += figure("Grafik 6 — Kaza çevresinde güvenlik", W2 / "6_safety.png", [
    "<b>Sol:</b> Kazadan önceki ~1 km'de ramak kala olaylar (TTC < 1,5 s). Agresif sürücüler (2.3) açık ara en "
    "çok, kuyrukları en kısa olmasına rağmen: akım yüksek hızda ve kısa aralıkla sürüyor.",
    "<b>Orta:</b> Kaza çevresinde SUMO çarpışma kayıtları. Kuyrukla birlikte artıyor; çoğu kuyrukta birleşirken "
    "yaşanan düşük hızlı arkadan sürtünmeler (genelde telefonla dikkati dağınık sürücüler).",
    "<b>Sağ:</b> Bütün yolda hareket hâlindeki (> 7 km/sa) çarpışmalar. Kesikli çizgi aynı senaryonun kazasız ikizi. "
    "Kaza ikincil çarpışmalar doğuruyor: yoğun trafikte koşu başına 1–6, agresif sürücülerde 5–7; ikizlerde ise "
    "neredeyse sıfır.",
], max_h=7 * cm)

# --- example runs
st += [PageBreak(), P("5. Örnek koşular (tohum 1) ve yorumları", H1),
       P("Aşağıdaki grafikler tek bir koşudan (tohum 1). Her senaryonun bütün grafikleri "
         "<i>figures/&lt;senaryo&gt;/uncontrolled_s1/</i> klasöründe.", SMALL)]
one = lambda sc, f: FIG / sc / "uncontrolled_s1" / f
st += figure("2.4 orta şerit — kaza özeti", one("2.4_M", "11_accident.png"), [
    "<b>A (zaman–konum haritası):</b> Kırmızı alan duran araçlar. Kuyruk km 25,3'teki kazadan geriye doğru büyüyor, "
    "Ümitköy'ü (noktalı çizgi) geçiyor. Kaza kaldırılınca kuyruk kazadan kopuyor ve dağılırken geriye doğru "
    "ilerliyor (sağa yatık kırmızı bant).",
    "<b>B:</b> Kuyruk 6,5 km'ye ulaştı ve temizlikten 44 dk sonra tamamen dağıldı. Kazadan geçen akım saatte "
    "5.424'ten 1.957 araca düştü. Kaza öncesi 3 km'nin hızı, talep bitene kadar normalin %90'ına dönmedi.",
    "<b>C:</b> Karşı yönde 484 sürücü baktı, hız ~6 km/sa düştü. <b>D:</b> Kapalı şeritten çıkan 236 sürücünün %86'sı "
    "son 50 m'de çıktı.",
], max_h=10 * cm)
st += figure("2.4 orta şerit — iki yönün zaman–konum haritası", one("2.4_M", "1_time_space.png"), [
    "Üstte doğu yönü (kaza yönü): kuyruk 40. dakikada km 25,3'ten başlıyor ve kaza kaldırıldığında km ~10'a kadar "
    "uzanıyor. km ~13'teki renk değişimi gerçek hız sınırı değişimi (110 → 82 km/sa).",
    "Altta batı yönü (karşı yön): kaza noktasının karşısından (km 4,2) geriye doğru kırmızı bir kuyruk var. Hiçbir "
    "şerit kapalı değil; bu kuyruğu tek başına kazaya bakan sürücüler yaratıyor. Kuyruk haritanın başına (km 0, "
    "Söğütözü tarafı) dayanıyor, yani gerçek karşı yön kuyruğu ölçtüğümüzden daha uzun olabilir.",
], max_h=11 * cm)
st += figure("2.4 orta şerit — şerit şerit zaman–konum haritası", one("2.4_M", "7_lane_time_space.png"), [
    "Kaza yönünde üç şerit birlikte duruyor; kapalı orta şeridin arkası koyu kırmızı. Açık şeritler de kuyruğa "
    "katılıyor, çünkü kapalı şeritten çıkan araçlar onların akımını kesiyor.",
    "Karşı yönde en çok sol şerit yavaşlıyor: refüje bakan ve kazayı en yakından gören şerit bu (Knoop ve ark. "
    "2008'in gözlemiyle uyumlu).",
], max_h=11 * cm)
st += figure("2.4 orta şerit — seyahat süreleri", one("2.4_M", "4_travel_times.png"), [
    "Doğu yönünde ortalama seyahat süresi 39,3 dk (30 km'lik yol), batı yönünde 10 dk. Kaza öncesinde doğu yönünde "
    "~21 dk olan süre, kazadan sonraki dakikalarda yola çıkanlar için ~44 dk'ya çıkıyor: süre iki katına çıkıyor.",
    "Batı yönünde de merak yüzünden süre ~7,5 dk'dan ~13 dk'ya yükseliyor.",
], max_h=6.5 * cm)
st += figure("2.5 sağ + orta şerit — en kötü durum", one("2.5_RM", "11_accident.png"), [
    "Tek şerit kaldığı için kazadan saatte yalnızca ~1.080 araç geçiyor (önce 5.424). Kuyruk 10 km'yi aşıyor ve "
    "temizlikten sonra kopup geriye doğru eriyor; simülasyon bittiğinde hâlâ yolda.",
    "Birleşenlerin %83'ü son 50 m'de; sakin sürücüler dahil herkes kuyrukla öne taşınıp orada birleşiyor.",
], max_h=10 * cm)
st += figure("2.6 sağ + orta şerit — kademeli temizlik", one("2.6_RM", "11_accident.png"), [
    "B panelindeki koyu turuncu bölüm \"kısmen açık\" dönem: orta şerit açılınca kuyruğun büyümesi yavaşlıyor ama "
    "durmuyor, çünkü talep iki şeridin kapasitesinden hâlâ yüksek. Tam açılışta kuyruk 6,5 km ve 29 dk'da dağılıyor.",
    "D panelinde birleşmeler 2.5'e göre daha yayılmış (son 50 m'de %44): kuyruk daha kısa ve hareketli, "
    "sürücüler boşluk bulup daha erken çıkabiliyor.",
], max_h=10 * cm)
st += figure("2.3 sağ şerit — agresif sürücüler", one("2.3_R", "11_accident.png"), [
    "Agresif sürücülerle kuyruk yalnızca 0,2 km ve kazadan geçen akım neredeyse hiç düşmüyor (3.570 → 3.550 araç/sa).",
    "Ama D panelinde 1.214 birleşme ve 539 ramak kala olay var: sürücüler 450 m'den itibaren sürekli şerit "
    "değiştiriyor ve araya sıkışıyor. Akıcılığın bedeli güvenlik.",
    "Karşı yönde 1.133 sürücü baktı, 594'ü telefonla çekti; hız 16,7 km/sa düştü.",
], max_h=10 * cm)

# --- calibration
st += [PageBreak(), P("6. Gerçek veriyle ilk karşılaştırma", H1),
       P("Proje bir dijital ikiz olarak kuruluyor: veri sentetik ama her girdi gerçek yolu kopyalamalı. Bu haftanın "
         "sonunda kalibrasyon için resmî kaynaklar araştırıldı:"),
       ] + bullets([
    "<b>KGM 2024 Trafik ve Ulaşım Bilgileri</b> (s. 67–70): D200'ün Ankara ili kesimleri (200-11, 200-12, 200-13) "
    "için yıllık ortalama günlük trafik, 5 araç sınıfı, ortalama ve %85'lik hız. Ankara'ya en yakın kesim (200-13): "
    "günde 33.900–40.900 araç; otobüs %1,9, kamyon %3,3, <b>tır %8,0</b>, ağır taşıt toplam %11. Bizim karışımda tır "
    "~%2,5, ağır taşıt (kamyon + tır) ~%7. Ancak KGM sayımı şehir girişinde; Ümitköy–Söğütözü belediye yolu olduğu "
    "için KGM orayı saymıyor.",
    "<b>ABB 2026 raporu:</b> Eskişehir Yolu'nda 24–30 Aralık 2025'te plaka okumayla günde 37.300–48.670 araç "
    "(ölçüm noktası ve yön belirtilmemiş, yılbaşı haftası).",
    "<b>Zirve saat (haber kaynağı):</b> Söğütözü'nde 1.850–2.100 araç/sa/şerit, 3 şeritte ~5.550–6.300 araç/sa. "
    "Bizim \"yüksek\" talebimiz ~4.900–5.000 araç/sa, yani gerçeğin biraz altında.",
]) + [P("<b>Ne anlama geliyor?</b> Gerçek zirve talebi ve ağır taşıt payı bizimkinden biraz yüksek görünüyor. İkisi "
        "de kapasiteyi düşürüp kuyruğu uzatır. Bu yüzden bu haftanın kuyruk ve gecikme değerleri büyük olasılıkla "
        "gerçeğin <b>altında</b>: sonuçlar temkinli tarafta. Göreli sonuçlar (hangi şerit kötü, merakın etkisi, "
        "agresif sürücünün güvenlik bedeli) bu farkla yön değiştirmez.", BOX)]

# --- limitations / next
st += [P("7. Sınırlılıklar", H1)] + bullets([
    "<b>Kalibre edilmemiş:</b> Talep seviyeleri, araç oranları ve sürücü parametreleri varsayım (bölüm 6).",
    "<b>Yalnızca ana yol:</b> Rampa ve kavşak yok. Gerçekte kuyruğun bir kısmı kazadan önceki çıkışlardan ayrılır; "
    "gerçek kuyruk biraz daha kısa olabilir. Uzatılan 20 km'de de kavşak yok.",
    "<b>Karşı yön haritası kısa:</b> Karşı yön, kaza noktasından geriye yalnızca ~4,2 km uzanıyor. Yoğun trafikte "
    "merak kuyruğu bu sınıra dayanıyor, yani karşı yön kuyruğu ve gecikmesi alt sınır.",
    "<b>Şerit içi model kapalı:</b> SUMO'nun şerit içi modeli (SL2015) şerit kapanmasında yapay bir kilitlenme "
    "yaratıyordu (bütün şeritler 10+ dk 0 km/sa). Kapatılınca motosikletler şerit arasından geçemiyor.",
    "<b>Ekip yok:</b> Ambulans, polis, yukarıda uyarı levhası modellenmedi.",
    "<b>Çarpışma kayıtları:</b> SUMO iki araç temas ettikçe her adımda kayıt düşüyor; bu yüzden hareket hâlindeki "
    "çarpışmalar ayrıca raporlandı.",
    "<b>Ramak kala ölçümü</b> araçların %20'siyle ve yalnızca kaza bölgesinde (bellek sınırı); 1. haftanın bütün yol "
    "değerleriyle doğrudan karşılaştırılamaz.",
    "<b>Işınlanma:</b> 2.5 ve 2.6'da SUMO koşu başına 1–3 aracı 10 dk sıkışık kaldığı için yoldan kaldırdı; binlerce "
    "araç yanında ihmal edilebilir.",
    "<b>Takip modeli Krauss:</b> Küçük bozulmaları sönümler; IDM/EIDM v2'de henüz denenmedi.",
])
st += [P("8. Sonraki adımlar", H1)] + bullets([
    "KGM 2024 araç sınıfı oranları ve hız dağılımlarıyla modelin kalibrasyonu; ABB'den Sürdürülebilir Ulaşım Ana "
    "Planı kavşak sayımlarının resmî yazıyla istenmesi.",
    "1. haftanın yeni araç karışımıyla tekrarı; kalibrasyondan sonra 1. ve 2. haftanın aynı modelle bir gecede "
    "yeniden koşulması (her şey otomatik; 2. hafta 4 paralel koşuyla ~5 saat sürdü).",
    "3. hafta (onay bekliyor): kavşak ve yan yollardan ana artere agresif birleşme. Yan yoldaki sürücü kibarca "
    "beklemiyor, boşluk bulduğu anda ana yola dalıyor.",
])
st += [P("Kaynaklar", H2), P(
    "KGM, 2024 Trafik ve Ulaşım Bilgileri · ABB, Ankara ulaşım raporu (2026) · TÜİK motorlu kara taşıtları 2024 · "
    "EGM trafik istatistikleri 2023 · KTK md. 46 ve 51 · Knoop, Hoogendoorn & van Zuylen (2008), Capacity Reduction "
    "at Incidents, TRR 2071 · FHWA / Atlanta / TxDOT kaza süresi çalışmaları · OpenStreetMap (D200 geometrisi, ODbL) · "
    "SUMO belgeleri (sumo.dlr.de). Ayrıntılı bağlantılar: docs/vehicle_and_driver_model.md, docs/accident_model.md.",
    SMALL)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Yolu Dijital İkizi — 2. Hafta: Kazalar")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"sayfa {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm,
                        bottomMargin=1.6 * cm, title="Eskişehir Yolu — 2. Hafta kaza senaryoları geniş özet",
                        author="SUMO Eskişehir Yolu projesi")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
