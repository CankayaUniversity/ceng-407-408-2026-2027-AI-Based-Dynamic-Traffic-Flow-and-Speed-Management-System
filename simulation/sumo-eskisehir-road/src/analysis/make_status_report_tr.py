"""Project status and road map in TURKISH (for the demo / presentation).
    python3 src/analysis/status_figures.py && python3 src/analysis/make_status_report_tr.py
-> Proje_Durumu_ve_Yol_Haritasi.pdf (project root). Needs reportlab."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from report_style import (A4, BOX, CELL, FIG, H0, H1, H2, ROOT, SMALL, BUL, P, PageBreak, Paragraph, SimpleDocTemplate,  # noqa: E402
                          Spacer, bullets, cm, colors, figure, table)
from reportlab.lib.styles import ParagraphStyle  # noqa: E402

OUT = ROOT / "Proje_Durumu_ve_Yol_Haritasi.pdf"
ST = FIG / "status"
CODE = ParagraphStyle("code", parent=SMALL, fontName="DV", fontSize=7.6, leading=10, backColor=colors.HexColor("#f4f4f2"),
                      borderPadding=5, spaceBefore=3, spaceAfter=8)


def code(t):
    return Paragraph(t.replace(" ", "&nbsp;").replace("\n", "<br/>"), CODE)


st = [
    P("Eskişehir Yolu Yapay Zekâ Destekli Trafik Yönetimi", H0),
    P("<b>Proje durumu, oluşturduğumuz veri ve sonraki adımlar</b><br/>CENG 407/408 · Simülasyon ekibi · 21 Aralık 2026"),
    Spacer(1, 6),
    P("<b>Kısaca:</b> Eskişehir Yolu'nun (Ümitköy – Söğütözü, iki yön) SUMO'da dijital ikizini kurduk ve senaryo kataloğunun ilk dört "
      "kategorisini koştuk: <b>747 koşu</b>, kategori 3–4 için <b>1,2 milyon satırlık</b> öğrenme tablosu. Bu veri, tahmin modeli (ANN/GNN) "
      "ve hız kontrolü (RL/MARL) için hazır. Kural tabanlı hız kontrolü gecikmeyi %5–22 azaltıyor; MARL ajanlarının geçmesi gereken çıta bu. "
      "Sırada: hafta 1–4 revizyonu, kategori 5–10, tahmin modeli, MARL ortamı ve dashboard'un yeni veriye bağlanması.", BOX),
    P("Projenin amacı (SRS'ten)", H1),
] + bullets([
    "Sinyalsiz bir şehir içi ana yolda <b>dur-kalk dalgalarını</b> oluşmadan önce fark etmek.",
    "Yolu 500 m'lik <b>segmentlere</b> ayırıp her segmentin 5–15 dakika sonraki hızını <b>GNN ile tahmin etmek</b>.",
    "Her segmente <b>MARL ajanıyla</b> ayrı hız sınırı önermek ({50, 60, 70, 82} km/sa), her öneriyi <b>güvenlik filtresinden</b> geçirmek.",
    "Kontrolsüz, kural tabanlı, MTFC ve MARL'ı aynı senaryolarda <b>karşılaştırmak</b>; sonuçları <b>web dashboard</b>'da göstermek.",
    "Gerçek hayatta hız tabelası değiştirilmiyor; değerlendirme yalnızca simülasyonda (SRS, Mode A).",
])
st += figure("Sistemin bütünü: mavi kutular hazır, turuncular sırada", ST / "pipeline.png", [
    "Döngü: SUMO yolu oynatır → ölçümler segment tablosuna yazılır → model 5–15 dakika sonrasını tahmin eder → MARL her segmente bir sınır "
    "önerir → güvenlik filtresi sınırı yumuşatır → SUMO bu sınırı uygular. MARL hazır değilken aynı yerde kural tabanlı kontrol çalışıyor.",
], max_h=7.4 * cm)

st += [PageBreak(), P("1. Şu ana kadar ne yaptık?", H1),
       table([["Hafta", "Kategori", "Koşu", "Yola ne eklendi?", "Ana sonuç"],
              ["1", "1 · Ana yol, normal trafik (1.1–1.7)", "94", "ana yol, 5 araç sınıfı, sakin / normal / agresif sürücü, ani fren",
               "Tetikleyici olmadan yol tıkanmıyor; ani fren dur-kalk dalgası yaratıyor (geriye 18 km/sa)"],
              ["2", "2 · Kaza ve engel (2.1–2.6)", "210", "11 araç sınıfı, şerit kapanması, merak frenlemesi, son anda birleşme",
               "Yoğun trafikte tek şeritlik kaza 7 km kuyruk; orta şerit kapanması en kötüsü"],
              ["3", "3 · Kavşak ve yan yol (3.1–3.6)", "205", "OSM'den 27 giriş + 27 çıkış, gün boyu profil, hayalet fren deneyi",
               "Yan yollar yoğunlaşınca gecikme 29 → 558 sn; tıkanma birleşmelerde başlıyor"],
              ["4", "4 · Rampa, örülme, şerit daralması (4.1–4.6)", "238", "motosiklet süzülmesi, 3→2 şerit, tahmine dayalı kontrol",
               "Tek rampa + ana yol ≈ 5.700 araç/sa'e kadar akıcı; 3→2 şerit gecikmeyi 85 → 245 sn yapıyor"],
              ["", "<b>Toplam</b>", "<b>747</b>", "", "her senaryo 10 tohum, her biri kendi “ikiz”iyle karşılaştırılıyor"]],
             [1.35, 3.7, 1.1, 4.9, 5.6], align_left_cols=(1, 3, 4)),
       Spacer(1, 6)]
st += bullets([
    "<b>Dijital ikiz ilkesi:</b> her parametre bir kaynaktan (OSM geometrisi, TÜİK araç payları, EGM kusur istatistikleri, ABB sayımı, KGM). "
    "Kaynağı olmayan her değer belgelerde <b>varsayım</b> diye işaretli.",
    "<b>İkiz yöntemi:</b> her senaryonun aynı tohumla, incelenen olay olmadan koşulan bir eşi var. Fark doğrudan o olayın bedeli.",
    "<b>Ölçülen her şey:</b> segment ve 100 m hücre × 10 sn, her araç × 10 sn, yolculuk süreleri, şerit değiştirmeler, ramak kala "
    "(çarpışmaya < 1,5 sn), çarpışmalar, olay kaydı, rampa kuyrukları, uygulanan hız sınırları.",
    "Her hafta İngilizce README, Türkçe sonuç kağıdı ve grafikler; kod ve belgeler İngilizce.",
])
st += figure("Kategori 1 — trafik nasıl tıkanıyor?", ST / "week1_how_it_builds_up.png", [
    "Yalnızca ani fren senaryosunda (1.7) tıkanma oluşuyor, 1.1–1.4'te hiç yok. Dalgalar geriye doğru medyan 18 km/sa hızla ilerliyor, literatürle (15–20) uyumlu.",
], max_h=7.5 * cm)
st += [PageBreak()]
st += figure("Kategori 2 — kuyruk zamanla nasıl büyüyor ve eriyor?", FIG / "week2" / "2_queue_over_time.png", [
    "Ağır trafikte kaza kuyruğu 7 km'yi geçiyor ve temizlendikten sonra 42–45 dakika daha sürüyor. İki şerit 45 dakika kapanınca (2.5) kuyruk "
    "simülasyon bitene kadar erimiyor.",
], max_h=9 * cm)
st += figure("Kategori 3 — yan yollar ana yola neye mal oluyor?", FIG / "week3" / "1_impact.png", [
    "Gri ikiz (yan yol trafiği yok), mavi senaryo. Belirleyici olan yan yollar: 3.3'te ana yol trafiği aynıyken gecikme 19 katına çıkıyor.",
], max_h=9.5 * cm)
st += [PageBreak()]
st += figure("Kategori 4 — tek bir rampa, örülme ya da kaybedilen şerit neye mal oluyor?", FIG / "week4" / "1_impact.png", [
    "En pahalısı şerit daralması (4.5): gecikme 85 → 245 sn, tıkalı yol 0,6 → 2,5 km. Yoğun rampa (4.2) gecikmeyi iki katından fazla artırıyor; "
    "rampadaki araç beklemiyor, bedeli ana yol ödüyor.",
], max_h=9.5 * cm)
st += figure("Kategori 4 — tek rampa yolu ne zaman tıkıyor?", FIG / "week4" / "4_ramp_limit.png", [
    "Ana yol + rampa toplamı saatte ~5.700 araca kadar akıcı (gecikme ≤ 35 sn), 6.000'den sonra hızla artıyor. Bu, ajanların ne zaman devreye "
    "girmesi gerektiğini gösteren somut bir eşik.",
], max_h=5.6 * cm)

st += [PageBreak(), P("2. Dört haftadan çıkan ortak dersler", H1)] + bullets([
    "<b>İki tür tıkanma var ve çözümleri farklı.</b> (1) Hayalet dalga: darboğaz olmadan tek bir fren büyüyerek geriye yayılıyor; hız kontrolü "
    "bunu tamamen söndürüyor (duran araç 16 → 0). (2) Kapasitesi aşılmış birleşme: gelen araç geçebilenden fazla; hız kontrolü yalnızca "
    "%5–22 iyileştiriyor.",
    "<b>Yol yavaş yavaş değil, birden tıkanıyor:</b> akıcı ile tıkalı arasında saatte ~600 araç fark var. Erken davranmak bu yüzden önemli; "
    "SRS'teki tahmin + kontrol fikrini veri destekliyor.",
    "<b>Tıkanma, sebebinin olduğu yerde değil, ilerideki darboğazda çıkabiliyor:</b> 4.2'de rampa km 2,7'de katılıyor, yol km 5,5'te tıkanıyor. "
    "Bu yüzden ajanların komşu segmentleri birlikte görmesi şart.",
    "<b>Güvenlik ile akış çelişebilir:</b> agresif sürücüler yolu akıtıyor ama ramak kala 4–10 kat artıyor; şerit daralmasında hız kontrolü "
    "gecikmeyi azaltırken çarpışmaları %34 artırdı. Ödül fonksiyonu ikisini de içermeli.",
])
st += figure("Hız kontrolünün etkisi ne kadar kesin? (kategori 4)", FIG / "week4" / "6b_certainty.png", [
    "Aynı tohumların kontrollü ve kontrolsüz farkı; mavi = %95 güven aralığı sıfırı geçmiyor. Basit kural gecikmede tutarlı kazanç sağlıyor, "
    "güvenlikte karışık. Tahmine dayalı kural (4.6) basit kuraldan iyi değil: rampaya bakıyor, darboğaz ise ileride.",
], max_h=5.6 * cm)
st += figure("Genel tez: hayalet fren", FIG / "week3" / "8_phantom_jam.png", [
    "120 araç, tek şerit, tek hafif fren. 25 m aralıkta 16 araç duruyor; %20 otonom araç ya da segment hız kontrolüyle hiç durmuyor.",
], max_h=8.2 * cm)

st += [PageBreak(), P("3. Oluşturduğumuz veri", H1),
       P("Her koşu bir klasör: <font face='DV'>outputs/&lt;senaryo&gt;/&lt;kontrol&gt;_s&lt;tohum&gt;/</font>. İçindeki dosyalar:"),
       table([["Dosya", "Bir satır =", "Ne işe yarar?"],
              ["segment_metrics.csv", "500 m segment × 10 sn", "hız, akım, yoğunluk, şerit sayısı → tahmin modelinin girdisi"],
              ["cell_metrics.csv", "100 m hücre × 10 sn", "zaman–yol ısı haritası, dalga tespiti"],
              ["fcd.xml.gz", "her araç × 10 sn", "dashboard'daki araç animasyonu, yörüngeler"],
              ["tripinfo.xml.gz", "bir yolculuk", "seyahat süresi, gecikme, araç ve sürücü tipi"],
              ["ssm.xml.gz / collisions.xml", "bir ramak kala / çarpışma", "güvenlik ölçüleri (TTC, DRAC), ödül fonksiyonu"],
              ["lanechanges.xml.gz", "bir şerit değiştirme", "zorunlu / hız için / sağa dönüş; birleşme davranışı"],
              ["ramp_timeline.csv, ramp_metrics.csv", "rampa × 60 sn / rampa", "yan yol kuyruğu ve bekleme"],
              ["control_log.csv", "segment × 60 sn", "ölçülen hız, önerilen ve güvenli sınır"],
              ["events.csv, waves.csv", "bir olay / bir tıkanma", "kaza, ani fren, kaçan çıkış; dalganın türü ve hızı"],
              ["run_summary.json, manifest.json", "bir koşu", "~45 özet ölçü; bütün ayarlar ve tam SUMO komutu (tekrar üretilebilir)"]],
             [4.4, 3.6, 8.0], align_left_cols=(0, 2)),
       Spacer(1, 6), P("Öğrenme tablosu (ANN / GNN / MARL için tek dosya)", H2),
       P("<font face='DV'>dataset_category3.csv.gz</font> (610.200 satır, 205 koşu) ve <font face='DV'>dataset_category4.csv.gz</font> "
         "(616.680 satır, 238 koşu). <b>Bir satır = bir segmentin bir dakikası.</b>"),
       table([["Grup", "Sütunlar"],
              ["Kimlik", "run_id, scenario, seed, split, minute, segment_id, direction, start_km, lanes"],
              ["Durum (girdi)", "speed_kmh, flow_veh_h, density_veh_km_lane; önceki segment (up_*) ve sonraki segment (down_*); joins, exits, ramp_queue_m"],
              ["Aksiyon", "limit_kmh (o dakika uygulanan sınır)"],
              ["Hedef (çıktı)", "speed_next_1min, speed_next_5min, jam_next_5min (5 dk sonra 40 km/sa altı mı)"]],
             [3, 13], align_left_cols=(0, 1)),
       Spacer(1, 4)]
st += bullets([
    "<b>Ayrım tohuma göre:</b> tohum 1–7 eğitim, 8 doğrulama, 9–10 test. Satıra göre bölmek yanlış olur, çünkü bir koşunun satırları birbirine bağlı (SRS FR-3.6).",
    "<b>Kategori 1–2</b> eski ana yol ağında (38 segment); aynı tabloya <font face='DV'>export_dataset.py</font>'nin küçük bir uyarlamasıyla eklenebilir.",
    "<b>Ham çıktılar büyük:</b> kategori 3 yaklaşık 6,9 GB, kategori 4 yaklaşık 5,3 GB. GitHub'a değil Drive'a konuyor; repoda tablolar, grafikler ve kod var.",
])
st += figure("Verinin bir koşudaki görünüşü (3.3, tohum 1)", FIG / "3.3" / "uncontrolled_s1" / "3_segment_speeds.png", [
    "Her hücre bir segmentin 5 dakikalık ortalama hızı. Tahmin modelinin görevi bu tablonun bir sonraki sütununu önceden doldurmak.",
], max_h=6.5 * cm)

st += [PageBreak(), P("4. Tahmin modeli (ANN / GNN) nasıl bağlanacak?", H1)] + bullets([
    "<b>Girdi:</b> her segmentin son 10–15 dakikası (hız, akım, yoğunluk, rampa kuyruğu, sınır) + komşu segmentler. GNN'de komşuluk grafı "
    "<font face='DV'>sumo/network/corridor.json</font>'dan hazır: her segmentin upstream / downstream'i ve hangi rampanın nereye bağlandığı.",
    "<b>Çıktı:</b> 5, 10, 15 dakika sonraki hız (regresyon) ve tıkanma riski 0–1 (sınıflandırma). Tabloda şu an 1 ve 5 dakika var; 10 ve 15 dakika "
    "aynı kodla bir satırda eklenir.",
    "<b>Sıra:</b> (1) taban çizgileri, (2) bir MLP veya LSTM/GRU, (3) GNN (STGCN / DCRNN / Graph WaveNet, SRS FR-3.4).",
    "<b>Ölçüler:</b> MAE, RMSE, MAPE; tıkanma için precision, recall, F1 (SRS FR-3.7).",
])
st += [P("Taban çizgileri: modelin geçmesi gereken çıta (test tohumları 9–10, ölçtük)", H2),
       table([["Veri", "Yöntem", "1 dk sonrası MAE", "1 dk RMSE", "5 dk sonrası MAE", "5 dk RMSE", "Tıkalı satır payı"],
              ["Kategori 3", "persistence (hız değişmez)", "2,46 km/sa", "3,84", "3,70 km/sa", "7,03", "%17"],
              ["", "damped trend (SRS FR-3.2)", "3,03", "4,58", "4,27", "7,52", ""],
              ["Kategori 4", "persistence", "2,40", "3,57", "3,28", "5,50", "%3,9"],
              ["", "damped trend", "3,00", "4,32", "3,91", "6,20", ""]],
             [2.2, 4.2, 2.3, 1.7, 2.3, 1.7, 2.2], align_left_cols=(1,)),
       Spacer(1, 4)]
st += bullets([
    "Ortalama hata küçük görünüyor çünkü çoğu dakika akıcı. Asıl zor ve değerli olan, <b>tıkanmanın başladığı dakikaları</b> doğru tahmin etmek. "
    "Bu yüzden yalnız MAE değil, tıkanma sınıfında F1 de raporlanmalı.",
    "<b>Sınıf dengesizliği:</b> kategori 4'te satırların yalnız %3,9'u tıkalı. Ağırlıklı kayıp ya da örnekleme gerekecek.",
    "Damped trend, persistence'tan kötü: 10 sn'lik oynak ölçümlerde eğilimi uzatmak hatayı büyütüyor. Model en az persistence'ı geçmeli.",
])

st += [PageBreak(), P("5. Hız kontrolü (RL / MARL) nasıl bağlanacak?", H1)]
st += figure("Öğrenme döngüsü", ST / "rl_loop.png", [], max_h=6.2 * cm)
st += bullets([
    "<b>Ortam hazır:</b> <font face='DV'>src/corridor_sim.py</font> her 60 saniyede kontrolcüye ölçümleri veriyor ve dönen sınırları güvenlik "
    "filtresinden geçirip SUMO'ya uyguluyor. Yapılacak iş, bunu Gym / PettingZoo arayüzüne sarmak:",
])
st += [code("env = EskisehirEnv(scenario=\"4.2\", seed=3)        # SUMO arka planda TraCI ile çalışır\n"
            "obs = env.reset()                                 # {segment_id: gözlem vektörü}\n"
            "while not done:\n"
            "    actions = {s: policy[s](obs[s]) for s in obs}  # her ajan bir sınır seçer\n"
            "    obs, reward, done, info = env.step(actions)    # 60 sn simülasyon, sonra yeni gözlem")]
st += bullets([
    "<b>Ajan:</b> her segment bir ajan (36). Eğitim merkezi, uygulama yerel (CTDE; ör. MAPPO). Komşu ajanlar gözlemlerini paylaşır.",
    "<b>Gözlem:</b> öğrenme tablosundaki durum sütunları + GNN tahmini (SRS FR-5.5).",
    "<b>Aksiyon:</b> sınır seti. <b>Ödül önerisi:</b> −(toplam gecikme) − a·(ramak kala) − b·(sert fren) − c·(sınır değişimi); a, b, c ayarlanacak. "
    "Kategori 4'te gecikme ile güvenlik ters yönde hareket ettiği için yalnız gecikmeyle ödül vermek tehlikeli.",
    "<b>Hızlı eğitim için:</b> bir bölümü 15 dk'ya kısaltmak, araç kaydını kapatmak (fcd, ssm yalnız değerlendirmede), birçok SUMO'yu paralel koşmak. "
    "Bir saatlik koşu bugün 1–2 dakika sürüyor.",
    "<b>Çevrimdışı ön eğitim sınırlı:</b> tablodaki aksiyonlar yalnız kontrolsüz ve kural tabanlı koşulardan geliyor, yani çeşitlilik az. "
    "Davranış klonlama başlangıç için olur, asıl öğrenme ortamda (online) olmalı.",
])
st += [P("Geçilmesi gereken çıta: kural tabanlı kontrol (10 tohum, aynı tohumlarla fark)", H2),
       table([["Senaryo", "Gecikme", "Hareketli çarpışma", "Ramak kala"],
              ["3.3 yoğun yan yol girişi", "−%9", "−%20", "−%7"],
              ["Zirve saat (3.5_open)", "−%5", "−%15 (kesin değil)", "+%4"],
              ["4.2 yoğun rampa", "−%18", "−%16 (kesin değil)", "−%16"],
              ["4.3 çıkış rampası kuyruğu", "−%22", "−%25", "−%8 (kesin değil)"],
              ["4.5 üç şeritten ikiye", "−%14", "<b>+%34</b>", "<b>+%29</b>"],
              ["4.6 ani rampa dalgası", "−%10", "−%20 (kesin değil)", "−%16"]],
             [6, 3, 4, 3], align_left_cols=(0,)),
       Spacer(1, 4), P("MARL'ın başarısı: bu tablodaki gecikme kazancını büyütmek ve güvenlik sütunlarını hiçbir senaryoda kötüleştirmemek.", BOX)]

st += [PageBreak(), P("6. Demo ve web sitesi", H1), P("Şu an elimizde olanlar", H2)] + bullets([
    "<b>Proje sitesi</b> (React + Vite): problem, mimari, SRS özetleri, ekip. Simülasyon sayfası \"dashboard yolda\" diyor.",
    "<b>Simülasyon dashboard'u</b> (Streamlit, <font face='DV'>feat/dashboard-vehicle-animation</font> dalı): senaryo kataloğu, harita üzerinde araç animasyonu, "
    "ısı haritası, tekrar oynatma, karşılaştırma. İnternetsiz çalışıyor; ham çıktılar Drive'dan indiriliyor.",
    "<b>Önemli:</b> dashboard bugün yalnız <b>kategori 1'in eski çıktı biçimini</b> okuyor (Türkçe anahtarlar, 38 segmentlik ana yol ağı, 94 koşu). "
    "Kategori 2–4 çıktılarında anahtarlar İngilizce, ağ 36 segment + rampalar, yeni dosyalar var (ramp_*, control_log). "
    "Demodan önce dashboard'a bu biçim için bir okuyucu eklenmeli.",
])
st += [P("Demoda gösterilmesini önerdiklerim (yaklaşık 8 dakika)", H2)] + bullets([
    "<b>1. Yol ve ikiz (1 dk):</b> harita (figures/week3/0_map.png) ve kavşaklar; \"her parametre gerçek veriden, varsayımlar işaretli\".",
    "<b>2. Canlı tekrar (2 dk):</b> 3.3 ya da 4.5'in araç animasyonu; tıkanmanın birleşmede başlayıp geriye büyümesi. Aynı anda zaman–yol ısı haritası.",
    "<b>3. Karşılaştırma (1,5 dk):</b> senaryo ve ikizi yan yana; kontrolsüz ve kural tabanlı yan yana (Compare görünümü, SRS UI-6).",
    "<b>4. Veri (1,5 dk):</b> bir koşu klasörü, öğrenme tablosunun ilk satırları, tohuma göre ayrım; \"1,2 milyon satır, 747 koşu\".",
    "<b>5. Yapay zekâ nasıl bağlanacak (2 dk):</b> sistem şeması ve öğrenme döngüsü (bu belgedeki iki şema), taban çizgisi tablosu ve geçilmesi gereken çıta.",
])
st += [P("Dashboard için gereken veri", H2),
       table([["Görünüm", "Okunacak dosya", "Not"],
              ["Katalog", "manifest.json, run_summary.json", "her senaryonun ortalaması; figures/week*/summary.csv hazır"],
              ["Isı haritası", "cell_metrics.csv / segment_metrics.csv", "36 segment, yön başına ayrı"],
              ["Araç animasyonu", "fcd.xml.gz + ağ dosyası", "kategori 4'te motosiklet şeridi ayrı bir şerit olarak görünür"],
              ["Rampa paneli", "ramp_timeline.csv", "yeni: yan yol kuyrukları"],
              ["Kontrol paneli", "control_log.csv", "her segmentin önerilen ve güvenli sınırı"]],
             [3, 5.5, 7.5], align_left_cols=(0, 1, 2))]

st += [PageBreak(), P("7. Önümüzdeki günler", H1)]
st += figure("Önerilen sıra", ST / "roadmap.png", [], max_h=8.8 * cm)
st += bullets([
    "<b>Hemen (bu hafta):</b> hafta 3–4'ün push'u; dashboard için yeni biçim okuyucusu; demo akışının provası.",
    "<b>Hafta 1–4 revizyonu:</b> motosiklet süzülmesi bütün haftalara; otobüs ve dolmuş durakları, trafik ışıkları, kavşakta kazalar; "
    "mümkünse gerçek rampa sayımıyla kalibrasyon (ABB, KGM).",
    "<b>Kategori 5–10</b> (katalogda 54 senaryo daha): saate göre değişen talep, ağır taşıt ve yağmur, sensör arızası ve kontrol gecikmesi, "
    "birleşik olaylar, 18 hız kontrolü varyantı (MARL dahil), 18 araç çeşitliliği senaryosu.",
    "<b>Yapay zekâ:</b> taban çizgileri → LSTM/GRU → GNN; ardından MARL ortamı, ödül ayarı, eğitim; son olarak kontrolsüz, kural, MTFC ve MARL karşılaştırması.",
    "<b>Yazım:</b> Dataset Description belgesinin güncellenmesi (D3 artık 747 koşu, kategori 3–4 tabloları), sonuç raporları.",
])
st += [P("8. Dikkat edilecekler", H1)] + bullets([
    "<b>SRS ile simülasyon arasında farklar var, birine karar verilmeli:</b> SRS 14 segment (yalnız doğu yönü), bizde 36 (iki yön); kontrol adımı SRS'te 30 sn, "
    "bizde 60 sn; sınır seti SRS'te {50, 60, 70, 82}, kodda {30, 40, 50, 60, 70, 80, 82}; SRS doluluk (occupancy) istiyor, kavşaklı ağda yoğunluk ölçülüyor.",
    "<b>Koşu sayısı:</b> Dataset belgesi D3 için 106 koşu yazıyor, diskte kategori 1'den 94 koşu var (70 senaryo + 24 tarama). Belgede düzeltilmeli.",
    "<b>Veri sentetik.</b> Gerçek sayımla kalibrasyon henüz yok; rampa hacimleri ve günün saatlik şekli varsayım. Sonuçlar karşılaştırma içindir, mutlak tahmin değildir.",
    "<b>Çarpışmalar</b> SUMO'nun temas kayıtları; gerçek kaza tahmini değil, senaryoları karşılaştırmak için.",
    "<b>Uyum:</b> bütün sürücülerin sınıra uyduğu varsayılıyor. Katalogdaki 9.16 (uyum oranları) bunu test edecek.",
])
st += [P("Belgeler ve kaynak kod", H2), P(
    "README.md (haftalık bölümler) · Hafta 2, 3 ve 4 sonuç kağıtları · docs/ (araç-sürücü modeli, kaza modeli, kavşak modeli, rampa modeli, veri seti, "
    "araçlar ve yöntem) · src/ (simülasyon, analiz, rapor kodları) · SRS, Literature Review, Dataset Description (repo kökü).", SMALL)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(1.6 * cm, 1.0 * cm, "Eskişehir Yolu — Proje durumu ve yol haritası")
    canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"sayfa {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.4 * cm, bottomMargin=1.6 * cm,
                        title="Eskişehir Yolu — Proje durumu ve yol haritası", author="SUMO Eskişehir Yolu projesi")
doc.build(st, onFirstPage=footer, onLaterPages=footer)
print("written", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
