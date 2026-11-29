"""
KATMAN 1 — YOL AĞI

Önceki demodaki Eskişehir Yolu haritasından (ortak.KAYNAK_AG) SADECE ANA YOL ağı üretir:
  - Güzergâh, eğrilik ve uzunluk haritadakiyle aynı (iki yön: doğu = Ümitköy→Söğütözü, batı = tersi).
  - Rampa, yan yol, kavşak YOK (Senaryo Planı, Kategori 1-2).
  - Her yönde sabit şerit sayısı (varsayılan 3). Haritadaki çıkış/giriş yardımcı şeritleri alınmadı:
    rampalar olmadan bu şeritler boşlukta biter ve her rampa yerinde yapay darboğaz oluşturur.
    Şerit daralması ayrı bir senaryo (4.5) olarak sonra eklenecek.
  - Yol segmentlere bölünür ve HER SEGMENT TEK BİR SUMO EDGE'İDİR: segment_id = edge_id
    (ör. dogu_S01). Ölçüm ve hız limiti birebir aynı yere gider (SRS rehberi 18.1).

Çıktılar (sumo/network/):
  <ad>.net.xml            SUMO ağı
  <ad>.segmentler.json    segment tablosu (DI-2: id, yön, başlangıç/bitiş km, uzunluk, şerit, limit, komşular)

Çalıştırma (Flatpak SUMO Python'u ile; run.sh ag ... bunu yapar):
  python3 src/build_network.py --serit 3 --segment 500 --limit 82
"""
import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as ortak  # noqa: E402

ortak.sumo_yolu_ekle()
import sumolib  # noqa: E402

YONLER = {"dogu": "dogu_ana", "bati": "bati_ana"}   # kaynak rotaların id'leri (KAYNAK_ROTALAR)
YON_ADI = {"dogu": "Ümitköy → Söğütözü", "bati": "Söğütözü → Ümitköy"}


def rota_sekli(net, edge_idleri):
    """Rotadaki edge'lerin merkez çizgilerini uç uca ekleyip tek bir çoklu çizgi yapar."""
    noktalar = []
    for eid in edge_idleri:
        for p in net.getEdge(eid).getShape():
            if not noktalar or math.dist(noktalar[-1], p) > 0.5:
                noktalar.append((round(p[0], 2), round(p[1], 2)))
    return noktalar


def uzunluk(sekil):
    return sum(math.dist(a, b) for a, b in zip(sekil, sekil[1:]))


