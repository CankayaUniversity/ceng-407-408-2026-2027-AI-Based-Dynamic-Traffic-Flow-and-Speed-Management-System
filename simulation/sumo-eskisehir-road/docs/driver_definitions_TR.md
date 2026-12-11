# Sürücü Tanımları — SUMO Eskişehir Yolu Projesi

*Son güncelleme: 29 Kasım 2026 · Kod: `src/drivers.py` (profiller), `src/vehicles.py` (ağır vasıta ve motosiklet),
`src/demand.py` (karışım) · Ayarlar: `scenarios/defaults.json`*

Bu belge simülasyondaki her sürücü tipinin **nasıl davrandığını**, **SUMO'da hangi parametrelerle kurulduğunu** ve
**hangi veriye dayandığını** anlatır. Bütün sayısal değerler **VARSAYIM**dır: Türkiye verisinden yön ve büyüklük
alındı, ancak Eskişehir Yolu'nda ölçülmüş sürücü verisiyle kalibre edilmedi.

---

## 1. Temel fikir: araç ≠ sürücü

Simülasyonda her araç iki katmanın birleşimidir:

- **Araç (fiziksel):** boy, genişlik, en yüksek hız, ivme, fren gücü. Örneğin bir tır 16.5 m uzunluğundadır ve
  yavaş hızlanır (`src/vehicles.py`).
- **Sürücü (davranış):** öndeki araca ne kadar yakın gittiği, limiti ne kadar aştığı, ne sıklıkla şerit
  değiştirdiği, yol verip vermediği, dikkatinin dağınık olup olmadığı (`src/drivers.py`).

Otomobil ve motosiklet için sürücü profili ayrı seçilir: aynı otomobil "sakin" de "deli" de olabilir. Otobüs,
kamyon ve tır şoförleri kendi mesleki davranışlarıyla gider; bunların bir kısmı "deli şoför" olarak işaretlenir
(bkz. 4. bölüm).

---

## 2. Otomobil ve motosiklet sürücü profilleri

### 2.1 Sakin sürücü (kurallara uyan)
Limitte gider, öndeki araçla güvenli mesafe bırakır (1.2 sn), sağ şeridi kullanır, sollamadan sonra sağa döner,
yol verir, şerit değiştirirken yumuşak ve yavaş geçer. Sağdan sollamaz. Ani hareket etmez.
Senaryo 1.1, 1.3 ve 1.5'te bütün otomobil/motosiklet sürücüleri böyledir.

### 2.2 Normal sürücü (tipik Türk sürücüsü)
Limiti **%8 aşar** (82 km/sa yolda ~89 km/sa): Karayolları Trafik Kanunu md. 51'e göre limiti %10'a kadar aşana
işlem yapılmadığı için sürücülerin çoğu "cezanın hemen altında" gider. Öndeki araca 1.0 sn mesafe bırakır.
Hız kazanmak için orta sıklıkta şerit değiştirir, sağa dönmekte biraz isteksizdir, ara sıra sağdan geçer.
Karma trafiğin yarısını oluşturur.

### 2.3 Agresif / "deli" sürücü (delilik oranını oluşturan sürücü)
Bizim "delilik" dediğimiz, KGM'nin "kaos" dediği davranışın sahibi. Sabırsızdır:

