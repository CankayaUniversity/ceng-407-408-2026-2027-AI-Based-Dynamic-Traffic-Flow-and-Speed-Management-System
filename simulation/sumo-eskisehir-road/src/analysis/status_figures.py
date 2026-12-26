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
    top = [(1.6, "SUMO digital twin", "Eskişehir Road, 36 segments\nstep by step with TraCI", DONE),
           (4.8, "Measure and record", "segment × 10 s, vehicles,\nevents, near misses, collisions", DONE),
           (8.0, "Dataset", "segment × minute table\n747 runs, 1.2 million rows", DONE),
           (11.4, "Forecast (ANN / GNN)", "speed in 5–15 min,\ncongestion risk 0–1", NEXT)]
    for x, t, s, c in top:
        box(ax, x, 4.7, W, H, t, s, c)
    low = [(11.4, "Speed control (MARL)", "one agent per segment\n{50, 60, 70, 82} km/h", NEXT),
           (8.0, "Safety filter", "steps of at most 10 km/h,\nneighbours differ ≤ 20 km/h", DONE),
           (4.8, "Speed limit applied", "segment speed in SUMO\n(TraCI setMaxSpeed)", DONE),
           (1.6, "Web dashboard", "live / replay / compare\n(SRS UI-1 … UI-6)", NEXT)]
    for x, t, s, c in low:
        box(ax, x, 1.9, W, H, t, s, c)
    for (a, *_), (b, *_) in zip(top, top[1:]):
        arrow(ax, (a + W / 2, 4.7), (b - W / 2, 4.7))
    arrow(ax, (11.4, 4.7 - H / 2), (11.4, 1.9 + H / 2), "forecasts enter the observation", off=(1.25, 0))
    arrow(ax, (11.4 - W / 2, 1.9), (8.0 + W / 2, 1.9), "proposed limit")
    arrow(ax, (8.0 - W / 2, 1.9), (4.8 + W / 2, 1.9), "safe limit")
    arrow(ax, (4.8, 1.9 + H / 2), (1.6 + 0.4, 4.7 - H / 2), "", rad=0.0)
    ax.text(3.5, 3.3, "loop closes every\n30–60 s", fontsize=8, color=INK2, style="italic", ha="left")
    arrow(ax, (4.8 - W / 2, 1.9), (1.6 + W / 2, 1.9), "monitoring")
    ax.text(8.0, 3.3, "Rule-based control (ready) takes over if MARL does not work", ha="center", fontsize=8.5, color=INK2)
    for c, l, x in ((DONE, "ready (CENG 407)", 0.3), (NEXT, "next (CENG 408)", 2.9)):
        ax.add_patch(FancyBboxPatch((x, 0.35), 0.35, 0.22, boxstyle="round,pad=0.01", fc="white", ec=c, lw=2.2))
        ax.text(x + 0.5, 0.46, l, va="center", fontsize=9)
    fig.savefig(os.path.join(OUT, "pipeline.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def rl_loop():
    fig, ax = plt.subplots(figsize=(14, 5.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5.2)
    ax.axis("off")
    box(ax, 3.0, 2.6, 4.2, 2.6, "Environment: corridor_sim.py", "reset(scenario, seed)\nstep(limits) → 60 s of SUMO\n\nready scenarios: 1.x – 5.x\n"
        "+ later Categories 6–10", DONE)
    box(ax, 11.0, 2.6, 4.2, 2.6, "Agents: 36 segments", "central training (CTDE, e.g. MAPPO)\nlocal execution: every agent sees\n"
        "its own + its neighbours' observation\n\naction: {50, 60, 70, 82} km/h", NEXT)
    arrow(ax, (5.15, 3.5), (8.85, 3.5), "", rad=-0.25)
    ax.text(7.0, 4.45, "observation: speed, flow, density (own + previous + next segment),\nramp queue, current limit, ANN/GNN forecast", ha="center",
            fontsize=8.6, color=INK2)
    arrow(ax, (5.15, 2.6), (8.85, 2.6), "")
    ax.text(7.0, 2.72, "reward: −delay − a·near misses\n− b·hard braking − c·limit changes", ha="center", fontsize=8.6, color=INK2)
    arrow(ax, (8.85, 1.7), (5.15, 1.7), "", rad=-0.25)
    ax.text(7.0, 0.7, "action: new speed limit of every segment → safety filter → SUMO", ha="center", fontsize=8.6, color=INK2)
    fig.savefig(os.path.join(OUT, "rl_loop.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def roadmap():
    rows = [("Cat. 1 main road, normal traffic", 0, 1, DONE), ("Cat. 2 accidents", 1, 2, DONE), ("Cat. 3 junctions, side roads", 2, 3, DONE),
            ("Cat. 4 ramps, lane drop", 3, 4, DONE), ("Revision of Weeks 1–4 (motorcycles, stops, signals …)", 6, 7.5, NEXT),
            ("Cat. 5 demand that changes over time", 5, 6, DONE), ("Cat. 6 heavy vehicles, rain", 6, 7, NEXT),
            ("Cat. 7 sensor failure, delays", 7, 8, NEXT), ("Cat. 8 combined events", 8, 9, NEXT),
            ("Cat. 9 speed-control variants (18)", 9, 11, NEXT), ("Cat. 10 vehicle diversity (18)", 11, 13, NEXT),
            ("Dashboard: new data format + demo", 4, 7, GREY), ("ANN / GNN forecast model", 5, 10, GREY), ("MARL environment and training", 7, 14, GREY),
            ("Comparison: none, rule, MTFC, MARL", 12, 15, GREY)]
    fig, ax = plt.subplots(figsize=(14, 6.4))
    for i, (l, a, b, c) in enumerate(rows):
        ax.barh(i, b - a, left=a, height=0.62, color=c, alpha=0.85 if c != GREY else 1, lw=0)
        ax.text(-0.3, i, l, ha="right", va="center", fontsize=9)
    ax.axvline(6, color=INK, lw=1.2, ls=(0, (3, 3)))
    ax.text(6.05, -0.9, "today", fontsize=9, fontweight="bold")
    ax.set_ylim(len(rows) - 0.4, -1.2)
    ax.set_xlim(-7.2, 15.2)
    ax.set_xticks(range(0, 16), [str(i + 1) for i in range(16)], fontsize=8.5)
    ax.set_xlabel("working week (1 week = 1 category; proposal, the team may change it)", color=INK2)
    ax.set_yticks([])
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    for c, l in ((DONE, "done"), (NEXT, "simulation, next"), (GREY, "AI and web, next")):
        ax.barh(0, 0, color=c, label=l)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    fig.savefig(os.path.join(OUT, "roadmap.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    pipeline()
    rl_loop()
    roadmap()
