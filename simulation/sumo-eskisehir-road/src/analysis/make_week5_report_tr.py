"""Week 5 (Category 5, demand that changes over time) — results paper in TURKISH with every figure interpreted.
    python3 src/analysis/make_week5_report_tr.py      -> Hafta5_Degisen_Talep_Sonuc_Kagidi.pdf (project root)
Needs reportlab. Values come from figures/week5/*.csv."""
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_style import (A4, BOX, FIG, H0, H1, ROOT, SMALL, P, PageBreak, SimpleDocTemplate, Spacer, bullets, cm,  # noqa: E402
                          colors, figure, table)

OUT = ROOT / "Hafta5_Degisen_Talep_Sonuc_Kagidi.pdf"
F5 = FIG / "week5"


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
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def g(sc, k, d=0):
    return n(S[sc][k], d)


def jam(sc):
    return n(S[sc]["mean_jam_km_east"] + S[sc]["mean_jam_km_west"], 1)


def diff(a, b, k="mean_delay_s"):
    r = D[a, b, k]
    lo, hi = float(r["low"]), float(r["high"])
    return f"{float(r['diff']):+.0f} [{lo:.0f}; {hi:.0f}]".replace("-", "−") + ("" if lo > 0 or hi < 0 else " kesin değil")


def pct(a, b, k):
    r = D[a, b, k]
    t = f"{float(r['percent']):+.0f}%".replace("-", "−")
    return f"<b>{t}</b>" if float(r["low"]) > 0 or float(r["high"]) < 0 else t + " (kesin değil)"


def brakes(sc):
    return f"{100 * (S[sc]['emergency_braking'] / S[sc[:3]]['emergency_braking'] - 1):+.0f}%".replace("-", "−")


TW = {"5.1": "5.1_even", "5.2": "5.2_even", "5.3": "5.3_even", "5.4": "5.4_steady", "5.5": "5.5_even"}
WHAT = {"5.1": "sabah, trafik artıyor", "5.2": "akşam, trafik azalıyor", "5.3": "araçlar gruplar hâlinde",
        "5.4": "10 dk kesinti, sonra dönüş", "5.5": "bir yön dolu, diğeri boş"}
rows = [["Kod", "Durum", "Gecikme (sn/araç)<br/>ikiz → senaryo", "Fark [%95]", "Tıkalı yol (km)<br/>ikiz → senaryo", "Ramak kala*<br/>ikiz → senaryo",
         "Hareketli çarpışma<br/>ikiz → senaryo"]]
for c, t in TW.items():
    rows.append([f"<b>{c}</b>", WHAT[c], f"{g(t, 'mean_delay_s')} → <b>{g(c, 'mean_delay_s')}</b>", diff(t, c), f"{jam(t)} → {jam(c)}",
                 f"{g(t, 'near_misses')} → {g(c, 'near_misses')}", f"{g(t, 'collisions_moving')} → {g(c, 'collisions_moving')}"])

