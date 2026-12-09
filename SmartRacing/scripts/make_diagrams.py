"""Architecture diagrams for the report (matplotlib, headless)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "report", "figures")
os.makedirs(OUT, exist_ok=True)


def box(ax, x, y, w, h, label, fc="#dfe9f7", ec="#1d4d8f", fs=8, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, a, b, label=None, rad=0.0, col="#444"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, lw=1.1, color=col, connectionstyle=f"arc3,rad={rad}"))
    if label:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.07, label, fontsize=6.5, ha="center", color="#333")


def elbow(ax, pts, label=None, lab_xy=None, col="#444"):
    """Orthogonal polyline with an arrowhead on the last segment (keeps loop-back arrows out of the boxes)."""
    xs, ys = zip(*pts[:-1])
    ax.plot(xs, ys, color=col, lw=1.1, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=11, lw=1.1, color=col, shrinkA=0, shrinkB=0))
    if label:
        ax.text(*lab_xy, label, fontsize=6.8, ha="center", color="#333")


def modules():
    fig, ax = plt.subplots(figsize=(10, 6.2)); ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.axis("off")
    ax.text(5, 6.0, "ui/ (pygame)  -  draws and replays; contains no algorithm", ha="center", fontsize=9, fontweight="bold", color="#8a3b12")
    for i, (n) in enumerate(["menu.py\nMain Menu", "explorer.py\nTrack Explorer", "race.py\nRacing screen", "lab.py\nAlgorithm Lab", "dashboard.py\nChampionship"]):
        box(ax, 0.2 + i * 1.95, 5.1, 1.8, 0.75, n, "#fbe9d9", "#8a3b12", 7.5)
    ax.text(5, 4.78, "core/  -  pure Python (no pygame): the single implementation of every algorithm", ha="center", fontsize=9, fontweight="bold", color="#14325c")
    rows = [[("graph.py\nVertex Edge Graph\neffects, version", 0.2), ("costs.py\nnormalise, presets\ncost(e)", 2.1), ("heap.py\nbinary min-heap", 4.0), ("counters.py\nCounters", 5.9), ("rules.py\nfrozen params", 7.8)],
            [("bfs_dfs.py\nBFS DFS bridges\ndead ends", 0.2), ("shortest_path.py\nDijkstra A*\nordered planner", 2.1), ("knapsack.py\nDP greedy oracle", 4.0), ("refuel_dp.py\nrefuel DP", 5.9), ("planner.py\nresource plan\nvalidate_plan", 7.8)],
            [("mst.py\nKruskal\nunion-find", 0.2), ("backtracking.py\nCSP + forward\nchecking", 2.1), ("track_gen.py\nvalidator pipeline", 4.0), ("events.py\nEventQueue\nlazy deletion", 5.9), ("sorting.py scoring.py\nmerge quick heap\ntop-k comparator", 7.8)],
            [("racers.py\nstrategies", 0.2), ("race_engine.py\nevent-driven\nsimulation", 2.1), ("track_io.py\nJSON tracks", 4.0), ("validator.py\nSection-6 checks", 5.9), ("gen_data.py\nseeded data", 7.8)]]
    for r, row in enumerate(rows):
        for lab, x in row:
            box(ax, x, 3.75 - r * 0.97, 1.8, 0.82, lab, fs=7)
    box(ax, 0.2, 0.0, 4.4, 0.55, "experiments/ exp1..exp5 + run_all.py (import core)", "#e6f4e6", "#2a6a2a", 7.5)
    box(ax, 5.2, 0.0, 4.4, 0.55, "tests/ unit - property - fuzz - integration - UI smoke", "#e6f4e6", "#2a6a2a", 7.5)
    arrow(ax, (5, 5.1), (5, 4.9), None)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "diagram_modules.png"), dpi=140); plt.close(fig)


def screens():
    fig, ax = plt.subplots(figsize=(10, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6); ax.axis("off")
    box(ax, 0.1, 1.4, 1.5, 0.8, "Main Menu", "#fbe9d9", "#8a3b12", 9, True)
    box(ax, 2.2, 2.7, 1.6, 0.7, "Instructions /\nSettings", fs=8)
    box(ax, 2.2, 0.2, 1.6, 0.7, "Algorithm Lab\n(screen 4)", "#e6f4e6", "#2a6a2a", 8, True)
    box(ax, 2.2, 1.45, 1.6, 0.7, "Start Championship /\nQuick Race (circuit)", fs=8)
    box(ax, 4.3, 1.4, 1.7, 0.8, "Track Explorer /\nRoute Planner (2)", "#dfe9f7", "#1d4d8f", 8, True)
    box(ax, 6.5, 1.4, 1.5, 0.8, "Racing screen\n(3)", "#dfe9f7", "#1d4d8f", 8, True)
    box(ax, 8.4, 1.4, 1.5, 0.8, "Championship\nDashboard (5)", "#dfe9f7", "#1d4d8f", 8, True)
    arrow(ax, (1.6, 1.9), (2.2, 3.0)); arrow(ax, (1.6, 1.75), (2.2, 1.8)); arrow(ax, (1.6, 1.5), (2.2, 0.6))
    arrow(ax, (3.8, 1.8), (4.3, 1.8))
    arrow(ax, (6.0, 1.8), (6.5, 1.8), "Start race"); arrow(ax, (8.0, 1.8), (8.4, 1.8), "finish")
    elbow(ax, [(9.15, 1.4), (9.15, 0.95), (5.15, 0.95), (5.15, 1.4)], "Next Race (races 2 and 3: circuit order 1 > 2 > 3)", (7.1, 0.99))
    ax.text(9.15, 0.45, "after race 3:\nChampion banner", ha="center", fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "diagram_screen_flow.png"), dpi=140); plt.close(fig)


def raceloop():
    fig, ax = plt.subplots(figsize=(10, 4.3)); ax.set_xlim(0, 10); ax.set_ylim(0, 4.3); ax.axis("off")
    ax.set_xlim(-0.5, 10)
    xs = [0.1, 2.6, 5.1, 7.6]
    top = ["next time t =\nmin(next event,\nnext racer action)", "1. pop + apply EVERY event\nwith time <= t in heap order\n(time, priority, seq)\nschedule expiry events", "2. wake Waiting racers if\ngraph.version changed", "3. racers due at t\nact in id order"]
    bot = ["arrive: checkpoint order, lap,\nnitro pickup, fuel station", "plan (at most ONCE per racer):\nstrategy.make_route -> ordered\nDijkstra/A*, fixed route, detour", "fuel check -> refuel / DNF;\nnitro rule; traverse edge\n(piecewise nitro model)", "no route: wait; no live event\nleft: DNF; all done or\ntime limit: results"]
    for x, lab in zip(xs, top):
        box(ax, x, 3.0, 2.2, 1.05, lab, fs=7)
    for x, lab in zip(xs, bot):
        box(ax, x, 1.2, 2.2, 1.05, lab, fs=7)
    for k in range(3):
        arrow(ax, (xs[k] + 2.2, 3.52), (xs[k + 1], 3.52)); arrow(ax, (xs[k] + 2.2, 1.72), (xs[k + 1], 1.72))
    elbow(ax, [(8.7, 3.0), (8.7, 2.62), (1.2, 2.62), (1.2, 2.25)])
    elbow(ax, [(8.7, 1.2), (8.7, 0.75), (-0.25, 0.75), (-0.25, 3.52), (0.1, 3.52)], "repeat until everybody finished / DNF / time limit", (4.5, 0.8))
    ax.text(5, 0.2, "UI: advance_to(t + 0.05 s) every tick  =  headless run(): same loop, identical results", ha="center", fontsize=8, style="italic")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "diagram_race_loop.png"), dpi=140); plt.close(fig)


def pipeline():
    fig, ax = plt.subplots(figsize=(10, 2.4)); ax.set_xlim(0, 10); ax.set_ylim(0, 2.4); ax.axis("off")
    names = ["place\nvertices\n(jittered grid)", "candidate\nedges\n(distance threshold)", "Kruskal MST\n(spanning tree,\nno cycles)", "extra edges\n(cycles, 3\nshortcuts)", "backtracking\nplacement\n(cps, services)", "one-way roads\n(after MST)", "validate\n(Section 6)\n+ smoke race"]
    for i, n in enumerate(names):
        box(ax, 0.05 + i * 1.42, 0.7, 1.25, 1.1, n, fs=7)
        if i:
            arrow(ax, (0.05 + i * 1.42 - 0.17, 1.25), (0.05 + i * 1.42, 1.25))
    elbow(ax, [(9.6, 0.7), (9.6, 0.35), (0.7, 0.35), (0.7, 0.7)], "reject -> retry with seed*1000 + attempt (<= 50 attempts)", (5.1, 0.4), "#b33")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "diagram_generation_pipeline.png"), dpi=140); plt.close(fig)


if __name__ == "__main__":
    modules(); screens(); raceloop(); pipeline()
    print("diagrams written")
