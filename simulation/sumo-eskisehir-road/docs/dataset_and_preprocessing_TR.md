# Veri Seti Tanımı ve Ön İşleme (Dataset Description & Preprocessing)

*SUMO Eskişehir Yolu Projesi · Son güncelleme: 29 Kasım 2026 · Kapsam: Kategori 1 (1.1–1.7) ve delilik taraması,
bütün koşular kontrolsüz (sabit limit).* İlgili belgeler: `driver_definitions_TR.md`, `tools_and_methods_TR.md`.

---

## 1. Veri setinin özeti

| Özellik | Değer |
|---|---|
| Tür | **Simülasyonla üretilmiş (sentetik) trafik verisi.** Gerçek sensör / dedektör verisi yok. |
| Üretici | SUMO 1.28 mikroskobik trafik simülatörü + TraCI (Python) |
| Yer | Ankara Eskişehir Yolu, Ümitköy–Söğütözü, iki yön (doğu 9.33 km, batı 9.53 km), yalnızca ana yol |
| Mekânsal birim | 500 m segment (38 segment: her yönde 19) ve 100 m × şerit hücre (~190 hücre × 3 şerit) |
| Zamansal çözünürlük | 10 sn (segment, hücre, araç örnekleri); 1 sn (isteğe bağlı yörünge); olay bazlı (yolculuk, şerit değiştirme, çatışma, çarpışma) |
| Bir koşunun süresi | 600 sn ısınma + 3600 sn ölçüm + en çok 1200 sn boşalma |
| Koşu sayısı | 7 senaryo × 10 seed = 70 · delilik taraması 12 grup × 3 seed = 36 · **toplam 106 koşu** |
| Koşu başına araç | ~3 600 (düşük talep) – ~10 200 (yüksek talep) yolculuk (ölçüm penceresi) |
| Koşu başına satır (örnek: 1.4) | segment 17 800 · hücre 88 000 · araç örneği (FCD) ~1.2 milyon |
| Boyut | koşu başına ~25–40 MB; toplam ~3–4 GB |
| Konum | `outputs/<senaryo>/uncontrolled_s<seed>/` (tarama: `outputs/sweep/d<delilik>_<talep>/…`) |
| Tekrarlanabilirlik | her koşuda `manifest.json`: bütün ayarlar + tam SUMO komutu; aynı seed aynı sonucu verir |

**Değişkenler (deney faktörleri):** talep (1800 / 3600 / 4400 / 5100 araç/sa/yön), sürücü karışımı ve
**delilik oranı** (0–1), ani fren olayı (var/yok), rastgele tohum (seed). Sabitler: ağ, 3 şerit, limit 82 km/sa,
araç karışımı (%82 otomobil, %4 motosiklet, %4 otobüs, %6 kamyon, %4 tır).

---

## 2. Ham girdiler (veriyi üretmek için kullanılanlar)

| Girdi | Kaynak | Not |
|---|---|---|
| Yol geometrisi | OpenStreetMap → önceki demonun Eskişehir Yolu ağı (`~/eskisehir_demo/eskisehir.net.xml`) | yeniden indirilmedi; koordinatlar UTM 36 |
| İki yönün güzergâhı | doğrulanmış ana yol rotaları (`dogu_ana`, `bati_ana`) | demo aşamasında elle doğrulandı |
| Araç payları | TÜİK 2024 (Ankara motosiklet), KGM 2024 taşıt-km | VARSAYIM; Eskişehir Yolu sayımı değil |
| Sürücü davranışları | EGM 2023 kusur istatistikleri, KTK md. 46/51, EGM telefon denetimleri, Türk DBQ çalışmaları | yön ve büyüklük; kalibre edilmedi |
| Senaryo tanımları | `SUMO_Ankara_Eskisehir_Tum_Senaryolar.docx` → `scenarios/*.json` | |

---

## 3. Veri setinin dosyaları ve alanları (her koşu klasörü)

### 3.1 Zaman serileri (makine öğrenmesi / analiz için ana tablolar)

**`segment_metrics.csv`** — segment × 10 sn (SRS Ek A.1 alanları)

| Alan | Birim | Açıklama |
|---|---|---|
| `run_id` | — | `<senaryo>_<kontrol>_s<seed>` |
| `sim_time_s` | sn | aralığın bitiş zamanı |
| `segment_id`, `yon`, `bas_km` | —, —, km | segment kimliği, yön, yol başından uzaklık |
| `mean_speed_kmh` | km/sa | segmentteki ortalama hız; araç yoksa boş |
| `flow_veh_h` | araç/sa | segmentten çıkan araç akışı |
| `density_veh_km_lane` | araç/km/şerit | yoğunluk |
| `occupancy_pct` | % | doluluk |
| `valid` | bool | ölçüm geçerli mi (sensör hatası senaryoları için ayrıldı) |

