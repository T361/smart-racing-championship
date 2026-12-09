import copy, json, random
import pytest
from core import rules
from core.race_engine import RaceEngine
from core.racers import make_racers, HumanController
from core.scoring import ChampionshipEntry, compare, rank_race, update_championship, RaceResult
from core.sorting import merge_sort, quick_sort, heap_sort, top_k_heap
from core.track_io import load_track, TRACK_FILES


def run(name, events=True, laps=2, **kw):
    tr = load_track(name)
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), laps=laps, use_track_events=events, **kw)
    return eng.run()


@pytest.mark.parametrize("name", TRACK_FILES)
@pytest.mark.parametrize("events", [False, True])
def test_complete_two_lap_race_all_finish(name, events):
    e = run(name, events)
    assert all(r.status == "Finished" for r in e.racers), [(r.name, r.dnf_reason) for r in e.racers]
    assert all(len(r.lap_times) == 2 for r in e.racers)


@pytest.mark.parametrize("name", TRACK_FILES)
def test_three_laps_configurable(name):
    e = run(name, False, laps=3)
    assert all(len(r.lap_times) == 3 for r in e.racers)


@pytest.mark.parametrize("name", TRACK_FILES)
def test_checkpoints_visited_in_order_each_lap(name):
    e = run(name, True)
    for r in e.racers:
        cps = [m for t, k, rid, m in e.log if k == "checkpoint" and rid == r.id]
        n = e.n_cp
        assert cps == [f"cp{(i % n) + 1}" for i in range(2 * n)]


@pytest.mark.parametrize("name", TRACK_FILES)
def test_determinism_two_runs_identical_logs(name):
    a, b = run(name), run(name)
    assert a.log == b.log and a.events.log == b.events.log
    assert [r.total_time for r in a.racers] == [r.total_time for r in b.racers]


@pytest.mark.parametrize("name", TRACK_FILES)
def test_tick_mode_equals_event_mode(name):
    tr = load_track(name)
    a = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex())).run()
    b = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()))
    t = 0.0
    while not b.done() and t < b.time_limit:
        t += 0.05; b.advance_to(t)
    assert a.log == b.log and [r.total_time for r in a.racers] == [r.total_time for r in b.racers]


def test_baseline_no_events_each_bot_deterministic_and_distinct():
    e = run("circuit_1", False)
    assert len({r.total_time for r in e.racers}) >= 3


def test_road_closure_midrace_reroutes_without_restart():
    tr = load_track("circuit_1")
    ev = [{"time": 12, "type": "block", "target": tr.graph.edge_between(8, 9).id}]
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), events=ev).run()
    assert any(k == "reroute" for _, k, _, _ in eng.log)
    assert all(r.status == "Finished" for r in eng.racers)
    assert [m for _, k, rid, m in eng.log if k == "checkpoint" and rid == 3][0] == "cp1"   # no restart


def test_bridge_closure_wait_then_recover_counts_waiting_time():
    tr = load_track("circuit_2"); br = tr.meta["bridge_edge"]
    base = run("circuit_2", False)
    ev = [{"time": 5, "type": "block", "target": br}, {"time": 5, "type": "clear_block", "target": br}]
    # close for a long window right when racers reach the bridge
    t_cross = next(t for t, k, rid, m in base.log if k == "checkpoint" and rid == 1 and m == "cp4")
    ev = [{"time": t_cross - 1, "type": "block", "target": br, "duration": 25}]
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), events=ev).run()
    assert any(k == "wait" for _, k, _, _ in eng.log)
    assert all(r.status == "Finished" for r in eng.racers)
    assert eng.racers[1].total_time > base.racers[1].total_time + 10      # waiting counted


def test_permanent_disconnection_is_dnf_not_silent_freeze():
    tr = load_track("circuit_2"); br = tr.meta["bridge_edge"]
    ev = [{"time": 20, "type": "block", "target": br}]
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), events=ev).run()
    assert all(r.status == "DNF" for r in eng.racers) and "disconnected" in eng.racers[0].dnf_reason
    assert any("DNF" in b[1] for b in eng.banners)


def test_fuel_starvation_dnf():
    tr = load_track("circuit_1")
    ev = [{"time": 0.5, "type": "station_off", "target": s, "duration": 1e6} for s in tr.graph.vertices_of_type("FuelStation")]
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), events=ev).run()
    assert all(r.status == "DNF" for r in eng.racers) and "fuel" in eng.racers[0].dnf_reason


def test_time_limit_ranking_and_zero_points():
    tr = load_track("circuit_1")
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), time_limit=70).run()
    res = eng.results()
    unf = [r for r in res if r.status == "Unfinished"]
    assert unf and all(r.points_awarded == 0 for r in unf)
    laps = [(r.laps, r.checkpoints) for r in unf]
    assert laps == sorted(laps, reverse=True)


def test_fuel_nitro_bounds_and_replan_once_per_tick():
    e = run("circuit_3", True)
    for r in e.racers:
        ts = r.state.get("replan_log", [])
        assert len(ts) == len(set(ts)), "more than one recalculation in one tick"
        assert 0 <= r.fuel <= rules.MAX_FUEL and 0 <= r.nitro_charges <= rules.MAX_NITRO


