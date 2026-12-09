"""Auditor's empirical SPACE probe (tracemalloc peak, bytes) - the team's experiments measure time/ops only.
Doubles the problem size and prints the peak-memory ratio: ~2x = linear, ~4x = quadratic, ~1x = constant/log."""
import os, sys, tracemalloc, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SmartRacing"))
from core.gen_data import random_graph, random_items
from core.bfs_dfs import bfs, dfs
from core.knapsack import knapsack_dp, knapsack_value_only
from core.sorting import merge_sort, quick_sort, heap_sort
from core.mst import kruskal
cmp = lambda a, b: (a > b) - (a < b)
def peak(fn):
    tracemalloc.start(); tracemalloc.reset_peak(); fn(); p = tracemalloc.get_traced_memory()[1]; tracemalloc.stop(); return p
def row(name, mk, run, sizes, expect):
    ps = []
    for s in sizes:
        data = mk(s); ps.append(peak(lambda: run(data)))
    print(f"{name:34s} " + "  ".join(f"{p/1024:9.0f}KiB" for p in ps) + "   ratios " + " ".join(f"{b/a:4.2f}" for a, b in zip(ps, ps[1:])) + f"   expected {expect}")
S = [4000, 8000, 16000]
row("BFS (V, E~2V)", lambda n: random_graph(1, n), lambda g: bfs(g, 0), S, "~2 (O(V))")
row("DFS (V, E~2V)", lambda n: random_graph(1, n), lambda g: dfs(g, 0), S, "~2 (O(V))")
row("0/1 DP table (m=200, B doubles)", lambda B: (random_items(1, 200, 20, 60), B), lambda d: knapsack_dp(d[0], d[1]), [500, 1000, 2000], "~2 (O(mB))")
row("0/1 DP table (B=1000, m doubles)", lambda m: (random_items(1, m, 20, 60), 1000), lambda d: knapsack_dp(d[0], d[1]), [100, 200, 400], "~2 (O(mB))")
row("0/1 DP value-only (m=200,B doubles)", lambda B: (random_items(1, 200, 20, 60), B), lambda d: knapsack_value_only(*d), [20000, 40000, 80000], "~2 but tiny (O(B))")
arr = lambda n: [random.Random(2).randint(0, 10**6) for _ in range(n)]
row("merge sort (aux buffer)", arr, lambda a: merge_sort(a, cmp), [20000, 40000, 80000], "~2 (O(n) aux + copy)")
row("quick sort (in place)", arr, lambda a: quick_sort(a, cmp), [20000, 40000, 80000], "~2 (copy only; stack O(log n))")
row("heap sort (in place)", arr, lambda a: heap_sort(a, cmp), [20000, 40000, 80000], "~2 (copy only; aux O(1))")
