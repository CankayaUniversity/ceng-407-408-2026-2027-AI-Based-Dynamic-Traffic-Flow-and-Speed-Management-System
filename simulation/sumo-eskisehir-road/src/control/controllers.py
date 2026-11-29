"""
KATMAN 5 — HIZ KONTROL SİSTEMİ: kontrolcüler

Her kontrolcü aynı arayüzü uygular (SRS NFR-13: yeni yöntem eklemek diğer modülleri değiştirmez):
    k = Kontrolcu(segmentler, kontrol_ayari)
    ham = k.karar(t, olcum, limitler)   -> {segment_id: ham öneri km/sa} veya None (müdahale yok)
        olcum   : {segment_id: {"hiz": km/sa | None, "arac": n, "gecerli": bool}}  (periyot ortalaması)
        limitler: şu an uygulanan limitler
Ham öneri her zaman güvenlik filtresinden geçer (guvenlik.py), kontrolcü bunu bilmek zorunda değil.

Tanımlı kontrolcüler:
    kontrolsuz  sabit yasal limit (SRS FR-18 i)
    kural       önceki demodaki kural tabanlı VSL: aşağı akıştaki 2 segmentin tahmini hızına göre
                kademeli limit. (SPECIALIST-benzeri ve MTFC baseline'ları sonraki adımda eklenecek.)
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
    # aşağı akıştaki en düşük tahmini hız -> hedef limit (km/sa). VARSAYIM: demo değerleri.
    ESIKLER = [(35, 50), (55, 60), (70, 70)]
    ARTIS_BEKLEME = 2            # limit artırmak için hedefin kaç periyot üst üste yüksek kalması gerekir
    YUMUSATMA = 0.5              # periyot ölçümleri üstel yumuşatılır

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
            v = o["hiz"] if o["hiz"] is not None else self.yasal[s]     # araç yok = serbest akış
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
                    h = limitler[s]                  # titremeyi önle: hemen yükseltme
            else:
                self.artis[s] = 0
            ham[s] = h
        return ham


KONTROLCULER = {k.ad: k for k in (Kontrolsuz, Kural)}


def olustur(ad, segmentler, ayar):
    if ad not in KONTROLCULER:
        raise ValueError(f"Bilinmeyen kontrolcü: {ad} (tanımlılar: {list(KONTROLCULER)})")
    return KONTROLCULER[ad](segmentler, ayar)
