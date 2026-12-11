"""
KATMAN 2 — ARAÇ SİSTEMİ

Araç türlerinin FİZİKSEL özellikleri: boy, genişlik, en yüksek hız, ivme, fren, görünüm.
Sürüş davranışı (takip mesafesi, şerit değiştirme, limite göre hız) KATMAN 3'te (surucu.py).

Boyutlar Senaryo Planı'ndaki "temsili araç boyutları" görselinden alındı. İvme/fren değerleri
SUMO varsayılanlarına yakın başlangıç değerleridir (VARSAYIM, kalibre edilmedi).

Kategori 1'de (2026-11-29'dan beri) beş tür: otomobil, motosiklet, otobüs, kamyon, tır. Karışım
defaults.json -> araclar (dayanağı orada). Diğer türler 6.x ve 10.x senaryoları için hazır.

Yanal davranış (alt şerit modeli, defaults.json -> alt_serit): motosiklet şeridin herhangi bir yerinde
gidebilir ve iki şerit arasındaki boşluktan geçebilir (Türkiye'de yaygın "şerit arası" sürüş). Diğer
türler şerit ortasında kalır. Alt şerit modeli kapalıysa yanal alanlar etkisizdir.
"""
import os

GORSEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sumo", "textures")

# surucu_etkiler: bu türde sürücü profili uygulanır mı? (otobüs/kamyon/tır kendi sabit davranışıyla gider)
TURLER = {
    "otomobil": dict(vClass="passenger", length=4.5, width=1.8, maxSpeed=50, accel=2.6, decel=4.5,
                     emergencyDecel=9, guiShape="passenger/sedan", img="car.png",
                     color="0.85,0.85,0.9", surucu_etkiler=True),
    "taksi": dict(vClass="taxi", length=4.5, width=1.8, maxSpeed=45, accel=2.8, decel=5.0,
                  emergencyDecel=9, guiShape="taxi", img="taxi.png", color="1,0.85,0",
                  surucu_etkiler=True),
    "minibus": dict(vClass="bus", length=6.0, width=2.0, maxSpeed=30, accel=1.8, decel=4.0,
                    emergencyDecel=8, guiShape="delivery", img="car.png", color="0.1,0.7,0.65",
                    surucu_etkiler=True),
    "hafif_ticari": dict(vClass="delivery", length=5.5, width=2.0, maxSpeed=36, accel=1.8, decel=4.0,
                         emergencyDecel=8, guiShape="delivery", img="car.png",
                         color="0.6,0.65,0.75", surucu_etkiler=True),
    "otobus": dict(vClass="bus", length=12, width=2.55, maxSpeed=19.4, accel=1.0, decel=3.5,
                   emergencyDecel=7, guiShape="bus/city", img="bus.png", color="0.1,0.65,0.3",
                   surucu_etkiler=False, davranis=dict(sigma=0.4, tau=1.4, minGap=3, speedFactor=0.95,
                                                       speedDev=0.05, lcKeepRight=5, lcSpeedGain=0.3)),
    "otobus_koruklu": dict(vClass="bus", length=18, width=2.55, maxSpeed=19.4, accel=0.8, decel=3.5,
                           emergencyDecel=7, guiShape="bus/flexible", img="articulated_bus.png",
                           color="0.1,0.65,0.3", surucu_etkiler=False,
                           davranis=dict(sigma=0.4, tau=1.5, minGap=3, speedFactor=0.95, speedDev=0.05,
                                         lcKeepRight=5, lcSpeedGain=0.3)),
    "kamyon": dict(vClass="truck", length=9, width=2.5, maxSpeed=25, accel=1.0, decel=4.0,
                   emergencyDecel=7, guiShape="truck", img="truck.png", color="0.4,0.45,0.55",
                   surucu_etkiler=False, davranis=dict(sigma=0.5, tau=1.5, minGap=3, speedFactor=1.0,
                                                       speedDev=0.05, lcKeepRight=3, lcSpeedGain=0.5)),
    "tir": dict(vClass="trailer", length=16.5, width=2.55, maxSpeed=22.2, accel=0.6, decel=3.5,
                emergencyDecel=7, guiShape="truck", img="semi_trailer.png", color="0.55,0.35,0.95",
                surucu_etkiler=False, davranis=dict(sigma=0.5, tau=1.6, minGap=3.5, speedFactor=0.95,
                                                    speedDev=0.05, lcKeepRight=5, lcSpeedGain=0.3)),
    "motosiklet": dict(vClass="motorcycle", length=2.2, width=0.8, maxSpeed=50, accel=4.0, decel=7.0,
                       emergencyDecel=10, guiShape="motorcycle", img=None, color="1,0.45,0.1",
                       surucu_etkiler=True,
                       yanal=dict(latAlignment="arbitrary", minGapLat=0.25, lcSublane=3.0, lcPushy=0.5)),
    "ambulans": dict(vClass="emergency", length=6.5, width=2.2, maxSpeed=45, accel=2.5, decel=5.0,
                     emergencyDecel=9, guiShape="emergency", img=None, color="1,1,1",
                     surucu_etkiler=False, davranis=dict(sigma=0.2, tau=1.0, minGap=2.5, speedFactor=1.3,
                                                         speedDev=0.0, lcSpeedGain=5)),
}

FIZIKSEL_ALANLAR = ("vClass", "length", "width", "maxSpeed", "accel", "decel", "emergencyDecel", "guiShape")

# Ağır vasıtanın (otobüs, kamyon, tır) "deli" sürücüsü: KTK'ya göre ağır taşıt sağ şeritte gitmeli; deli
# olan sol şeritlere çıkar, sollamak için zorlar, yakın takip eder. Payı = senaryonun delilik oranı.
# Aracın kendi davranışının ÜSTÜNE yazılır. VARSAYIM.
AGIR_DELI = dict(lcKeepRight=0.2, lcSpeedGain=2.0, lcAssertive=2.0, lcCooperative=0.3, tau=1.0, sigma=0.6,
                 speedFactor=1.08)
AGIR_TURLER = ("otobus", "otobus_koruklu", "kamyon", "tir")
AGIR_DIKKATSIZ_PAY = 0.10


def fiziksel_ozellikler(tur, alt_serit=False):
    """vType'a yazılacak fiziksel öznitelikler (sözlük)."""
    t = TURLER[tur]
    d = {k: t[k] for k in FIZIKSEL_ALANLAR}
    if t.get("img"):
        d["imgFile"] = os.path.join(GORSEL, t["img"])   # çıktı klasöründen okunduğu için mutlak yol
    if alt_serit:
        d.update(t.get("yanal", {}))
    return d
