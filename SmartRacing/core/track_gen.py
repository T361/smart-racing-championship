"""Challenge 1: automatic track generation.
Pipeline: jittered-grid vertices -> candidate edges -> Kruskal MST -> extra edges (cycles,
shortcuts) -> backtracking placement (checkpoints, stations, nitro) -> one-way roads (AFTER the MST)
-> validation -> retry with deterministic seed progression (<= MAX_RETRIES)."""
import math
import random
from . import rules
from .backtracking import solve
from .bfs_dfs import find_bridges, bfs
from .costs import CostModel, Norm
from .counters import Counters
from .graph import Graph
from .mst import kruskal
from .shortest_path import dijkstra, plan_route
from .sorting import merge_sort, isort
from .track_io import Track
from .race_engine import RaceEngine
from .racers import make_racers
from .validator import validate_track

SPEED = {1: 70, 2: 60, 3: 50, 4: 42, 5: 35}


def place_vertices(rng, rows=6, cols=6, w=1280, h=720, margin=110):
    """Seeded jittered-grid vertex positions; returns (positions, grid spacing)."""
    dx, dy = (w - 2 * margin) / (cols - 1), (h - 2 * margin) / (rows - 1)
    pts = {}
    for r in range(rows):
        for c in range(cols):
            pts[r * cols + c] = (margin + c * dx + rng.uniform(-0.22, 0.22) * dx,
                                 margin + r * dy + rng.uniform(-0.22, 0.22) * dy)
    return pts, math.hypot(dx, dy)


def candidate_edges(pts, radius):
    """All pairs closer than `radius` (simple distance threshold). Sorted later by Kruskal."""
    ids = isort(pts)
    out, k = [], 0
    for i, u in enumerate(ids):
        for v in ids[i + 1:]:
            d = math.hypot(pts[u][0] - pts[v][0], pts[u][1] - pts[v][1])
            if d <= radius:
                k += 1
                out.append((d, u, v, k))
    return out


def _angle(pts, v, c):
    return math.atan2(pts[v][1] - c[1], pts[v][0] - c[0]) % (2 * math.pi)


def place_checkpoints(g, pts, n=10, counters=None, prune=True, first_angle=None, observer=None):
    """Backtracking: choose n checkpoint vertices with (1) all different, (2) strictly increasing
    angle around the centroid (a feasible loop walk), (3) consecutive spacing in [smin, smax],
    (4) not on a degree-1 vertex.  Forward check: enough candidates must remain at larger angles.
    Pruning is safe because each rule is a NECESSARY condition of a valid placement."""
    ids = isort(pts)
    cx = sum(p[0] for p in pts.values()) / len(pts)
    cy = sum(p[1] for p in pts.values()) / len(pts)
    ang = {v: _angle(pts, v, (cx, cy)) for v in ids}
    deg = {v: len(g.adj[v]) for v in ids}
    cand = [v for v in ids if deg[v] >= 2]
    cand = merge_sort(cand, lambda a, b: (ang[a] > ang[b]) - (ang[a] < ang[b]))
    dists = lambda a, b: math.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1])
    smin, smax = 90.0, 460.0

    def ok(assign, i, v):
        if i == 0:
            return True
        p = assign[i - 1]
        return ang[v] > ang[p] and v not in assign and smin <= dists(p, v) <= smax

    def forward(assign, i):
        remaining = n - 1 - i
        return sum(1 for v in cand if ang[v] > ang[assign[i]]) >= remaining
    sols, c = solve([cand] * n, ok, forward, prune=prune, counters=counters, node_limit=2_000_000, observer=observer)
    return (sols[0] if sols else None), c


