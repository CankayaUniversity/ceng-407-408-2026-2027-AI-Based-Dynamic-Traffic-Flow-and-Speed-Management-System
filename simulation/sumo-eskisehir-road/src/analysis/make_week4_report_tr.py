"""Week 4 (Category 4, ramps, weaving, lane drop) — results paper in TURKISH with every figure interpreted.
    python3 src/analysis/make_week4_report_tr.py      -> Hafta4_Rampalar_Sonuc_Kagidi.pdf (project root)
Needs reportlab. Values come from figures/week4/summary.csv and paired.csv."""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_style import (A4, BOX, FIG, H0, H1, H2, ROOT, SMALL, P, PageBreak, SimpleDocTemplate, Spacer, bullets, cm,  # noqa: E402
                          colors, figure, table)

OUT = ROOT / "Hafta4_Rampalar_Sonuc_Kagidi.pdf"
F4 = FIG / "week4"
S, D = defaultdict(dict), {}
for r in csv.DictReader(open(F4 / "summary.csv")):
    S[r["scenario"]][r["measure"]] = float(r["mean"])
for r in csv.DictReader(open(F4 / "paired.csv")):
    D[r["from"], r["to"], r["measure"]] = r


def n(v, d=0):
    t = f"{v:,.{d}f}"
    return t.replace(",", "X").replace(".", ",").replace("X", ".")


def g(sc, k, d=0):
    return n(S[sc][k], d)


def jam(sc):
    return n(S[sc]["mean_jam_km_east"] + S[sc]["mean_jam_km_west"], 1)


def diff(a, b, k="mean_delay_s"):
    r = D[a, b, k]
    lo, hi = float(r["low"]), float(r["high"])
    sure = lo > 0 or hi < 0
    return f"{float(r['diff']):+.0f} [{lo:.0f}; {hi:.0f}]".replace("-", "−") + ("" if sure else " kesin değil")


def pct(a, b, k):
    r = D[a, b, k]
    sure = float(r["low"]) > 0 or float(r["high"]) < 0
    t = f"{float(r['percent']):+.0f}%".replace("-", "−").replace("+", "+")
    return (f"<b>{t}</b>" if sure else t + " (kesin değil)")


TW = {"4.1": "4.1_none", "4.2": "4.2_none", "4.3": "4.3_open", "4.4": "4.4_none", "4.5": "4.5_open", "4.6": "4.6_none"}
WHAT = {"4.1": "rampadan az araç, sakin", "4.2": "yoğun rampa, zirve, karma", "4.3": "çıkış rampası tıkalı",
        "4.4": "100 m'de giriş-çıkış (örülme), agresif", "4.5": "üç şeritten ikiye", "4.6": "rampadan ani dalga"}
rows = [["Kod", "Durum", "Gecikme (sn/araç)<br/>ikiz → senaryo", "Fark [%95]", "Tıkalı yol (km)<br/>ikiz → senaryo", "Ramak kala*<br/>ikiz → senaryo",
         "Hareketli çarpışma<br/>ikiz → senaryo"]]
for c, t in TW.items():
    rows.append([f"<b>{c}</b>", WHAT[c], f"{g(t, 'mean_delay_s')} → <b>{g(c, 'mean_delay_s')}</b>", diff(t, c), f"{jam(t)} → {jam(c)}",
                 f"{g(t, 'near_misses')} → {g(c, 'near_misses')}", f"{g(t, 'collisions_moving')} → {g(c, 'collisions_moving')}"])
rows.append(["4.4_mixed", "örülme, karma sürücü", f"<b>{g('4.4_mixed', 'mean_delay_s')}</b>", "", jam("4.4_mixed"), g("4.4_mixed", "near_misses"),
             g("4.4_mixed", "collisions_moving")])

