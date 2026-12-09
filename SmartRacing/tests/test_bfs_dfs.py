import itertools
import pytest
from core.graph import Graph
from core.bfs_dfs import bfs, dfs, has_cycle, connected_components, dead_ends, find_bridges, enumerate_routes, reachable_checkpoints
from .helpers import random_graph, line_graph


def triangle():
    g = Graph()
    for i in range(3): g.add_vertex(i, i * 10, 0)
    g.add_edge(1, 0, 1, 10, 1, 1); g.add_edge(2, 1, 2, 10, 1, 1); g.add_edge(3, 0, 2, 20, 1, 1)
    return g


def fw(g):
    INF = 10 ** 9
    d = {u: {v: (0 if u == v else INF) for v in g.vertices} for u in g.vertices}
    for u in g.vertices:
        for e, v in g.neighbors(u): d[u][v] = 1
    for k, i, j in itertools.product(g.vertices, g.vertices, g.vertices):
        if d[i][k] + d[k][j] < d[i][j]: d[i][j] = d[i][k] + d[k][j]
    return d


def test_brief_example_bfs_min_edges_not_min_distance():
    g = Graph()
    for i, n in enumerate("STAB"): g.add_vertex(i, 0, 0)       # S=0 T=1 A=2 B=3 (all at one point: dist free)
    g.add_edge(1, 0, 1, 10, 1, 1); g.add_edge(2, 0, 2, 2, 1, 1); g.add_edge(3, 2, 3, 2, 1, 1); g.add_edge(4, 3, 1, 2, 1, 1)
    r = bfs(g, 0, 1)
    assert r["path"] == [0, 1]                               # 1 edge, distance 10
    alt = [0, 2, 3, 1]
    assert sum(g.edge_between(a, b).distance for a, b in zip(alt, alt[1:])) == 6


def test_bfs_single_vertex_and_source_is_target():
    g = Graph(); g.add_vertex(0, 0, 0)
    r = bfs(g, 0, 0)
    assert r["path"] == [0] and r["reachable"] == {0} and not r["unreachable"]


def test_bfs_unreachable_reported_no_loop():
    g = line_graph(3); g.add_vertex(9, 0, 5)
    r = bfs(g, 0, 9)
    assert r["unreachable"] and r["path"] is None


def test_bfs_respects_blocked_and_direction():
    g = line_graph(3); g.block_edge(2)
    assert bfs(g, 0)["reachable"] == {0, 1}
    g2 = Graph(); g2.add_vertex(0, 0, 0); g2.add_vertex(1, 5, 0); g2.add_edge(1, 0, 1, 5, 1, 1, directed=True)
    assert bfs(g2, 1)["reachable"] == {1} and bfs(g2, 0)["reachable"] == {0, 1}


@pytest.mark.parametrize("seed", range(25))
def test_bfs_min_edges_vs_floyd_warshall(seed):
    g = random_graph(seed, 10, 8, directed_frac=0.3, connected=False)
    d = fw(g)
    for s in g.vertices:
        r = bfs(g, s)
        for v in g.vertices:
            if d[s][v] >= 10 ** 9: assert v not in r["dist"]
            else: assert r["dist"][v] == d[s][v]


def test_bfs_counters_linear():
    from core.counters import Counters
    c = Counters(); bfs(line_graph(50), 0, counters=c)
    assert c.visited == 50 and c.examined_edges == 98


def test_dfs_cycle_triangle_and_tree():
    assert has_cycle(triangle()) and not has_cycle(line_graph(6))


def test_dfs_parallel_edges_form_cycle():
    g = line_graph(2); g.add_edge(9, 0, 1, 11, 1, 1)
    assert has_cycle(g)


def test_dfs_directed_cycle_semantics():
    g = Graph()
    for i in range(3): g.add_vertex(i, i, 0)
    g.add_edge(1, 0, 1, 5, 1, 1, directed=True); g.add_edge(2, 1, 2, 5, 1, 1, directed=True); g.add_edge(3, 0, 2, 5, 1, 1, directed=True)
    assert not has_cycle(g, respect_direction=True)         # DAG
    g.add_edge(4, 2, 0, 5, 1, 1, directed=True)
    assert has_cycle(g, respect_direction=True)


def test_dfs_times_nested():
    r = dfs(line_graph(5), 0)
    for v in r["order"]: assert r["disc"][v] < r["fin"][v]


def test_dfs_10k_path_no_recursion_error():
    r = dfs(line_graph(10000), 0)
    assert len(r["order"]) == 10000


def test_components():
    g = line_graph(4); g.add_vertex(10, 99, 99); g.add_vertex(11, 99, 100); g.add_edge(50, 10, 11, 5, 1, 1)
    assert connected_components(g) == [[0, 1, 2, 3], [10, 11]]


def test_bridges():
    g = triangle(); g.add_vertex(5, 50, 0); g.add_edge(9, 2, 5, 30, 1, 1)
    assert find_bridges(g) == [9]


def test_dead_end_definition():
    g = Graph()
    for i, (x, y) in enumerate([(0, 0), (10, 0), (10, 10), (0, 10), (20, 0)]):
        g.add_vertex(i, x, y, "Finish" if i == 0 else "Intersection")
    for i, (u, v) in enumerate([(0, 1), (1, 2), (2, 3), (3, 0), (1, 4)], 1): g.add_edge(i, u, v, 20, 1, 1)
    assert dead_ends(g, 0) == [4]                          # pendant vertex 4; loop vertices are not dead ends


def test_dead_end_excludes_mandatory():
    g = line_graph(3); g.vertices[2].type = "Checkpoint"; g.vertices[2].checkpoint_order = 1; g.vertices[0].type = "Finish"
    assert dead_ends(g, 0) == []


def test_enumerate_routes_limit_and_truncation():
    g = Graph()
    for i in range(8): g.add_vertex(i, i, 0)
    k = 0
    for a in range(7):
        for b in range(a + 1, 8):
            k += 1; g.add_edge(k, a, b, 100, 1, 1)
    routes, trunc = enumerate_routes(g, 0, 7, max_routes=5)
    assert len(routes) == 5 and trunc
    assert all(len(set(v)) == len(v) for v, _ in routes)    # simple paths


def test_enumerate_routes_alternative_differs_from_main():
    g = triangle()
    main = [g.edge_between(0, 2).id]
    routes, _ = enumerate_routes(g, 0, 2, main_edges=main)
    assert len(routes) == 1 and routes[0][0] == [0, 1, 2]


def test_reachable_checkpoints():
    g = line_graph(4); g.vertices[2].type = "Checkpoint"; g.vertices[2].checkpoint_order = 1
    assert reachable_checkpoints(g, 0) == [(1, 2)]


def test_observer_called():
    steps = []; bfs(line_graph(4), 0, observer=steps.append)
    assert steps and steps[0]["algo"] == "BFS"