| Davranış | Ne yapıyor | Neden (dayanak) |
|---|---|---|
| Hız | Limiti **%20 aşar** (~98 km/sa), sürücüler arası fark büyük | EGM 2023: ölümlü-yaralanmalı kazalardaki sürücü kusurlarının ~%37'si "hızı şartlara uydurmamak" |
| Yakın takip | Öndeki araca **0.6 sn** mesafeyle gider, durunca 1.5 m bırakır | Yakın takip saldırgan ihlallerin tipik maddesi (Türk DBQ çalışmaları, Özkan & Lajunen) |
| Makas / ani şerit değiştirme | Sürekli hız için şerit değiştirir, **küçük boşluklara dalar**, şeridi sert ve hızlı geçer (yanal hız 2 m/s; sakinin iki katı) | EGM 2023 ilk 5 ay: 8.817 yaralanmalı kazada kusur "hatalı şerit değiştirme" |
| Sol şerit işgali | Sağa **hiç dönmez**, sol şeritte kalır | KTK md. 46: sol şerit sollama içindir |
| Sağdan sollama | Sağ şerit boşsa sağdan geçer | yaygın ihlal |
| Yol vermeme | Şerit değiştirmek isteyene yol açmaz | — |
| Sabırsızlık | Bekledikçe daha küçük boşluklara girer | — |
| Sert fren / ivme | Daha sert hızlanır (%23) ve frenler (%33) | — |
| Hızlı refleks | Kararlarını 0.5 sn'de bir günceller (diğerleri 1.0 sn) | Yakın takip edip çarpışmaması için gerekli (Krauss modelinde takip süresi ≥ tepki süresi) |
| Dikkat dağınıklığı | Bu sürücülerin **%20'si** telefonla oyalanır | bkz. 3. bölüm |

### 2.4 Temkinli sürücü (kategori 6 — yağış için hazır, şu an kullanılmıyor)
Limitin %15 altında gider, 1.8 sn mesafe bırakır, nadiren şerit değiştirir.

### 2.5 Motosiklet sürücüsü
Motosiklet de yukarıdaki profillerden birini alır (sakin/normal/agresif). Ek olarak **şerit arasından geçer:**
SUMO'nun alt şerit (sublane, 0.8 m) modeli açık olduğu için motosiklet şeridin içinde herhangi bir yerde gidebilir,
iki şerit arasındaki boşluktan araçları geçebilir, diğer araçlara yanlamasına daha az mesafe bırakır (0.25 m).
Türkiye şehir içi trafiğinde yaygın bir davranış.

### Parametre tablosu (SUMO karşılıkları)

| Parametre | Anlamı | Sakin | Normal | Agresif | Temkinli |
|---|---|---|---|---|---|
| `speedFactor` | limite göre istenen hız | 1.00 | 1.08 | 1.20 | 0.85 |
| `speedDev` | sürücüler arası hız farkı | 0.05 | 0.06 | 0.10 | 0.05 |
| `tau` | takip süresi (sn) | 1.2 | 1.0 | 0.6 | 1.8 |
| `minGap` | durunca bırakılan mesafe (m) | 2.5 | 2.0 | 1.5 | 3.5 |
| `sigma` | sürücü kusuru / hız dalgalanması (0–1) | 0.2 | 0.4 | 0.7 | 0.3 |
| `actionStepLength` | tepki süresi (sn) | 1.0 | 1.0 | 0.5 | 1.0 |
| ivme / fren çarpanı | aracın değerine çarpılır | 1.0 / 1.0 | 1.1 / 1.1 | 1.23 / 1.33 | 0.8 / 0.8 |
| `lcSpeedGain` | hız için şerit değiştirme isteği | 1 | 2 | 8 | 0.5 |
| `lcSpeedGainRight` | sağa geçerek hızlanma isteği | 0.1 | 0.3 | 1.0 | 0.1 |
| `lcKeepRight` | sağ şeride dönme isteği | 1 | 0.5 | 0 | 1.5 |
| `lcAssertive` | küçük boşluğa girme cesareti | 1 | 1.5 | 3 | 0.8 |
| `lcCooperative` | yol verme isteği | 1 | 0.7 | 0.2 | 1 |
| `lcImpatience` | beklerken sabırsızlaşma | 0 | 0.3 | 1 | 0 |
| `lcOvertakeRight` | sağdan sollama | 0 | 0.2 | 1 | 0 |
| `maxSpeedLat` | şerit değiştirme yanal hızı (m/s) | 1.0 | 1.3 | 2.0 | 0.8 |
| dikkatsiz payı | telefonla oyalanan oranı | %5 | %10 | %20 | %5 |

---

## 3. Telefonla oyalanan (dikkati dağınık) sürücü

