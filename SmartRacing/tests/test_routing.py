import math
import pytest
from core.costs import CostModel, Norm, PRESETS
from core.counters import Counters
from core.graph import Graph
from core.shortest_path import dijkstra, astar, plan_route, route_cost
from core.track_io import load_track, TRACK_FILES
from .helpers import random_graph, bf_dist, line_graph


def dm(g, w=(1, 0, 0, 0, 0)): return CostModel(g, w, Norm.from_graph(g))


def test_source_is_target():
    g = line_graph(3)
    r = dijkstra(g, 1, 1, dm(g)); assert r.vertices == [1] and r.cost == 0
    r = astar(g, 1, 1, dm(g)); assert r.vertices == [1] and r.cost == 0


def test_unreachable():
    g = line_graph(3); g.add_vertex(9, 5, 5)
    assert not dijkstra(g, 0, 9, dm(g)).found and not astar(g, 0, 9, dm(g)).found


def test_blocked_edge_excluded_and_recalc_immediate():
    g = line_graph(3); g.add_edge(9, 0, 2, 25, 1, 1)
    m = dm(g)
    assert dijkstra(g, 0, 2, m).vertices == [0, 1, 2]
    g.block_edge(1)
    assert dijkstra(g, 0, 2, m).vertices == [0, 2]         # uses the fresh graph state


def test_equal_cost_paths_deterministic():
    g = Graph()
    for i, (x, y) in enumerate([(0, 0), (10, 5), (10, -5), (20, 0)]): g.add_vertex(i, x, y)
    for i, (u, v) in enumerate([(0, 1), (0, 2), (1, 3), (2, 3)], 1): g.add_edge(i, u, v, 12, 1, 1)
    outs = {tuple(dijkstra(g, 0, 3, dm(g)).vertices) for _ in range(5)}
    assert len(outs) == 1


def test_zero_weight_edges():
    g = Graph()
    for i in range(3): g.add_vertex(i, 0, 0)
    g.add_edge(1, 0, 1, 0, 0, 0); g.add_edge(2, 1, 2, 0, 0, 0)
    m = CostModel(g, (1, 1, 1, 0, 0))
    assert dijkstra(g, 0, 2, m).cost == 0 and astar(g, 0, 2, m).cost == 0
    assert m.heuristic_ratio() == 0.0                       # h = 0 documented case


@pytest.mark.parametrize("seed", range(120))
def test_astar_equals_dijkstra_cost_random(seed):
    g = random_graph(seed, 15, 14, directed_frac=0.25 if seed % 3 == 0 else 0)
    w = [(0.25, 0.25, 0.2, 0.15, 0.15), (1, 0, 0, 0, 0), (0, 1, 0, 0, 0), (0, 0, 1, 0, 0), (0.1, 0.5, 0.1, 0.2, 0.1)][seed % 5]
    m = CostModel(g, w, Norm.from_graph(g))
    s, t = seed % 15, (seed * 7 + 3) % 15
    a, b = dijkstra(g, s, t, m), astar(g, s, t, m)
    assert a.found == b.found
    if a.found: assert a.cost == pytest.approx(b.cost, abs=1e-9)


@pytest.mark.parametrize("seed", range(30))
def test_dijkstra_vs_bellman_ford(seed):
    g = random_graph(seed + 500, 14, 12, directed_frac=0.3)
    m = dm(g, (0.3, 0.3, 0.2, 0.1, 0.1))
    d = dijkstra(g, 0, None, m).dist_map
    bf = bf_dist(g, 0, m.cost)
    for v in g.vertices:
        if bf[v] == math.inf: assert v not in d
        else: assert d[v] == pytest.approx(bf[v], abs=1e-9)