st = [
    P("Ankara Eskişehir Yolu Dijital İkizi", H0),
    P("<b>5. Hafta — Kategori 5: Zamanla değişen trafik</b><br/>Sonuç kağıdı, grafik yorumları ve sınırlılıklar · SUMO 1.28 · "
      "236 koşu · 26 Aralık 2026"),
    Spacer(1, 6), P("Bu hafta ne sorduk?", H1),
    P("Önceki haftalarda yola giren trafik çoğunlukla sabitti. Bu hafta <b>trafiğin zaman içindeki değişimini</b> inceledik: sabah artışı, akşam "
      "azalışı, gruplar hâlinde gelen araçlar, kısa bir kesintiden sonra toplu dönüş ve bir yönü dolu, diğer yönü boş yol. Ayrıca hız "
      "kontrolünün bu değişime zamanında, gereksiz uzamadan ve kararlı biçimde yanıt verip vermediğine baktık. Koşular <b>yeni haritada</b> "
      "yapıldı: Ümitköy – Konya Yolu, yedi kavşak, her yönde dört şerit."),
    Spacer(1, 4),
    P(f"<b>Kısa sonuç:</b> Aynı sayıda araç zamana ya da yönlere dengesiz dağılınca gecikme belirgin artıyor: sabah {g('5.1_even', 'mean_delay_s')} → "
      f"{g('5.1', 'mean_delay_s')} sn, akşam {g('5.2_even', 'mean_delay_s')} → {g('5.2', 'mean_delay_s')} sn, tek yönlü yüklenmede "
      f"{g('5.5_even', 'mean_delay_s')} → {g('5.5', 'mean_delay_s')} sn. <b>Bugünkü kural tabanlı hız kontrolü bu yolda çözüm olmadı:</b> beş "
      f"senaryonun hepsinde gecikmeyi %{n(float(D['5.1', '5.1_vsl', 'mean_delay_s']['percent']))} ile "
      f"%{n(float(D['5.3', '5.3_pred', 'mean_delay_s']['percent']))} arasında artırdı. Kural, kavşaklardaki kısa yavaşlamayı tıkanma sanıp "
      "önündeki açık yolu da yavaşlatıyor.", BOX),
    P("Ana bulgular", H1),
] + bullets([
    "<b>Toplam araç sayısı tek başına yetmiyor.</b> 5.1, 5.2 ve 5.5'in ikizlerinde aynı sayıda araç eşit dağıtılıyor ve yol neredeyse "
    "hiç tıkanmıyor. Farkı yaratan, yoğunluğun birkaç dakikaya ya da tek yöne toplanması.",
    "<b>Tıkanma katılımlarda başlıyor.</b> Hız, kavşaktan gelen araçların ana yola girdiği yerlerde düşüyor; en belirgin yer doğuda Söğütözü.",
    "<b>Gruplar yolda dağılıyor (5.3).</b> Bir dakika yoğun, bir dakika seyrek gelen araçların dalgalanması ilk 4 km'de ortalamanın yaklaşık "
    f"%35'inden %17'sine iniyor. Bedeli küçük: {diff('5.3_even', '5.3')} sn.",
    f"<b>Kesintinin bedeli sınırlı (5.4):</b> {diff('5.4_steady', '5.4')} sn. Araçlar toplu dönünce tıkalı yol bir süre iki katına çıkıyor.",
    "<b>Yönler birbirinden bağımsız (5.5).</b> Kontrol, boş yönde hiç sınır düşürmedi. Bu istenen davranış.",
    f"<b>Kontrol sürüşü yumuşatıyor ama süreyi uzatıyor.</b> Karma sürücülü senaryolarda sert fren sayısı basit kuralla {brakes('5.3_vsl')} ile "
    f"{brakes('5.5_vsl')} arasında değişti. Buna karşılık ramak kala hiçbir senaryoda azalmadı.",
    "<b>Ölçüm düzeltmesi:</b> gecikme artık yasal sınıra (82 km/sa) göre hesaplanıyor. Bu, 3. ve 4. haftanın kontrol sonuçlarını da değiştiriyor "
    "(bölüm 5).",
    "236 koşunun hiçbirinde SUMO yoldan araç kaldırmadı; kontrollü 100 koşuda güvenlik kurallarının ihlali yok.",
])
st += [PageBreak(), P("1. Yol ve senaryolar", H1)]
st += figure("Grafik 0 — Yeni harita", F5 / "0_road.png", [
    "Doğu 10,3 km, batı 10,3 km; her yönde dört şerit, sınır 82 km/sa. Katılımlarda 200 m hızlanma şeridi, Söğütözü'nde dört ışıklı kavşak var.",
], max_h=5 * cm)
st += [table([["Kod", "Ne inceleniyor", "Yola giren trafik (araç/sa, yön başına)", "Sürücü", "İkizi"],
              ["5.1", "sabah artışı: erken tepki", "2.100 → 5.900, 60 dakikada", "karma", "eşit dağılmış"],
              ["5.2", "akşam azalışı: sınırlar gereksiz uzuyor mu?", "5.900 → 2.100, 60 dakikada", "karma", "eşit dağılmış"],
              ["5.3", "gruplar hâlinde geliş: dur-kalk", "ortalama 5.000; 1 dk yoğun, 1 dk seyrek", "karma", "eşit aralıklı"],
              ["5.4", "kesinti ve dönüş: kontrolün kararlılığı", "4.000; 35–45. dk %5'i; sonraki 20 dk 5.900", "sakin", "kesinti yok"],
              ["5.5", "yön dengesizliği: yöne özel kontrol", "doğu 5.900, batı 2.100", "karma", "iki yön eşit"]],
             [1.0, 5.4, 6.0, 1.5, 2.5], align_left_cols=(1, 2)),
       Spacer(1, 4),
       P("Her senaryo üç biçimde koştu: kontrolsüz, basit kural (<b>_vsl</b>) ve rampadaki trafiğe de bakan tahmine dayalı kural (<b>_pred</b>). "
         "Her biri ve ikizi 10 tohumla: 20 × 10 = 200 koşu. Ek tarama: 4 zirve hacmi × 3 artış süresi × 3 tohum = 36 koşu. Yan yollardan giren "
         "araçlarla akım yolun sonuna doğru yaklaşık 1,3 katına çıkıyor.", SMALL)]
