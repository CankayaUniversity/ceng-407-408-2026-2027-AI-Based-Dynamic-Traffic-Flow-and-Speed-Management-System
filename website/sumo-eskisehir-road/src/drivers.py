"""
KATMAN 3 — SÜRÜCÜ SİSTEMİ

Sürücü profilleri: araç takibi (Krauss) ve şerit değiştirme (LC2013 / alt şerit açıksa SL2015) parametreleri.
Profil, aracın fiziksel özelliklerinden (arac.py) bağımsızdır; otomobil de motosiklet de "agresif" olabilir.
Otobüs/kamyon/tır kendi sabit davranışıyla gider; onların "deli" payı arac.py'deki AGIR_DELI ile verilir.

DELİLİK ORANI (KGM'nin "kaos" metriğine karşılık gelen bizim tanımımız)
    Trafikteki kural dışı/sabırsız sürücülerin payı (0-1). Senaryodaki sürücü karışımındaki "agresif" payıdır;
    ağır vasıtalarda aynı pay "sol şerit işgal eden ağır vasıta" olarak uygulanır.
    1.1/1.3/1.5 = 0 · 1.4/1.7 (karma) = 0.2 · 1.2/1.6 = 1.0
    Ölçülen karşılıkları (metrikler.py -> run_summary.json, "delilik_*" alanları): limit+%10 üstü hız payı,
    1 sn'den kısa takip payı, sol şerit kullanım payı, sol şeritteki ağır vasıta payı, sağdan sollama payı.

Delilik profiline eklenen davranışlar ve dayanakları (Türkiye verisi; sayılar parametreye birebir
çevrilemez, yön ve büyüklük için kullanıldı — VARSAYIM):
  1. Hız toleransı sömürüsü — KTK md. 51: limiti %10'a kadar aşana işlem yapılmaz. Sürücülerin çoğu bu
     yüzden "limit + %10" ile gider: normal profil speedFactor 1.08 (cezanın hemen altı), agresif 1.20.
     EGM 2023: ölümlü-yaralanmalı kazalardaki sürücü kusurlarının ~%37'si "hızı şartlara uydurmamak".
  2. Hatalı / ani şerit değiştirme ("makas") — EGM 2023 ilk 5 ay: 8.817 yaralanmalı kazada kusur "hatalı
     şerit değiştirme". Agresif: küçük boşluğa dalma (lcAssertive 3), yol vermeme (lcCooperative 0.2),
     hızlı yanal manevra (maxSpeedLat 2.0 m/s; sakin 1.0), sağdan sollama (lcOvertakeRight 1,
     lcSpeedGainRight 1 — SUMO varsayılanı 0.1).
  3. Sol şerit işgali — KTK md. 46: sol şerit sollama içindir. Agresif lcKeepRight 0.
  4. Yakın takip — agresif tau 0.6 sn (Krauss'ta tau >= tepki süresi olmalı, tepki 0.5 sn).
  5. Dikkat dağınıklığı (telefon) — EGM özel denetimleri: kontrol edilen sürücülerin %6.9 (2019) ile
     %15.5'i (2020) seyir halinde telefon kullanırken yakalandı. Profil başına "dikkatsiz" payı
     (sakin %5, normal %10, agresif %20; karmada ortalama ~%10). Dikkatsiz sürücüye SUMO'nun
     driverstate cihazı takılır: öndeki aracın mesafesini/hızını hatalı algılar, geç tepki verir.
  6. Motosikletin şerit arasından geçmesi — arac.py (alt şerit modeli, yalnızca motosiklet).
  7. Ağır vasıtanın sol şeridi kullanması — arac.py AGIR_DELI.

Parametrelerin anlamı:
    sigma          sürücü kusuru / hız dalgalanması (0-1)
    tau            öndeki araçla takip süresi (sn); küçük = yakın takip
    minGap         dururken bırakılan mesafe (m)
    speedFactor    limite göre istenen hız (1.20 = %20 fazlası); speedDev = sürücüler arası fark
    decel/accel    en sert normal fren / ivme çarpanı (aracın değerine çarpılır)
    lcSpeedGain    hız kazanmak için şerit değiştirme isteği (büyük = sürekli değiştirir)
    lcSpeedGainRight sağa geçerek hız kazanma isteği (sağdan sollamanın sıklığı)
    lcKeepRight    sağ şeride dönme isteği (0 = sol şeritte kalır)
    lcAssertive    küçük boşluklara girme cesareti
    lcCooperative  başkasına yol açma isteği (1 = çok yardımsever)
    lcImpatience   beklerken sabırsızlaşma
    lcOvertakeRight sağdan sollama (0 = kurala uyar)
    maxSpeedLat    yanal hız (m/s); yalnızca alt şerit modeli açıkken etkili (şerit değiştirmenin sertliği)
    actionStepLength TEPKİ SÜRESİ (sn). Gerçek sürücü tepkisi ~0.7-1.5 sn; fantom sıkışıklığı büyüten budur.
    dikkatsiz_pay  bu profildeki sürücülerin dikkati dağınık (telefon) olanlarının payı
"""