st = [
    P("Ankara Eskişehir Yolu Dijital İkizi", H0),
    P("<b>4. Hafta — Kategori 4: Rampalar, örülme ve şerit daralması</b><br/>Sonuç kağıdı, grafik yorumları ve sınırlılıklar · SUMO 1.28 · "
      "238 koşu · 21 Aralık 2026"),
    Spacer(1, 6), P("Bu hafta ne sorduk?", H1),
    P("3. haftanın gerçek kavşaklı yolunda bu hafta <b>her seferinde tek bir yeri</b> inceledik: her yönde bir katılım rampası (doğuda Bilkent km 4,8, "
      "batıda ODTÜ km 2,7), tıkanan bir çıkış rampası, 100 m içinde giriş ve çıkış (örülme) ve üç şeritten ikiye daralma. Diğer yan yollar boş "
      "ya da az, böylece etki incelenen yere ait. Yeni: <b>motosikletler kuyrukta araçların arasından süzülüyor.</b>"),
    Spacer(1, 4),
    P("<b>Kısa sonuç:</b> Yolu en çok şerit kaybı zorluyor: gecikme 85'ten 245 saniyeye çıkıyor. Yoğun rampadaki araç beklemiyor, bedeli ana yol "
      "ödüyor (52 → 117 sn). Tıkanma her zaman sebebin olduğu yerde değil: batıda rampa km 2,7'de katılıyor, yol km 5,5'te tıkanıyor. Segment hız "
      "kontrolü rampalarda gecikmeyi %10–22 azaltıyor; şerit daralmasında ise gecikmeyi azaltırken çarpışmaları %34 artırıyor.", BOX),
    P("Ana bulgular", H1),
] + bullets([
    "<b>Şerit kaybı en pahalısı (4.5):</b> tıkalı yol 0,6'dan 2,5 km'ye çıkıyor, doğudaki kuyruk haritanın başına (Ümitköy) dayanıyor.",
    "<b>Yoğun rampa (4.2):</b> rampadan saatte 1.500 araç gelince rampadakiler 0–2 sn içinde giriyor; herkesin gecikmesi iki katından fazla artıyor, "
    "ramak kala üç katına çıkıyor.",
    "<b>Sebep ile tıkanma ayrı yerde olabiliyor:</b> batıda toplayıcı yolun iki şeridi km 5,35'te geri katılıyor ve 5 şerit 3'e iniyor. Rampadan gelen "
    "fazla araç birleşmeyi geçiyor ama orada takılıyor.",
    "<b>Tek rampa + ana yol toplamı saatte ~5.700 araca kadar akıcı</b> (gecikme ≤ 35 sn); 6.000'den sonra hızla artıyor.",
    "<b>Örülme sürücüye bağlı:</b> agresif sürücülerle bedeli 3,5 sn; karma sürücülerde (sakinler daha büyük boşluk bekliyor) ODTÜ yonca rampasında 138 sn "
    "bekleme ve 5 kat ramak kala. Bu \"agresif sürmek iyidir\" demek değil: kısa örülme alanında küçük boşluk kabulü akışı sürdürüyor.",
    "<b>Motosikletler süzülüyor:</b> kuyrukta 16–19 km/sa, otomobiller 13–16 km/sa.",
    "238 koşunun hiçbirinde SUMO yoldan araç kaldırmadı.",
])
st += [PageBreak(), P("1. Senaryolar", H1),
       table([["Kod", "Ne inceleniyor", "Ana yol", "Sürücü", "İkizi"],
              ["4.1", "katılım rampasından saatte 240 araç", "az", "sakin", "rampa trafiği yok"],
              ["4.2", "katılım rampasından saatte 1.500 araç", "yoğun", "karma", "rampa trafiği yok"],
              ["4.3", "ODTÜ (doğu) ve Bilkent (batı) çıkışları 25–45. dk 5 km/sa'te; çıkan payı ×2", "yoğun", "karma", "çıkış açık"],
              ["4.4", "örülme: Bilkent yonca (doğu, 107 m) ve ODTÜ yonca (batı, 92 m); giriş 900 / 1.400 araç/sa, çıkan payı ×3", "orta-yoğun",
               "agresif", "giriş-çıkış yok"],
              ["4.5", "üç şerit ikiye: doğu km 2,5–3,0, batı km 5,0–5,35 (varsayım, ör. yol çalışması)", "yoğun", "karma", "üç şerit"],
              ["4.6", "rampa saatte 400 araç; 25–35. dk +1.100 araç", "orta-yoğun", "karma", "dalga yok"]],
             [1.0, 8.4, 1.8, 1.6, 2.8], align_left_cols=(1,)),
       Spacer(1, 4), P("Ek koşular: <b>_vsl</b> segment hız kontrolü, <b>4.6_pred</b> tahmine dayalı kontrol, <b>4.4_mixed</b> karma sürücü. "
                       "Hacim taraması: ana yol 3.600–5.400 × rampa 600–1.500 araç/sa, 45 dk, 3 tohum. Rampa en çok 1.500 araç/sa, çünkü haritada "
                       "rampayı arkasındaki yolun tek şeridi besliyor ve o şerit saatte ~1.700 araçtan fazlasını taşıyamıyor.", SMALL),
       P("2. Sonuç tablosu (10 tohumun ortalaması)", H1), table(rows, [1.8, 3.4, 2.4, 2.6, 2.2, 2.2, 2.2], align_left_cols=(1,)),
       P("Fark = aynı tohumların senaryo − ikiz farkı, köşeli parantez %95 güven aralığı. Tıkalı yol = 30 km/sa'in altındaki yolun saatlik ortalaması, iki yön. "
         "*Ramak kala = çarpışmaya 1,5 sn'den az; araçların %10'unda ölçüldü. 4.2'nin ikizi bile 52 sn gecikmeli: yoğun trafikte yol rampa olmadan da "
         "Ümitköy'de (km 0,6) ve sonunda (km 8,4, iki şerit) yavaşlıyor.", SMALL), Spacer(1, 4)]
