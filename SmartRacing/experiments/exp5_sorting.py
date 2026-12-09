"""Experiment 5: Merge / Quick / Heap sort and top-k, all through the championship comparator."""
import random
from functools import cmp_to_key
from core.counters import Counters
from core.scoring import ChampionshipEntry, compare
from core.sorting import merge_sort, quick_sort, heap_sort, top_k_heap, top_k_extract
from . import common as K


def make(n, kind, seed=1):
    rng = random.Random(seed * 1000003 + n)
    if kind == "all-equal":
        es = [ChampionshipEntry(0, 10, 1, 5, 50.0) for _ in range(n)]
    elif kind == "duplicate-heavy (10 values)":
        es = [ChampionshipEntry(0, rng.randint(0, 9) * 3, 0, 5, 50.0) for _ in range(n)]
    else:
        es = [ChampionshipEntry(0, rng.randint(0, n), rng.randint(0, 5), rng.randint(3, 40), 40 + rng.random() * 30) for _ in range(n)]
    for i, e in enumerate(es):
        e.racer_id = i
    if kind == "sorted":
        es = merge_sort(es, compare)
    elif kind == "reverse-sorted":
        es = merge_sort(es, compare)[::-1]
    return es


def naive_quick_sort(a, cmp, c):
    """DEMONSTRATION ONLY (not used by the game): first-element pivot, 2-way partition."""
    a = list(a)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        p = a[lo]
        i = lo + 1
        for j in range(lo + 1, hi + 1):
            c.comparisons += 1
            if cmp(a[j], p) < 0:
                a[i], a[j] = a[j], a[i]
                i += 1
        a[lo], a[i - 1] = a[i - 1], a[lo]
        stack.append((lo, i - 2)); stack.append((i, hi))
    return a


def run_scale(quick=False):
    """1,000,000-record run (random and sorted input, 3 timed runs): checks that the n log n behaviour continues beyond 100k."""
    n = 20000 if quick else 1000000
    rows = []
    for kind in ("random", "sorted"):
        es = make(n, kind)
        oracle = [e.racer_id for e in sorted(es, key=cmp_to_key(compare))]   # test oracle: builtin allowed here only
        for an, fn in {"Merge": merge_sort, "Quick (3-way, ninther)": quick_sort, "Heap": heap_sort}.items():
            c = Counters()
            out = fn(es, compare, c)
            assert [e.racer_id for e in out] == oracle, (an, kind, n)
            st = K.stats(K.timeit(lambda: fn(es, compare), 3, 0))
            rows.append({"n": n, "input": kind, "algo": an, "comparisons": c.comparisons, "swaps": c.swaps, "n_log2_n": int(n * n.bit_length()), **st})
    K.write_csv("exp5_scale_1m.csv", rows)
    return rows


