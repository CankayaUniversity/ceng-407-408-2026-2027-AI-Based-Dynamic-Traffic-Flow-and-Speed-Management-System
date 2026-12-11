"""
ŞOK DALGASI / SIKIŞIKLIK OLAYI TESPİTİ (çevrimdışı, SRS FR-10, FR-11)

Girdi: zaman–uzay hız ızgarası (her yön için: zaman adımı × segment, km/sa).
Yöntem:
  1) Hızı `hiz_esigi` altında kalan hücreler "sıkışık" işaretlenir.
  2) Birbirine değen (zaman ya da uzayda komşu, köşegen dahil) sıkışık hücreler tek OLAY sayılır.
  3) `min_sure` saniyeden kısa olaylar gürültü sayılıp atılır.
  4) Her olay için: başlangıç, süre, kapsadığı segmentler, en düşük hız, GENLİK (olay öncesi/çevresindeki
     serbest hız − en düşük hız) ve YAYILIM: olayın başı (en aşağı akış segmenti) zamanla yukarı akışa
     (geriye) kayıyorsa "geri_yayilan" (dur-kalk dalgası), yerinde kalıyorsa "sabit" (darboğaz kuyruğu).

Bu tanım ve eşikler bizim seçimimizdir (SRS'de açık konu D-13); defaults.json → olcum içinden değiştirilir.
"""


def olaylari_bul(izgara, zamanlar, segment_baslari_km, hiz_esigi=50, min_sure=30, serbest_hiz=82):
    """izgara[i][j]: zamanlar[i] anında j. segmentin hızı (km/sa) veya None (araç yok = serbest).
    segmentler akış yönünde sıralı (j büyüdükçe aşağı akış). Dönüş: olay sözlükleri listesi."""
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
        # her zaman adımında olayın en aşağı akış (baş) ve en yukarı akış (kuyruk) segmenti
        bas = {}
        kuyruk = {}
        for i, j in hucreler:
            bas[i] = max(bas.get(i, -1), j)
            kuyruk[i] = min(kuyruk.get(i, ns), j)
        ilk, son = ti[0], ti[-1]
        bas_kayma = bas[son] - bas[ilk]            # negatif = baş geriye (yukarı akışa) kaymış
        kuyruk_kayma = kuyruk[son] - kuyruk[ilk]
        if bas_kayma < 0:
            tur = "geri_yayilan"
        elif len(sj) >= 2 and kuyruk_kayma < 0:
            tur = "buyuyen_kuyruk"
        else:
            tur = "sabit"
        # genlik: olay başlamadan hemen önce aynı segmentlerdeki hız (yoksa serbest hız)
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