def place_services(g, route, rng, n_stations=4, n_nitro=5, counters=None):
    """Backtracking along the lap route: stations at increasing route positions with
    min separation (>=2 edges) and max gap (<= 40 fuel between stops); nitro pickups at distinct
    vertices >= 100 px apart, never on dead ends / checkpoints / stations."""
    cps = {g.checkpoint_vertex(k) for k in g.checkpoint_orders()}
    pos = [i for i in range(1, len(route) - 1) if route[i] not in cps and len(g.adj[route[i]]) >= 2]
    fuel_to = [0.0]
    for a, b in zip(route, route[1:]):
        fuel_to.append(fuel_to[-1] + g.fuel_use(g.edge_between(a, b, True)))
    total = fuel_to[-1]
    maxgap = 40.0

    def ok(assign, i, p):
        if i == 0:
            return fuel_to[p] <= maxgap
        q = assign[i - 1]
        good = p - q >= 2 and fuel_to[p] - fuel_to[q] <= maxgap and route[p] != route[q]
        return good and (i < n_stations - 1 or total - fuel_to[p] <= maxgap)

    def forward(assign, i):
        last = assign[i]
        remaining = n_stations - 1 - i
        return sum(1 for p in pos if p > last + 1) >= remaining and total - fuel_to[last] <= maxgap * (remaining + 1)
    sols, c = solve([pos] * n_stations, ok, forward, counters=counters)
    if not sols:
        return None
    st = [route[p] for p in sols[0]]
    free = [v for v in isort(g.vertices) if v not in cps and v not in st and v not in (g.finish_vertex(), g.start_vertex())
            and len(g.adj[v]) >= 2]
    dist = lambda a, b: g.euclid(a, b)
    ok2 = lambda assign, i, v: v not in assign and all(dist(v, u) >= 100 for u in assign) and (i == 0 or v > assign[i - 1])
    sols2, _ = solve([free] * n_nitro, ok2, None, counters=counters)
    if not sols2:
        return None
    return st, sols2[0]


def _edge_attrs(d, diff, shortcut, rng):
    if shortcut:
        return round(d / 62, 2), round(d * 0.035 * 1.9, 2)
    return round(d / SPEED[diff], 2), round(d * 0.035, 2)


def build_candidate(seed, rows=6, cols=6, log=None, extra=0.45):
    """Stages 1-4 (vertices, candidate edges, MST, extra edges).  Returns (graph, pts, info)."""
    rng = random.Random(seed)
    pts, spacing = place_vertices(rng, rows, cols)
    cand = candidate_edges(pts, spacing * 1.05)
    mst, w, tree = kruskal(isort(pts), cand, merge_sort)
    info = {"vertices": len(pts), "candidates": len(cand), "mst_edges": len(mst), "mst_weight": round(w, 1),
            "spanning": tree}
    if log is not None:
        log.append(("vertices", f"{len(pts)} jittered-grid vertices"))
        log.append(("candidate edges", f"{len(cand)} candidate roads (distance <= {spacing*1.05:.0f}px)"))
        log.append(("MST (Kruskal)", f"{len(mst)} edges, weight {w:.0f}, spanning tree={tree}"))
    return rng, pts, cand, mst, info