st += figure("Grafik 1 — Beş senaryonun trafiği", F5 / "1_demand.png", [
    "Gri ikiz, renkli senaryo. İkizde araç sayısı aynı, incelenen değişim yok. Gölgeli ilk 15 dakika ısınma; ölçülmüyor.",
], max_h=5.4 * cm)
st += [PageBreak(), P("2. Sonuç tablosu (kontrolsüz, 10 tohumun ortalaması)", H1), table(rows, [1.1, 3.7, 2.5, 2.8, 2.3, 2.4, 2.2], align_left_cols=(1,)),
       P("Fark = aynı tohumların senaryo − ikiz farkı, köşeli parantez %95 güven aralığı. Gecikme = yolculuk süresi − yasal sınırla gidilseydi "
         "geçecek süre. Tıkalı yol = 30 km/sa'in altındaki yolun ortalaması, iki yön. *Ramak kala = çarpışmaya 1,5 sn'den az; araçların %10'unda "
         "ölçüldü. 5.1 ile 5.2 birbiriyle karşılaştırılmamalı: 5.2 ısınma sırasında da zirvede, yani zirvesi 15 dakika daha uzun.", SMALL), Spacer(1, 4)]
st += figure("Grafik 2 — Trafiğin değişmesi neye mal oluyor?", F5 / "2_impact.png", [
    "<b>Nasıl okunur:</b> gri ikiz, mavi senaryo; çubuk ortalama, nokta bir tohum.",
    "5.1, 5.2 ve 5.5'te gecikmede ikiz ile senaryo tamamen ayrı: en iyi senaryo koşusu bile en kötü ikizden daha yavaş.",
    "5.3 ve 5.4'te yalnız gecikme farkı kesin; ramak kala ve çarpışmada fark yok.",
], max_h=11 * cm)
st += [PageBreak(), P("3. Trafik nasıl gelişti?", H1)]
st += figure("Grafik 3 — Nerede ve ne zaman tıkanıyor?", F5 / "3_time_space.png", [
    "<b>Nasıl okunur:</b> yatay zaman, dikey yol; koyu kırmızı yavaş trafik. Kesikli çizgiler kavşaklar.",
    "Yavaşlama kavşakların hemen ardındaki katılımlarda, kısa bantlar hâlinde. Kilometrelerce uzayan tek bir kuyruk yok.",
    "<b>5.4:</b> kesinti, yol boyunca ilerleyen açık renkli bir bant olarak görünüyor; ardından bütün katılımlar birlikte koyulaşıyor.",
], max_h=19 * cm)
st += [PageBreak()]
st += figure("Grafik 4 — Tıkanma ne zaman başlıyor, ne kadar sürüyor?", F5 / "4_over_time.png", [
    "Noktalı çizgi giren trafik (sağ eksen), gri kontrolsüz, mavi basit kural, turuncu tahmine dayalı kural, yeşil ikiz.",
    "<b>5.2:</b> giren trafik 35. dakikada azalmaya başlıyor, tıkalı yol kontrolsüzken yaklaşık 70. dakikada, kontrollüyken 80. dakikada sıfırlanıyor.",
], max_h=19 * cm)
st += [PageBreak()]
st += figure("Grafik 8 — Araç grupları yolda ne oluyor?", F5 / "8_platoons.png", [
    "Solda üç noktadaki akım, sağda dalgalanmanın yol boyunca değişimi. 4. km'den sonra gruplu ve gruplu olmayan trafik neredeyse aynı görünüyor.",
], max_h=9 * cm)
st += figure("Grafik 9 — Sabah trafiği ne kadar yükselebilir, ne kadar hızlı artabilir?", F5 / "9_sweep.png", [
    "Zirve hacmi belirleyici: 5.100'de gecikme yaklaşık 30 sn, 6.300'de 87–118 sn.",
    "Yavaş artışta gecikme daha yüksek, çünkü yol zirveden önce daha uzun süre yoğun trafik taşıyor. Ramak kala sütunu saat başına; hızlı artışta "
    "koşu daha kısa ve zirvenin payı daha büyük.",
], max_h=5.5 * cm)
st += [PageBreak(), P("4. Hız kontrolü işe yarıyor mu?", H1)]
st += figure("Grafik 6 — Aynı trafik, kontrollü ve kontrolsüz", F5 / "6_solutions.png", [], max_h=9.5 * cm)
st += [table([["Kontrollü − kontrolsüz, aynı tohumlar", "Gecikme (sn) [%95]", "Gecikme", "Ramak kala", "Hareketli çarpışma", "Sert fren**"]] +
             [[f"{b} {WHAT[b]}, {l}", diff(b, b + s), pct(b, b + s, "mean_delay_s"), pct(b, b + s, "near_misses"), pct(b, b + s, "collisions_moving"),
               brakes(b + s)] for b in TW for s, l in (("_vsl", "basit"), ("_pred", "tahmine dayalı"))],
             [5.6, 2.8, 1.6, 2.4, 2.8, 1.6], align_left_cols=(0,)),
       P("**Sert fren değişimi ortalamaların oranı; güven aralığı hesaplanmadı. 5.4'te sayı çok küçük (koşu başına ~12).", SMALL), Spacer(1, 4)]