def kes(sekil, kesim_noktalari):
    """Çizgiyi verilen metrelerden (artan) böler. Dönüş: parça şekilleri listesi."""
    parcalar, mevcut, konum = [], [sekil[0]], 0.0
    kesimler = list(kesim_noktalari)
    for a, b in zip(sekil, sekil[1:]):
        d = math.dist(a, b)
        while kesimler and kesimler[0] <= konum + d:
            t = (kesimler.pop(0) - konum) / d if d else 0
            p = (round(a[0] + t * (b[0] - a[0]), 2), round(a[1] + t * (b[1] - a[1]), 2))
            mevcut.append(p)
            parcalar.append(mevcut)
            mevcut = [p]
        mevcut.append(b)
        konum += d
    parcalar.append(mevcut)
    # aynı noktalar (kesim tam köşeye denk gelirse) temizlenir
    return [[p for i, p in enumerate(s) if i == 0 or math.dist(p, s[i - 1]) > 0.01] for s in parcalar]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serit", type=int, default=3)
    ap.add_argument("--segment", type=int, default=500, help="segment uzunluğu (m)")
    ap.add_argument("--limit", type=float, default=82, help="yasal hız sınırı (km/sa)")
    args = ap.parse_args()

    ad = f"anayol_{args.serit}serit_{args.segment}m"
    hedef = os.path.join(ortak.SUMO_DIZIN, "network")
    os.makedirs(hedef, exist_ok=True)
    gecici = os.path.join(hedef, "_raw")
    os.makedirs(gecici, exist_ok=True)

    net = sumolib.net.readNet(ortak.KAYNAK_AG)
    rotalar = {r.id: r.edges.split() for r in sumolib.xml.parse(ortak.KAYNAK_ROTALAR, "route")}

    dugumler, kenarlar, segmentler = [], [], []
    for yon, rota_id in YONLER.items():
        sekil = rota_sekli(net, rotalar[rota_id])
        L = uzunluk(sekil)
        n = max(1, round(L / args.segment))           # son parça 0.5–1.5 segment boyunda kalır
        if L - (n - 1) * args.segment > 1.5 * args.segment:
            n += 1
        kesimler = [i * args.segment for i in range(1, n)]
        parcalar = kes(sekil, kesimler)
        sinirlar = [0.0] + kesimler + [L]
        for i, parca in enumerate(parcalar):
            dugumler.append((f"{yon}_N{i:02d}", parca[0]))
            sid = f"{yon}_S{i + 1:02d}"
            kenarlar.append((sid, f"{yon}_N{i:02d}", f"{yon}_N{i + 1:02d}", parca))
            segmentler.append({
                "segment_id": sid, "yon": yon, "yon_adi": YON_ADI[yon], "sira": i + 1,
                "bas_m": round(sinirlar[i], 1), "son_m": round(sinirlar[i + 1], 1),
                "uzunluk_m": round(sinirlar[i + 1] - sinirlar[i], 1),
                "serit": args.serit, "yasal_limit_kmh": args.limit,
                "yukari_akis": f"{yon}_S{i:02d}" if i > 0 else None,
                "asagi_akis": f"{yon}_S{i + 2:02d}" if i + 1 < len(parcalar) else None,
            })
        dugumler.append((f"{yon}_N{len(parcalar):02d}", parcalar[-1][-1]))
        print(f"{yon}: {L / 1000:.2f} km, {len(parcalar)} segment")

    nod = os.path.join(gecici, f"{ad}.nod.xml")
    edg = os.path.join(gecici, f"{ad}.edg.xml")
    with open(nod, "w", encoding="utf-8") as f:
        f.write("<nodes>\n")
        for nid, (x, y) in dugumler:
            f.write(f'    <node id="{nid}" x="{x}" y="{y}" type="priority"/>\n')
        f.write("</nodes>\n")
    with open(edg, "w", encoding="utf-8") as f:
        f.write("<edges>\n")
        for eid, a, b, parca in kenarlar:
            sekil = " ".join(f"{x},{y}" for x, y in parca)
            f.write(f'    <edge id="{eid}" from="{a}" to="{b}" numLanes="{args.serit}" '
                    f'speed="{args.limit / 3.6:.4f}" priority="10" spreadType="center" '
                    f'disallow="pedestrian bicycle" shape="{sekil}"/>\n')
        f.write("</edges>\n")

    cikti = os.path.join(hedef, f"{ad}.net.xml")
    netconvert = "netconvert"
    subprocess.run([netconvert, "-n", nod, "-e", edg, "-o", cikti,
                    "--offset.disable-normalization", "true",   # koordinatlar = UTM 36 (kaynak haritayla aynı)
                    "--no-turnarounds", "true",
                    "--geometry.remove", "false",
                    "--junctions.limit-turn-speed", "-1",
                    "--no-warnings", "true"], check=True)
    ortak.json_yaz(os.path.join(hedef, f"{ad}.segments.json"), {
        "ag": ad, "kaynak": os.path.basename(ortak.KAYNAK_AG),
        "aciklama": "Sadece ana yol; her segment = 1 edge. Mesafeler yön başlangıcından (m).",
        "segmentler": segmentler})
    print(f"Yazıldı: sumo/network/{ad}.net.xml ve {ad}.segmentler.json ({len(segmentler)} segment)")


if __name__ == "__main__":
    main()
