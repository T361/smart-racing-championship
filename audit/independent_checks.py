"""Independent re-verification of the SmartRacing algorithms (written by the auditor, NOT reusing the
team's tests).  Every oracle here is a different, deliberately naive method.
Run:  SmartRacing/.venv/bin/python audit/independent_checks.py        (exit 0 = all checks passed)"""
import itertools, math, os, random, sys, functools
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SmartRacing")
sys.path.insert(0, ROOT)
from core.knapsack import knapsack_dp, knapsack_greedy, knapsack_exhaustive, knapsack_value_only, knapsack_2d
from core.refuel_dp import refuel_plan, refuel_bruteforce
from core.sorting import merge_sort, quick_sort, heap_sort, top_k_heap, top_k_extract
from core.heap import BinaryHeap
from core.gen_data import random_graph
from core.costs import CostModel
from core.shortest_path import dijkstra, astar
from core.bfs_dfs import bfs, dfs
from core.mst import kruskal, UnionFind
from core.backtracking import solve
from core.counters import Counters

fails, n_checks = [], 0
def check(name, ok, info=""):
    global n_checks
    n_checks += 1
    if not ok:
        fails.append(f"{name}: {info}")

cmp = lambda a, b: (a > b) - (a < b)
rng = random.Random(20261209)

# ---- 1. knapsack: DP == exhaustive == value-only; greedy feasible and <= DP; 2-D DP vs brute force
greedy_strict = 0
for t in range(400):
    m = rng.randint(0, 11)
    B = rng.randint(0, 40)
    items = [(i, rng.randint(0, 15), rng.randint(0, 30)) for i in range(m)]
    v, sel, _ = knapsack_dp(items, B)
    ev, _ = knapsack_exhaustive(items, B)
    check("dp==exhaustive", v == ev, (items, B, v, ev))
    check("dp value == sum(sel)", v == sum(x[2] for x in items if x[0] in sel))
    check("dp sel within budget", sum(x[1] for x in items if x[0] in sel) <= B)
    check("value_only==dp", knapsack_value_only(items, B) == v)
    gv, gsel = knapsack_greedy(items, B)
    check("greedy feasible", sum(x[1] for x in items if x[0] in gsel) <= B)
    check("greedy<=dp", gv <= v)
    greedy_strict += gv < v
check("greedy strictly worse on some instances (so comparison is meaningful)", greedy_strict > 10, greedy_strict)
# classic textbook counter-example: greedy 30 vs DP 48 (cap 10: items (5,30),(4,... )
ex = [("a", 5, 30), ("b", 4, 24), ("c", 6, 18)]  # ratios 6,6,3 ; B=9 -> a+b=54?  just sanity: dp optimal
check("textbook", knapsack_dp(ex, 9)[0] == 54)
for t in range(60):
    m = rng.randint(0, 8); B1 = rng.randint(0, 12); B2 = rng.randint(0, 4)
    it = [(i, rng.randint(0, 6), rng.randint(0, 2), rng.randint(0, 20)) for i in range(m)]
    best = 0
    for mask in range(1 << m):
        c1 = sum(it[i][1] for i in range(m) if mask >> i & 1); c2 = sum(it[i][2] for i in range(m) if mask >> i & 1)
        if c1 <= B1 and c2 <= B2: best = max(best, sum(it[i][3] for i in range(m) if mask >> i & 1))
    check("knapsack_2d==brute", knapsack_2d(it, B1, B2)[0] == best)

# ---- 2. refuel DP vs my own recursive enumerator (memoised, independent formulation)
def my_refuel(seg, st, f0, C, A, T):
    @functools.lru_cache(None)
    def go(j, f):
        if j == len(seg): return 0
        best = math.inf
        top = min(C - f, A) if st[j] else 0
        for a in range(top + 1):
            g = f + a - seg[j]
            if g >= 0: best = min(best, (T if a else 0) + go(j + 1, g))
        return best
    return go(0, f0)
for t in range(150):
    m = rng.randint(1, 6); C = rng.randint(5, 14); A = rng.randint(1, C)
    seg = [rng.randint(0, C) for _ in range(m)]; st = [rng.random() < .6 for _ in range(m)]
    f0 = rng.randint(0, C)
    r = refuel_plan(seg, st, f0, capacity=C, max_buy=A, stop_time=3.0)
    ref = my_refuel(tuple(seg), tuple(st), f0, C, A, 3.0)
    check("refuel feasibility", r["feasible"] == (ref < math.inf), (seg, st, f0, C, A))
    if r["feasible"]:
        check("refuel optimal", abs(r["stop_time"] - ref) < 1e-9, (r["stop_time"], ref))
        # replay the plan: fuel never negative, never above C, purchases only at stations, <=A
        f = f0; ok = True
        for j in range(m):
            a = r["buys"].get(j, 0)
            ok &= (a == 0 or st[j]) and a <= A and f + a <= C and f + a - seg[j] >= 0
            f += a - seg[j]
        check("refuel plan replays legally", ok, (seg, st, f0, r))

# ---- 3. sorting: equals Python sorted, merge stable, quick/heap agree incl. heavy duplicates & sorted/reversed
for t in range(300):
    n = rng.choice([0, 1, 2, 3, 10, 57, 200])
    hi = rng.choice([2, 5, 1000])
    a = [(rng.randint(0, hi), i) for i in range(n)]            # key, original index
    k = lambda x, y: cmp(x[0], y[0])
    ref_stable = sorted(a, key=lambda x: x[0])
    check("merge stable == sorted", merge_sort(a, k) == ref_stable)
    check("quick keys", [x[0] for x in quick_sort(a, k)] == [x[0] for x in ref_stable])
    check("heap keys", [x[0] for x in heap_sort(a, k)] == [x[0] for x in ref_stable])
    check("quick perm", sorted(quick_sort(a, k)) == sorted(a))
    kk = rng.randint(0, n + 2)
    full = lambda x, y: cmp(x, y)
    ref = sorted(a)[:kk]
    check("topk_heap", top_k_heap(a, kk, full) == ref)
    check("topk_extract", top_k_extract(a, kk, full) == ref)