st += [PageBreak()]
st += figure("Grafik 6e — Kontrol neden süre kaybettiriyor?", F5 / "6e_why.png", [
    "Gri çizgide hız yalnız katılımlarda düşüyor, aralarda 70–80 km/sa. Kural, ilerideki hız 55'in altına inince önceki kilometrede 60 gösteriyor.",
    f"Katılımlar art arda olduğu için bütün yol 60'a iniyor: zirvede ortalama hız {n(float(WHY['no control']['mean_speed_kmh']))}'den "
    f"{n(float(WHY['segment speed control']['mean_speed_kmh']))} km/sa'e düşüyor.",
    f"Yoldan çıkan araç da artmıyor, azalıyor: saatte {n(float(WHY['no control']['outflow_veh_h']))} → "
    f"{n(float(WHY['segment speed control']['outflow_veh_h']))}. Yavaşlatma katılımdaki geçişi hızlandırsaydı bu sayı artardı.",
], max_h=6.5 * cm)
st += figure("Grafik 6d — Zaman nerede kayboluyor?", F5 / "6d_lost_time.png", [
    "Koyu gri kuyrukta, renkli kısım hareket hâlinde ama yavaş giderken kaybedilen süre. Kontrolün eklediği kaybın çoğu renkli kısımda.",
], max_h=5.6 * cm)
st += figure("Grafik 6b — Etkiler ne kadar kesin?", F5 / "6b_certainty.png", [
    "Mavi: %95 aralığı sıfırı geçmiyor. Tek kesin iyileşme 5.5'te tahmine dayalı kuralın hareketli çarpışmayı azaltması; aynı koşularda ramak kala arttı.",
], max_h=5.6 * cm)
st += [PageBreak()]
st += figure("Grafik 5 — Kontrol sınırı nerede ve ne zaman düşürüyor?", F5 / "5_limits.png", [
    "<b>5.1:</b> iki kural da ilk sınırı yaklaşık 64. dakikada, belirgin tıkanmadan yarım saat kadar önce düşürüyor. Yani tepki erken, ama tıkanmayı önlemiyor. "
    "Tahmine dayalı kural basit kuraldan daha erken davranmadı.",
    "<b>5.5:</b> dolu yönde sınırlar bütün saat boyunca düşük, boş yönde hiç düşmüyor.",
], max_h=11.5 * cm)
st += figure("Grafik 7 — Kontrol gerektiği kadar mı çalışıyor, kararlı mı?", F5 / "7_timing.png", [
    f"<b>5.2:</b> düşük sınırların %{n(100 * S['5.2_vsl']['needless_limit_segmin'] / S['5.2_vsl']['reduced_limit_segmin'])}'ü yol açıkken gösterildi: "
    f"koşu başına {g('5.2_vsl', 'needless_limit_segmin')} segment-dakika. Son sınır ortalama 88. dakikada kalkıyor.",
    f"<b>5.4:</b> koşu başına {g('5.4_vsl', 'limit_changes')} sınır değişikliği; bunların {g('5.4_vsl', 'limit_reversals')} tanesi 5 dakika içinde geri "
    "dönüyor. Kontrol yeterince kararlı değil.",
], max_h=6.5 * cm)
st += [P("<b>Yorum:</b> Bu sonuç hız kontrolü fikrini değil, denediğimiz iki kuralı değerlendiriyor. Kural her katılımdaki olağan yavaşlamaya tepki veriyor ve katılımdan sonrasını "
         "düşünmüyor. Sonraki denetleyici (planlanan MARL) kısa yavaşlamayı tıkanmadan ayırmalı, komşu segmentleri birlikte görmeli ve toplam yolculuk "
         "süresiyle ödüllendirilmeli. Geçmesi gereken çıta basit kural değil, <b>kontrolsüz yol</b>.", BOX)]