def test_nitro_uses_charge_and_double_fuel_portion():
    tr = load_track("circuit_1")
    eng = RaceEngine(tr, make_racers(tr, tr.graph.start_vertex()), use_track_events=False)
    e = eng.graph.edges[1]
    dur, fuel = eng._traverse(e, 0.0, 4.0)       # boost active for the first 4 s
    d0, f0 = eng._traverse(e, 0.0, -1.0)
    assert dur < d0 and f0 < fuel <= 2 * f0 + 1e-9


def test_pickup_capacity_cannot_be_exceeded():
    e = run("circuit_2", False)
    assert all(r.nitro_charges <= rules.MAX_NITRO for r in e.racers)


def test_human_scripted_manual_input_sequence():
    tr = load_track("circuit_1")
    racers = make_racers(tr, tr.graph.start_vertex(), human_manual=True)
    eng = RaceEngine(tr, racers, use_track_events=False)
    human = racers[0]
    steps = 0
    while not human.status == "Finished" and steps < 4000 and not eng.done():
        eng.advance_to(eng.time + 0.5)
        if human.state.get("await_station"):
            eng.human_refuel(human, 40)
        elif human.state.get("await_input"):
            from core.shortest_path import plan_route
            from core.costs import CostModel
            g = eng.graph
            p = plan_route(g, CostModel(g, "Balanced", eng.norm), human.current_vertex, human.cp_done, eng.n_cp, g.finish_vertex())
            assert eng.human_choose(human, p.vertices[1])
        steps += 1
    assert human.status == "Finished" and len(human.lap_times) == 2


def test_human_wrong_choice_rejected_and_checkpoint_order_enforced():
    tr = load_track("circuit_1")
    racers = make_racers(tr, tr.graph.start_vertex(), human_manual=True)
    eng = RaceEngine(tr, racers, use_track_events=False); eng.advance_to(0.1)
    assert not eng.human_choose(racers[0], 15)           # not a neighbour
    assert racers[0].next_checkpoint == 1


def test_ranking_points_table_and_bonus():
    rows = [{"id": i, "status": "Finished", "time": 100 + i, "laps": 2, "cps": 20, "lap_times": [50 + i, 51]} for i in range(4)]
    res = rank_race(rows, 1)
    assert [r.points_awarded for r in res] == [26, 18, 15, 12]          # +1 fastest lap to racer 0
    assert rules.POINTS == (25, 18, 15, 12, 10, 8, 6, 4, 2, 1)


def test_finish_tie_broken_by_lower_id():
    rows = [{"id": i, "status": "Finished", "time": 100.0, "laps": 2, "cps": 20, "lap_times": [50.0]} for i in (3, 1, 2)]
    assert [r.racer_id for r in rank_race(rows, 1)] == [1, 2, 3]


def test_dnf_and_unfinished_score_zero():
    rows = [{"id": 0, "status": "DNF", "time": 5, "laps": 0, "cps": 2, "lap_times": []},
            {"id": 1, "status": "Finished", "time": 90, "laps": 2, "cps": 20, "lap_times": [45, 45]}]
    res = rank_race(rows, 1)
    assert res[0].racer_id == 1 and res[1].points_awarded == 0


def test_full_three_race_championship_standings_all_sorts_agree():
    entries = {}
    for i, name in enumerate(TRACK_FILES, 1):
        e = run(name, True)
        update_championship(entries, e.results())
    lst = list(entries.values())
    a = [x.racer_id for x in merge_sort(lst, compare)]
    assert a == [x.racer_id for x in quick_sort(lst, compare)] == [x.racer_id for x in heap_sort(lst, compare)]
    assert [x.racer_id for x in top_k_heap(lst, 2, compare)] == a[:2]
    assert sum(x.total_points for x in lst) >= 3 * 55


def test_watchdog_exists():
    assert rules.MAX_SIM_STEPS > 0


@pytest.mark.parametrize("seed", range(500))
def test_fuzz_random_event_scripts_hold_invariants(seed):
    rng = random.Random(seed)
    name = TRACK_FILES[seed % 3]
    tr = load_track(name); g = tr.graph
    types = ["block", "clear_block", "shortcut_close", "shortcut_open", "oil", "speed", "station_off", "station_on", "nitro_spawn", "bogus"]
    ev = []
    for _ in range(rng.randint(3, 14)):
        t = rng.choice(["block", "oil", "speed", "shortcut_close", "clear_block", "shortcut_open", "station_off", "station_on", "nitro_spawn", "bogus"])
        tgt = rng.choice(list(g.edges)) if t in ("block", "clear_block", "oil", "speed", "shortcut_close", "shortcut_open") else rng.choice(list(g.vertices))
        if rng.random() < 0.05: tgt = 9999
        ev.append({"time": rng.uniform(0, 150), "type": t, "target": tgt, **({"duration": rng.uniform(2, 40)} if rng.random() < 0.5 else {})})
    eng = RaceEngine(tr, make_racers(tr, g.start_vertex()), events=ev)
    last, prev_cp = 0.0, {r.id: (1, 1) for r in eng.racers}
    while not eng.done() and eng.time < eng.time_limit:
        eng.advance_to(eng.time + 7.0)
        assert eng.time >= last; last = eng.time
        for r in eng.racers:
            assert -1e-9 <= r.fuel <= rules.MAX_FUEL + 1e-9 and 0 <= r.nitro_charges <= rules.MAX_NITRO
            cur = (r.lap, r.next_checkpoint)
            assert cur >= prev_cp[r.id]; prev_cp[r.id] = cur
        if eng.steps > 200000: break
    assert not eng.watchdog
