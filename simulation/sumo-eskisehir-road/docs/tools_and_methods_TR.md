# Kullanılan Araçlar, Modeller, Veriler ve Yöntem — SUMO Eskişehir Yolu Projesi

*Son güncelleme: 29 Kasım 2026 · Kapsam: Kategori 1 (1.1–1.7, yalnızca ana yol) ve delilik taraması.
Bu aşamada yalnızca simülasyon yapılıyor; hız kontrolü (VSL/MARL) uygulanmadı (bütün koşular "kontrolsüz").*

---

## 1. Yazılım

| Ne | Sürüm / not | Ne için |
|---|---|---|
| SUMO (Eclipse) | 1.28.0, Flatpak `org.eclipse.sumo` | trafik simülasyonu |
| TraCI | SUMO 1.28 ile gelen | Python'dan simülasyonu adım adım yönetmek (ani fren olayı, ölçüm, yörünge kaydı) |
| sumolib | SUMO 1.28 ile gelen | ağ dosyasını okumak |
| Python (simülasyon) | Flatpak içindeki Python 3 | `src/simulation.py` |
| Python (analiz) | sistem Python 3 + matplotlib + numpy | metrikler ve grafikler |
| Giriş noktası | `run.sh` | `sim`, `seri`, `coklu`, `grafik`, `karsilastir` komutları |

## 2. Yol ağı (Katman 1)

- Kaynak: önceki demoda kullanılan Eskişehir Yolu (Ümitköy–Söğütözü) haritası (OSM tabanlı, yeniden indirilmedi).
- Kategori 1 = **yalnızca ana yol:** rampa, yan yol, kavşak yok. Her yönde sabit **3 şerit**, şerit genişliği
  3.2 m, yasal limit **82 km/sa**.
- Doğu (Ümitköy → Söğütözü) 9.33 km, batı (Söğütözü → Ümitköy) 9.53 km.
- Yol **500 m'lik segmentlere** bölündü, her segment bir SUMO edge'i (`dogu_S01` … `bati_S19`; toplam 38).
- Dosya: `sumo/network/mainroad_3lane_500m.net.xml`, segment tablosu `…segments.json`.

## 3. Araçlar (Katman 2)

| Tür | Pay | Boy × en | En yüksek hız | İvme / fren (m/s²) |
|---|---|---|---|---|
| Otomobil | %82 | 4.5 × 1.8 m | 180 km/sa (sürücü limiti belirler) | 2.6 / 4.5 |
| Motosiklet | %4 | 2.2 × 0.8 m | 180 km/sa | 4.0 / 7.0 |
| Otobüs | %4 | 12 × 2.55 m | 70 km/sa | 1.0 / 3.5 |
| Kamyon | %6 | 9 × 2.5 m | 90 km/sa | 1.0 / 4.0 |
| Tır | %4 | 16.5 × 2.55 m | 80 km/sa | 0.6 / 3.5 |

