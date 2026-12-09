"""Experiment 2: Dijkstra vs A* (counts, runtime, equal costs)."""
import random
from core.costs import CostModel, Norm, PRESETS
from core.counters import Counters
from core.gen_data import random_graph
from core.graph import Graph
from core.shortest_path import dijkstra, astar
from core.track_io import load_track, TRACK_FILES
from . import common as K


def _strip_observer(fn, module):
    """Builds a copy of fn whose `if observer...:` blocks are deleted from the SOURCE (the idealised 'no guard at all' program)."""
    import inspect, re, textwrap
    lines = textwrap.dedent(inspect.getsource(fn)).split("\n")
    out, i = [], 0
    while i < len(lines):
        m = re.match(r"^(\s*)if observer( is not None)?:\s*$", lines[i])
        if m:
            ind = len(m.group(1)); i += 1
            while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > ind):
                i += 1
            continue
        out.append(lines[i]); i += 1
    ns = dict(vars(module))
    exec("\n".join(out), ns)
    return ns[fn.__name__]


def guard_cost(quick=False):
    """Isolates the cost of the bare `if observer` guard: original code vs the same code with the guard deleted, interleaved A/B runs."""
    import time, gc
    from core import shortest_path as sp, bfs_dfs as bd
    g = random_graph(777, 500 if quick else 2000, 3.0, 1000)
    s, t = far_pair(g)
    m = CostModel(g, "Balanced", Norm.from_graph(g))
    cases = {"Dijkstra": (lambda f: f(g, s, t, m), dijkstra, _strip_observer(dijkstra, sp)),
             "BFS (full)": (lambda f: f(g, s, None, None, None, False), __import__("core.bfs_dfs", fromlist=["bfs"]).bfs, _strip_observer(bd.bfs, bd))}
    rows, reps = [], (5 if quick else 25)
    for name, (call, orig, stripped) in cases.items():
        call(orig); call(stripped)
        a, b = [], []
        for _ in range(reps):                      # ABBA ordering cancels drift
            for fn, acc in ((orig, a), (stripped, b), (stripped, b), (orig, a)):
                gc.collect(); gc.disable(); t0 = time.perf_counter_ns(); call(fn); acc.append(time.perf_counter_ns() - t0); gc.enable()
        sa, sb = K.stats(a), K.stats(b)
        rows.append({"algorithm": name, "with_guard_ms": sa["mean_ms"], "guard_deleted_ms": sb["mean_ms"], "std_with_ms": sa["std_ms"], "std_without_ms": sb["std_ms"],
                     "overhead_percent": 100.0 * (sa["mean_ms"] / sb["mean_ms"] - 1.0), "samples_each": len(a)})
    K.write_csv("exp2_guard_cost.csv", rows)
    return rows


def far_pair(g):
    ids = list(g.vertices)
    s = ids[0]
    t = ids[0]
    best = -1
    for v in ids:
        d = g.euclid(s, v)
        if d > best:
            best, t = d, v
    return s, t


def grid_graph(n):
    g = Graph()
    for r in range(n):
        for c in range(n):
            g.add_vertex(r * n + c, c * 10.0, r * 10.0)
    k = 0
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0)):
                if r + dr < n and c + dc < n:
                    k += 1
                    g.add_edge(k, r * n + c, (r + dr) * n + c + dc, 10.0, 1.0, 1.0, 1)
    return g


