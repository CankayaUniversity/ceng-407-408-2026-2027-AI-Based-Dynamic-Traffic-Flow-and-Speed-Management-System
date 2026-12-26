"""
LAYER 5 — SPEED CONTROL SYSTEM: controllers

Every controller has the same interface (SRS NFR-13: adding a method does not change other modules):
    k = Kontrolcu(segmentler, kontrol_ayari)
    ham = k.karar(t, olcum, limitler)   -> {segment_id: raw proposal km/h} or None (no action)
        olcum   : {segment_id: {"hiz": km/h | None, "arac": n, "gecerli": bool}}  (mean of the period)
        limitler: limits applied at the moment
The raw proposal always passes the safety filter (safety_filter.py); the controller need not know about it.

Controllers:
    kontrolsuz  fixed legal limit (SRS FR-18 i)
    kural       rule-based VSL of the earlier demo: stepwise limit from the predicted speed of the 2 segments
                downstream. (SPECIALIST-like and MTFC baselines follow in the next step.)
"""
import forecast as tahmin


class Kontrolsuz:
    ad = "uncontrolled"

    def __init__(self, segmentler, ayar):
        pass

    def karar(self, t, olcum, limitler):
        return None


class Kural:
    ad = "kural"
    # lowest predicted speed downstream -> target limit (km/h). ASSUMPTION: values of the demo.
    ESIKLER = [(35, 50), (55, 60), (70, 70)]
    ARTIS_BEKLEME = 2            # number of consecutive periods the target must stay higher before the limit is raised
    YUMUSATMA = 0.5              # period measurements are smoothed exponentially

    def __init__(self, segmentler, ayar):
        self.yasal = {s["segment_id"]: s["yasal_limit_kmh"] for s in segmentler}
        self.asagi = {s["segment_id"]: s["asagi_akis"] for s in segmentler}
        self.tahminci = tahmin.SonumluTrend(ust=max(self.yasal.values()))
        self.gecmis = {s: [] for s in self.yasal}
        self.artis = {s: 0 for s in self.yasal}
        self.son_tahmin = {}

    def _hedef(self, v):
        for esik, limit in self.ESIKLER:
            if v < esik:
                return limit
        return None

    def karar(self, t, olcum, limitler):
        for s, o in olcum.items():
            v = o["hiz"] if o["hiz"] is not None else self.yasal[s]     # no vehicle = free flow
            g = self.gecmis[s]
            g.append(v if not g else self.YUMUSATMA * v + (1 - self.YUMUSATMA) * g[-1])
            del g[:-10]
        self.son_tahmin = self.tahminci.tahmin(self.gecmis)

        ham = {}
        for s in self.yasal:
            onumuzdeki, a = [], self.asagi[s]
            while a is not None and len(onumuzdeki) < 2:
                onumuzdeki.append(self.son_tahmin[a])
                a = self.asagi[a]
            h = self._hedef(min(onumuzdeki)) if onumuzdeki else None
            h = self.yasal[s] if h is None else h
            if h > limitler[s]:
                self.artis[s] += 1
                if self.artis[s] < self.ARTIS_BEKLEME:
                    h = limitler[s]                  # avoid flicker: do not raise at once
            else:
                self.artis[s] = 0
            ham[s] = h
        return ham


KONTROLCULER = {k.ad: k for k in (Kontrolsuz, Kural)}


def olustur(ad, segmentler, ayar):
    if ad not in KONTROLCULER:
        raise ValueError(f"Unknown controller: {ad} (available: {list(KONTROLCULER)})")
    return KONTROLCULER[ad](segmentler, ayar)