**`cell_metrics.csv`** — 100 m hücre × 10 sn (3 şeridin ağırlıklı ortalaması): `sim_time_s`, `hucre_id`,
`segment_id`, `yon`, `km_bas`, `mean_speed_kmh`, `density_veh_km_lane`. Şerit bazlı ham değerler
`cell.xml.gz` içinde (E2 dedektörü, her şerit ayrı).

**`fcd.xml.gz`** — her araç × 10 sn: `id`, `type` (araç türü + sürücü profili), `speed` (m/s), `lane`,
`leaderGap` (öndeki araca mesafe, m), `leaderSpeed`.

**`trajectories.csv.gz`** (yalnızca `--yorunge` koşularında) — her araç × 1 sn: `t`, `arac`, `tip`, `yon`, `km`,
`hiz_kmh`, `serit`.

### 3.2 Olay kayıtları

| Dosya | Bir satır = | Alanlar |
|---|---|---|
| `tripinfo.xml` | bir yolculuk | kalkış/varış zamanı ve şeridi, `departDelay` (giriş beklemesi), `duration`, `routeLength`, `timeLoss`, `waitingTime`, `waitingCount` (durma), `vType`, `speedFactor`, takılı cihazlar |
| `lanechanges.xml.gz` | bir şerit değiştirme | araç, tip, zaman, nereden/nereye şerit, yön (`dir`: +1 sol, −1 sağ), `reason` (speedGain, keepRight, …), öndeki/arkadaki araç mesafeleri |
| `ssm.xml.gz` | bir çatışma (araç %20'sinde) | ego ve karşı araç, `minTTC` (değer, tip, konum), `maxDRAC` |
| `collisions.xml` | bir çarpışma | zaman, şerit, konum, çarpan/çarpılan araç ve tipi, hızları |
| `events.csv` | bir olay | ani fren (zaman, segment, araçlar, hız düşüşü), çevrimiçi hız düşüşü uyarısı |
| `control_log.csv` | segment × 60 sn | ölçülen hız, ham ve güvenli limit (kontrolsüzde hep 82, `kontrol_yok`) |

### 3.3 Türetilmiş tablolar (ön işleme çıktısı)

| Dosya | İçerik |
|---|---|
| `waves.csv` | tespit edilen her sıkışıklık olayı: yön, başlangıç/bitiş, süre, tür (geri yayılan / büyüyen kuyruk / sabit), kapsadığı km, en düşük hız, genlik, geri yayılma hızı |
| `run_summary.json/.csv` | koşu başına ~55 özet ölçüt (yolculuk, hız, throughput, hız std, kuyruk, dalga, TTC, çarpışma, acil fren, şerit değiştirme, araç türüne göre hız/zaman kaybı, ölçülen delilik) |
| `figures/multi_seed/summary.csv` | senaryo başına ortalama, std, min, max ve en kötü seed |
| `figures/multi_seed/worst_seeds.csv` | en çok çarpışma / sıkışıklık / kuyruk üreten seed'ler |

---

## 4. Ön işleme (Preprocessing)

### 4.1 Yol ağının hazırlanması (`src/build_network.py`)
1. **Temizlik (demo aşaması):** OSM'den gelen ağdan yaya yolları, 0 m'lik halkalar, bağlantısız rampalar ve yetim
   düğümler silindi.
2. **Ana yol çıkarımı:** doğrulanmış iki rota boyunca edge'lerin merkez çizgileri uç uca eklenip her yön için tek
   bir çoklu çizgi oluşturuldu; güzergâh, eğrilik ve uzunluk korundu.
3. **Sadeleştirme:** rampalar, yan yollar, kavşaklar ve giriş/çıkış yardımcı şeritleri çıkarıldı (rampa olmadan
   bu şeritler boşlukta biter ve her rampa yerinde yapay darboğaz oluşturuyordu). Her yönde sabit 3 şerit,
   limit 82 km/sa.
4. **Segmentleme:** her yön 500 m'lik parçalara bölündü (son parça 0.5–1.5 segment boyunda kalır); **her segment
   tek bir SUMO edge'i** yapıldı, böylece ölçülen yer ile limitin uygulandığı yer birebir aynı.
5. **Segment tablosu** (`segments.json`): id, yön, sıra, başlangıç/bitiş m, uzunluk, şerit, limit,
   yukarı/aşağı akış komşusu (graf yapısı).
6. Ağ `netconvert` ile üretildi; koordinatlar UTM 36'da bırakıldı (normalizasyon kapalı).

### 4.2 Talep ve araç üretimi (`src/demand.py`)
- Araç türü × sürücü profili × dikkatli/dikkatsiz (ağır vasıtada kurala uyan/deli × dikkatli/dikkatsiz)
  kombinasyonları olasılıklarıyla tek bir `vTypeDistribution`'a yazıldı (25'e kadar alt tip).
- Her yön için sabit saatlik akış (`flow`); araçlar en uygun şeritten, en yüksek hızla girer.

### 4.3 Zaman penceresi ve birimler
- **Isınma atılır:** ilk 600 sn (yol boş başlar, koridoru bir kez geçme süresi ~7 dk). Yalnızca ölçüm
  penceresi (600–4200 sn) metriklere girer. Yolculuklar **kalkış zamanına** göre pencereye alınır.
