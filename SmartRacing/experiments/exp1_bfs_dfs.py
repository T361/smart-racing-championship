"""Experiment 1: BFS and DFS vs O(V+E)."""
import math
from core.bfs_dfs import bfs, dfs, connected_components, has_cycle
from core.counters import Counters
from core.gen_data import random_graph
from core.mst import UnionFind
from core.shortest_path import dijkstra
from core.track_io import load_track, TRACK_FILES
from . import common as K


class _Unit:                                    # unit edge weight: Dijkstra == BFS oracle
    def cost(self, e):
        return 1.0


def run(quick=False):
    sizes = [100, 500, 1000] if quick else [100, 500, 1000, 5000, 10000, 50000]
    runs = 3 if quick else 7
    dens = {"sparse E~2V": lambda n: 2.0, "dense E~10V": lambda n: 10.0, "E~V log2 V": lambda n: max(2.0, math.log2(n))}
    rows, verify = [], []
    insts = [(f"{dn}", n, random_graph(1000 + n, n, f(n))) for dn, f in dens.items() for n in sizes]
    insts += [("circuit", len(t.graph.vertices), t.graph) for t in (load_track(k) for k in TRACK_FILES)]
    for dn, n, g in insts:
        V, E = len(g.vertices), len(g.edges)
        for algo in ("BFS", "DFS"):
            c = Counters()
            fn = (lambda: bfs(g, 0 if dn != "circuit" else g.start_vertex(), counters=Counters())) if algo == "BFS" else (lambda: dfs(g, counters=Counters(), respect_direction=False))
            ns = K.timeit(fn, runs)
            c = Counters()
            (bfs(g, 0 if dn != "circuit" else g.start_vertex(), counters=c) if algo == "BFS" else dfs(g, counters=c, respect_direction=False))
            rows.append({"graph": dn, "V": V, "E": E, "V_plus_E": V + E, "algo": algo, "visited": c.visited,
                         "examined_edges": c.examined_edges, **K.stats(ns)})
        # ---- correctness pass (NOT timed)
        src = 0 if dn != "circuit" else g.start_vertex()
        r = bfs(g, src)
        oracle = dijkstra(g, src, None, _Unit()).dist_map
        ok_bfs = all(r["dist"][v] == oracle[v] for v in r["dist"]) and set(r["dist"]) == set(oracle)
        uf = UnionFind(list(g.vertices))
        for e in g.edges.values():
            uf.union(e.src, e.dst)
        n_comp_oracle = len({uf.find(v) for v in g.vertices})
        ok_comp = n_comp_oracle == len(connected_components(g))
        directed = any(e.directed for e in g.edges.values())
        ok_cyc = True if directed else (has_cycle(g) == (len(g.edges) >= len(g.vertices) - n_comp_oracle + 1))
        verify.append({"graph": dn, "V": V, "E": E, "bfs_min_edges_ok": ok_bfs, "components_ok": ok_comp, "cycle_ok": ok_cyc})
        assert ok_bfs and ok_comp and ok_cyc, (dn, V)
    K.write_csv("exp1_bfs_dfs.csv", rows)
    K.write_csv("exp1_verification.csv", verify)
    plt = K.chart_setup()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    facts = {}
    for algo, mk in (("BFS", "o"), ("DFS", "s")):
        for dn in dens:
            pts = [(r["V_plus_E"], r["mean_ms"]) for r in rows if r["algo"] == algo and r["graph"] == dn]
            ax[0].plot(*zip(*pts), marker=mk, label=f"{algo} {dn}")
            facts[f"slope_{algo}_{dn}"] = K.loglog_slope(*zip(*pts))
        pts = [(r["examined_edges"], r["mean_ms"]) for r in rows if r["algo"] == algo and r["graph"] != "circuit"]
        ax[1].scatter(*zip(*pts), marker=mk, label=algo)
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlabel("V + E (count)"); ax[0].set_ylabel("mean runtime (ms)")
    ax[0].set_title("Runtime vs V+E (log-log)"); ax[0].legend(fontsize=6)
    ax[1].set_xscale("log"); ax[1].set_yscale("log"); ax[1].set_xlabel("examined edges (count)"); ax[1].set_ylabel("mean runtime (ms)")
    ax[1].set_title("Runtime vs examined edges"); ax[1].legend()
    fig.tight_layout(); fig.savefig(K.CHARTS + "/exp1_bfs_dfs.png"); plt.close(fig)
    facts["all_verified"] = True
    return facts