def old(c, k):
    r = OLD[c, k]
    a, b = float(r["delay_without_s"]), float(r["delay_with_s"])
    sure = float(r["low"]) > 0 or float(r["high"]) < 0
    return f"{n(a)} → {n(b)}" + ("" if sure else " (kesin değil)")


st += [PageBreak(), P("5. Ölçüm düzeltmesi: 3. ve 4. hafta kontrol sonuçları", H1),
       P("SUMO'nun gecikme ölçüsü (timeLoss) süreyi <b>o an tabelada yazan sınıra</b> göre sayar. Kontrol sınırı 82'den 60'a indirince 60 ile gitmek "
         "gecikme sayılmaz; kontrolün kendi yavaşlatması görünmez. 3. ve 4. hafta raporları bu ölçüyü kullandı. Aynı kayıtlı yolculukları yasal "
         "sınıra göre yeniden hesapladık:"), Spacer(1, 4),
       table([["Senaryo", "Raporlardaki ölçü (sn)", "Yasal sınıra göre (sn)"]] +
             [[l, old(c, "sumo_time_loss"), old(c, "against_legal_limit")] for c, l in (
                 ("3.3_vsl", "3.3 yoğun yan yollar"), ("3.5_open_vsl", "3.5 (açık çıkışlar)"), ("4.2_vsl", "4.2 yoğun rampa"), ("4.3_vsl", "4.3 tıkalı çıkış"),
                 ("4.5_vsl", "4.5 üç şerit ikiye"), ("4.6_vsl", "4.6 ani dalga"), ("4.6_pred", "4.6 tahmine dayalı"))],
             [5.5, 5.0, 5.0], align_left_cols=(0,)), Spacer(1, 4),
       P("Yani \"kontrol gecikmeyi %4–22 azaltıyor\" sonucu yolculuk süresi için geçerli değil: hiçbirinde kesin kazanç yok, beşinde kesin kayıp var. Çarpışma ve "
         "ramak kala sayıları bu düzeltmeden etkilenmiyor. Eski raporlar değiştirilmedi. 4.4 tabloda yok, çünkü orada kontrol neredeyse hiç "
         "devreye girmedi."),
       P("6. Örnek koşu: 5.5, tohum 1", H1)]