**Dayanak:** EGM'nin özel denetimlerinde kontrol edilen sürücülerin **%6.9'u (2019; 78.761'den 5.457)** ve
**%15.5'i (2020; 115.805'ten 18.002)** seyir halinde telefon kullanırken yakalandı. Otobüs/kamyon şoförleriyle
yapılan bir ankette (530 şoför) %51'i sürüşte telefonla temas halinde olduğunu söyledi (beyan, gözlem değil).

**Simülasyonda:** Her profilin bir kısmı "dikkatsiz" olarak doğar (araç tipi adında `_dikkatsiz`). Bu
sürücülere SUMO'nun **driverstate** cihazı takılır:

- öndeki aracın **mesafesini ve hızını yanlış algılar** (algı hatası), hata zamanla yavaşça kayar (dalgın bakış);
- küçük değişiklikleri **geç fark eder** (algı eşiği), bu yüzden geç ve sert frenler.

| Parametre | Değer | Anlamı |
|---|---|---|
| `initialAwareness` | 0.5 | dikkat düzeyi (1 = tam dikkat) |
| `errorTimeScaleCoefficient` | 100 | hatanın ne kadar yavaş değiştiği |
| `errorNoiseIntensityCoefficient` | 0.2 | hatanın büyüklüğü |
| `headwayErrorCoefficient` | 0.75 | mesafe algısındaki hata |
| `speedDifferenceErrorCoefficient` | 0.15 | hız farkı algısındaki hata |

Paylar: sakin %5, normal %10, agresif %20, otobüs/kamyon/tır şoförü %10. Karma trafikte ortalama ~%10, yani
denetim oranlarının ortası.

---

## 4. Ağır vasıta şoförleri (otobüs, kamyon, tır)

### 4.1 Kurala uyan şoför
Sağ şeritte kalır (sağa dönme isteği yüksek: 3–5), nadiren sollar, uzun takip mesafesi bırakır (1.4–1.6 sn).

| | Otobüs | Kamyon | Tır |
|---|---|---|---|
| Boy × en | 12 × 2.55 m | 9 × 2.5 m | 16.5 × 2.55 m |
| En yüksek hız | 70 km/sa | 90 km/sa | 80 km/sa |
| İvme | 1.0 m/s² | 1.0 m/s² | 0.6 m/s² |
| `speedFactor` | 0.95 | 1.00 | 0.95 |
| `tau` (takip, sn) | 1.4 | 1.5 | 1.6 |
| `minGap` (m) | 3.0 | 3.0 | 3.5 |
| `sigma` | 0.4 | 0.5 | 0.5 |
| `lcKeepRight` | 5 | 3 | 5 |
| `lcSpeedGain` | 0.3 | 0.5 | 0.3 |

### 4.2 "Deli" ağır vasıta şoförü
KTK'ya göre ağır taşıt sağ şeritten gitmelidir. Deli şoför **sol şeritlere çıkar**, sollamak için zorlar, yakın
takip eder. Payı senaryonun delilik oranına eşittir (karma trafikte %20). Ayarlar aracın kendi değerlerinin üstüne
yazılır: `lcKeepRight` 0.2, `lcSpeedGain` 2, `lcAssertive` 2, `lcCooperative` 0.3, `tau` 1.0 sn, `sigma` 0.6,
`speedFactor` 1.08. Araç tipi adında `_deli` (ör. `kamyon_deli`).

---

## 5. Delilik oranı

**Tanım:** Trafikteki agresif ("deli") sürücülerin payı, 0–1 arası. KGM'nin "kaos" metriğine karşılık gelen
bizim tanımımızdır. Aynı pay ağır vasıtalarda "deli şoför" olarak uygulanır.

| Senaryo | Sürücü karışımı | Delilik oranı |
|---|---|---|
| 1.1, 1.3, 1.5 | %100 sakin | 0 |
| 1.4, 1.7 (karma) | %30 sakin, %50 normal, %20 agresif | 0.2 |
| 1.2, 1.6 | %100 agresif | 1.0 |
| Delilik taraması (`scenarios/sweep/`) | agresif = d; kalan (1−d) sakin:normal = 3:5 | 0, 0.2, 0.4, 0.6, 0.8, 1.0 |

