"""
SÜRÜCÜ UYUMU (Senaryo Planı: uyum oranı %25/%50/%75/%100; SRS A-05)

SUMO'da bir segmentin limiti düşürülünce o segmentteki HERKES yeni limite göre gider (%100 uyum).
Uyum oranı u < 1 ise araçların (1-u) kadarı yola çıkarken "uymayan" olarak işaretlenir; bunlar dinamik
limiti yok sayıp yasal limite göre gitmeye devam eder:
    speedFactor = kendi_speedFactor * yasal_limit / segment_limiti
Uymayan araçların bulunduğu segment TraCI aboneliğiyle izlenir; segment veya limit değişince güncellenir.
Kontrolsüz senaryoda uyum uygulanmaz.
"""
import traci
from traci import constants as tc


class Uyum:
    def __init__(self, oran, rng, yasal):
        self.oran = oran
        self.rng = rng
        self.yasal = yasal               # {segment_id: km/sa}
        self.uymayan = {}                # vid -> [kendi speedFactor, bulunduğu segment]
        self.toplam = 0

    @property
    def etkin(self):
        return self.oran < 1.0

    def _ayarla(self, vid, seg, limitler):
        sf, _ = self.uymayan[vid]
        self.uymayan[vid][1] = seg
        if seg in limitler:
            traci.vehicle.setSpeedFactor(vid, sf * self.yasal[seg] / limitler[seg])

    def adim(self, limitler):
        if not self.etkin:
            return
        for vid in traci.simulation.getDepartedIDList():
            self.toplam += 1
            if self.rng.random() >= self.oran:
                self.uymayan[vid] = [traci.vehicle.getSpeedFactor(vid), None]
                traci.vehicle.subscribe(vid, [tc.VAR_ROAD_ID])
        for vid in traci.simulation.getArrivedIDList():
            self.uymayan.pop(vid, None)
        sonuc = traci.vehicle.getAllSubscriptionResults()
        for vid, (sf, seg) in list(self.uymayan.items()):
            yol = sonuc.get(vid, {}).get(tc.VAR_ROAD_ID)
            if yol is not None and yol != seg and not yol.startswith(":"):
                self._ayarla(vid, yol, limitler)

    def limitler_degisti(self, degisen, limitler):
        if not self.etkin:
            return
        for vid, (sf, seg) in self.uymayan.items():
            if seg in degisen:
                self._ayarla(vid, seg, limitler)