def run(quick=False):
    sizes = [50, 100, 500, 1000] if quick else [50, 100, 500, 1000, 5000, 20000]
    runs = 3 if quick else 7
    rows, tracks_rows = [], []
    cases = [("random", n, random_graph(2000 + n, n, 3.0, 1000), None) for n in sizes]
    cases += [("circuit", len(t.graph.vertices), t.graph, k) for k, t in ((k, load_track(k)) for k in TRACK_FILES)]
    for kind, n, g, name in cases:
        s, t = far_pair(g) if kind == "random" else (g.start_vertex(), g.checkpoint_vertex(6))
        for preset in PRESETS:
            m = CostModel(g, preset, Norm.from_graph(g))
            variants = {"Dijkstra": lambda: dijkstra(g, s, t, m, counters=Counters()),
                        "A* (ratio heuristic)": lambda: astar(g, s, t, m, counters=Counters()),
                        "A* (h=0, weak)": lambda: astar(g, s, t, m, counters=Counters(), heuristic=lambda u: 0.0)}
            res = {}
            for nm, fn in variants.items():
                ns = K.timeit(fn, runs)
                c = Counters()
                r = {"Dijkstra": lambda: dijkstra(g, s, t, m, counters=c),
                     "A* (ratio heuristic)": lambda: astar(g, s, t, m, counters=c),
                     "A* (h=0, weak)": lambda: astar(g, s, t, m, counters=c, heuristic=lambda u: 0.0)}[nm]()
                res[nm] = r
                rows.append({"instance": name or "random", "V": len(g.vertices), "E": len(g.edges), "preset": preset, "algo": nm,
                             "expanded": c.expanded, "relaxed": c.relaxed, "heap_push": c.heap_push, "heap_pop": c.heap_pop,
                             "cost": round(r.cost, 9) if r.found else "inf", **K.stats(ns)})
            costs = {round(r.cost, 9) for r in res.values() if r.found}
            assert len(costs) <= 1, ("cost mismatch", name, n, preset)
    K.write_csv("exp2_dijkstra_astar.csv", rows)
    # ---- fewer / equal / more over many small instances + tie-heavy grid
    cnt = {"fewer": 0, "equal": 0, "more": 0}
    rng = random.Random(9)
    trials = 60 if quick else 400
    for i in range(trials):
        n = rng.choice([40, 80, 160])
        g = random_graph(5000 + i, n, rng.choice([1.5, 2.5, 4.0]), 1000)
        s, t = rng.sample(list(g.vertices), 2)
        m = CostModel(g, rng.choice(list(PRESETS)), Norm.from_graph(g))
        a, b = Counters(), Counters()
        dijkstra(g, s, t, m, counters=a); astar(g, s, t, m, counters=b)
        cnt["fewer" if b.expanded < a.expanded else ("equal" if b.expanded == a.expanded else "more")] += 1
    gg = grid_graph(15 if quick else 30)
    last = len(gg.vertices) - 1
    gm = CostModel(gg, (1, 0, 0, 0, 0), Norm.from_graph(gg))
    ga, gb = Counters(), Counters()
    dijkstra(gg, 0, last, gm, counters=ga); astar(gg, 0, last, gm, counters=gb)
    tie_rows = [{"case": f"{trials} random graphs", **cnt, "note": "A* expansions vs Dijkstra"},
                {"case": "uniform grid (ties)", "fewer": int(gb.expanded < ga.expanded), "equal": int(gb.expanded == ga.expanded),
                 "more": int(gb.expanded > ga.expanded), "note": f"Dijkstra {ga.expanded} vs A* {gb.expanded} expanded"}]
    K.write_csv("exp2_fewer_equal_more.csv", tie_rows)
    # ---- observer overhead (Section 12): observer=None vs a no-op callback, same instance
    gO = random_graph(777, 2000 if not quick else 500, 3.0, 1000)
    sO, tO = far_pair(gO)
    mO = CostModel(gO, "Balanced", Norm.from_graph(gO))
    t_none = K.stats(K.timeit(lambda: dijkstra(gO, sO, tO, mO), runs))
    t_obs = K.stats(K.timeit(lambda: dijkstra(gO, sO, tO, mO, observer=lambda d: None), runs))
    K.write_csv("exp2_observer_overhead.csv", [{"V": len(gO.vertices), "observer": "None", **t_none},
                                               {"V": len(gO.vertices), "observer": "no-op callback", **t_obs}])
    obs_ratio = t_obs["mean_ms"] / t_none["mean_ms"]
    guard = guard_cost(quick)
    plt = K.chart_setup()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    for algo, mk in (("Dijkstra", "o"), ("A* (ratio heuristic)", "s"), ("A* (h=0, weak)", "^")):
        pts = [(r["V"], r["expanded"]) for r in rows if r["algo"] == algo and r["preset"] == "Balanced" and r["instance"] == "random"]
        ax[0].plot(*zip(*pts), marker=mk, label=algo)
        pts = [(r["V"], r["mean_ms"]) for r in rows if r["algo"] == algo and r["preset"] == "Balanced" and r["instance"] == "random"]
        ax[1].plot(*zip(*pts), marker=mk, label=algo)
    for a_, yl in ((ax[0], "expanded vertices (count)"), (ax[1], "mean runtime (ms)")):
        a_.set_xscale("log"); a_.set_yscale("log"); a_.set_xlabel("V (vertices)"); a_.set_ylabel(yl); a_.legend()
    ax[0].set_title("Expanded vertices, Balanced preset"); ax[1].set_title("Runtime, Balanced preset")
    fig.tight_layout(); fig.savefig(K.CHARTS + "/exp2_dijkstra_astar.png"); plt.close(fig)
    return {"fewer": cnt["fewer"], "equal": cnt["equal"], "more": cnt["more"], "trials": trials,
            "observer_overhead_ratio": obs_ratio, "guard_overhead_percent": {r["algorithm"]: r["overhead_percent"] for r in guard}, "grid_dijkstra": ga.expanded, "grid_astar": gb.expanded, "costs_equal_everywhere": True}