**Ölçülen delilik** (girdi değil, yolda ortaya çıkan davranış; her koşunun `run_summary.json` dosyasında):

| Alan | Ne ölçer |
|---|---|
| `delilik_hiz_tolerans_asim_payi` | Hızı yasal limit + %10'u (90 km/sa) aşan araç örneklerinin payı |
| `delilik_kisa_takip_payi` | Öndeki araca 1 sn'den kısa zaman aralığıyla gidenlerin payı (hız > 18 km/sa, 150 m içinde öncü olan) |
| `delilik_sol_serit_payi` | En sol şeritteki araç payı (3 şeritte eşit dağılım = 0.33) |
| `delilik_sol_seritte_agir_payi` | Ağır vasıta örneklerinden en sol şeritte olanların payı |
| `delilik_sagdan_sollama_payi` | Şerit değiştirmelerden "hız kazanmak için SAĞA geçme" olanların payı (sağdan sollama dahil) |

Örnekler her 10 sn'de bütün araçlardan alınır (`fcd.xml.gz`), yalnızca ölçüm penceresi (600–4200 sn) sayılır.

---

## 6. Sınırlar ve açık noktalar

- Sürücü parametreleri **kalibre edilmedi.** Türkiye için şehir içi takip mesafesi, şerit değiştirme sıklığı ya da
  sol şerit kullanımı gibi doğrudan parametreye çevrilebilecek gözlem verisi bulunamadı. Elimizdeki veriler kaza
  kusur istatistikleri, denetim sonuçları ve kanun eşikleri.
- KGM'nin "kaos" metriğinin resmi tanımı elimizde değil; bulunursa delilik oranı ona göre yeniden tanımlanmalı.
- Rampa/kavşakta "burnunu sokma" davranışı (yan yoldan ana yola zorla girme) kategori 1'de yok (ana yol dışında yol
  yok); kategori 3–4'te eklenecek.
- Profil oranları (karma = 30/50/20) varsayımdır.

## Kaynaklar

- EGM aylık trafik istatistikleri, 2023: <https://www.trafik.gov.tr/kurumlar/trafik.gov.tr/04-Istatistik/Aylik/202309/ekim23.pdf>
- EGM ilk 5 ay 2023 özeti (hatalı şerit değiştirme): <https://haber.sol.org.tr/haber/egm-yilin-ilk-5-ayinda-207-bin-675-kaza-gerceklesti-1056-kisi-oldu-377214>
- KGM Trafik Kazaları Özeti 2023: <https://kgm.gov.tr/SiteCollectionDocuments/KGMdocuments/Trafik/TrafikKazalariOzeti2023.pdf>
- Hız toleransı (KTK md. 51): <https://e-yasamrehberi.com/oto-rehberi/karayolu-hiz-sinirlari.html>
- EGM telefon denetimi 2020: <https://www.trthaber.com/haber/turkiye/turkiye-genelinde-18-bin-surucuye-cep-telefonu-cezasi-492190.html>
- EGM telefon denetimi 2019: <https://www.turkiyegazetesi.com.tr/yasam/cep-telefonu-kullanan-5-bin-surucuye-ceza-648725>
- Şoför anketi: <https://www.tgrthaber.com/yasam/iki-soforden-biri-seyir-halindeyken-telefonla-temas-halinde-2668638>
- Özkan & Lajunen, Türk DBQ: <https://avesis.metu.edu.tr/yayin/47a180ad-79a9-412d-b109-3a2a34bcb1c4/a-new-addition-to-dbq-positive-driver-behaviours-scale>
- SUMO driverstate: <https://sumo.dlr.de/docs/Driver_State.html> · SUMO sürücü/araç parametreleri: <https://sumo.dlr.de/docs/Definition_of_Vehicles%2C_Vehicle_Types%2C_and_Routes.html>
