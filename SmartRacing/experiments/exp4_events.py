"""Experiment 4: event priority queue (hand-written heap) incl. ties, lazy cancellation, expiry."""
import random
from core.counters import Counters
from core.events import EventQueue, PRIORITY
from core.graph import Graph
from core.heap import BinaryHeap
from . import common as K


def small_graph(n_edges=50):
    g = Graph()
    for i in range(n_edges + 1):
        g.add_vertex(i, i * 10.0, 0.0)
    for i in range(n_edges):
        g.add_edge(i + 1, i, i + 1, 10.0, 1.0, 1.0)
    return g


def run(quick=False):
    counts = [100, 1000, 10000] if quick else [100, 1000, 10000, 100000, 500000]
    rows = []
    for n in counts:
        runs = 3 if quick else (7 if n <= 100000 else 5)
        rng = random.Random(n)
        keys = [(rng.randint(0, n), rng.randint(1, 6), i) for i in range(n)]
        holder = {}

        def ins():
            c = Counters(); h = BinaryHeap(counters=c)
            for k in keys:
                h.push(k, None)
            holder["h"], holder["c"] = h, c

        ns_ins = K.timeit(ins, runs)
        c_ins = Counters(); h = BinaryHeap(counters=c_ins)
        for k in keys:
            h.push(k, None)

        def ext():
            hh = BinaryHeap()
            hh.heapify([(k, None) for k in keys])      # O(n) build (not timed separately) then drain below
            while len(hh):
                hh.pop()
        ns_ext = K.timeit(lambda: _drain(keys), runs)
        c_ext = Counters(); hd = BinaryHeap(counters=c_ext)
        for k in keys:
            hd.push(k, None)
        c_ext.heap_pop = 0
        out = []
        while len(hd):
            out.append(hd.pop()[0])
        assert out == sorted(keys)                    # verification pass: oracle (test-only use of sorted)
        si, se = K.stats(ns_ins), K.stats(ns_ext)
        rows.append({"events": n, "insert_total_ms": si["mean_ms"], "insert_avg_us": si["mean_ms"] * 1000 / n, "insert_std_ms": si["std_ms"],
                     "drain_total_ms": se["mean_ms"], "extract_avg_us": (se["mean_ms"] - si["mean_ms"]) * 1000 / n,
                     "heap_push": c_ins.heap_push, "heap_pop": c_ext.heap_pop, "comparisons_push": c_ins.comparisons,
                     "comparisons_total": c_ext.comparisons, "order_matches_sorted_oracle": True})
    K.write_csv("exp4_heap_scaling.csv", rows)
    # ---- ties
    tie_rows = []
    for name, gen in (("equal timestamps", lambda i: (5, (i % 6) + 1, i)), ("equal time+priority", lambda i: (5, 3, i)),
                      ("all keys identical but seq", lambda i: (0, 1, i))):
        n = 5000
        h = BinaryHeap()
        ks = [gen(i) for i in range(n)]
        random.Random(1).shuffle(ks)
        for k in ks:
            h.push(k, None)
        out = [h.pop()[0] for _ in range(n)]
        tie_rows.append({"case": name, "events": n, "pop_order_equals_sorted_key_order": out == sorted(ks)})
        assert out == sorted(ks)
    K.write_csv("exp4_ties.csv", tie_rows)
    # ---- lazy cancellation
    canc = []
    N = 20000 if quick else 100000
    for ratio in (0.0, 0.1, 0.5, 0.9):
        g = small_graph(50)
        q = EventQueue(g)
        rng = random.Random(7)
        ids = []
        for i in range(N):
            ev = q.schedule("oil", rng.randint(0, N), rng.randint(1, 50), duration=20)
            ids.append(ev.id)
        for i in rng.sample(ids, int(ratio * N)):
            q.cancel(i)
        stored = len(q)
        live = q.live_count()
        import time
        t0 = time.perf_counter_ns()
        popped = 0
        while True:
            t = q.peek_time()
            if t is None:
                break
            for ev in q.pop_due(t):
                popped += 1
        dt = (time.perf_counter_ns() - t0) / 1e6
        canc.append({"events": N, "cancel_ratio": ratio, "stored_after_cancel": stored, "live": live,
                     "dead_entries_held_in_memory": stored - live, "drain_ms": dt, "delivered": popped})
        assert popped == live
    K.write_csv("exp4_lazy_cancellation.csv", canc)
    # ---- expiry chains
    g = small_graph(50)
    q = EventQueue(g)
    rng = random.Random(3)
    n_oil = 2000 if quick else 20000
    for i in range(n_oil):
        q.schedule("oil", rng.uniform(0, 500), rng.randint(1, 50), duration=20)
    applied = rejected_ = 0
    last = -1.0
    ok = True
    while True:
        t = q.peek_time()
        if t is None:
            break
        for ev in q.pop_due(t):
            ok &= ev.trigger_time >= last
            last = ev.trigger_time
            if q.apply(ev, ev.trigger_time) is None:
                rejected_ += 1
            else:
                applied += 1
    residual = sum(e.eff_oil for e in g.edges.values())
    exp_rows = [{"oil_spills_scheduled": n_oil, "events_processed_incl_expiry": applied, "rejected": rejected_,
                 "residual_oil_after_all_expiries": residual, "time_order_monotone": ok}]
    K.write_csv("exp4_expiry_chain.csv", exp_rows)
    assert residual == 0 and ok
    plt = K.chart_setup()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    ax[0].plot([r["events"] for r in rows], [r["insert_total_ms"] for r in rows], "o-", label="insert all")
    ax[0].plot([r["events"] for r in rows], [r["drain_total_ms"] for r in rows], "s-", label="insert + extract all")
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlabel("events n (count)"); ax[0].set_ylabel("mean total time (ms)")
    ax[0].set_title("Heap insertion / extraction scaling"); ax[0].legend()
    ax[1].bar([f"{int(c['cancel_ratio'] * 100)}%" for c in canc], [c["dead_entries_held_in_memory"] for c in canc], color="#58a")
    ax[1].set_xlabel("cancelled fraction"); ax[1].set_ylabel("dead entries still stored (count)")
    ax[1].set_title("Lazy deletion: memory held by cancelled events")
    fig.tight_layout(); fig.savefig(K.CHARTS + "/exp4_events.png"); plt.close(fig)
    return {"slope_insert": K.loglog_slope([r["events"] for r in rows], [r["insert_total_ms"] for r in rows]),
            "expiry_ok": True, "ties_ok": True}


def _drain(keys):
    h = BinaryHeap()
    for k in keys:
        h.push(k, None)
    while len(h):
        h.pop()
