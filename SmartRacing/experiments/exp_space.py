"""Supplement to Experiments 1-5: (a) measured SPACE (tracemalloc peak) and (b) model-fit comparison
(O(n) vs O(n log n) vs O(n^2)) of the timing/operation data already written by experiments 1-5."""
import math
import os
import sys
import tracemalloc
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments import common as K
from core.gen_data import random_graph, random_items
from core.bfs_dfs import bfs, dfs
from core.costs import CostModel
from core.shortest_path import dijkstra, astar
from core.knapsack import knapsack_dp, knapsack_value_only
from core.sorting import merge_sort, quick_sort, heap_sort
from core.heap import BinaryHeap

CMP = lambda a, b: (a > b) - (a < b)


def peak_bytes(fn):
    tracemalloc.start()
    tracemalloc.reset_peak()
    fn()
    p = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return p


def _arr(n):
    r = random.Random(7)
    return [r.randint(0, 10 ** 6) for _ in range(n)]


def space_rows(quick):
    gs = [1000, 2000, 4000] if quick else [1000, 2000, 4000, 8000, 16000, 32000]
    ns = [2000, 4000, 8000] if quick else [5000, 10000, 20000, 40000, 80000]
    Bs = [200, 400, 800] if quick else [250, 500, 1000, 2000, 4000]
    series = []                                    # (algo, size label, x, builder, runner, theory)
    for V in gs:
        g = random_graph(1, V)
        cm = CostModel(g, "Balanced")
        series += [("BFS", "V", V, g, lambda g=g: bfs(g, 0), "O(V)"),
                   ("DFS", "V", V, g, lambda g=g: dfs(g, 0), "O(V)"),
                   ("Dijkstra", "V", V, g, lambda g=g, cm=cm, V=V: dijkstra(g, 0, V - 1, cm), "O(V)"),
                   ("A*", "V", V, g, lambda g=g, cm=cm, V=V: astar(g, 0, V - 1, cm), "O(V)")]
    for B in Bs:
        it = random_items(3, 100, 20, 60)
        series += [("Knapsack DP table (m=100)", "B", B, it, lambda it=it, B=B: knapsack_dp(it, B), "O(mB)"),
                   ("Knapsack DP value-only (m=100)", "B", B, it, lambda it=it, B=B: knapsack_value_only(it, B), "O(B)")]
    for n in ns:
        a = _arr(n)
        series += [("Merge sort", "n", n, a, lambda a=a: merge_sort(a, CMP), "O(n) aux"),
                   ("Quick sort", "n", n, a, lambda a=a: quick_sort(a, CMP), "O(log n) aux"),
                   ("Heap sort", "n", n, a, lambda a=a: heap_sort(a, CMP), "O(1) aux")]

        def heap_fill(n=n):
            h = BinaryHeap()
            for i in range(n):
                h.push((i * 7919) % n, i)
        series.append(("Binary heap (n pushes)", "n", n, None, heap_fill, "O(n)"))
    rows = []
    for algo, lab, x, data, fn, theory in series:
        # input copy cost is subtracted so only the algorithm's own working memory is reported
        copy_cost = peak_bytes(lambda d=data: list(d) if isinstance(d, list) else None) if isinstance(data, list) else 0
        p = peak_bytes(fn)
        rows.append({"algo": algo, "size_label": lab, "size": x, "peak_kib": round(p / 1024, 1),
                     "own_working_kib": round(max(0, p - copy_cost) / 1024, 1), "theory": theory})
    return rows


def _resid_sd(xs, ys, f):
    r = [math.log(y) - math.log(f(x)) for x, y in zip(xs, ys) if y > 0]
    m = sum(r) / len(r)
    return math.sqrt(sum((v - m) ** 2 for v in r) / len(r))


MODELS = {"1": lambda x: 1.0, "log n": lambda x: math.log2(x), "n": lambda x: x, "n log n": lambda x: x * math.log2(x), "n^2": lambda x: x * x}


def fit_rows(space):
    """For each series: log-log slope and the spread of log(y / c f(x)) for each model; best = smallest spread."""
    series = {}

    def add(name, quantity, pts):
        pts = sorted((float(x), float(y)) for x, y in pts if float(y) > 0)
        if len(pts) >= 3:
            series[(name, quantity)] = pts
    e1 = K.read_csv("exp1_bfs_dfs.csv")
    for algo in ("BFS", "DFS"):
        add(f"{algo}, sparse E~2V", "time vs V+E", [(r["V_plus_E"], r["median_ms"]) for r in e1 if r["algo"] == algo and r["graph"].startswith("sparse")])
        add(f"{algo}, sparse E~2V", "examined edges vs V+E", [(r["V_plus_E"], r["examined_edges"]) for r in e1 if r["algo"] == algo and r["graph"].startswith("sparse")])
    for r_algo in ("Dijkstra", "A* (ratio heuristic)"):
        add(r_algo, "time vs V+E (Balanced)", [(float(r["V"]) + float(r["E"]), r["median_ms"]) for r in K.read_csv("exp2_dijkstra_astar.csv") if r["instance"] == "random" and r["preset"] == "Balanced" and r["algo"] == r_algo])
    e5 = K.read_csv("exp5_sorting.csv")
    for algo in sorted({r["algo"] for r in e5}):
        add(algo, "time vs n (random)", [(r["n"], r["median_ms"]) for r in e5 if r["algo"] == algo and r["input"] == "random"])
        add(algo, "comparisons vs n (random)", [(r["n"], r["comparisons"]) for r in e5 if r["algo"] == algo and r["input"] == "random"])
    for (algo, lab) in sorted({(r["algo"], r["size_label"]) for r in space}):
        add(algo, f"peak memory vs {lab}", [(r["size"], r["own_working_kib"] if r["own_working_kib"] > 0 else r["peak_kib"]) for r in space if r["algo"] == algo])
    out = []
    for (name, q), pts in series.items():
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        sds = {m: _resid_sd(xs, ys, f) for m, f in MODELS.items()}
        out.append({"series": name, "quantity": q, "points": len(pts), "loglog_slope": round(K.loglog_slope(xs, ys), 3),
                    "spread_const": round(sds["1"], 3), "spread_logn": round(sds["log n"], 3), "spread_n": round(sds["n"], 3), "spread_nlogn": round(sds["n log n"], 3), "spread_n2": round(sds["n^2"], 3),
                    "best_model": min(sds, key=sds.get)})
    return out


def run(quick=False):
    space = space_rows(quick)
    K.write_csv("exp_space.csv", space)
    fits = fit_rows(space)
    K.write_csv("exp_fits.csv", fits)
    plt = K.chart_setup()
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for k, (title, pick) in enumerate((("Graph algorithms (V)", lambda r: r["size_label"] == "V"),
                                       ("DP table vs value-only (B)", lambda r: r["size_label"] == "B"),
                                       ("Sorts and heap (n)", lambda r: r["size_label"] == "n"))):
        for algo in dict.fromkeys(r["algo"] for r in space if pick(r)):
            pts = [(r["size"], r["peak_kib"]) for r in space if r["algo"] == algo]
            ax[k].plot(*zip(*pts), marker="o", label=algo)
        ax[k].set_xscale("log"); ax[k].set_yscale("log"); ax[k].set_title(title); ax[k].set_xlabel("size"); ax[k].set_ylabel("tracemalloc peak (KiB)")
        ax[k].legend(fontsize=6)
    fig.tight_layout(); fig.savefig(K.CHARTS + "/exp_space.png"); plt.close(fig)
    return {"space_points": len(space), "fit_series": len(fits)}


if __name__ == "__main__":
    print(run("--quick" in sys.argv))
