"""Week 3 (Category 3, junctions and side roads) — results paper in TURKISH with every figure interpreted.

    python3 src/analysis/make_week3_report_tr.py      -> Hafta3_Kavsak_ve_Yan_Yollar_Sonuc_Kagidi.pdf (project root)

The code is English like the rest of the project; only the report text is Turkish (for the weekly presentation).
Needs reportlab. Table values come from figures/week3/summary.csv.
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
OUT = ROOT / "Hafta3_Kavsak_ve_Yan_Yollar_Sonuc_Kagidi.pdf"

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
F3 = FIG / "week3"
S = defaultdict(dict)
for r in csv.DictReader(open(F3 / "summary.csv")):
    S[r["scenario"]][r["measure"]] = float(r["mean"])


def g(sc, key, fmt="{:.0f}"):
    txt = fmt.format(S[sc][key])
    return txt.replace(".", ",") if "." in txt else f"{int(round(S[sc][key])):,}".replace(",", ".")


def results_table():
    rows = [["Kod", "Durum", "İkizi", "Gecikme (sn/araç)<br/>ikiz → senaryo", "Ana yol hızı (km/sa)<br/>ikiz → senaryo",
             "Tıkalı yol<br/>(km)", "Yan yolda<br/>bekleme (sn)", "Hareketli<br/>çarpışma", "Ramak<br/>kala*"]]
    for c, t, what, tw in (("3.1", "3.1_main", "hafif trafik, sakin", "yan yol yok"), ("3.2", "3.2_main", "normal trafik, karma", "yan yol yok"),
                           ("3.3", "3.3_main", "yan yollardan yoğun giriş, karma", "yan yol yok"),
                           ("3.4", "3.4_main", "zirve, agresif", "yan yol yok"),
                           ("3.5", "3.5_open", "zirve, iki çıkış yolu tıkanıyor", "çıkışlar açık"),
                           ("3.6", "3.2", "normal + yan yoldan ani dalga", "dalga yok")):
        rows.append([f"<b>{c}</b>", what, tw, f"{g(t, 'mean_delay_s')} → <b>{g(c, 'mean_delay_s')}</b>",
                     f"{g(t, 'speed_both')} → <b>{g(c, 'speed_both')}</b>", g(c, "mean_jam_km", "{:.1f}"), g(c, "ramp_delay_s"),
                     f"{g(t, 'collisions_moving')} → {g(c, 'collisions_moving')}", g(c, "near_misses")])
    return table(rows, [1.0, 3.3, 1.9, 2.5, 2.5, 1.4, 1.7, 2.1, 1.5], align_left_cols=(1, 2))


# ---------------------------------------------------------------- story
st = [
    P("Ankara Eskişehir Yolu Dijital İkizi", H0),
    P("<b>3. Hafta — Kategori 3: Kavşaklar ve yan yollar</b><br/>Sonuç kağıdı, grafik yorumları ve sınırlılıklar · SUMO 1.28 · "
      "205 koşu · 20 Aralık 2026"),
    Spacer(1, 6),
    P("Bu hafta ne sorduk?", H1),
    P("İlk iki haftada yalnız ana yol vardı. Bu hafta Ümitköy ile Söğütözü arasındaki <b>gerçek kavşaklar ve yan yollar</b> eklendi: iki yönde "
      "toplam 27 katılım ve 27 çıkış. Sorular: <b>Trafik ne zaman oluyor? Simülasyonda nasıl gelişti? Çözümü ne? Yolu segmentlere "
      "ayırıp her segmente ayrı hız versek ne değişir?</b>"),
    Spacer(1, 5),
    P("<b>Kısa sonuç:</b> Ana yoldaki araç sayısı aynı kalsa bile yan yollardan yoğun giriş olunca ortalama gecikme 29 saniyeden "
      "558 saniyeye çıkıyor, hız 80'den 12 km/sa'e düşüyor. Tıkanıklık kavşakların birleşme noktalarında başlıyor ve geriye doğru büyüyor. "
      "Segment bazlı hız kontrolü gecikmeyi %5–9 azaltıyor ama kapasitesi aşılmış yolu açamıyor.", BOX),
    P("Ana bulgular", H1),
] + bullets([
    "<b>Belirleyici olan yan yollar.</b> Hafif ve normal trafikte (3.1, 3.2) yan yolların bedeli yok denecek kadar az. Yoğun girişte (3.3) "
    "yol saatin çoğunda tıkalı.",
    "<b>Yol yavaş yavaş değil, birden tıkanıyor.</b> Akıcı durum ile tıkalı durum arasında saatte yalnızca ~600 araç fark var.",
    "<b>Tıkanıklık yoğun saatten uzun sürüyor.</b> Gün boyu koşuda sabah talebi 09:00'dan sonra düşüyor, ama Ümitköy → Söğütözü yönü ancak "
    "11:15 civarında normale dönüyor.",
    "<b>Yan yollar boşalıyor,</b> ta ki ana yol dolana kadar. 3.1, 3.2, 3.4 ve 3.6'da yan yoldan gelen araçların tamamı giriyor ve ortalama 1–2 sn bekliyor.",
    "<b>Segment hız kontrolü biraz yardım ediyor:</b> 3.3'te gecikme %9, hareketli çarpışma %20 azalıyor. Zirve saatte ise yan yoldakiler 8 sn "
    "daha fazla bekliyor.",
    "<b>Hayalet fren:</b> kaza ve kavşak olmadan, tek bir aracın 90'dan 80 km/sa'e hafifçe yavaşlaması, 25 m aralıkla giden 120 araçtan "
    "ortalama 16'sını tamamen durduruyor. 2 saniyelik takip mesafesinde kimse durmuyor.",
])
st += [PageBreak(), P("1. Yol ve deney düzeni", H1)]
st += figure("Harita — gerçek kavşaklar ve yan yollar", F3 / "0_map.png", [
    "Şerit sayıları, uzunluklar ve virajlar OpenStreetMap'ten. Siyah ana yol, mavi katılan yollar, turuncu çıkışlar.",
    "Büyük rampaların arkasında en az 600 m gerçek yol bırakıldı, böylece yan yoldaki kuyruk da görünüyor.",
], max_h=6 * cm)
st += bullets([
    "<b>Koşular:</b> 13 senaryo × 10 tohum, 06:00–22:00 arası bütün bir gün × 3 tohum, ana yol ve yan yol hacminin 24 birleşimi × 3 tohum.",
    "<b>İkiz:</b> her senaryonun aynı tohumla, incelenen etki olmadan koşulmuş bir eşi var. Aradaki fark o etkinin maliyeti.",
    "<b>Önceki haftalardan gelenler:</b> 11 araç sınıfı, sakin / normal / agresif sürücüler, kural dışı ağır vasıta, telefonla oynayan sürücüler, "
    "ramak kala ve çarpışma ölçümü.",
    "<b>Sürücüler birleşirken beklemiyor:</b> ivmelenme şeridini kullanıp bulduğu ilk boşluğa giriyor, şeridin sonunda fermuar gibi sırayla "
    "geçiyor. Yanlış şeritte kalan sürücü birkaç saniye sonra zorla giriyor ya da çıkışını kaçırıp devam ediyor.",
    "<b>Günlük ufak frenler:</b> her yönde 1–3 dakikada bir sürücü sebepsiz yavaşlıyor (varsayım).",
])
st += [PageBreak(), P("2. Sonuç tablosu (10 tohumun ortalaması)", H1), results_table(), Spacer(1, 5),
       P("Tıkalı yol = 30 km/sa'in altındaki yolun saat boyunca ortalama uzunluğu, iki yön toplamı. Hareketli çarpışma = 7 km/sa'in üstünde. "
         "*Ramak kala = çarpışmaya 1,5 saniyeden az kalan karşılaşma, araçların %10'unda ölçüldü.", SMALL), Spacer(1, 6)]
st += figure("Grafik 1 — Yan yollar ana yola neye mal oluyor?", F3 / "1_impact.png", [
    "<b>Nasıl okunur:</b> gri ikiz, mavi senaryo; çubuk ortalama, her nokta bir tohum.",
    "<b>3.3:</b> ana yola giren araç aynı, fark yalnız yan yollar. Gecikme yaklaşık 19 katına çıkıyor.",
    "<b>3.4'te noktalar çok dağınık:</b> aynı trafikte gecikme 26 ile 193 sn arasında değişiyor. Yol tam sınırda; küçük bir olay "
    "tıkanıp tıkanmayacağını belirliyor. Bu yüzden tek koşuya bakıp karar verilemez.",
    "<b>3.5:</b> zirve saat çıkışlar açıkken de tıkalı (353 sn). İki çıkışın tıkanması buna 64 sn (%18) ekliyor.",
], max_h=11.5 * cm)
st += [PageBreak(), P("3. Trafik ne zaman oluyor?", H1)]
st += figure("Grafik 5 — Hacme ve saate göre", F3 / "5_when.png", [
    "<b>Üst (hacim):</b> yan yollar azken ana yol saatte 4.800 araca kadar akıyor (50 sn gecikme), 5.400'de tıkanıyor (139 sn). Yan yollar "
    "yoğunsa sınır 3.600–4.200'e iniyor. Yan yollar çok yoğunsa ana yol boşken bile (2.400) tıkanıyor.",
    "<b>Orta (saat):</b> Söğütözü yönü yaklaşık 08:15–11:00 arasında 40 km/sa'in altında, en düşük 18 km/sa (09:20). Ümitköy yönü "
    "17:45–21:00 arasında, en düşük 17 km/sa (19:10). Öğlen iki yön de 81–82 km/sa.",
    "<b>Alt (güvenlik):</b> ramak kala olaylar tıkanıklıkla birlikte geliyor: öğlen 15 dakikada 20'den az, akşam 1.100'e kadar.",
    "<b>Dikkat:</b> günün saatlik şekli bizim varsayımımız. Yayımlanmış yoğun saatlere (07:30–09:30, 17:30–19:30) ve ABB'nin günlük sayımına göre "
    "kuruldu. TomTom'un Ankara 2025 yoğun saat hızı 20,9 km/sa, bizim değerlerimiz buna yakın.",
], max_h=14.5 * cm)
st += [PageBreak(), P("4. Trafik simülasyonlarda nasıl gelişti?", H1)]
st += figure("Grafik 2 — Tıkanıklık yolda nasıl yayılıyor?", F3 / "2_time_space.png", [
    "<b>Nasıl okunur:</b> yatay zaman, dikey yol; koyu kırmızı duran trafik. Araçlar yukarı doğru gider, kırmızı alan aşağı doğru büyür.",
], max_h=20 * cm)
st += [PageBreak()] + bullets([
    "<b>1. Başlangıç:</b> katılan araçla birlikte akım, birleşmeden sonraki şeritlerin taşıyabileceğini aşıyor; hız ilk orada düşüyor. "
    "Söğütözü yönünde Ümitköy (km 0,6), Bilkent (km 4,5–5,0) ve ODTÜ öncesi (km 5,9); Ümitköy yönünde Bilkent (km 4,3) ve toplayıcı yolun "
    "geri bağlandığı yer (km 5,5).",
    "<b>2. Büyüme:</b> arkadan gelenler kuyruğa ekleniyor, kuyruk geriye uzuyor. Birleşmenin ilerisi ise neredeyse boş.",
    "<b>3. Birleşme:</b> kuyruk bir önceki kavşağa ulaşınca onun giriş ve çıkışlarını da kapatıyor; iki ayrı tıkanıklık tek parça oluyor.",
    "<b>4. Yan yollara taşma:</b> 3.3'te yan yol talebinin %19'u bir saat içinde giremiyor, ODTÜ'deki kuyruk 1,3 km'ye çıkıyor.",
])
st += figure("Grafik 3 — Nerede tıkanıyor?", F3 / "3_where.png", [
    "Her sütun 500 m'lik bir segment, sayı o segmentin zamanın yüzde kaçında tıkalı olduğu (40 km/sa altı).",
    "En kötü segmentler doğu yönünde S9–S12 (toplayıcı yol – Bilkent – ODTÜ öncesi), batı yönünde S9–S11. Söğütözü tarafı hiçbir senaryoda tıkanmıyor.",
    "Bu tablo, hız kontrolünün ve MARL ajanlarının önce nereye odaklanması gerektiğini gösteriyor.",
], max_h=7 * cm)
st += figure("Grafik 4 — Yan yollar boşalıyor mu?", F3 / "4_ramps.png", [
    "Sol: gelen aracın yüzde kaçı ana yola girebildi. Orta: girene kadar ortalama bekleme. Sağ: en uzun kuyruk.",
    "3.1, 3.2, 3.4 ve 3.6'da bütün yan yollar %100 boşalıyor. 3.3'te ODTÜ rampaları gelen aracın yalnız %46'sını, toplayıcı yol %52'sini geçirebiliyor.",
    "Sebep sürücünün kibarca beklemesi değil: ana yol dolu ve girecek boşluk yok.",
], max_h=10.5 * cm)
st += figure("Grafik 6 — Bir olayın etkisi ne kadar sürüyor?", F3 / "6_over_time.png", [
    "<b>3.5 (üst):</b> ODTÜ çıkışı 20 dk tıkanınca doğu yönünde fark, çıkış açıldıktan sonra da kapanmıyor. Batıda Bilkent çıkışının etkisi neredeyse yok, "
    "çünkü orası zaten tıkalı.",
    "<b>3.6 (alt):</b> 10 dakikalık ani dalganın etkisi doğuda ~20, batıda ~35 dakika sürüyor. Kısa bir olay kendisinden 2–3 kat uzun iz bırakıyor.",
], max_h=9 * cm)
st += [PageBreak(), P("5. Çözüm: yolu segmentlere ayırmak", H1),
       P("Yol yaklaşık 500 metrelik <b>36 segmente</b> ayrıldı (yön başına 18). Her 60 saniyede bir her segmente ayrı hız sınırı verilebiliyor. Fikir: "
         "aracı tıkanıklığa <b>varmadan önce</b> yavaşlatmak, böylece tıkanan yere daha az araç varsın ve sert fren azalsın. Bir adımda en "
         "fazla 10 km/sa değişim, komşu segmentler arasında en fazla 20 km/sa fark var.")]
st += figure("Grafik 7 — Aynı trafik, kontrollü ve kontrolsüz", F3 / "7_solutions.png", [], max_h=7.6 * cm)
st += [table([
    ["Aynı tohumların farkı<br/>(parantez: %95 güven aralığı)", "3.3 yoğun yan yol girişi", "Zirve saat (3.5_open)"],
    ["Gecikme", "<b>−49 sn</b> [−71, −26] · −%9", "<b>−18 sn</b> [−29, −7] · −%5"],
    ["Hareketli çarpışma", "<b>−25</b> [−36, −13] · −%20", "−10 [−21, +1] · −%15, kesin değil"],
    ["Ramak kala", "−%7", "<b>+%4 (kötüleşti)</b>"],
    ["Yan yolda bekleme", "−9 sn · −%7", "<b>+8 sn · +%22 (kötüleşti)</b>"],
], [4.5, 5.8, 5.8], align_left_cols=(0,)), Spacer(1, 6)]
st += figure("Grafik 7b — Zirve saatte zaman–yol görünümü", F3 / "7b_solutions_time_space.png", [
    "Kontrollü hâlde (alt) kuyruğun önünde açık turuncu bir alan var: araçlar oraya yavaşlayarak geliyor. Koyu kırmızı alan ise hemen hemen aynı.",
], max_h=6.2 * cm)
st += [Spacer(1, 5), P("<b>Yorum:</b> Basit hız kuralı yer açamaz. Gelen araç birleşmenin geçirebileceğinden fazlaysa kuyruk kalır. Ayrıca kural ancak hız düştükten sonra "
         "tepki veriyor. Bu sonuç, sonraki aşamadaki <b>MARL ajanlarının geçmesi gereken taban çizgisi</b>: ajanlar daha erken davranabilir, komşu "
         "segmentleri birlikte yönetebilir ve yan yoldaki beklemeyi de hesaba katabilir.", BOX)]
st += [PageBreak(), P("6. Genel tez: hayalet fren", H1)]
st += figure("Grafik 8 — Tek bir hafif fren", F3 / "8_phantom_jam.png", [
    "<b>Deney:</b> tek şeritte 120 otomobil. İlk araç 3 saniyeliğine 90'dan 80 km/sa'e iniyor ve devam ediyor. Kaza yok, kavşak yok.",
    "<b>25 m aralık (sol üst):</b> her sürücü öndekinden biraz daha sert frenliyor; dalga geriye doğru büyüyor ve ortalama 16,4 araç tamamen duruyor.",
    "<b>52 m aralık (2 saniye):</b> dalga sönüyor, duran araç yok.",
    "<b>Çözümler:</b> otonom araç payı %5'te 11,3, %10'da 2,8, %20'de 0 araç duruyor. Segment hız kontrolü de duran aracı sıfırlıyor.",
    "<b>Önemli ayrım:</b> hız kontrolü <b>dalgaya</b> karşı çok işe yarıyor, <b>kapasitesi aşılmış kavşağa</b> karşı az. İki tür trafiğin çözümü farklı.",
], max_h=11 * cm)
st += [PageBreak(), P("7. Örnek koşular (tohum 1)", H1)]
st += figure("3.3 — yan yollardan yoğun giriş", FIG / "3.3" / "uncontrolled_s1" / "1_overview.png", [
    "Üstte hız haritası, altta en uzun dört yan yol kuyruğu. Yan yol kuyrukları, ana yoldaki kırmızı alan o kavşağa ulaşınca hızla uzuyor.",
], max_h=9 * cm)
st += figure("3.6 — yan yoldan ani dalga", FIG / "3.6" / "uncontrolled_s1" / "1_overview.png", [
    "Dalga 25. dakikada başlıyor. Tıkanıklık birkaç yüz metrede kalıyor ve kendiliğinden dağılıyor, çünkü yolun geri kalanında boş kapasite var.",
], max_h=9 * cm)
st += [PageBreak(), P("8. Sınırlılıklar", H1)] + bullets([
    "<b>Rampa sayımı yok.</b> Yan yollardaki araç sayıları ve çıkışların payı varsayım. Bu hafta sonucu en çok bunların belirlediği görüldü; en değerli "
    "sonraki adım gerçek kavşak sayımı bulmak (ABB).",
    "<b>Günün saatlik şekli varsayım.</b> Saatler ancak bu varsayım kadar doğru.",
    "<b>İvmelenme şeritleri</b> (180 m) ve sonundaki fermuar geçiş, haritada olmayan yerlerde varsayım.",
    "<b>Motosikletler süzülmüyor.</b> Trafikte varlar (%3 motosiklet, %1,5 kurye) ama kuyrukta araçların arasından geçmeyip otomobil gibi bekliyorlar. "
    "SUMO'nun hazır çözümü bu yolu yapay olarak kilitliyor. Çalışan bir çözüm hazırlandı ve 4. haftadan itibaren kullanılıyor.",
    "<b>Trafik ışığı, durak, yaya ve kaza yok.</b> Yan yoldan araçlar ışıktan çıkan gruplar hâlinde değil, rastgele geliyor; otobüs ve dolmuş durakta durmuyor.",
    "<b>Çok uzun bekleyen tek tük araçlar var.</b> En yoğun bir saatlik koşularda bir araç çatal önünde 10, gün boyu koşuda 14 dakikaya kadar durabiliyor. "
    "3.3'te sürücülerin %2,6'sı çıkışını kaçırıyor. SUMO bir saatlik koşularda 0–3, gün boyu koşularda 7–29 sıkışmış aracı yoldan kaldırdı.",
    "<b>Çarpışma sayıları</b> SUMO'nun temas kayıtlarıdır; senaryoları karşılaştırmak için kullanılır, gerçek kaza tahmini değildir.",
    "<b>Kuyruk haritanın başına dayanıyor</b> (Ümitköy). 3.3 ve 3.5'in gecikmesi bu yüzden alt sınır.",
    "<b>Hayalet fren deneyi</b> tek şerit ve yalnız otomobil. 25 m aralıkta ilk fren olmasa da hız yavaşça düşüyor; duran araçlar ancak 100. araçtan sonra başlıyor.",
    "<b>Tek bir kontrol kuralı denendi</b> ve bütün sürücülerin yeni sınıra uyduğu varsayıldı.",
])
st += [P("9. Veri seti ve sonraki adım", H1)] + bullets([
    "<b>MARL / ANN veri seti:</b> dataset_category3.csv.gz, 610.200 satır. Her satır bir segmentin bir dakikası: hız, akım, yoğunluk, komşu segmentler, rampa kuyruğu, "
    "hız sınırı, 1 ve 5 dakika sonraki hız. Eğitim, doğrulama ve test ayrımı tohuma göre yapıldı.",
    "<b>4. hafta:</b> Kategori 4, yani tek tek rampalar, örülme (kısa mesafede giriş ve çıkış), üç şeritten ikiye daralma ve tahmine dayalı hız kontrolü.",
])
st += [P("Kaynaklar", H2), P(
    "OpenStreetMap (ODbL) · ABB Eskişehir Yolu sayımı, Aralık 2025 · TomTom Traffic Index Ankara 2025 · Yeni Ankara, yoğun saatler · "
    "Sugiyama ve ark. (2008), halka deneyi · SPECIALIST, A12 denemesi (EPFL infoscience 155496) · İzmir boşluk kabul çalışması (Okan Üniversitesi) · "
    "SUMO belgeleri. Bağlantılar README'de; ayrıntılar docs/junction_model.md.", SMALL)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Yolu Dijital İkizi — 3. Hafta: Kavşaklar ve yan yollar")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"sayfa {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm,
                        bottomMargin=1.6 * cm, title="Eskişehir Yolu — 3. Hafta sonuç kağıdı", author="SUMO Eskişehir Yolu projesi")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
