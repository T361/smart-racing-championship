import pytest
from core.graph import Graph
from core import rules
from .helpers import line_graph


def test_single_vertex():
    g = Graph(); g.add_vertex(0, 0, 0)
    assert list(g.neighbors(0)) == [] and g.version >= 1


def test_duplicate_vertex_rejected():
    g = Graph(); g.add_vertex(0, 0, 0)
    with pytest.raises(ValueError):
        g.add_vertex(0, 1, 1)


@pytest.mark.parametrize("bad", [dict(distance=-1), dict(base_time=-1), dict(fuel_cost=-1), dict(difficulty=0), dict(difficulty=6)])
def test_invalid_edge_fields(bad):
    g = line_graph(2)
    kw = dict(distance=10, base_time=1, fuel_cost=1, difficulty=1); kw.update(bad)
    with pytest.raises(ValueError):
        g.add_edge(99, 0, 1, **kw)


def test_self_loop_rejected():
    g = line_graph(2)
    with pytest.raises(ValueError):
        g.add_edge(9, 0, 0, 1, 1, 1)


def test_missing_endpoint_rejected():
    g = line_graph(2)
    with pytest.raises(ValueError):
        g.add_edge(9, 0, 7, 1, 1, 1)


def test_distance_autocorrected_to_euclid_and_logged():
    g = line_graph(2)
    e = g.add_edge(9, 0, 1, 1.0, 1, 1)         # 1 < euclid 10
    assert e.distance == pytest.approx(10.0) and g.corrections


def test_distance_strict_mode():
    g = line_graph(2)
    with pytest.raises(ValueError):
        g.add_edge(9, 0, 1, 1.0, 1, 1, strict=True)


def test_parallel_edges_allowed():
    g = line_graph(2)
    g.add_edge(9, 0, 1, 12, 1, 1)
    assert len(list(g.neighbors(0))) == 2


def test_directed_edge_one_way():
    g = Graph(); g.add_vertex(0, 0, 0); g.add_vertex(1, 10, 0)
    g.add_edge(1, 0, 1, 10, 1, 1, directed=True)
    assert [v for _, v in g.neighbors(0)] == [1] and list(g.neighbors(1)) == []


def test_undirected_both_ways():
    g = line_graph(2)
    assert [v for _, v in g.neighbors(1)] == [0]


def test_block_unblock_without_rebuild_and_version():
    g = line_graph(3)
    v0 = g.version
    g.block_edge(1)
    assert g.version == v0 + 1 and [v for _, v in g.neighbors(0)] == []
    g.unblock_edge(1)
    assert g.version == v0 + 2 and [v for _, v in g.neighbors(0)] == [1]


def test_restricted_edge_remains_traversable_but_slower():
    g = line_graph(2)
    t0 = g.eff_time(g.edges[1])
    g.set_restricted(1, 0.5)
    assert [v for _, v in g.neighbors(0)] == [1] and g.eff_time(g.edges[1]) == pytest.approx(t0 / 0.5)


def test_vertex_activation_bumps_version():
    g = line_graph(2); v = g.version
    g.set_vertex_active(0, False)
    assert not g.vertices[0].active and g.version == v + 1


def test_overlapping_oil_uses_max_and_expiry_keeps_other():
    g = line_graph(2)
    a = g.add_effect(1, "oil", 1.0, 10); b = g.add_effect(1, "oil", 2.0, 20)
    assert g.edges[1].eff_oil == 2.0
    g.remove_effect(b)
    assert g.edges[1].eff_oil == 1.0          # first spill still active
    g.remove_effect(a)
    assert g.edges[1].eff_oil == 0.0


def test_strictest_speed_cap_and_blockage_overlap():
    g = line_graph(2)
    s1 = g.add_effect(1, "speed", 0.8); s2 = g.add_effect(1, "speed", 0.5)
    assert g.edges[1].eff_cap == 0.5
    blk = g.add_effect(1, "block")
    assert g.edges[1].eff_blocked
    g.remove_effect(s2)
    assert g.edges[1].eff_cap == 0.8 and g.edges[1].eff_blocked
    g.remove_effect(blk)
    assert not g.edges[1].eff_blocked and g.edges[1].eff_cap == 0.8


def test_base_block_not_erased_by_effect_expiry():
    g = line_graph(2); g.block_edge(1)
    x = g.add_effect(1, "block"); g.remove_effect(x)
    assert g.edges[1].eff_blocked


def test_roundtrip_dict():
    g = line_graph(4)
    g2 = Graph.from_dict(g.to_dict())
    assert len(g2.edges) == 3 and g2.edges[2].distance == 10.0


def test_effect_on_missing_edge():
    with pytest.raises(KeyError):
        line_graph(2).add_effect(99, "oil")
