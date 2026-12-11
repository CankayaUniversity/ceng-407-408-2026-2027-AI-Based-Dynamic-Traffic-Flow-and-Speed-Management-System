"""
TAHMİN (SRS FR-6..FR-9)

Şimdilik basit kıyas tahmincileri (FR-8). GNN (FR-7, ör. STGCN) sonraki aşamada aynı arayüzle eklenecek:
    tahminci.tahmin(gecmis) -> {segment_id: bir kontrol periyodu sonraki hız (km/sa)}
gecmis: {segment_id: [periyot ortalama hızları, en yenisi sonda]}
"""


class Persistence:
    """Yarın da bugün gibi: tahmin = son ölçüm."""
    ad = "persistence"

    def tahmin(self, gecmis):
        return {s: g[-1] for s, g in gecmis.items() if g}


class SonumluTrend:
    """Önceki demodaki tahminci: v = v_son + w * (v_son - v_onceki), [0, üst sınır] aralığında."""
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