def run(quick=False):
    ns = [100, 1000, 10000] if quick else [100, 1000, 10000, 100000]
    kinds = ["random", "sorted", "reverse-sorted", "duplicate-heavy (10 values)", "all-equal"]
    algos = {"Merge": merge_sort, "Quick (3-way, ninther)": quick_sort, "Heap": heap_sort}
    rows = []
    for n in ns:
        runs = 3 if quick else (7 if n <= 10000 else 5)
        for kind in kinds:
            es = make(n, kind)
            oracle = [e.racer_id for e in sorted(es, key=cmp_to_key(compare))]   # test oracle: builtin allowed here only
            for an, fn in algos.items():
                c = Counters()
                out = fn(es, compare, c)
                assert [e.racer_id for e in out] == oracle, (an, kind, n)
                st = K.stats(K.timeit(lambda: fn(es, compare), runs))
                rows.append({"n": n, "input": kind, "algo": an, "comparisons": c.comparisons, "swaps": c.swaps, **st})
    K.write_csv("exp5_sorting.csv", rows)
    run_scale(quick)
    # ---- top-k vs full sort
    tk = []
    for n in ([1000, 10000] if quick else [1000, 10000, 100000]):
        es = make(n, "random", 2)
        full = merge_sort(es, compare)
        cf = Counters(); merge_sort(es, compare, cf)
        tf = K.stats(K.timeit(lambda: merge_sort(es, compare), 3 if quick else 5))["mean_ms"]
        for k in sorted({1, 5, 10, max(1, n // 100), n // 10, n // 2, n - 1}):
            c1, c2 = Counters(), Counters()
            a = top_k_heap(es, k, compare, c1)
            b = top_k_extract(es, k, compare, c2)
            assert [e.racer_id for e in a] == [e.racer_id for e in full[:k]] == [e.racer_id for e in b]
            t1 = K.stats(K.timeit(lambda: top_k_heap(es, k, compare), 3 if quick else 5))["mean_ms"]
            t2 = K.stats(K.timeit(lambda: top_k_extract(es, k, compare), 3 if quick else 5))["mean_ms"]
            tk.append({"n": n, "k": k, "topk_heap_ms": t1, "topk_heap_cmp": c1.comparisons, "heapify_extract_ms": t2,
                       "heapify_extract_cmp": c2.comparisons, "full_merge_sort_ms": tf, "full_merge_cmp": cf.comparisons,
                       "heap_faster_than_full": t1 < tf})
    K.write_csv("exp5_topk.csv", tk)
    # ---- quick sort worst case demonstration
    wc = []
    for n in ([500, 1000] if quick else [500, 1000, 2000, 4000]):
        es = make(n, "sorted")
        c1, c2 = Counters(), Counters()
        naive_quick_sort(es, compare, c1)
        quick_sort(es, compare, c2)
        wc.append({"n": n, "naive_first_pivot_comparisons": c1.comparisons, "median_of_3_comparisons": c2.comparisons,
                   "n_squared_over_2": n * n // 2, "n_log2_n": int(n * (n.bit_length()))})
    K.write_csv("exp5_quicksort_worst_case.csv", wc)
    plt = K.chart_setup()
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for an in algos:
        pts = [(r["n"], r["mean_ms"]) for r in rows if r["algo"] == an and r["input"] == "random"]
        ax[0].plot(*zip(*pts), marker="o", label=an)
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlabel("n (records)"); ax[0].set_ylabel("mean runtime (ms)")
    ax[0].set_title("Random input"); ax[0].legend(fontsize=7)
    nn = ns[-1]
    w = 0.25
    for i, an in enumerate(algos):
        vals = [next(r["mean_ms"] for r in rows if r["n"] == nn and r["algo"] == an and r["input"] == k) for k in kinds]
        ax[1].bar([x + i * w for x in range(len(kinds))], vals, w, label=an)
    ax[1].set_xticks([x + w for x in range(len(kinds))]); ax[1].set_xticklabels([k.split(" ")[0] for k in kinds], rotation=20)
    ax[1].set_ylabel("mean runtime (ms)"); ax[1].set_title(f"Input shapes, n={nn}"); ax[1].legend(fontsize=7)
    big = [r for r in tk if r["n"] == tk[-1]["n"]]
    ax[2].plot([r["k"] for r in big], [r["topk_heap_ms"] for r in big], "o-", label="size-k heap")
    ax[2].plot([r["k"] for r in big], [r["heapify_extract_ms"] for r in big], "s-", label="heapify + k extracts")
    ax[2].plot([r["k"] for r in big], [r["full_merge_sort_ms"] for r in big], "--", label="full merge sort")
    ax[2].set_xscale("log"); ax[2].set_xlabel(f"k (n={big[0]['n']})"); ax[2].set_ylabel("mean runtime (ms)")
    ax[2].set_title("Top-k vs full sort"); ax[2].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(K.CHARTS + "/exp5_sorting.png"); plt.close(fig)
    cross = [r for r in tk if r["n"] == tk[-1]["n"] and not r["heap_faster_than_full"]]
    return {"crossover_k": cross[0]["k"] if cross else None, "n_top": tk[-1]["n"], "all_verified": True}
