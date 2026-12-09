import random
from functools import cmp_to_key
import pytest
from core.heap import BinaryHeap
from core.counters import Counters
from core.sorting import merge_sort, quick_sort, heap_sort, top_k_heap, top_k_extract
from core.scoring import ChampionshipEntry, compare


def entries(n, seed, distinct=None):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        p = rng.randint(0, distinct if distinct else 50)
        out.append(ChampionshipEntry(i, p, rng.randint(0, 2), rng.randint(3, 12),
                                     float(rng.randint(40, 60))))
    return out


@pytest.mark.parametrize("seed", range(5))
def test_heap_invariant_random_ops(seed):
    rng = random.Random(seed); h = BinaryHeap(); ref = []
    for _ in range(500):
        if ref and rng.random() < 0.4:
            k, _ = h.pop(); assert k == min(ref); ref.remove(k)
        else:
            k = rng.randint(0, 100); h.push(k, k); ref.append(k)
        assert h.is_valid()


def test_heapify_o_n_valid():
    h = BinaryHeap(); h.heapify([(x, x) for x in random.Random(1).sample(range(1000), 300)])
    assert h.is_valid()
    out = [h.pop()[0] for _ in range(300)]
    assert out == sorted(out)


def test_heap_counters():
    c = Counters(); h = BinaryHeap(counters=c)
    for x in (3, 1, 2): h.push(x, x)
    h.pop()
    assert c.heap_push == 3 and c.heap_pop == 1 and c.comparisons > 0


@pytest.mark.parametrize("n", [0, 1, 2, 7, 50, 300])
@pytest.mark.parametrize("kind", ["random", "sorted", "reverse", "dups", "equal"])
def test_sorts_agree_with_oracle(n, kind):
    es = entries(n, 7, distinct=3 if kind == "dups" else None)
    if kind == "equal":
        es = [ChampionshipEntry(0, 5, 1, 4, 50.0) for _ in range(n)]
        for i, e in enumerate(es): e.racer_id = i
    if kind == "sorted": es = sorted(es, key=cmp_to_key(compare))
    if kind == "reverse": es = sorted(es, key=cmp_to_key(compare), reverse=True)
    oracle = sorted(es, key=cmp_to_key(compare))
    for fn in (merge_sort, quick_sort, heap_sort):
        assert [e.racer_id for e in fn(es, compare)] == [e.racer_id for e in oracle], fn.__name__


def test_comparator_is_total_order_on_ids():
    a = ChampionshipEntry(1, 10, 1, 5, 50.0); b = ChampionshipEntry(2, 10, 1, 5, 50.0)
    assert compare(a, b) == -1 and compare(b, a) == 1 and compare(a, a) == 0


@pytest.mark.parametrize("field,better,worse", [("total_points", 20, 10), ("wins", 2, 1)])
def test_tie_break_higher_is_better(field, better, worse):
    a, b = ChampionshipEntry(5, 10, 1, 5, 50.0), ChampionshipEntry(1, 10, 1, 5, 50.0)
    setattr(a, field, better); setattr(b, field, worse)
    assert compare(a, b) == -1


def test_tie_break_sum_positions_and_fastest_lap():
    a, b = ChampionshipEntry(5, 10, 1, 4, 50.0), ChampionshipEntry(1, 10, 1, 6, 40.0)
    assert compare(a, b) == -1                    # lower sum of positions wins before lap time
    a.sum_of_finish_positions = b.sum_of_finish_positions
    assert compare(b, a) == -1                    # then lower best fastest lap


def test_stability_of_merge_sort():
    items = [(1, 'a'), (0, 'b'), (1, 'c'), (0, 'd')]
    out = merge_sort(items, lambda x, y: (x[0] > y[0]) - (x[0] < y[0]))
    assert [x[1] for x in out] == ['b', 'd', 'a', 'c']


def test_quicksort_adversarial_and_no_deep_recursion():
    n = 20000
    out = quick_sort(list(range(n)), lambda a, b: (a > b) - (a < b))
    assert out == list(range(n))
    out = quick_sort([5] * 3000 + [1] * 3000, lambda a, b: (a > b) - (a < b))
    assert out == [1] * 3000 + [5] * 3000


def test_quicksort_organ_pipe_counts():
    c = Counters(); n = 2000
    arr = list(range(n // 2)) + list(range(n // 2, 0, -1))
    quick_sort(arr, lambda a, b: (a > b) - (a < b), c)
    assert c.comparisons < n * n // 8                  # ninther avoids the n^2 blow-up here


@pytest.mark.parametrize("seed", range(6))
def test_topk_equals_prefix_for_all_k(seed):
    es = entries(40, seed, distinct=4)
    full = [e.racer_id for e in sorted(es, key=cmp_to_key(compare))]
    for k in range(0, 43):
        assert [e.racer_id for e in top_k_heap(es, k, compare)] == full[:k]
        assert [e.racer_id for e in top_k_extract(es, k, compare)] == full[:k]


def test_topk_comparisons_fewer_than_sort_for_small_k():
    es = entries(5000, 3); a, b = Counters(), Counters()
    top_k_heap(es, 5, compare, a); merge_sort(es, compare, b)
    assert a.comparisons < b.comparisons


def test_final_racer_id_tiebreak_case():
    es = [ChampionshipEntry(i, 10, 1, 5, 50.0) for i in (3, 1, 2)]
    assert [e.racer_id for e in merge_sort(es, compare)] == [1, 2, 3]


@pytest.mark.parametrize("trial", range(30))
def test_randomized_sorts_1000_trials_condensed(trial):
    es = entries(33 + trial, trial, distinct=6)
    o = [e.racer_id for e in sorted(es, key=cmp_to_key(compare))]
    assert [e.racer_id for e in merge_sort(es, compare)] == o
    assert [e.racer_id for e in quick_sort(es, compare)] == o
    assert [e.racer_id for e in heap_sort(es, compare)] == o


def test_naive_first_pivot_quicksort_is_quadratic_on_sorted_input_but_ours_is_not():
    from experiments.exp5_sorting import naive_quick_sort
    n = 800
    es = [ChampionshipEntry(i, n - i, 0, 5, 50.0) for i in range(n)]            # already in championship order
    c1, c2 = Counters(), Counters()
    naive_quick_sort(es, compare, c1)
    quick_sort(es, compare, c2)
    assert c1.comparisons >= n * (n - 1) // 2 - n and c2.comparisons < 25 * n


def test_wall_time_counter_populated_for_algorithms():
    from core.bfs_dfs import bfs
    from core.knapsack import knapsack_dp
    from .helpers import line_graph
    c = Counters(); bfs(line_graph(200), 0, counters=c); assert c.wall_time_ns > 0
    c = Counters(); knapsack_dp([(1, 3, 5)] * 20, 50, c); assert c.wall_time_ns > 0
    for fn in (merge_sort, quick_sort, heap_sort):
        c = Counters(); fn(list(range(300, 0, -1)), lambda a, b: (a > b) - (a < b), c); assert c.wall_time_ns > 0
    c = Counters(); top_k_heap(list(range(100)), 5, lambda a, b: (a > b) - (a < b), c); assert c.wall_time_ns > 0


def test_quicksort_sorted_reverse_large_is_n_log_n():
    n = 20000
    cmp = lambda a, b: (a > b) - (a < b)
    for arr in (list(range(n)), list(range(n, 0, -1))):
        c = Counters()
        assert quick_sort(arr, cmp, c) == sorted(arr)
        assert c.comparisons < 3 * n * n.bit_length() // 2      # was ~10x larger with plain median-of-three