Pay dayanağı: Ankara'da kayıtlı ~135 bin motosiklet / 2.78 milyon motorlu taşıt (≈%5, TÜİK 2024); KGM 2024
devlet yollarında taşıt-km'de otobüs %3.8, ağır taşıt %21.6 (şehirlerarası) → şehir içi arterde yaklaşık yarısı,
%10 ağır (Senaryo Planı'ndaki "%10 ağır araç" örneğiyle aynı); kamyon:tır = 60:40. **Eskişehir Yolu'nun kendi
sayımıyla kalibre edilmedi.**

## 4. Sürücüler (Katman 3)

Ayrıntı: `docs/driver_definitions_TR.md`. Özet: sakin / normal / agresif (deli) profilleri, telefonla oyalanan
sürücüler (driverstate), deli ağır vasıta şoförleri, şerit arasından geçen motosiklet. **Delilik oranı** =
agresif sürücü payı.

## 5. SUMO modelleri

| Model | Ayar | Ne yapar |
|---|---|---|
| Araç takip: **Krauss** | SUMO varsayılanı, `sigma` ile kusurlu | öndeki araca göre hız seçimi; çarpışmasız güvenli hız |
| Şerit değiştirme: **SL2015** (alt şerit) | `--lateral-resolution 0.8` | şerit değiştirme yanal hızla (anlık değil); motosiklet şerit arasından geçebilir |
| **driverstate** cihazı | dikkatsiz sürücülerde | algı hatası ve geç tepki (telefon) |
| **SSM** cihazı (güvenlik) | araçların %20'sinde; TTC eşiği 1.5 sn, DRAC eşiği 3 m/s², menzil 50 m | riskli yaklaşmaları sayar |
| Çarpışma kontrolü | `--collision.action warn`, `--collision-output` | gerçek çarpışmaları kaydeder (araçlar yolda kalır) |
| Teleport | 300 sn | 300 sn takılan araç silinir (hiçbir koşuda olmadı) |
| Adım | 0.5 sn | |

## 6. Talep ve süreler

| Talep seviyesi | Araç/saat/yön (3 şerit) | Kullanıldığı senaryolar |
|---|---|---|
| düşük | 1800 | 1.1, 1.2 |
| orta | 3600 | 1.3, 1.4 |
| orta-yüksek | 4400 | 1.7, taramanın yarısı |
| yüksek | 5100 | 1.5, 1.6, taramanın yarısı |

Isınma 600 sn (metriklere girmez) → ölçüm 3600 sn → boşalma en çok 1200 sn. Araçlar yolun başından en uygun
şeritten ve en yüksek hızla girer (`departLane=best`, `departSpeed=max`).

## 7. Olaylar (Katman 4)

**Ani fren (1.7 ve tarama):** Her yönde 1.5–2.5 dakikada bir, yolun ortasında (8–12. segment, ~3.5–6 km)
rastgele bir noktada **her şeritte birer araç** 2.5 sn'de 10 km/sa'e iner, 4 sn yavaş gider, sonra normale döner
(yola düşen cisim, radar, kaza merakı). Kayıt: `events.csv`.

## 8. Ölçüm

| Kayıt | Çözünürlük | Dosya | Kullanım |
|---|---|---|---|
| Segment ölçümü (edgeData) | 500 m × 10 sn | `segment_metrics.csv` | segment hızları, temel diyagram |
| Hücre ölçümü (E2 dedektörleri) | 100 m × her şerit × 10 sn | `cell.xml.gz`, `cell_metrics.csv` | zaman–uzay, sıkışıklık/dalga tespiti, şerit bazlı grafik |
| Araç örnekleri (FCD) | bütün araçlar, 10 sn | `fcd.xml.gz` | ölçülen delilik, araç türü grafikleri |
| Yolculuklar | araç başına | `tripinfo.xml` | süre, hız, zaman kaybı, durma, giriş beklemesi |
| Şerit değiştirmeler | her değiştirme, sebebiyle | `lanechanges.xml.gz` | şerit değiştirme haritası, sağdan sollama |
| Güvenlik (SSM) | çatışma başına | `ssm.xml.gz` | TTC, DRAC, risk matrisi |
| Çarpışmalar | her çarpışma | `collisions.xml` | yer, zaman, çarpan/çarpılan tipi |
| Yörünge (isteğe bağlı `--yorunge`) | her araç, 1 sn | `trajectories.csv.gz` | yörünge diyagramı |
| Ayarlar | koşu başına | `manifest.json` | tekrarlanabilirlik (bütün ayarlar + SUMO komutu) |

## 9. Ölçütlerin tanımları

| Ölçüt | Tanım |
|---|---|
| Ort. yolculuk süresi / hızı | ölçüm penceresinde yola çıkan araçların ortalaması |
| Zaman kaybı | serbest akışa göre kaybedilen süre (SUMO `timeLoss`) |
| Hız std | segment hızlarının zaman–uzaydaki standart sapması |
| Sıkışıklık olayı | 100 m hücre hızının **< 50 km/sa** olduğu, birbirine değen hücre kümesi, **≥ 30 sn** |
| Geri yayılan dalga | olayın başı zamanla yukarı akışa (geriye) kayıyorsa (dur-kalk dalgası) |
| Büyüyen kuyruk / sabit | kuyruk ucu geriye uzuyor ama baş yerinde / hiçbiri yerinden oynamıyor |
| Genlik | olay öncesi hız − olaydaki en düşük hız |
| Kuyruk | hızı < 30 km/sa olan toplam yol uzunluğu |
| TTC < 1.5 sn | çarpışmaya 1.5 sn'den az kalan yaklaşma; SSM'nin "111" tipi (alt şerit yanılgısı) hariç; 100 SSM'li araç başına |
| DRAC > 3 m/s² | çarpışmayı önlemek için 3 m/s²'den sert fren gereken yaklaşma |
| Acil fren | SUMO'nun saydığı, istenen frenden sert fren yapma sayısı |
| Çarpışma | SUMO'nun gerçek çarpışma sayacı |
| Giriş beklemesi | aracın yola girebilmek için haritanın dışında beklediği süre (`departDelay`) |
| Sıkışıklık tetikleyicisi | olay başlamadan en çok 60–90 sn önce, olayın 0.5 km önü ile 1 km ilerisi arasında çarpışma → "çarpışma", ani fren → "ani fren", hiçbiri yoksa "kendiliğinden" (yoğunluk, şerit değiştirme, ağır vasıta) |

Dalga tanımı ve eşikler bizim seçimimizdir (SRS'de açık konu D-13; `defaults.json → olcum`).

## 10. Deney tasarımı

1. **Senaryo seed deneyi:** 1.1–1.7 × **10 seed** (1–10). Amaç: hangi senaryonun en çok kaza / sıkışıklık ürettiği,
   sonuçların seed'e göre ne kadar oynadığı, en kötü seed'ler. Koşular sırayla (paralel değil; RAM sınırı).
2. **Delilik taraması:** 1.7 ile aynı ana yol ve aynı ani fren olayı; delilik **0, 0.2, 0.4, 0.6, 0.8, 1.0** ×
   talep **orta-yüksek, yüksek** × **3 seed** = 36 koşu. Amaç: "trafik delilikten mi oluşuyor, kurallı sürüşte de
   oluşuyor mu?" sorusu. Senaryolar `src/make_sweep.py` ile `scenarios/sweep/` altında üretilir.
3. **En kötü seed'lerin yörünge koşusu:** en çok sıkışıklık / çarpışma üreten seed'ler `--yorunge` ile yeniden
   koşulur (aynı seed aynı sonucu verir), araç yörüngeleri çizilir.

Komutlar:
```bash
./run.sh coklu 1.1 1.2 1.3 1.4 1.5 1.6 1.7 --seedler "1 2 3 4 5 6 7 8 9 10"
./run.sh coklu $(python3 src/make_sweep.py) --seedler "1 2 3"
python3 src/analysis/multi_run.py senaryo 1.1 1.2 1.3 1.4 1.5 1.6 1.7     # figures/multi_seed/
python3 src/analysis/multi_run.py tarama                                 # figures/chaos_sweep/
flatpak run --command=python3 --filesystem=home org.eclipse.sumo src/simulation.py 1.7 --seed N --yorunge
python3 src/analysis/plots.py 1.7 --seed N                          # tek koşu grafikleri (1–10)
```

## 11. Grafikler

**Her koşu** (`figures/<senaryo>/uncontrolled_s<seed>/`): 1 zaman–uzay hız · 2 temel diyagram · 3 segment
hızları · 4 yolculuk süreleri · 6 araç türleri (şerit kullanımı, hız, takip aralığı) · 7 şerit bazlı zaman–uzay ·
8 şerit değiştirme haritası · 9 ani fren etkisi (olaya hizalı ortalama) · 10 yörünge (yalnızca `--yorunge` ile).

**Çok seed** (`figures/multi_seed/`) ve **delilik taraması** (`figures/chaos_sweep/`):
1 seed dağılımı · 2 nerede birikiyor · 3 nasıl birikiyor (tetikleyici, tür, süre–derinlik, dalga yayılma hızı) ·
4 risk matrisi (kim kimi tehlikeye atıyor, telefon etkisi) · 5 delilik → trafik/güvenlik eğrileri · 6 girdi
delilik → ölçülen davranış · `summary.csv`, `worst_seeds.csv`.

**Karşılaştırma** (`figures/comparison/`): seed 1 için senaryoların ana ölçütleri ve delilik paneli.

## 12. Veri kaynakları

| Veri | Kaynak | Kullanıldığı yer |
|---|---|---|
| Ankara motosiklet ve taşıt sayısı | TÜİK 2024 (haber aktarımı): <https://www.trthaber.com/haber/ekonomi/trafikte-dengeler-degisti-5-ilde-motosiklet-zirvede-901263.html>, <https://www.cnbce.com/otomotiv/trafige-kayitli-arac-sayisi-2024te-yuzde-135-artti-h8729> | motosiklet payı |
| Taşıt-km dağılımı | KGM Karayolu Ulaşım İstatistikleri 2024: <https://www.kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Yayinlar/YayinPdf/KarayoluUlasimIstatistikleri2024.pdf> | otobüs ve ağır taşıt payı |
| Ağır taşıt eğilimi | KGM 2015–2020 ağır taşıt raporu: <https://www.kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Yayinlar/YayinPdf/KarayollarındaAgirTasitTrafigininveYukTasimacıligininOzellikleriveEğilimleri(2015-2020).pdf> | kamyon:tır oranı |
| Sürücü kusurları | EGM aylık bültenler 2023: <https://www.trafik.gov.tr/kurumlar/trafik.gov.tr/04-Istatistik/Aylik/202309/ekim23.pdf>; KGM kaza özeti 2023: <https://kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Trafik/TrafikKazalariOzeti2023.pdf> | hız ve şerit değiştirme davranışları |
| Hatalı şerit değiştirme | EGM 2023 ilk 5 ay: <https://haber.sol.org.tr/haber/egm-yilin-ilk-5-ayinda-207-bin-675-kaza-gerceklesti-1056-kisi-oldu-377214> | makas davranışı |
| Hız toleransı | KTK md. 51: <https://e-yasamrehberi.com/oto-rehberi/karayolu-hiz-sinirlari.html> | normal sürücünün %8 aşımı |
| Telefon kullanımı | EGM denetimleri 2019/2020: <https://www.turkiyegazetesi.com.tr/yasam/cep-telefonu-kullanan-5-bin-surucuye-ceza-648725>, <https://www.trthaber.com/haber/turkiye/turkiye-genelinde-18-bin-surucuye-cep-telefonu-cezasi-492190.html> | dikkatsiz sürücü payı |
| Türk sürücü davranışı | Özkan & Lajunen (DBQ): <https://avesis.metu.edu.tr/yayin/47a180ad-79a9-412d-b109-3a2a34bcb1c4/a-new-addition-to-dbq-positive-driver-behaviours-scale> | agresif profil yönü |
| Senaryo kataloğu | `~/SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx` | 1.1–1.7 tanımları |

## 13. Varsayımlar ve bilinen sınırlar

1. **Kalibrasyon yok:** talep seviyeleri, araç payları ve sürücü parametreleri Eskişehir Yolu verisiyle ölçülmedi.
2. **Giriş noktası etkisi:** araçlar haritanın başında doğuyor. Yüksek talepte (1.5) yolun ilk ~300 m'sinde
   biriken yavaşlama kısmen yapaydır (gerçekte kuyruk haritadan önceki yolda olurdu); grafiklerde işaretli.
   Yola giremeyen araçların bekleme süresi ayrı ölçüt (giriş beklemesi).
3. **SSM ve alt şerit modeli:** SSM yanal konuma bakmaz. Aynı şeridi yan yana paylaşan araçlar (motosiklet +
   otomobil) "çarpışma (tip 111)" sayılıyor; bunlar TTC'den çıkarıldı. Ancak şerit arasından geçen motosikletin
   yanındaki araçla yakınlığı yine de "takip" olarak sayılabileceği için motosikletin TTC/DRAC değerleri
   olduğundan yüksek olabilir. Gerçek çarpışmalar SUMO'nun kendi kaydından alınır.
4. **Krauss modeli kararlıdır:** küçük bozulmaları söndürür; IDM/EIDM ile dalgalar daha kolay büyüyebilir
   (README "Açık karar"). Bu aşamada Krauss kullanıldı.
5. **Kategori 1'de darboğaz yok:** rampa, kavşak, şerit daralması yok; sıkışıklık ancak ani fren, çarpışma, yoğunluk
   ve sürücü davranışıyla oluşabilir.
6. **Rastgelelik:** her senaryo 10 seed (tarama 3 seed); tek seed sonucu genelleme için yetersizdir.