st += figure("Grafik 1 — Bir rampa, bir örülme ya da bir şerit neye mal oluyor?", F4 / "1_impact.png", [
    "<b>Nasıl okunur:</b> gri ikiz, mavi senaryo; çubuk ortalama, nokta bir tohum.",
    "4.1'de fark yok: az araçlı rampa yolu etkilemiyor. 4.5 ve 4.2 bütün ölçülerde en kötüler.",
    "4.3'te gecikme farkı kesin değil (aralık sıfırı içeriyor) ama tıkalı yol ve çarpışmalar kesin artıyor.",
], max_h=10 * cm)
st += [PageBreak(), P("3. Trafik nasıl gelişti?", H1)]
st += figure("Grafik 2 — Tıkanma yolda nasıl yayılıyor?", F4 / "2_time_space.png", [
    "<b>Nasıl okunur:</b> yatay zaman, dikey yol; koyu kırmızı duran trafik. Sağa ve aşağı eğilen kırmızı kama geriye büyüyen kuyruktur.",
    "<b>4.5 doğu:</b> km 2,5'teki daralmadan geriye büyüyen kuyruk 30. dakikada haritanın başına ulaşıyor.",
    "<b>4.2 ve 4.3 batı:</b> koyu şerit km 5,5'te; rampa ve çıkış oradan kilometrelerce önce.",
], max_h=19.5 * cm)
st += [PageBreak()]
st += figure("Grafik 3 — Hız yolun neresinde kayboluyor?", F4 / "3_speed_profile.png", [
    "Turuncu bant incelenen yer. Gri ikiz, mavi senaryo; çizgi 10 tohum ortalaması, bant en düşük ile en yüksek tohum.",
    "4.2 batıda mavi çizgi rampada (km 2,7) değil km 5,5'te çöküyor. 4.3 doğuda hız ODTÜ çıkışından (km 6,2) geriye, Bilkent'e kadar düşük.",
    "4.5 batıda daralma km 5,0'da; ikizde km 5,5'teki darboğaz bu kez daralmanın önüne kayıyor.",
], max_h=18 * cm)
st += [PageBreak()]
st += figure("Grafik 5 — Bir olayın etkisi ne kadar sürüyor?", F4 / "5_over_time.png", [
    "<b>4.3 doğu:</b> çıkış 45. dakikada açılıyor ama tıkalı yol azalmıyor, saat sonuna kadar ikizin iki katı.",
    "<b>4.3 batı:</b> Bilkent çıkışının tıkanması neredeyse fark etmiyor, çünkü yol km 5,5'te zaten tıkalı.",
    "<b>4.6:</b> 10 dakikalık dalganın etkisi doğuda ~15 dakika daha sürüyor; batıda saat bittiğinde kuyruk hâlâ var.",
], max_h=9 * cm)
st += figure("Grafik 4 — Tek rampa ne kadar araç ekleyebilir?", F4 / "4_ramp_limit.png", [
    "Ana yol 4.800 + rampa 900 = 5.700 araç/sa'te gecikme 35 sn; 4.800 + 1.200 = 6.000'de 48 sn; 4.800 + 1.500'de 67 sn.",
    "5.400'te rampa küçük olsa da gecikme 72 sn: ana yolun kendi darboğazları devreye giriyor.",
    "Ramak kala gecikmeden daha önce artıyor (4.800 + 600'de bile 117): güvenlik, yol tıkanmadan bozulmaya başlıyor.",
], max_h=5.6 * cm)
st += [PageBreak()]
st += figure("Grafik 7 — Örülme: giren ve çıkan araçlar 100 m içinde kesişiyor", F4 / "7_weaving.png", [
    "Gri: giriş-çıkış yok (sürücüler yine agresif). Mavi: örülme, agresif. Turuncu: örülme, karma sürücü.",
    "Karma sürücülerde bedel yan yolda: ODTÜ yonca rampasında gelen aracın %91'i bir saat içinde girebiliyor ve ortalama 138 sn bekliyor (bütün yan yolların ortalaması 84 sn; agresif sürücülerle bu rampada 7 sn). Kaçan çıkış 7'den 22'ye çıkıyor.",
    "Tohumlar arası fark büyük (gecikme 36–103 sn): kısa örülme alanı tam sınırda.",
], max_h=5.8 * cm)
st += figure("Grafik 8 — Motosikletler kuyrukta süzülüyor", F4 / "8_motorcycles.png", [
    "Motosiklet ve kuryeler sol şeridin yanındaki 1 m'lik bantta; yandaki şeritler 40 km/sa'in altındayken onlardan 15 km/sa hızlı gidebiliyorlar "
    "(iki sayı da varsayım). Otomobil bu banta giremiyor.",
    "Kuyrukta motosiklet 16–19, otomobil 13–16 km/sa. Fark 3–4 km/sa, çünkü bant da dolu olunca motosikletler de yavaşlıyor.",
], max_h=6.2 * cm)
st += [PageBreak(), P("4. Çözüm: segment hız kontrolü rampalarda işe yarıyor mu?", H1)]
st += figure("Grafik 6 — Aynı trafik, kontrollü ve kontrolsüz", F4 / "6_solutions.png", [], max_h=9 * cm)
st += [table([["Aynı tohumlar, kontrollü − kontrolsüz", "Gecikme (sn) [%95]", "Gecikme %", "Hareketli çarpışma", "Ramak kala"]] +
             [[l, diff(a, b), pct(a, b, "mean_delay_s"), pct(a, b, "collisions_moving"), pct(a, b, "near_misses")]
              for l, a, b in (("4.2 yoğun rampa", "4.2", "4.2_vsl"), ("4.3 tıkalı çıkış", "4.3", "4.3_vsl"), ("4.4 örülme", "4.4", "4.4_vsl"),
                              ("4.5 üç şerit ikiye", "4.5", "4.5_vsl"), ("4.6 ani dalga", "4.6", "4.6_vsl"),
                              ("4.6 tahmine dayalı (kontrolsüze göre)", "4.6", "4.6_pred"), ("4.6 tahmine dayalı (basit kurala göre)", "4.6_vsl", "4.6_pred"))],
             [5.2, 3.4, 2.4, 3.0, 2.6], align_left_cols=(0,)), Spacer(1, 6)]
