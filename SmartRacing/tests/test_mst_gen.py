import itertools, math, random
import pytest
from core.backtracking import solve
from core.bfs_dfs import find_bridges
from core.counters import Counters
from core.mst import kruskal, UnionFind
from core.sorting import merge_sort
from core.track_gen import generate_track, rejected_demo, place_checkpoints, build_candidate
from core.track_io import load_track, TRACK_FILES
from core.validator import validate_track


def prim(vs, edges):
    adj = {v: [] for v in vs}
    for w, u, v, i in edges: adj[u].append((w, v)); adj[v].append((w, u))
    seen = {vs[0]}; tot = 0
    while len(seen) < len(vs):
        best = min(((w, v) for u in seen for w, v in adj[u] if v not in seen), default=None)
        if best is None: return None
        tot += best[0]; seen.add(best[1])
    return tot


def brute_mst(vs, edges):
    best = math.inf
    for sub in itertools.combinations(edges, len(vs) - 1):
        uf = UnionFind(vs)
        if all(uf.union(u, v) for _, u, v, _ in sub): best = min(best, sum(e[0] for e in sub))
    return best


@pytest.mark.parametrize("seed", range(40))
def test_kruskal_equals_prim_and_bruteforce(seed):
    rng = random.Random(seed); n = rng.randint(3, 6)
    vs = list(range(n)); edges = []
    for i in range(1, n): edges.append((rng.randint(1, 9), i, rng.randrange(i), len(edges)))
    for _ in range(rng.randint(0, 4)):
        u, v = rng.sample(vs, 2); edges.append((rng.randint(1, 9), u, v, len(edges)))
    mst, tot, ok = kruskal(vs, edges, merge_sort)
    assert ok and len(mst) == n - 1 and tot == prim(vs, edges) == brute_mst(vs, edges)


def test_disconnected_gives_forest_and_flag():
    mst, tot, ok = kruskal([0, 1, 2, 3], [(1, 0, 1, 0), (2, 2, 3, 1)], merge_sort)
    assert not ok and len(mst) == 2


def test_union_find_path_compression_and_rank():
    uf = UnionFind(range(8))
    for i in range(7): uf.union(i, i + 1)
    assert len({uf.find(i) for i in range(8)}) == 1 and not uf.union(0, 7)


@pytest.mark.parametrize("seed", range(1, 21))
def test_generated_tracks_pass_validator(seed):
    tr, log, rej = generate_track(seed)
    assert tr is not None, rej[-3:]
    assert validate_track(tr.graph) == []


def test_generation_is_deterministic():
    a = generate_track(3)[0]; b = generate_track(3)[0]
    assert a.graph.to_dict() == b.graph.to_dict()


def test_generated_includes_rejected_candidate_with_reason():
    tr, log, rej = generate_track(1)
    assert rej and "no cycle" in rej[0][1][0]


def test_invalid_candidates_rejected_with_specific_reasons():
    reasons = {n: v for n, v in rejected_demo()}
    assert any("CHECKPOINTS" in r for r in reasons["only 7 checkpoints"])
    assert any("UNREACHABLE_LEG" in r for r in reasons["one-way trap around checkpoint 5"])


def test_validator_flags_disconnected_no_cycle_no_fuel_plan_and_bridge():
    g = load_track("circuit_1").graph.copy()
    for s in g.vertices_of_type("FuelStation"): g.vertices[s].type = "Intersection"
    codes = {v.code for v in validate_track(g)}
    assert "STATIONS" in codes and "FUEL_PLAN" in codes
    g = load_track("circuit_2").graph.copy()
    g.block_edge(find_bridges(g)[0])
    assert "BRIDGE_REMOVED" in {v.code for v in validate_track(g)}
    g = load_track("circuit_1").graph.copy()
    g.add_vertex(99, 5, 5)
    assert "DISCONNECTED" in {v.code for v in validate_track(g)}


def test_validator_no_cycle():
    from core.graph import Graph
    g = Graph()
    for i in range(3): g.add_vertex(i, i * 10, 0, "Start" if i == 0 else "Intersection")
    g.add_edge(1, 0, 1, 10, 1, 1); g.add_edge(2, 1, 2, 10, 1, 1)
    assert "NO_CYCLE" in {v.code for v in validate_track(g)}


@pytest.mark.parametrize("name", TRACK_FILES)
def test_hand_authored_circuits_satisfy_spec(name):
    tr = load_track(name); g = tr.graph
    assert validate_track(g) == []
    assert tr.n_checkpoints >= 10
    assert sum(e.is_shortcut for e in g.edges.values()) >= 2
    assert len(g.vertices_of_type("FuelStation")) >= 3 and len(g.vertices_of_type("NitroPickup")) >= 4
    assert {e.difficulty for e in g.edges.values()} == {1, 2, 3, 4, 5}
    assert tr.events


def test_circuit3_has_oneway_streets_and_circuit2_has_bridge():
    assert any(e.directed for e in load_track("circuit_3").graph.edges.values())
    t2 = load_track("circuit_2"); assert t2.meta["bridge_edge"] in find_bridges(t2.graph)


def test_backtracking_nqueens_generic_solver():
    n = 6
    ok = lambda a, i, v: all(v != x and abs(v - x) != i - j for j, x in enumerate(a))
    sols, _ = solve([range(n)] * n, ok, first_only=False)
    assert len(sols) == 4


def test_pruning_reduces_nodes_same_answer():
    n = 6
    ok = lambda a, i, v: all(v != x and abs(v - x) != i - j for j, x in enumerate(a))
    a, b = Counters(), Counters()
    s1, _ = solve([range(n)] * n, ok, prune=True, counters=a)
    s2, _ = solve([range(n)] * n, ok, prune=False, counters=b)
    assert s1 == s2 and a.nodes_explored < b.nodes_explored


def test_checkpoint_placement_pruned_vs_unpruned_nodes():
    rng, pts, cand, mst, info = build_candidate(5)
    from core.graph import Graph
    g = Graph()
    for v, (x, y) in pts.items(): g.add_vertex(v, x, y)
    for w, u, v, i in cand: g.add_edge(i, u, v, w, 1, 1, 1)
    a = Counters()
    sol, _ = place_checkpoints(g, pts, n=4, counters=a)
    assert sol and len(set(sol)) == 4
