import random
import pytest
from core import rules
from core.events import EventQueue, PRIORITY
from core.graph import Graph
from .helpers import line_graph


def setup():
    g = line_graph(5)
    g.vertices[2].type = "FuelStation"; g.vertices[3].type = "NitroPickup"; g.vertices[3].active = False
    g.edges[2].is_shortcut = True
    return g, EventQueue(g)


def test_priority_table_exact():
    assert [PRIORITY[t] for t in ("block", "shortcut_close", "oil", "speed", "station_off", "nitro_spawn")] == [1, 2, 3, 4, 5, 6]


def test_simultaneous_events_fire_in_priority_order():
    g, q = setup()
    q.schedule("oil", 10, 1); q.schedule("block", 10, 3); q.schedule("speed", 10, 4)
    assert [e.type for e in q.pop_due(10)] == ["block", "oil", "speed"]


def test_equal_priority_uses_insertion_sequence():
    g, q = setup()
    a = q.schedule("oil", 5, 1); b = q.schedule("oil", 5, 3); c = q.schedule("oil", 5, 4)
    assert [e.id for e in q.pop_due(5)] == [a.id, b.id, c.id]


def test_lazy_cancel_before_pop_and_not_after():
    g, q = setup()
    a = q.schedule("oil", 5, 1); b = q.schedule("oil", 6, 1)
    assert q.cancel(a.id)
    assert len(q) == 2                                   # lazy: still stored (memory trade-off)
    assert [e.id for e in q.pop_due(10)] == [b.id]
    assert len(q) == 0
    assert not q.cancel(a.id)


def test_cancel_after_pop_has_no_effect():
    g, q = setup()
    a = q.schedule("block", 1, 1)
    q.apply(q.pop_due(1)[0], 1)
    q.cancel(a.id)
    assert g.edges[1].eff_blocked


def test_missing_target_rejected_not_crash():
    g, q = setup()
    assert q.schedule("block", 1, 999) is None
    assert q.schedule("shortcut_close", 1, 1) is None            # not a shortcut
    assert q.schedule("station_off", 1, 0) is None               # not a station
    assert q.schedule("nitro_spawn", 1, 2) is None
    assert q.schedule("meteor", 1, 1) is None
    assert len(q.rejected) == 5


def test_invalid_in_current_state_rejected():
    g, q = setup()
    ev = q.schedule("clear_block", 1, 1)
    assert q.apply(ev, 1) is None and q.rejected


def test_oil_expiry_scheduled_and_restores_state():
    g, q = setup()
    q.schedule("oil", 3, 1)
    for t in (3, 23):
        for ev in q.pop_due(t): q.apply(ev, t)
        if t == 3: assert g.edges[1].eff_oil == rules.OIL_LEVELS
    assert g.edges[1].eff_oil == 0


def test_overlapping_oil_spills_different_expiry():
    g, q = setup()
    q.schedule("oil", 0, 1, duration=10, magnitude=1.0); q.schedule("oil", 5, 1, duration=20, magnitude=2.0)
    log = []
    while True:
        t = q.peek_time()
        if t is None: break
        for ev in q.pop_due(t): q.apply(ev, t)
        log.append((t, g.edges[1].eff_oil))
    assert (5, 2.0) in log and (10, 2.0) in log and log[-1] == (25, 0.0)


def test_restriction_overlapping_blockage():
    g, q = setup()
    q.schedule("speed", 0, 1, duration=10); q.schedule("block", 5, 1, duration=20)
    for t in (0, 5, 10, 25):
        for ev in q.pop_due(t): q.apply(ev, t)
        if t == 10: assert g.edges[1].eff_blocked and g.edges[1].eff_cap == 1.0     # speed lifted, block stays
    assert not g.edges[1].eff_blocked


def test_shortcut_close_open_and_blockage_independent():
    g, q = setup()
    g.add_effect(2, "block")
    q.schedule("shortcut_close", 1, 2); q.schedule("shortcut_open", 2, 2)
    for t in (1, 2):
        for ev in q.pop_due(t): q.apply(ev, t)
    assert g.edges[2].eff_blocked                       # blockage survives the shortcut re-open


def test_station_toggle_and_nitro_bonus_cancel():
    g, q = setup()
    q.schedule("station_off", 1, 2, duration=10); q.schedule("nitro_spawn", 1, 3)
    for ev in q.pop_due(1): q.apply(ev, 1)
    assert not g.vertices[2].active and g.vertices[3].active
    assert q.collect_nitro_bonus(3) and not g.vertices[3].active
    n0 = q.rejected.copy()
    for t in (11, 26):
        for ev in q.pop_due(t): q.apply(ev, t)
    assert g.vertices[2].active and q.rejected == n0     # cancelled expiry silently skipped


@pytest.mark.parametrize("seed", range(3))
def test_pop_order_equals_sorted_oracle_10k(seed):
    g, q = setup()
    rng = random.Random(seed); keys = []
    types = ["block", "oil", "speed", "clear_block"]
    for _ in range(10000):
        t = rng.choice([1, 2, 3, 4, 5, rng.randint(0, 50)])
        ev = q.schedule(rng.choice(types), t, rng.randint(1, 4))
        keys.append(ev.key())
    out = []
    while len(q):
        ev = q.heap.pop()[1]; out.append(ev.key())
    assert out == sorted(keys)


def test_heap_property_after_random_ops():
    g, q = setup(); rng = random.Random(1)
    for i in range(300):
        q.schedule("oil", rng.randint(0, 90), rng.randint(1, 4))
        if rng.random() < 0.3: q.cancel(rng.randint(1, i + 1))
        assert q.heap.is_valid()


def test_load_script_counts_valid():
    g, q = setup()
    assert q.load_script([{"time": 1, "type": "oil", "target": 1}, {"time": 2, "type": "oil", "target": 77}]) == 1


def test_overlapping_blockages_expire_independently():
    """Regression (critique round 1): a timed blockage expiring must not erase another active blockage."""
    g, q = setup()
    q.schedule("block", 0, 1, duration=20); q.schedule("block", 5, 1)          # timed + permanent
    for t in (0, 5):
        for ev in q.pop_due(t): q.apply(ev, t)
    for ev in q.pop_due(20): q.apply(ev, 20)                                   # timed one expires
    assert g.edges[1].eff_blocked                                              # permanent one remains
    q.schedule("clear_block", 21, 1)
    for ev in q.pop_due(21): q.apply(ev, 21)
    assert not g.edges[1].eff_blocked


def test_clear_block_leaves_timed_blockage_to_expire_itself():
    g, q = setup()
    q.schedule("block", 0, 1, duration=30); q.schedule("block", 1, 1); q.schedule("clear_block", 2, 1)
    for t in (0, 1, 2):
        for ev in q.pop_due(t): q.apply(ev, t)
    assert g.edges[1].eff_blocked and len(g.effects_on(1, "block")) == 1
    for ev in q.pop_due(30): q.apply(ev, 30)
    assert not g.edges[1].eff_blocked
