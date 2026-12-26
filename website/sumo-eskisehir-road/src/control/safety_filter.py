"""
SAFETY FILTER (SRS FR-15, NFR-5..NFR-8)

The raw speed proposals of any controller pass through here. Order (SRS guide 9.4):
    1) NFR-8 fallback : the target of a segment with an invalid measurement is the legal limit (alarm recorded)
    2) NFR-5 legal    : a proposal cannot exceed the legal limit
    3) NFR-6 step     : at most ±10 km/h change between two consecutive decisions on a segment
    4) NFR-7 neighbour: at most 20 km/h difference between consecutive segments; on a violation the HIGHER one is lowered
                        (the safe direction), but not below the step constraint
    5) discrete set   : placed on the values a sign can show (nearest value within the step constraint)

Conflict rule (open issue D-18 in the SRS; our choice): the step constraint (NFR-6) always holds.
The fallback also returns to the legal limit within the step constraint. If the neighbour constraint cannot be met
because of the step constraint, the state is recorded as "komsu_ihlal".
"""


class GuvenlikFiltresi:
    def __init__(self, segmentler, ayar):
        self.yasal = {s["segment_id"]: s["yasal_limit_kmh"] for s in segmentler}
        self.asagi = {s["segment_id"]: s["asagi_akis"] for s in segmentler}
        self.adim = ayar["en_fazla_adim_degisimi_kmh"]
        self.komsu = ayar["en_fazla_komsu_farki_kmh"]
        self.kume = sorted(ayar["ayrik_limitler_kmh"])

    def uygula(self, ham, onceki, gecerli):
        """ham, onceki: {segment_id: km/h}; gecerli: {segment_id: bool}.
        Returns: ({segment_id: safe km/h}, {segment_id: state})"""
        durum, v = {}, {}
        for s, h in ham.items():
            if not gecerli.get(s, True):
                h, durum[s] = self.yasal[s], "fallback"
            v[s] = min(h, self.yasal[s])
            alt, ust = onceki[s] - self.adim, onceki[s] + self.adim
            v[s] = max(alt, min(ust, v[s]))

        for _ in range(100):                       # neighbour constraint: until it settles
            degisti = False
            for s, a in self.asagi.items():
                if a is None or s not in v or a not in v:
                    continue
                yuksek, dusuk = (s, a) if v[s] > v[a] else (a, s)
                if v[yuksek] - v[dusuk] > self.komsu:
                    yeni = max(v[dusuk] + self.komsu, onceki[yuksek] - self.adim)
                    if yeni < v[yuksek]:
                        v[yuksek], degisti = yeni, True
            if not degisti:
                break

        for s in v:                                 # place on the discrete set
            adaylar = [k for k in self.kume
                       if abs(k - onceki[s]) <= self.adim + 1e-9 and k <= self.yasal[s]]
            v[s] = min(adaylar, key=lambda k: (abs(k - v[s]), k)) if adaylar else onceki[s]

        for s, a in self.asagi.items():
            if a is not None and s in v and a in v and abs(v[s] - v[a]) > self.komsu + 1e-9:
                durum.setdefault(s, "komsu_ihlal")
        for s in v:
            durum.setdefault(s, "kabul" if abs(v[s] - ham[s]) < 1e-9 else "sinirlandi")
        return v, durum
