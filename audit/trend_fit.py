"""Auditor's own log-log slope fits from results/raw/*.csv (compare with the slopes quoted in the report)."""
import csv, math, os, collections
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "raw")
def rows(f): return list(csv.DictReader(open(os.path.join(RAW, f))))
def slope(xs, ys):
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]; n = len(xs)
    mx, my = sum(lx) / n, sum(ly) / n
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)
def fit(name, pts):
    pts = sorted(pts); print(f"{name:55s} slope={slope([p[0] for p in pts], [p[1] for p in pts]):.2f}  (n={len(pts)})")
g = collections.defaultdict(list)
for r in rows("exp1_bfs_dfs.csv"):
    if r["graph"] != "circuit": g[(r["graph"], r["algo"])].append((float(r["V_plus_E"]), float(r["median_ms"])))
for k, v in g.items(): fit(f"E1 {k[1]} time vs V+E, {k[0]}", v)
g = collections.defaultdict(list)
for r in rows("exp2_dijkstra_astar.csv"):
    if r["instance"] == "random" and r["preset"] == "Balanced": g[r["algo"]].append((float(r["V"]) + float(r["E"]), float(r["median_ms"])))
for k, v in g.items(): fit(f"E2 {k} time vs V+E (Balanced)", v)
fit("E3 DP time vs states m(B+1)", [(float(r["dp_states"]), float(r["dp_median_ms"])) for r in rows("exp3_dp_greedy.csv")])
fit("E3 value-only DP time vs states", [(float(r["dp_states"]), float(r["dp_valueonly_mean_ms"])) for r in rows("exp3_dp_greedy.csv")])
fit("E4 heap insert total vs n", [(float(r["events"]), float(r["insert_total_ms"])) for r in rows("exp4_heap_scaling.csv")])
fit("E4 heap drain total vs n", [(float(r["events"]), float(r["drain_total_ms"])) for r in rows("exp4_heap_scaling.csv")])
g = collections.defaultdict(list)
for r in rows("exp5_sorting.csv"): g[(r["algo"], r["input"])].append((float(r["n"]), float(r["median_ms"])))
for k, v in sorted(g.items()): fit(f"E5 {k[0]} / {k[1]}", v)
w = rows("exp5_quicksort_worst_case.csv")
fit("E5 naive quick (first pivot, sorted) comparisons vs n", [(float(r["n"]), float(r["naive_first_pivot_comparisons"])) for r in w])
fit("E5 median-of-3 quick comparisons vs n", [(float(r["n"]), float(r["median_of_3_comparisons"])) for r in w])
