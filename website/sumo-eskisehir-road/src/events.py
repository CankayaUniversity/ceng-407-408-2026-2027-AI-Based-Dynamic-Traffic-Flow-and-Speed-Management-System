"""
LAYER 4 — EVENT SYSTEM

Applies the "olaylar" (events) list of the scenario through TraCI during the simulation and records every event.

Events so far:
    ani_fren   (1.7) sudden braking: a random vehicle on given segments brakes suddenly, drives slowly for a moment and
               returns to normal. Trigger of phantom jams (stop-and-go waves without an accident or junction).
               Settings: yonler, segmentler [first, last] (index), aralik_s [min, max], hedef_hiz_kmh,
               fren_suresi_s, yavas_kalma_s

To add an event: put a class into the _OLAYLAR dictionary (methods baslat / adim).
Planned for later categories: accidents (2.x), demand surge from side roads / ramps (3.6, 4.6), slow vehicle (6.4).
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
        self.bekleyen = []          # (time, function) — actions for later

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
                    pass            # the vehicle may have left the road meanwhile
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
                self.siradaki[yon] = t + 1          # no suitable vehicle, try again 1 s later
                continue
            if self.ayar.get("tum_seritler"):
                # braking across the road: on every lane the vehicle closest to a random point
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
                        f"{len(secilen)} vehicles, mean {v0:.0f} km/h -> {self.ayar['hedef_hiz_kmh']} km/h")
            self.siradaki[yon] = t + self.rng.uniform(*self.ayar["aralik_s"])


_OLAYLAR = {"ani_fren": AniFren}


class OlayYoneticisi:
    def __init__(self, olay_listesi, segmentler, rng, kaydet):
        """kaydet(t, segment_id, olay_tipi, arac_id, aciklama) -> writes to events.csv."""
        self.olaylar = []
        for ayar in olay_listesi:
            if ayar["tip"] not in _OLAYLAR:
                raise ValueError(f"Unknown event type: {ayar['tip']} (available: {list(_OLAYLAR)})")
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