st += figure("Grafik 6b — Etkiler ne kadar kesin?", F4 / "6b_certainty.png", [
    "Mavi: %95 aralığı sıfırı geçmiyor. Gri: şans olabilir.",
], max_h=5.4 * cm)
st += [PageBreak()]
st += figure("Grafik 6c — Kontrol yolda neyi değiştiriyor?", F4 / "6c_solutions_time_space.png", [
    "Kontrollü hâlde kuyruğun önünde açık turuncu bir yavaşlama alanı var: araçlar kuyruğa yavaşlayarak geliyor. Koyu kırmızı alan biraz küçülüyor ama kaybolmuyor.",
], max_h=12 * cm)
st += [P("<b>Yorum:</b> Basit kural rampalarda gecikmede küçük ama kesin kazanç sağlıyor. Şerit daralmasında gecikme ile güvenlik ters yönde: "
         "kontrolle birlikte zorla şerit değiştiren sürücü sayısı da artıyor (koşu başına 254 → 297); nedeni henüz ayrıca incelenmedi. "
         "Tahmine dayalı kural rampadaki akıma bakıyor, oysa batıdaki tıkanma 2,8 km ileride başlıyor; bu yüzden yanlış segmentleri yavaşlatıyor "
         "(doğu hızı 74 → 63 km/sa, kazanç yok). Sonraki aşamadaki MARL ajanları komşu segmentleri birlikte görmeli ve yalnız gecikmeyle değil "
         "güvenlikle de ödüllendirilmeli.", BOX)]
