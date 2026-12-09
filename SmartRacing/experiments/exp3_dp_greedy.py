"""Experiment 3: 0/1 knapsack DP vs greedy; refuel DP timing."""
import random
from core.counters import Counters
from core.knapsack import knapsack_dp, knapsack_greedy, knapsack_exhaustive, knapsack_value_only
from core.refuel_dp import refuel_plan
from . import common as K


def instance(rng, m, B):
    mc = max(2, B // 4)
    return [(i, rng.randint(1, mc), rng.randint(1, 60)) for i in range(m)]


def run(quick=False):
    ms = [5, 10, 20, 50] if quick else [5, 10, 20, 50, 100, 200]
    Bs = [20, 50, 100] if quick else [20, 50, 100, 500, 1000, 5000]
    runs = 3 if quick else 7
    rows = []
    for m in ms:
        for B in Bs:
            rng = random.Random(m * 100003 + B)
            items = instance(rng, m, B)
            c = Counters()
            v, sel, _ = knapsack_dp(items, B, counters=c)
            gv, gsel = knapsack_greedy(items, B)
            ns_dp = K.timeit(lambda: knapsack_dp(items, B), runs)
            ns_gr = K.timeit(lambda: knapsack_greedy(items, B), runs)
            ns_vo = K.timeit(lambda: knapsack_value_only(items, B), runs)
            assert knapsack_value_only(items, B) == v
            rows.append({"m": m, "B": B, "dp_benefit": v, "dp_selected": len(sel), "greedy_benefit": gv, "greedy_selected": len(gsel),
                         "dp_states": c.dp_states, "dp_states_formula_m(B+1)": m * (B + 1),
                         "dp_mean_ms": K.stats(ns_dp)["mean_ms"], "dp_median_ms": K.stats(ns_dp)["median_ms"], "dp_std_ms": K.stats(ns_dp)["std_ms"],
                         "dp_valueonly_mean_ms": K.stats(ns_vo)["mean_ms"], "greedy_mean_ms": K.stats(ns_gr)["mean_ms"]})
            assert c.dp_states == m * (B + 1)
    K.write_csv("exp3_dp_greedy.csv", rows)
    # supplied example + frequency of greedy-worse
    abc = [("A", 6, 30), ("B", 5, 24), ("C", 5, 24)]
    example = {"greedy": knapsack_greedy(abc, 10)[0], "dp": knapsack_dp(abc, 10)[0]}
    freq = []
    trials = 200 if quick else 1000
    for m in ([5, 10, 20] if quick else [5, 10, 20, 50, 100, 200]):
        worse, gap = 0, 0.0
        for t in range(trials):
            rng = random.Random(m * 7919 + t)
            items = instance(rng, m, 100)
            d, g = knapsack_dp(items, 100)[0], knapsack_greedy(items, 100)[0]
            assert g <= d
            if g < d:
                worse += 1
                gap += (d - g) / d
        freq.append({"m": m, "B": 100, "trials": trials, "greedy_strictly_worse": worse, "freq": worse / trials,
                     "mean_gap_when_worse": (gap / worse) if worse else 0.0})
    K.write_csv("exp3_greedy_worse_freq.csv", freq)
    # DP vs exhaustive (verification pass)
    checked = 0
    for t in range(100 if quick else 400):
        rng = random.Random(t)
        items = instance(rng, rng.randint(1, 14), 40)
        assert knapsack_dp(items, 40)[0] == knapsack_exhaustive(items, 40)[0]
        checked += 1
    # refuel DP across C (scale) and number of stops
    ref = []
    for scale in (1, 10):
        for m in ([5, 10] if quick else [5, 10, 20, 40]):
            rng = random.Random(m + scale)
            segs = [rng.uniform(8, 22) for _ in range(m)]
            st = [True] * m
            ns = K.timeit(lambda: refuel_plan(segs, st, 100, scale=scale), 3 if quick else 5)
            r = refuel_plan(segs, st, 100, scale=scale)
            ref.append({"scale": scale, "capacity_units": 100 * scale, "stops_m": m, "feasible": r["feasible"], "states": r["states"],
                        "stop_time_s": r["stop_time"], **K.stats(ns)})
    K.write_csv("exp3_refuel_dp.csv", ref)
    plt = K.chart_setup()
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    for m in ms:
        pts = [(r["m"] * (r["B"] + 1), r["dp_mean_ms"]) for r in rows if r["m"] == m]
        ax[0].plot(*zip(*pts), marker="o", label=f"m={m}")
    ax[0].set_xscale("log"); ax[0].set_yscale("log"); ax[0].set_xlabel("DP states m(B+1) (count)"); ax[0].set_ylabel("DP mean runtime (ms)")
    ax[0].set_title("Knapsack DP runtime vs states"); ax[0].legend(fontsize=7)
    ax[1].bar([str(f["m"]) for f in freq], [100 * f["freq"] for f in freq], color="#d65")
    ax[1].set_xlabel("items m (B=100)"); ax[1].set_ylabel("instances where greedy is strictly worse (%)")
    ax[1].set_title(f"Greedy-worse frequency ({trials} random instances each)")
    fig.tight_layout(); fig.savefig(K.CHARTS + "/exp3_dp_greedy.png"); plt.close(fig)
    return {"example": example, "exhaustive_checked": checked, "freq": freq, "trials": trials}
