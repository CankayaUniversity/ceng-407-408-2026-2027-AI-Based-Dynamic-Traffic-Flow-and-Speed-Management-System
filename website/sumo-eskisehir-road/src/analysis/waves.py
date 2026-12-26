"""
DETECTION OF SHOCK WAVES / CONGESTION EVENTS (offline, SRS FR-10, FR-11)

Input: time–space speed grid (per direction: time step × segment, km/h).
Method:
  1) Cells with a speed below `hiz_esigi` are marked "congested".
  2) Congested cells that touch (neighbours in time or space, diagonals included) form one EVENT.
  3) Events shorter than `min_sure` seconds are dropped as noise.
  4) For every event: start, duration, segments covered, lowest speed, AMPLITUDE (free speed before/around the event
     − lowest speed) and PROPAGATION: if the head of the event (most downstream segment) moves upstream (backwards)
     over time it is "geri_yayilan" (stop-and-go wave), if it stays it is "sabit" (queue at a bottleneck).

This definition and the thresholds are our own choice (open issue D-13 in the SRS); change them in defaults.json → olcum.
"""


def olaylari_bul(izgara, zamanlar, segment_baslari_km, hiz_esigi=50, min_sure=30, serbest_hiz=82):
    """izgara[i][j]: speed (km/h) of segment j at time zamanlar[i], or None (no vehicle = free).
    segmentler are ordered in driving direction (larger j = downstream). Returns: list of event dictionaries."""
    nt = len(izgara)
    ns = len(izgara[0]) if nt else 0
    dt = (zamanlar[1] - zamanlar[0]) if nt > 1 else 10
    sikisik = [[izgara[i][j] is not None and izgara[i][j] < hiz_esigi for j in range(ns)] for i in range(nt)]
    etiket = [[-1] * ns for _ in range(nt)]
    olaylar = []
    for i0 in range(nt):
        for j0 in range(ns):
            if not sikisik[i0][j0] or etiket[i0][j0] >= 0:
                continue
            no = len(olaylar)
            yigin, hucreler = [(i0, j0)], []
            etiket[i0][j0] = no
            while yigin:
                i, j = yigin.pop()
                hucreler.append((i, j))
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        a, b = i + di, j + dj
                        if 0 <= a < nt and 0 <= b < ns and sikisik[a][b] and etiket[a][b] < 0:
                            etiket[a][b] = no
                            yigin.append((a, b))
            olaylar.append(hucreler)

    sonuc = []
    for hucreler in olaylar:
        ti = sorted({i for i, _ in hucreler})
        sure = (ti[-1] - ti[0] + 1) * dt
        if sure < min_sure:
            continue
        sj = sorted({j for _, j in hucreler})
        en_dusuk = min(izgara[i][j] for i, j in hucreler)
        # most downstream (head) and most upstream (tail) segment of the event at every time step
        bas = {}
        kuyruk = {}
        for i, j in hucreler:
            bas[i] = max(bas.get(i, -1), j)
            kuyruk[i] = min(kuyruk.get(i, ns), j)
        ilk, son = ti[0], ti[-1]
        bas_kayma = bas[son] - bas[ilk]            # negative = the head moved backwards (upstream)
        kuyruk_kayma = kuyruk[son] - kuyruk[ilk]
        if bas_kayma < 0:
            tur = "geri_yayilan"
        elif len(sj) >= 2 and kuyruk_kayma < 0:
            tur = "buyuyen_kuyruk"
        else:
            tur = "sabit"
        # amplitude: speed on the same segments just before the event (free speed if there is none)
        onceki = [izgara[ilk - 1][j] for j in sj if ilk > 0 and izgara[ilk - 1][j] is not None]
        referans = max(onceki) if onceki else serbest_hiz
        km = [segment_baslari_km[j] for j in sj]
        yayilim_hizi = None
        if tur == "geri_yayilan" and son > ilk:
            d_km = segment_baslari_km[bas[ilk]] - segment_baslari_km[bas[son]]
            yayilim_hizi = round(d_km / ((zamanlar[son] - zamanlar[ilk]) / 3600), 1)
        sonuc.append({
            "baslangic_s": zamanlar[ilk], "bitis_s": zamanlar[son], "sure_s": sure,
            "ilk_segment": sj[0], "son_segment": sj[-1], "bas_km": min(km), "son_km": max(km),
            "segment_sayisi": len(sj), "en_dusuk_hiz_kmh": round(en_dusuk, 1),
            "genlik_kmh": round(max(0.0, referans - en_dusuk), 1), "tur": tur,
            "geri_yayilim_hizi_kmh": yayilim_hizi,
        })
    return sorted(sonuc, key=lambda o: o["baslangic_s"])