- Birim dönüşümü: m/s → km/sa; uzunluk m → km.
- Toplama: SUMO dedektörleri 10 sn'lik aralıklarla ortalar; kontrolcü görünümü 60 sn'lik ortalamadır.

### 4.4 Hücre hızlarının hesaplanması
- Her şeritte 100 m'lik E2 alan dedektörü. Hücre hızı = şerit hızlarının **araç-saniye (sampledSeconds) ile
  ağırlıklı** ortalaması. Duran araçlar dahil (sıkışıklık boş görünmez).
- Araç olmayan hücre/segment = **boş (None)**, "serbest akış" kabul edilir (sıfır hız sayılmaz).
- Hücre yoğunluğu = araç-saniye / (aralık × hücre boyu × şerit sayısı).

### 4.5 Temizleme ve filtreler
| Adım | Neden |
|---|---|
| SSM'nin **tip 111** ("çarpışma") kayıtları TTC sayımından çıkarıldı | alt şerit modelinde yan yana aynı şeridi paylaşan araçları (motosiklet + otomobil) yanal konuma bakmadan çarpışma sayıyor; gerçek çarpışma SUMO'nun kendi kaydından alınır |
| `reason="sublane"` şerit değiştirmeleri sayılmadı | şerit içi yanal kayma, gerçek şerit değiştirme değil |
| Bitmeyen / buharlaşan yolculuklar ayrı sayıldı (`bitmeyen_yolculuk`) | ortalama yolculuk süresini bozmasın |
| Takip aralığı için hız > 5 m/s ve 150 m içinde öncü şartı | duran araçta zaman aralığı tanımsız; öncüsü olmayan araç serbest akışta |
| Grafiklerde takip aralığı 6 sn'de kırpıldı | uzun kuyruk ölçeği bozmasın |
| Yolun ilk ~300 m'si "giriş bölgesi" olarak işaretlendi | araçlar burada haritaya doğuyor; yoğun talepte buradaki birikme kısmen yapay |

### 4.6 Etiketleme ve türetilmiş özellikler
- **Sürücü sınıfı:** araç tipi adından (`otomobil_agresif_dikkatsiz` → agresif, dikkatsiz; `kamyon_deli` → ağır-deli).
- **Sıkışıklık olayı:** hücre hızı < 50 km/sa olan, zaman veya uzayda birbirine değen (köşegen dahil) hücre
  kümeleri; 30 sn'den kısa olanlar gürültü sayılıp atılır.
- **Olay türü:** olayın başı zamanla geriye kayıyorsa geri yayılan dalga; yalnızca kuyruk ucu uzuyorsa büyüyen
  kuyruk; ikisi de sabitse sabit. Genlik = olay öncesi hız − en düşük hız; yayılma hızı = başın geriye kayma hızı.
- **Tetikleyici:** olaydan en çok 60–90 sn önce, olayın 0.5 km önü ile 1 km ilerisi arasında çarpışma →
  "çarpışma", ani fren → "ani fren", hiçbiri → "kendiliğinden".
- **Şerit değiştirme sebebi:** `speedGain` + sola → sollama; `speedGain` + sağa → sağa geçip hızlanma (sağdan
  sollama); `keepRight` → sağa dönme; diğerleri → zorunlu/iş birliği.
- **Ölçülen delilik göstergeleri:** limit+%10 üstü payı, 1 sn'den kısa takip payı, sol şerit payı, sol şeritteki
  ağır vasıta payı, sağdan sollama payı (FCD ve şerit değiştirme kaydından).

### 4.7 Normalizasyon
| Ölçüt | Normalize edildiği şey |
|---|---|
| TTC, DRAC olayı | 100 SSM'li araç (SSM araçların %20'sinde) |
| Acil fren | 100 araç |
| Şerit değiştirme | 100 araç·km |
| Risk matrisi | satırdaki sürücü sınıfının SSM'li araç sayısı |
| Çok seed grafikleri | seed başına ortalama (± std) |

---

## 5. Veri setinin sınırları

1. **Sentetik:** bütün değerler simülasyon modeline (Krauss + SL2015) ve varsayılan parametrelere bağlı;
   gerçek Eskişehir Yolu ölçümüyle doğrulanmadı.
2. **Kategori 1'de darboğaz yok:** sıkışıklık az; veri seti çoğunlukla serbest/yoğun akış içerir, ağır
   sıkışıklık örnekleri sınırlı (kaza ve rampa kategorileriyle artacak).
3. **Sınıf dengesizliği:** çarpışma ve dalga olayları nadir; birçok koşuda sıfır.
4. **SSM yanal konuma bakmaz:** motosiklet kaynaklı TTC/DRAC değerleri olduğundan yüksek olabilir.
5. **Giriş noktası etkisi:** yüksek talepte haritaya giremeyen araçlar dışarıda bekler (giriş beklemesi ayrı ölçüt).