@pytest.mark.parametrize("name", TRACK_FILES)
@pytest.mark.parametrize("preset", list(PRESETS))
def test_astar_dijkstra_on_circuits_all_presets(name, preset):
    g = load_track(name).graph; m = CostModel(g, preset)
    vs = sorted(g.vertices)
    for s, t in [(vs[0], vs[-1]), (vs[3], vs[len(vs) // 2]), (g.start_vertex(), g.finish_vertex())]:
        a, b = dijkstra(g, s, t, m), astar(g, s, t, m)
        assert a.found == b.found and (not a.found or a.cost == pytest.approx(b.cost))


def test_astar_inconsistent_heuristic_needs_reopen():
    """Admissible but inconsistent h: closed-set A* can be suboptimal; reopening is optimal."""
    found_bad = False
    for seed in range(300):
        g = random_graph(seed, 9, 10)
        m = dm(g)
        t = 8
        true = {}
        rev = Graph()
        for v in g.vertices.values(): rev.add_vertex(v.id, v.x, v.y)
        for e in g.edges.values(): rev.add_edge(e.id, e.dst, e.src, e.distance, 1, 1, 1)
        td = dijkstra(rev, t, None, dm(rev)).dist_map
        import random
        rng = random.Random(seed)
        hv = {v: td.get(v, 0) * rng.choice([0, 0.2, 1.0]) for v in g.vertices}   # admissible, erratic
        h = lambda u: hv[u]
        opt = dijkstra(g, 0, t, m)
        ro = astar(g, 0, t, m, heuristic=h, reopen_closed=True)
        rc = astar(g, 0, t, m, heuristic=h, reopen_closed=False)
        assert ro.cost == pytest.approx(opt.cost)
        if rc.found and rc.cost > opt.cost + 1e-9: found_bad = True
    assert found_bad


def test_long_route_5000():
    g = line_graph(5000)
    r = dijkstra(g, 0, 4999, dm(g)); assert r.found and len(r.vertices) == 5000
    assert astar(g, 0, 4999, dm(g)).cost == pytest.approx(r.cost)


def test_counters_recorded():
    g = random_graph(3, 30, 40); c = Counters()
    dijkstra(g, 0, 20, dm(g), c)
    assert c.expanded > 0 and c.relaxed > 0 and c.heap_push >= c.heap_pop - 0 and c.heap_pop > 0


def test_displayed_cost_equals_optimised_cost():
    g = load_track("circuit_1").graph; m = CostModel(g, "Balanced")
    r = dijkstra(g, 7, 9, m)
    assert route_cost(g, m, r.edges) == pytest.approx(r.cost)


@pytest.mark.parametrize("name", TRACK_FILES)
def test_ordered_checkpoint_plan_never_skips(name):
    tr = load_track(name); g = tr.graph; n = tr.n_checkpoints
    plan = plan_route(g, CostModel(g, "Balanced"), g.start_vertex(), 0, n, g.finish_vertex())
    assert plan.feasible
    nxt = 1
    for v in plan.vertices:                       # visiting later checkpoints early does not count
        if g.vertices[v].checkpoint_order == nxt: nxt += 1
    assert nxt == n + 1
    targets = [leg[0] for leg in plan.legs]
    assert targets == [g.checkpoint_vertex(k) for k in range(1, n + 1)] + [g.finish_vertex()]


def test_plan_recomputed_from_live_state_after_block():
    tr = load_track("circuit_1"); g = tr.graph; m = CostModel(g, "Balanced")
    p1 = plan_route(g, m, g.start_vertex(), 0, 10, g.finish_vertex())
    e = g.edge_between(p1.vertices[3], p1.vertices[4]); g.block_edge(e.id)
    p2 = plan_route(g, m, g.start_vertex(), 0, 10, g.finish_vertex())
    assert p2.vertices != p1.vertices and e.id not in p2.edges


def test_presets_select_different_routes_hard_requirement():
    tr = load_track("circuit_1"); g = tr.graph; d = tr.meta["preset_demo"]
    paths = {p: tuple(dijkstra(g, d["from"], d["to"], CostModel(g, p)).vertices) for p in PRESETS}
    assert len({paths["Speed"], paths["Economy"], paths["Safety"]}) == 3


def test_weights_must_be_nonnegative():
    with pytest.raises(ValueError):
        CostModel(line_graph(2), (1, -1, 0, 0, 0))


def test_oil_raises_cost_only():
    g = line_graph(2); m = dm(g, (0.2, 0.2, 0.2, 0.2, 0.2)); c0 = m.cost(g.edges[1])
    g.add_effect(1, "oil", 2.0, 5)
    assert m.cost(g.edges[1]) > c0


def test_heuristic_ratio_refreshed_on_version_change():
    g = line_graph(3); m = dm(g, (0.5, 0.5, 0, 0, 0)); r0 = m.heuristic_ratio()
    g.add_effect(1, "oil", 2.0, 5); g.add_effect(2, "oil", 2.0, 5)
    assert m.heuristic_ratio() >= r0


@pytest.mark.parametrize("seed", range(20))
def test_astar_stays_optimal_when_costs_rise_and_fall_with_same_model(seed):
    """Critique round 2: the cached heuristic ratio must be refreshed when oil appears AND when it expires."""
    g = random_graph(seed + 900, 14, 14)
    m = CostModel(g, (0.2, 0.4, 0.1, 0.2, 0.1), Norm.from_graph(g))
    s, t = 0, 13
    ids = list(g.edges)[:6]
    for phase in range(3):
        a, b = dijkstra(g, s, t, m), astar(g, s, t, m)
        assert a.cost == pytest.approx(b.cost, abs=1e-9)
        if phase == 0:
            xs = [g.add_effect(i, "oil", 2.0, 9) for i in ids]
        elif phase == 1:
            for x in xs: g.remove_effect(x)          # costs FALL back
