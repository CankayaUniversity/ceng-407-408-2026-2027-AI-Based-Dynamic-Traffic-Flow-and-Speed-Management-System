"""
GÜVENLİK FİLTRESİ (SRS FR-15, NFR-5..NFR-8)

Hangi kontrolcü kullanılırsa kullanılsın ham hız önerileri buradan geçer. Uygulama sırası (SRS rehberi 9.4):
    1) NFR-8 fallback : ölçümü geçersiz segmentin hedefi yasal limittir (alarm kaydedilir)
    2) NFR-5 yasal    : öneri yasal sınırı aşamaz
    3) NFR-6 adım     : bir segmentte ardışık iki kontrol arasında en çok ±10 km/sa değişim
    4) NFR-7 komşu    : ardışık segmentler arasında en çok 20 km/sa fark; ihlalde YÜKSEK olan düşürülür
                        (güvenli yön), ama adım kısıtının altına inilmez
    5) ayrık küme     : tabelada görünebilecek değerlere yerleştirme (adım kısıtı içindeki en yakın değer)

Çatışma kuralı (SRS'de açık konu D-18; bizim seçimimiz): adım kısıtı (NFR-6) her zaman korunur.
Fallback da adım kısıtıyla yasal limite döner. Komşu kısıtı adım kısıtı yüzünden sağlanamazsa
durum "komsu_ihlal" olarak kaydedilir.
"""


class GuvenlikFiltresi:
    def __init__(self, segmentler, ayar):
        self.yasal = {s["segment_id"]: s["yasal_limit_kmh"] for s in segmentler}
        self.asagi = {s["segment_id"]: s["asagi_akis"] for s in segmentler}
        self.adim = ayar["en_fazla_adim_degisimi_kmh"]
        self.komsu = ayar["en_fazla_komsu_farki_kmh"]
        self.kume = sorted(ayar["ayrik_limitler_kmh"])

    def uygula(self, ham, onceki, gecerli):
        """ham, onceki: {segment_id: km/sa}; gecerli: {segment_id: bool}.
        Dönüş: ({segment_id: güvenli km/sa}, {segment_id: durum})"""
        durum, v = {}, {}
        for s, h in ham.items():
            if not gecerli.get(s, True):
                h, durum[s] = self.yasal[s], "fallback"
            v[s] = min(h, self.yasal[s])
            alt, ust = onceki[s] - self.adim, onceki[s] + self.adim
            v[s] = max(alt, min(ust, v[s]))

        for _ in range(100):                       # komşu kısıtı: sabitlenene kadar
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

        for s in v:                                 # ayrık kümeye yerleştir
            adaylar = [k for k in self.kume
                       if abs(k - onceki[s]) <= self.adim + 1e-9 and k <= self.yasal[s]]
            v[s] = min(adaylar, key=lambda k: (abs(k - v[s]), k)) if adaylar else onceki[s]

        for s, a in self.asagi.items():
            if a is not None and s in v and a in v and abs(v[s] - v[a]) > self.komsu + 1e-9:
                durum.setdefault(s, "komsu_ihlal")
        for s in v:
            durum.setdefault(s, "kabul" if abs(v[s] - ham[s]) < 1e-9 else "sinirlandi")
        return v, durum