def generate_track(seed, rows=6, cols=6, max_retries=rules.MAX_RETRIES, extra=0.45):
    """Full pipeline. Returns (Track|None, log list, rejected list[(attempt, [violations])])."""
    log, rejected = [], []
    for attempt in range(max_retries):
        s = seed * 1000 + attempt
        rng, pts, cand, mst, info = build_candidate(s, rows, cols, None)
        if attempt == 0:
            log += [("vertices", f"{info['vertices']} jittered-grid vertices (seed {s})"),
                    ("candidate edges", f"{info['candidates']} candidate roads"),
                    ("MST (Kruskal)", f"{info['mst_edges']} edges, weight {info['mst_weight']}, spanning={info['spanning']}")]
            g0 = Graph()
            for v, (x, y) in pts.items():
                g0.add_vertex(v, x, y)
            for w, u, v, i in mst:
                g0.add_edge(i, u, v, w * 1.0, 1, 1, 1)
            rejected.append((-1, [f"MST-only candidate: tree has no cycle ({len(mst)} edges for {len(pts)} vertices) -> "
                                  "no alternative routes; extra edges required"]))
        tree_ids = {i for _, _, _, i in mst}
        extras = [c for c in cand if c[3] not in tree_ids]
        rng.shuffle(extras)
        k_extra = int(len(pts) * extra)
        chosen = extras[:k_extra]
        # shortcuts: the 3 longest of the extra candidates become fast hard roads
        longest = merge_sort(extras, lambda a, b: (a[0] < b[0]) - (a[0] > b[0]))[:3]
        shortcut_ids = {c[3] for c in longest}
        edges = list(mst) + [c for c in chosen if c[3] not in shortcut_ids] + longest
        g = Graph()
        for v, (x, y) in pts.items():
            g.add_vertex(v, x, y)
        diffs = [1, 2, 3, 4, 5]
        for j, (w, u, v, i) in enumerate(edges):
            sc = i in shortcut_ids
            diff = 5 if sc else (diffs[j % 5] if j < 5 else rng.choice([1, 2, 2, 3, 3, 4, 5]))
            t, f = _edge_attrs(w * 1.1 if not sc else w, diff, sc, rng)
            g.add_edge(i, u, v, w * (1.0 if sc else 1.1), t, f, diff, "Open", sc, False)
        if attempt == 0:
            log.append(("extra edges", f"+{len(edges) - len(mst)} edges -> {len(edges)} roads, 3 shortcuts"))
        cps, c1 = place_checkpoints(g, pts)
        if cps is None:
            rejected.append((attempt, ["no feasible checkpoint placement (backtracking exhausted)"]))
            continue
        for k, v in enumerate(cps, 1):
            g.vertices[v].type, g.vertices[v].checkpoint_order = "Checkpoint", k
        if attempt == 0 or not any(x[0] == "checkpoints" for x in log):
            log.append(("checkpoints", f"10 checkpoints placed by backtracking ({c1.nodes_explored} nodes)"))
        # finish = a degree>=2 non-checkpoint vertex nearest the bottom centre; start = new vertex beside it
        free = [v for v in isort(pts) if g.vertices[v].type == "Intersection" and len(g.adj[v]) >= 2]
        free = merge_sort(free, lambda a, b: ((abs(pts[a][0]-640)+(720-pts[a][1])) > (abs(pts[b][0]-640)+(720-pts[b][1]))) - ((abs(pts[a][0]-640)+(720-pts[a][1])) < (abs(pts[b][0]-640)+(720-pts[b][1]))))
        fin = free[0]
        g.vertices[fin].type = "Finish"
        sv = max(g.vertices) + 1
        g.add_vertex(sv, pts[fin][0] - 70, min(700, pts[fin][1] + 55), "Start")
        nb = isort(g.adj[fin])
        g.add_edge(10_000, sv, fin, math.hypot(70, 55) * 1.05, 1.2, 1.0, 1)
        other = next((g.edges[e].other(fin) for e in nb), None)
        if other is not None:
            g.add_edge(10_001, sv, other, g.euclid(sv, other) * 1.1, 2.5, 2.0, 2)
        plan = plan_route(g, CostModel(g, (1, 0, 0, 0, 0)), fin, 0, 10, fin, "dijkstra")
        if not plan.feasible:
            rejected.append((attempt, ["no ordered lap route"]))
            continue
        lap0 = sum(g.fuel_use(g.edge_between(a, b, True)) for a, b in zip(plan.vertices, plan.vertices[1:]))
        kf = 88.0 / lap0                                   # calibrate: one lap needs ~88 fuel units
        for e in g.edges.values():
            e.fuel_cost = round(e.fuel_cost * kf, 3)
        sv_pair = place_services(g, plan.vertices, rng)
        if sv_pair is None:
            rejected.append((attempt, ["no feasible service placement (fuel gap / spacing constraints)"]))
            continue
        for v in sv_pair[0]:
            g.vertices[v].type = "FuelStation"
        for v in sv_pair[1]:
            g.vertices[v].type = "NitroPickup"
        # dead end stub (one pendant vertex)
        pend = max(g.vertices) + 1
        base = next(v for v in isort(g.vertices) if g.vertices[v].type == "Intersection" and len(g.adj[v]) >= 3)
        g.add_vertex(pend, g.vertices[base].x + 40, g.vertices[base].y + 40, "DeadEnd")
        g.add_edge(10_002, base, pend, g.euclid(base, pend) * 1.3, 3.0, 2.0, 3)
        # one-way roads AFTER the MST: orient ~15% of non-bridge edges that are off the lap route
        bridges = set(find_bridges(g))
        on_route = set()
        for a, b in zip(plan.vertices, plan.vertices[1:]):
            on_route.add(g.edge_between(a, b, True).id)
        oneway = [e for e in isort(g.edges) if e not in bridges and e not in on_route
                  and not g.edges[e].is_shortcut and g.vertices[g.edges[e].src].type != "Start"
                  and g.vertices[g.edges[e].dst].type != "Start"]
        rng.shuffle(oneway)
        for e in oneway[:max(2, len(oneway) // 7)]:
            g.edges[e].directed = True
            if rng.random() < 0.5:
                g.edges[e].src, g.edges[e].dst = g.edges[e].dst, g.edges[e].src
        viol = validate_track(g)
        if viol:
            rejected.append((attempt, [str(x) for x in viol]))
            continue
        # fixed-rule metadata for the opponents
        main = plan.vertices
        tm = CostModel(g, (0, 1, 0, 0, 0))
        scp = plan_route(g, tm, fin, 0, 10, fin, "dijkstra")
        sc_edges = [g.edge_between(a, b, True).id for a, b in zip(scp.vertices, scp.vertices[1:])
                    if g.edge_between(a, b, True).is_shortcut]
        dm = CostModel(g, (1, 0, 0, 0, 0))
        detours = {}
        for u, v in zip(main, main[1:]):
            e = g.edge_between(u, v)
            g.block_edge(e.id)
            p = dijkstra(g, u, v, dm)
            g.unblock_edge(e.id)
            if p.found and len(p.vertices) > 2:
                detours[(u, v)] = p.vertices
        ev_edges = [e for e in isort(g.edges) if e not in bridges and g.vertices[g.edges[e].src].type != "Start"
                    and g.vertices[g.edges[e].dst].type != "Start"]
        rng.shuffle(ev_edges)
        events = [{"time": 15 + 9 * i, "type": t, "target": ev_edges[i]} for i, t in
                  enumerate(["oil", "speed", "block", "oil", "speed"])]
        events[2]["duration"] = 15
        meta = {"laps": 2, "time_limit": 900, "main_route": main,
                "shortcut_route": scp.vertices if sc_edges else main,
                "bot_shortcut_edge": sc_edges[0] if sc_edges else None, "detours": detours,
                "preset_demo": None, "title": "Generated circuit (seed %d)" % seed, "seed": seed,
                "topology": "generated: MST + extra edges + backtracking"}
        smoke = RaceEngine(Track("generated", g, meta, events), make_racers(Track("generated", g, meta, events), g.start_vertex()),
                           use_track_events=False).run()
        bad = [r.name for r in smoke.racers if r.status != "Finished"]
        if bad:
            rejected.append((attempt, ["baseline smoke race: " + ", ".join(bad) + " did not finish"]))
            continue
        log.append(("backtracking placement", f"{len(sv_pair[0])} stations, {len(sv_pair[1])} nitro pickups"))
        log.append(("one-way roads", f"{sum(1 for e in g.edges.values() if e.directed)} directed edges added after the MST"))
        log.append(("validation", f"PASSED on attempt {attempt + 1} (seed {s})"))
        return Track("generated", g, meta, events), log, rejected
    return None, log + [("validation", "FAILED all retries")], rejected


def rejected_demo(seed=1):
    """Deliberately broken candidates, each with the validator's reasons (for the UI / report)."""
    from .track_io import load_track
    out = []
    base = load_track("circuit_1")

    g = base.graph.copy()
    for b in find_bridges(g)[:1]:
        g.block_edge(b)
    out.append(("critical bridge edge blocked", [str(v) for v in validate_track(base.graph.copy())]))
    g = base.graph.copy()
    for e in list(g.edges.values()):
        if g.vertices[e.src].type in ("Start",) or g.vertices[e.dst].type == "Start":
            continue
    g2 = Graph()
    for v in g.vertices.values():
        if v.checkpoint_order and v.checkpoint_order > 7:
            g2.add_vertex(v.id, v.x, v.y, "Intersection", None)
        else:
            g2.add_vertex(v.id, v.x, v.y, v.type, v.checkpoint_order)
    for e in g.edges.values():
        g2.add_edge(e.id, e.src, e.dst, e.distance, e.base_time, e.fuel_cost, e.difficulty, "Open", e.is_shortcut, e.directed)
    out = [("only 7 checkpoints", [str(v) for v in validate_track(g2)])]
    g3 = base.graph.copy()
    cp = g3.checkpoint_vertex(5)
    for eid in g3.adj[cp]:
        e = g3.edges[eid]
        e.directed = True
        if e.dst == cp:
            e.src, e.dst = e.dst, e.src          # every road points OUT of checkpoint 5: unreachable
    out.append(("one-way trap around checkpoint 5", [str(v) for v in validate_track(g3)]))
    return out
