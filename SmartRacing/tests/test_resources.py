import random
import pytest
from core import rules
from core.knapsack import knapsack_dp, knapsack_value_only, knapsack_greedy, knapsack_exhaustive, knapsack_2d
from core.refuel_dp import refuel_plan, refuel_bruteforce
from core.planner import plan_resources, validate_plan
from core.track_io import load_track, TRACK_FILES

ABC = [("A", 6, 30), ("B", 5, 24), ("C", 5, 24)]


def test_brief_example_greedy_30_dp_48():
    assert knapsack_greedy(ABC, 10)[0] == 30
    v, sel, _ = knapsack_dp(ABC, 10)
    assert v == 48 and sel == ["B", "C"]


@pytest.mark.parametrize("items,B", [
    ([(1, 10, 60), (2, 6, 36), (3, 6, 36)], 12),             # ratio 6 each; greedy takes #1 (10) -> 60 < 72
    ([(1, 3, 12), (2, 2, 7), (3, 2, 7), (4, 2, 7)], 6),      # greedy 12+7=19 < 21
])
def test_team_cases_greedy_strictly_worse(items, B):
    g, d = knapsack_greedy(items, B)[0], knapsack_dp(items, B)[0]
    assert g < d == knapsack_exhaustive(items, B)[0]


@pytest.mark.parametrize("seed", range(120))
def test_dp_equals_exhaustive_random(seed):
    rng = random.Random(seed)
    m = rng.randint(0, 12)
    items = [(i, rng.randint(0, 9), rng.randint(0, 30)) for i in range(m)]
    B = rng.randint(0, 25)
    v, sel, _ = knapsack_dp(items, B)
    assert v == knapsack_exhaustive(items, B)[0] == knapsack_value_only(items, B)
    assert sum(items[i][1] for i in sel) <= B and sum(items[i][2] for i in sel) == v
    gv, gs = knapsack_greedy(items, B)
    assert gv <= v and sum(items[i][1] for i in gs) <= B


def test_knapsack_edge_cases():
    assert knapsack_dp([], 10)[0] == 0
    assert knapsack_dp(ABC, 0)[0] == 0
    assert knapsack_dp([("x", 50, 99)], 10)[0] == 0           # cost > B
    assert knapsack_dp([("z", 0, 7), ("w", 0, 0)], 0)[0] == 7  # zero-cost items
    assert knapsack_greedy([("z", 0, 7), ("w", 0, 0)], 0) == (7, ["z"])


def test_knapsack_dp_states_formula():
    from core.counters import Counters
    c = Counters(); knapsack_dp(ABC, 10, c); assert c.dp_states == 3 * 11


def test_knapsack_duplicates_deterministic():
    items = [(1, 5, 24), (2, 5, 24)]
    assert knapsack_dp(items, 5)[1] == knapsack_dp(items, 5)[1]
    assert knapsack_greedy(items, 5)[1] == [1]                 # tie -> lower id


@pytest.mark.parametrize("seed", range(20))
def test_two_constraint_knapsack_matches_bruteforce(seed):
    rng = random.Random(seed)
    items = [(i, rng.randint(0, 6), rng.randint(0, 2), rng.randint(0, 20)) for i in range(8)]
    B1, B2 = 10, 3
    best = 0
    for mask in range(1 << 8):
        c1 = sum(items[i][1] for i in range(8) if mask >> i & 1); c2 = sum(items[i][2] for i in range(8) if mask >> i & 1)
        if c1 <= B1 and c2 <= B2: best = max(best, sum(items[i][3] for i in range(8) if mask >> i & 1))
    assert knapsack_2d(items, B1, B2)[0] == best


@pytest.mark.parametrize("seed", range(100))
def test_refuel_dp_equals_bruteforce(seed):
    rng = random.Random(seed)
    m = rng.randint(1, 4)
    segs = [rng.randint(0, 8) for _ in range(m)]
    stations = [rng.random() < 0.7 for _ in range(m)]
    cap, mb, f0 = 10, 4, rng.randint(0, 10)
    r = refuel_plan(segs, stations, f0, capacity=cap, max_buy=mb, stop_time=3.0)
    bf = refuel_bruteforce(segs, stations, f0, cap, mb, 3.0)
    assert (r["stop_time"] == bf) or (not r["feasible"] and bf == float("inf"))


def test_refuel_insufficient_fuel_infeasible():
    assert not refuel_plan([60, 60], [True, False], 10)["feasible"]


def test_refuel_full_tank_needs_no_stop():
    r = refuel_plan([30, 30], [True, True], 100)
    assert r["feasible"] and r["stop_time"] == 0 and r["buys"] == {}


def test_refuel_unavailable_station_blocks_plan():
    assert not refuel_plan([80, 80], [False, False], 100)["feasible"]
    assert refuel_plan([80, 80], [False, True], 100)["feasible"] is False   # needs 80 then 80 w/ buy 40 only after 20 left


def test_refuel_capacity_limit_and_max_buy():
    r = refuel_plan([60, 60, 10], [False, True, True], 100)
    assert r["feasible"] and all(a <= 40 for a in r["buys"].values())


def test_refuel_scale_10_tenths():
    r1 = refuel_plan([60.5, 50], [False, True], 100, scale=1)
    r10 = refuel_plan([60.5, 50], [False, True], 100, scale=10)
    assert r1["feasible"] and r10["feasible"] and r10["states"] > r1["states"]


def test_refuel_no_purchase_at_destination():
    assert not refuel_plan([120], [True], 100)["feasible"]


@pytest.mark.parametrize("name", TRACK_FILES)
def test_plan_valid_in_engine_no_dnf_and_matches_prediction(name):
    tr = load_track(name)
    p = plan_resources(tr.graph)
    v = validate_plan(tr, p["final_route"], p["buys_by_index"], p["refuel"]["stop_time"])
    assert v["ok"] and v["fuel_match"] and v["stop_match"]
    assert len(p["recommended"][1]) <= p["capacity"]          # nitro capacity never exceeded


def test_validate_plan_catches_infeasible_plan():
    tr = load_track("circuit_1")
    p = plan_resources(tr.graph)
    v = validate_plan(tr, p["final_route"], {}, 0.0)           # no refuel at all -> DNF
    assert not v["ok"]