st += [PageBreak(), P("5. Örnek koşu: 4.5, tohum 1", H1)]
st += figure("Genel görünüm", FIG / "4.5" / "uncontrolled_s1" / "1_overview.png", [
    "Üstte hız haritası, altta en uzun dört yan yol kuyruğu. Doğuda kırmızı alan km 2,5'ten geriye büyüyor.",
], max_h=8.5 * cm)
st += [PageBreak()]
st += figure("Nerede şerit değiştiriliyor, nerede tehlikeli?", FIG / "4.5" / "uncontrolled_s1" / "7_lane_changes_and_safety.png", [
    "Her sütun ana yolun 500 m'si. Ramak kala ve çarpışmalar şerit değiştirmenin yoğun olduğu kavşaklarda ve daralmanın önünde toplanıyor.",
    "Her senaryonun tohum 1 koşusu için sekiz grafik var: figures/&lt;senaryo&gt;/&lt;kontrol&gt;_s1/.",
], max_h=10 * cm)
st += [P("6. Sınırlılıklar", H1)] + bullets([
    "<b>Rampa sayımı yok.</b> Rampa ve örülme hacimleri, çıkış payları varsayım (3. haftadaki gibi).",
    "<b>Şerit daralması uydurma:</b> o iki yerde gerçekte üç şerit var; yol çalışması böyle görünür.",
    "<b>Örülme agresif sürücülerle</b> test edildi (senaryo planındaki gibi); karma sürücü koşusu sonucun buna bağlı olduğunu gösteriyor.",
    "<b>Süzülme basitleştirilmiş:</b> tek bant, tek hız kuralı; sağ şeritler arasından süzülme yok. 40 ve +15 km/sa varsayım.",
    "<b>3. haftada süzülme yok,</b> bu yüzden 3. ve 4. haftanın sayıları doğrudan karşılaştırılmamalı; her senaryo kendi ikiziyle karşılaştırılıyor.",
    "<b>Rampa en çok 1.500 araç/sa</b> (haritada tek besleyen şerit).",
    "<b>Kuyruk haritanın başına dayanıyor</b> (4.5); gecikmesi alt sınır.",
    "<b>Çarpışmalar</b> SUMO temas kayıtları; karşılaştırma için. Yalnız kural tabanlı kontrol denendi, bütün sürücüler sınıra uyuyor.",
])
st += [P("7. Veri seti", H1)] + bullets([
    "<b>dataset_category4.csv.gz:</b> 616.680 satır, 238 koşu; bir satır bir segmentin bir dakikası, sütunlar 3. haftayla aynı. Ayrım tohuma göre "
    "(1–7 eğitim, 8 doğrulama, 9–10 test).",
    "Satırların yalnız %3,9'u 5 dakika sonra tıkalı (3. haftada %17): model için ağırlıklı kayıp ya da örnekleme gerekecek.",
    "Taban çizgisi (test tohumları): hiçbir şey değişmez varsayımıyla 5 dakika sonraki hız hatası 3,28 km/sa. Model bunu geçmeli.",
])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Yolu Dijital İkizi — 4. Hafta: Rampalar, örülme, şerit daralması")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"sayfa {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title="Eskişehir Yolu — 4. Hafta sonuç kağıdı", author="SUMO Eskişehir Yolu projesi")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