PROFILLER = {
    "sakin": dict(
        renk="0.85,0.85,0.9", actionStepLength=1.0, sigma=0.2, tau=1.2, minGap=2.5, ivme_carpani=1.0, fren_carpani=1.0,
        speedFactor=1.0, speedDev=0.05,
        lcSpeedGain=1.0, lcSpeedGainRight=0.1, lcKeepRight=1.0, lcAssertive=1.0, lcCooperative=1.0,
        lcImpatience=0.0, lcOvertakeRight=0.0, maxSpeedLat=1.0, dikkatsiz_pay=0.05,
    ),
    "normal": dict(
        renk="0.35,0.6,1", actionStepLength=1.0, sigma=0.4, tau=1.0, minGap=2.0, ivme_carpani=1.1, fren_carpani=1.1,
        speedFactor=1.08, speedDev=0.06,
        lcSpeedGain=2.0, lcSpeedGainRight=0.3, lcKeepRight=0.5, lcAssertive=1.5, lcCooperative=0.7,
        lcImpatience=0.3, lcOvertakeRight=0.2, maxSpeedLat=1.3, dikkatsiz_pay=0.10,
    ),
    "agresif": dict(
        renk="1,0.3,1", actionStepLength=0.5, sigma=0.7, tau=0.6, minGap=1.5, ivme_carpani=1.23, fren_carpani=1.33,
        speedFactor=1.20, speedDev=0.10,
        lcSpeedGain=8.0, lcSpeedGainRight=1.0, lcKeepRight=0.0, lcAssertive=3.0, lcCooperative=0.2,
        lcImpatience=1.0, lcOvertakeRight=1.0, maxSpeedLat=2.0, dikkatsiz_pay=0.20,
    ),
    # 6.3 yağış benzeri sürüş için hazır (Kategori 6)
    "temkinli": dict(
        renk="0.5,0.8,0.8", actionStepLength=1.0, sigma=0.3, tau=1.8, minGap=3.5, ivme_carpani=0.8, fren_carpani=0.8,
        speedFactor=0.85, speedDev=0.05,
        lcSpeedGain=0.5, lcSpeedGainRight=0.1, lcKeepRight=1.5, lcAssertive=0.8, lcCooperative=1.0,
        lcImpatience=0.0, lcOvertakeRight=0.0, maxSpeedLat=0.8, dikkatsiz_pay=0.05,
    ),
}

DAVRANIS_ALANLARI = ("actionStepLength", "sigma", "tau", "minGap", "speedFactor", "speedDev", "lcSpeedGain",
                     "lcSpeedGainRight", "lcKeepRight", "lcAssertive", "lcCooperative", "lcImpatience",
                     "lcOvertakeRight", "maxSpeedLat")

# Dikkatsiz (telefonla oyalanan) sürücünün algı hataları: SUMO driverstate cihazı parametreleri.
# initialAwareness 1 = tam dikkat; düşük değer algı hatasını büyütür. VARSAYIM.
DIKKATSIZ_PARAM = {
    "has.driverstate.device": "true",
    "device.driverstate.initialAwareness": "0.5",
    "device.driverstate.minAwareness": "0.1",
    "device.driverstate.errorTimeScaleCoefficient": "100",
    "device.driverstate.errorNoiseIntensityCoefficient": "0.2",
    "device.driverstate.speedDifferenceErrorCoefficient": "0.15",
    "device.driverstate.headwayErrorCoefficient": "0.75",
}


def davranis(profil, accel, decel, takip_modeli="Krauss"):
    """Profilin vType'a yazılacak davranış öznitelikleri; ivme/fren aracın değeriyle çarpılır.
    takip_modeli: "Krauss" (SUMO varsayılanı) | "IDM" | "EIDM" (tepki gecikmesi ve algı hatası içeren IDM).
    EIDM kendi tepki süresi modelini kullanır; actionStepLength yazılmaz."""
    p = PROFILLER[profil]
    d = {k: p[k] for k in DAVRANIS_ALANLARI}
    d["carFollowModel"] = takip_modeli
    if takip_modeli == "EIDM":
        d.pop("actionStepLength")
    d["accel"] = round(accel * p["ivme_carpani"], 2)
    d["decel"] = round(decel * p["fren_carpani"], 2)
    d["color"] = p["renk"]
    return d


def delilik_orani(karisim):
    """Sürücü karışımındaki agresif (deli) payı."""
    return float(karisim.get("agresif", 0.0))