st += figure("Genel görünüm", FIG / "5.5" / "uncontrolled_s1" / "1_overview.png", [
    "Her senaryonun tohum 1 koşusu için aynı grafik var: figures/&lt;senaryo&gt;/&lt;kontrol&gt;_s1/1_overview.png. Araçların hareketi websitesindeki "
    "Simulation Replay bölümünde saniye saniye izlenebiliyor.",
], max_h=9 * cm)
st += [PageBreak(), P("7. Sınırlılıklar", H1)] + bullets([
    "<b>Saatlik gerçek sayım yok.</b> Artış ve azalış eğrileri, yan yol hacimleri ve çıkış payları varsayım.",
    "<b>Yeni harita sadeleştirilmiş:</b> her yerde dört şerit. Türkan Saylan Kavşağı'nın yeri, hızlanma şeritleri ve ışık süreleri kısmen varsayım.",
    "<b>1.–4. haftayla doğrudan karşılaştırılamaz:</b> harita ve gecikme tanımı değişti. Her senaryo kendi ikiziyle karşılaştırılıyor.",
    "<b>Senaryo planı dört kontrol yaklaşımı istiyor,</b> burada üçü var: kontrolsüz, basit kural, tahmine dayalı kural. GNN tahmini ve MARL henüz yok.",
    "<b>Bütün sürücüler sınıra uyuyor</b> varsayıldı.",
    "<b>5.4 orta hacimle koştu,</b> çünkü sakin sürücülerle yol daha yüksek hacimde kesinti olmadan da tıkanıyordu.",
    "<b>5.1 ve 5.5 bittiğinde tıkanma sürüyor;</b> daha uzun bir zirvede gecikme daha yüksek olurdu.",
    "<b>Çarpışmalar</b> SUMO temas kayıtları; mutlak sayı değil, karşılaştırma için.",
])
st += [P("8. Veri seti", H1)] + bullets([
    "<b>dataset_category5.csv.gz:</b> 876.960 satır, 236 koşu; bir satır bir segmentin bir dakikası, sütunlar 3. ve 4. haftayla aynı. Ayrım tohuma göre "
    "(1–7 eğitim, 8 doğrulama, 9–10 test).",
    "Satırların %2,8'i 5 dakika sonra tıkalı: model için ağırlıklı kayıp ya da örnekleme gerekecek.",
    "Taban çizgisi (test tohumları): \"hiçbir şey değişmez\" varsayımıyla 5 dakika sonraki hız hatası 3,72 km/sa. Tahmin modeli bunu geçmeli.",
    "Bütün koşularda araç konumları saniyede bir kaydedildi (fcd_1s.xml.gz).",
])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Yolu Dijital İkizi — 5. Hafta: Zamanla değişen trafik")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"sayfa {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title="Eskişehir Yolu — 5. Hafta sonuç kağıdı", author="SUMO Eskişehir Yolu projesi")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
