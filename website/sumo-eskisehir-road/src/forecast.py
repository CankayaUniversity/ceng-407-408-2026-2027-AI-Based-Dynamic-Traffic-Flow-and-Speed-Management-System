"""
FORECAST (SRS FR-6..FR-9)

Only simple reference forecasts so far (FR-8). A GNN (FR-7, e.g. STGCN) will follow with the same interface:
    tahminci.tahmin(gecmis) -> {segment_id: speed one control period ahead (km/h)}
gecmis: {segment_id: [mean speeds of the periods, newest last]}
"""


class Persistence:
    """Persistence: forecast = last measurement."""
    ad = "persistence"

    def tahmin(self, gecmis):
        return {s: g[-1] for s, g in gecmis.items() if g}


class SonumluTrend:
    """Forecast of the earlier demo: v = v_son + w * (v_son - v_onceki), within [0, upper limit]."""
    ad = "sonumlu_trend"

    def __init__(self, agirlik=0.5, ust=82):
        self.w, self.ust = agirlik, ust

    def tahmin(self, gecmis):
        sonuc = {}
        for s, g in gecmis.items():
            if not g:
                continue
            v = g[-1] if len(g) == 1 else g[-1] + self.w * (g[-1] - g[-2])
            sonuc[s] = max(0.0, min(self.ust, v))
        return sonuc
