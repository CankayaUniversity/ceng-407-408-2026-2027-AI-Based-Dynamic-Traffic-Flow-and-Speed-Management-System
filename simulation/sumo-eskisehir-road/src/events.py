"""
KATMAN 4 — OLAY SİSTEMİ

Senaryodaki "olaylar" listesini simülasyon sırasında TraCI ile uygular ve her olayı kaydeder.

Şimdilik tanımlı olaylar:
    ani_fren   (1.7) Belirli segmentlerdeki rastgele bir araç aniden frenler, kısa süre yavaş gider, normale
               döner. Fantom sıkışıklığın (kaza/kavşak olmadan oluşan dur-kalk dalgası) tetikleyicisi.
               Ayarlar: yonler, segmentler [ilk, son] (sıra no), aralik_s [en az, en çok], hedef_hiz_kmh,
               fren_suresi_s, yavas_kalma_s

Yeni olay eklemek için: _OLAYLAR sözlüğüne bir sınıf ekle (baslat / adim metodları).
Sonraki kategoriler için planlananlar: kaza (2.x), yan yol / rampa talep dalgası (3.6, 4.6), yavaş araç (6.4).
"""
import traci

KIRMIZI = (255, 0, 0, 255)


class AniFren:
    def __init__(self, ayar, segmentler, rng, kaydet):
        self.ayar = ayar
        self.rng = rng
        self.kaydet = kaydet
        ilk, son = ayar["segmentler"]
        self.adaylar = {yon: [s["segment_id"] for s in segmentler
                              if s["yon"] == yon and ilk <= s["sira"] <= son]
                        for yon in ayar["yonler"]}
        self.siradaki = {}
        self.bekleyen = []          # (zaman, fonksiyon) — ileri tarihli işlemler

    def baslat(self, t):
        for yon in self.adaylar:
            self.siradaki[yon] = t + self.rng.uniform(*self.ayar["aralik_s"])

    def adim(self, t):
        kalan = []
        for zaman, is_ in self.bekleyen:
            if t >= zaman:
                try:
                    is_()
                except traci.TraCIException:
                    pass            # araç bu arada yoldan çıkmış olabilir
            else:
                kalan.append((zaman, is_))
        self.bekleyen = kalan

        hedef = self.ayar["hedef_hiz_kmh"] / 3.6
        for yon, zaman in self.siradaki.items():
            if t < zaman:
                continue
            seg = self.rng.choice(self.adaylar[yon])
            arac = [v for v in traci.edge.getLastStepVehicleIDs(seg) if traci.vehicle.getSpeed(v) > hedef + 20 / 3.6]
            if not arac:
                self.siradaki[yon] = t + 1          # uygun araç yok, 1 sn sonra tekrar dene
                continue
            if self.ayar.get("tum_seritler"):
                # kesit freni: rastgele bir noktada her şeritte o noktaya en yakın araç
                nokta = traci.vehicle.getLanePosition(self.rng.choice(arac))
                en_yakin = {}
                for v in arac:
                    ln, d = traci.vehicle.getLaneIndex(v), abs(traci.vehicle.getLanePosition(v) - nokta)
                    if ln not in en_yakin or d < en_yakin[ln][1]:
                        en_yakin[ln] = (v, d)
                secilen = [v for v, _ in en_yakin.values()]
            else:
                secilen = [self.rng.choice(arac)]
            v0 = sum(traci.vehicle.getSpeed(v) for v in secilen) / len(secilen) * 3.6
            for vid in secilen:
                renk = traci.vehicle.getColor(vid)
                traci.vehicle.slowDown(vid, hedef, self.ayar["fren_suresi_s"])
                traci.vehicle.setColor(vid, KIRMIZI)
                t_yavas = t + self.ayar["fren_suresi_s"]
                t_birak = t_yavas + self.ayar["yavas_kalma_s"]
                self.bekleyen.append((t_yavas, lambda v=vid: traci.vehicle.setSpeed(v, hedef)))
                self.bekleyen.append((t_birak, lambda v=vid, r=renk: (traci.vehicle.setSpeed(v, -1),
                                                                        traci.vehicle.setColor(v, r))))
            self.kaydet(t, seg, "ani_fren", " ".join(secilen),
                        f"{len(secilen)} araç, ort. {v0:.0f} km/sa -> {self.ayar['hedef_hiz_kmh']} km/sa")
            self.siradaki[yon] = t + self.rng.uniform(*self.ayar["aralik_s"])


_OLAYLAR = {"ani_fren": AniFren}


class OlayYoneticisi:
    def __init__(self, olay_listesi, segmentler, rng, kaydet):
        """kaydet(t, segment_id, olay_tipi, arac_id, aciklama) -> events.csv'ye yazar."""
        self.olaylar = []
        for ayar in olay_listesi:
            if ayar["tip"] not in _OLAYLAR:
                raise ValueError(f"Bilinmeyen olay tipi: {ayar['tip']} (tanımlılar: {list(_OLAYLAR)})")
            self.olaylar.append(_OLAYLAR[ayar["tip"]](ayar, segmentler, rng, kaydet))
        self.basladi = False

    def adim(self, t, isinma_bitti):
        if not self.olaylar or not isinma_bitti:
            return
        if not self.basladi:
            for o in self.olaylar:
                o.baslat(t)
            self.basladi = True
        for o in self.olaylar:
            o.adim(t)
