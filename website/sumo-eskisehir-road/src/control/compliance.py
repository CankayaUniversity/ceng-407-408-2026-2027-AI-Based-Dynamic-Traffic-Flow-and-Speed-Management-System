"""
DRIVER COMPLIANCE (Scenario Plan: compliance 25%/50%/75%/100%; SRS A-05)

When the limit of a segment is lowered in SUMO, EVERYBODY on it follows the new limit (100% compliance).
With a compliance u < 1, a share (1-u) of the vehicles is marked as "not complying" on departure; they ignore the
dynamic limit and keep driving by the legal limit:
    speedFactor = own_speedFactor * legal_limit / segment_limit
The segment of a non-complying vehicle is followed by a TraCI subscription and updated when segment or limit changes.
Without control there is no compliance to apply.
"""
import traci
from traci import constants as tc


class Uyum:
    def __init__(self, oran, rng, yasal):
        self.oran = oran
        self.rng = rng
        self.yasal = yasal               # {segment_id: km/h}
        self.uymayan = {}                # vid -> [own speedFactor, current segment]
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