for shape in (list(range(5000)), list(range(5000, 0, -1)), [7] * 5000, [i % 3 for i in range(5000)],
              [abs(2500 - i) for i in range(5000)]):
    for f in (merge_sort, quick_sort, heap_sort):
        check(f"{f.__name__} adversarial shape", f(shape, cmp) == sorted(shape))

# ---- 4. heap: pop order == sorted, push/pop interleaved, invariant after every op
for t in range(60):
    h, mirror = BinaryHeap(), []
    for _ in range(300):
        if mirror and rng.random() < .4:
            mirror.sort(); check("heap pop min", h.pop()[0] == mirror.pop(0))
        else:
            x = rng.randint(0, 50); h.push(x, x); mirror.append(x)
        check("heap invariant", h.is_valid())

# ---- 5. shortest paths vs Floyd-Warshall on arcs derived from graph.neighbors, all 4 presets
for seed in range(25):
    g = random_graph(seed, rng.choice([8, 20, 40]), rng.choice([1.3, 2.0, 3.0]))
    for preset in ("Balanced", "Speed", "Economy", "Safety"):
        cm = CostModel(g, preset)
        V = list(g.vertices); INF = math.inf
        D = {u: {v: (0 if u == v else INF) for v in V} for u in V}
        for u in V:
            for e, v in g.neighbors(u):
                D[u][v] = min(D[u][v], cm.cost(e))
        for k in V:
            for i in V:
                for j in V:
                    if D[i][k] + D[k][j] < D[i][j]: D[i][j] = D[i][k] + D[k][j]
        for _ in range(8):
            s, t = rng.choice(V), rng.choice(V)
            d, a = dijkstra(g, s, t, cm), astar(g, s, t, cm)
            check("dijkstra==FW", abs(d.cost - D[s][t]) < 1e-9 if D[s][t] < INF else not d.found, (seed, preset, s, t))
            check("astar==FW", abs(a.cost - D[s][t]) < 1e-9 if D[s][t] < INF else not a.found, (seed, preset, s, t))
            if d.found:   # path is a real chain of edges whose recomputed cost matches
                tot = sum(cm.cost(g.edges[i]) for i in d.edges)
                check("dijkstra path cost consistent", abs(tot - d.cost) < 1e-9)
    # BFS == hop-count Floyd; DFS reaches same set
    V = list(g.vertices)
    H = {u: {v: (0 if u == v else math.inf) for v in V} for u in V}
    for u in V:
        for e, v in g.neighbors(u): H[u][v] = min(H[u][v], 1)
    for k in V:
        for i in V:
            for j in V:
                H[i][j] = min(H[i][j], H[i][k] + H[k][j])
    s = rng.choice(V); b = bfs(g, s)
    check("bfs dist==FW hops", all(b["dist"].get(v, math.inf) == H[s][v] for v in V))
    check("dfs covers all vertices", set(dfs(g, s)["disc"]) == b["reachable"])

# ---- 6. Kruskal weight == Prim weight and == minimum over ALL spanning trees (tiny)
def prim(vs, es):
    vs = list(vs); seen = {vs[0]}; tot = 0
    while len(seen) < len(vs):
        c = [e for e in es if (e[1] in seen) != (e[2] in seen)]
        if not c: return None
        e = min(c, key=lambda e: e[0]); tot += e[0]; seen |= {e[1], e[2]}
    return tot
for t in range(150):
    n = rng.randint(2, 7); vs = list(range(n))
    es = [(rng.randint(1, 9), rng.randrange(n), rng.randrange(n), i) for i in range(rng.randint(n - 1, 14))]
    es = [e for e in es if e[1] != e[2]]
    mst, w, span = kruskal(vs, es, merge_sort)
    p = prim(vs, es)
    check("kruskal spanning flag", span == (p is not None))
    if p is not None:
        check("kruskal==prim", abs(w - p) < 1e-9)
        if len(es) <= 11:
            best = math.inf
            for comb in itertools.combinations(es, n - 1):
                uf = UnionFind(vs)
                if all(uf.union(e[1], e[2]) for e in comb): best = min(best, sum(e[0] for e in comb))
            check("kruskal==all-trees", abs(w - best) < 1e-9)

# ---- 7. backtracking: generic solver counts N-queens solutions (known: 1,0,0,2,10,4,40,92)
known = {4: 2, 5: 10, 6: 4, 7: 40, 8: 92}
for n, cnt in known.items():
    ok = lambda asg, i, v: all(v != asg[j] and abs(v - asg[j]) != i - j for j in range(i))
    sols, c = solve([list(range(n))] * n, ok, first_only=False)
    check(f"queens {n}", len(sols) == cnt, len(sols))
    sols2, c2 = solve([list(range(n))] * n, ok, first_only=False, prune=False) if n <= 6 else (sols, c)
    check(f"queens {n} prune==generate-and-test", len(sols2) == cnt)
    if n == 6: check("pruning explores fewer nodes", c.nodes_explored < c2.nodes_explored, (c.nodes_explored, c2.nodes_explored))

print(f"{n_checks} independent checks, {len(fails)} failures")
for f in fails[:20]: print("FAIL", f)
sys.exit(1 if fails else 0)
