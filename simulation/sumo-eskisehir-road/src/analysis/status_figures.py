"""Diagrams of the status paper.      python3 src/analysis/status_figures.py      -> figures/status/*.png"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "figures", "status")
INK, INK2, DONE, NEXT, GREY = "#191919", "#666666", "#257de0", "#f47230", "#b9b9b5"


def box(ax, x, y, w, h, title, sub, c):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc="white", ec=c, lw=2.2))
    ax.text(x, y + h / 2 - 0.28, title, ha="center", va="center", fontsize=10.5, fontweight="bold", color=INK)
    ax.text(x, y + h / 2 - 0.5, sub, ha="center", va="top", fontsize=8.2, color=INK2, linespacing=1.3)


def arrow(ax, a, b, text="", rad=0.0, off=(0, -0.9)):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=14, lw=1.4, color=INK2, connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, ha="center", fontsize=8, color=INK2, style="italic")


def pipeline():
    fig, ax = plt.subplots(figsize=(14, 6.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    W, H = 2.55, 1.15
    top = [(1.6, "SUMO dijital ikiz", "Eskişehir Yolu, 36 segment\nTraCI ile adım adım", DONE),
           (4.8, "Ölçüm ve kayıt", "segment × 10 sn, araç, olay,\nramak kala, çarpışma", DONE),
           (8.0, "Veri seti", "segment × dakika tablosu\n747 koşu, 1,2 milyon satır", DONE),
           (11.4, "Tahmin (ANN / GNN)", "5–15 dk sonraki hız,\ntıkanma riski 0–1", NEXT)]
    for x, t, s, c in top:
        box(ax, x, 4.7, W, H, t, s, c)
    low = [(11.4, "Hız kontrolü (MARL)", "her segment bir ajan\n{50, 60, 70, 82} km/sa", NEXT),
           (8.0, "Güvenlik filtresi", "en çok 10 km/sa adım,\nkomşu fark ≤ 20 km/sa", DONE),
           (4.8, "Hız sınırı uygulanır", "SUMO'da segment hızı\n(TraCI setMaxSpeed)", DONE),
           (1.6, "Web dashboard", "canlı / tekrar / karşılaştırma\n(SRS UI-1 … UI-6)", NEXT)]
    for x, t, s, c in low:
        box(ax, x, 1.9, W, H, t, s, c)
    for (a, *_), (b, *_) in zip(top, top[1:]):
        arrow(ax, (a + W / 2, 4.7), (b - W / 2, 4.7))
    arrow(ax, (11.4, 4.7 - H / 2), (11.4, 1.9 + H / 2), "tahminler gözleme girer", off=(1.25, 0))
    arrow(ax, (11.4 - W / 2, 1.9), (8.0 + W / 2, 1.9), "önerilen sınır")
    arrow(ax, (8.0 - W / 2, 1.9), (4.8 + W / 2, 1.9), "güvenli sınır")
    arrow(ax, (4.8, 1.9 + H / 2), (1.6 + 0.4, 4.7 - H / 2), "", rad=0.0)
    ax.text(3.5, 3.3, "döngü her\n30–60 sn kapanır", fontsize=8, color=INK2, style="italic", ha="left")
    arrow(ax, (4.8 - W / 2, 1.9), (1.6 + W / 2, 1.9), "izleme")
    ax.text(8.0, 3.3, "Kural tabanlı kontrol (hazır) MARL çalışmazsa devreye girer", ha="center", fontsize=8.5, color=INK2)
    for c, l, x in ((DONE, "hazır (CENG 407)", 0.3), (NEXT, "sıradaki iş (CENG 408)", 2.9)):
        ax.add_patch(FancyBboxPatch((x, 0.35), 0.35, 0.22, boxstyle="round,pad=0.01", fc="white", ec=c, lw=2.2))
        ax.text(x + 0.5, 0.46, l, va="center", fontsize=9)
    fig.savefig(os.path.join(OUT, "pipeline.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def rl_loop():
    fig, ax = plt.subplots(figsize=(14, 5.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    box(ax, 3.0, 2.6, 4.2, 2.6, "Ortam: corridor_sim.py", "reset(senaryo, tohum)\nstep(sınırlar) → 60 sn SUMO\n\nhazır senaryolar: 1.x – 4.x\n"
        "+ ileride 5–10. kategoriler", DONE)
    box(ax, 11.0, 2.6, 4.2, 2.6, "Ajanlar: 36 segment", "eğitim merkezi (CTDE, ör. MAPPO)\nuygulama yerel: her ajan\n"
        "kendi + komşu gözlemine bakar\n\naksiyon: {50, 60, 70, 82} km/sa", NEXT)
    arrow(ax, (5.15, 3.5), (8.85, 3.5), "", rad=-0.25)
    ax.text(7.0, 4.45, "gözlem: hız, akım, yoğunluk (kendi + önceki + sonraki segment),\nrampa kuyruğu, mevcut sınır, ANN/GNN tahmini", ha="center",
            fontsize=8.6, color=INK2)
    arrow(ax, (5.15, 2.6), (8.85, 2.6), "")
    ax.text(7.0, 2.85, "ödül: −gecikme − a·ramak kala − b·sert fren − c·sınır değişimi", ha="center", fontsize=8.6, color=INK2)
    arrow(ax, (8.85, 1.7), (5.15, 1.7), "", rad=-0.25)
    ax.text(7.0, 0.7, "aksiyon: her segmentin yeni hız sınırı → güvenlik filtresi → SUMO", ha="center", fontsize=8.6, color=INK2)
    fig.savefig(os.path.join(OUT, "rl_loop.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def roadmap():
    rows = [("Kat. 1 ana yol, normal trafik", 0, 1, DONE), ("Kat. 2 kazalar", 1, 2, DONE), ("Kat. 3 kavşaklar, yan yollar", 2, 3, DONE),
            ("Kat. 4 rampalar, şerit daralması", 3, 4, DONE), ("Hafta 1–4 revizyonu (motosiklet, durak, ışık …)", 4, 5.5, NEXT),
            ("Kat. 5 saate göre değişen talep", 5, 6, NEXT), ("Kat. 6 ağır taşıt, yağmur", 6, 7, NEXT),
            ("Kat. 7 sensör arızası, gecikme", 7, 8, NEXT), ("Kat. 8 birleşik olaylar", 8, 9, NEXT),
            ("Kat. 9 hız kontrolü varyantları (18)", 9, 11, NEXT), ("Kat. 10 araç çeşitliliği (18)", 11, 13, NEXT),
            ("Dashboard: yeni veri biçimi + demo", 4, 7, GREY), ("ANN / GNN tahmin modeli", 5, 10, GREY), ("MARL ortamı ve eğitim", 7, 14, GREY),
            ("Karşılaştırma: kontrolsüz, kural, MTFC, MARL", 12, 15, GREY)]
    fig, ax = plt.subplots(figsize=(14, 6.4))
    for i, (l, a, b, c) in enumerate(rows):
        ax.barh(i, b - a, left=a, height=0.62, color=c, alpha=0.85 if c != GREY else 1, lw=0)
        ax.text(-0.3, i, l, ha="right", va="center", fontsize=9)
    ax.axvline(4, color=INK, lw=1.2, ls=(0, (3, 3)))
    ax.text(4.05, -0.9, "bugün", fontsize=9, fontweight="bold")
    ax.set_ylim(len(rows) - 0.4, -1.2)
    ax.set_xlim(-7.2, 15.2)
    ax.set_xticks(range(0, 16), [str(i + 1) for i in range(16)], fontsize=8.5)
    ax.set_xlabel("çalışma haftası (1 hafta = 1 kategori; öneri, takım kararıyla değişebilir)", color=INK2)
    ax.set_yticks([])
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    for c, l in ((DONE, "bitti"), (NEXT, "simülasyon, sırada"), (GREY, "yapay zekâ ve web, sırada")):
        ax.barh(0, 0, color=c, label=l)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    fig.savefig(os.path.join(OUT, "roadmap.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    pipeline()
    rl_loop()
    roadmap()
