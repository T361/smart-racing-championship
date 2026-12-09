"""Writes results/summary.md from the raw CSVs (tables only; interpretation lives in the report)."""
import json
import os
from . import common as K


def _f(x, d=3):
    try:
        return f"{float(x):.{d}f}"
    except (TypeError, ValueError):
        return str(x)


def write():
    lines = ["# Experiment summary (auto-generated from results/raw/*.csv)\n"]
    env = json.load(open(os.path.join(K.RAW, "environment.json")))
    lines.append(f"Environment: {env['os']}; CPU {env['cpu']}; RAM {env['ram']}; Python {env['python']}; {env['build_mode']}.\n")
    def tab(title, name, cols, fmt=None, limit=None):
        try:
            rows = K.read_csv(name)
        except OSError:
            return
        lines.append(f"## {title}\n")
        lines.append(K.md_table(rows[:limit] if limit else rows, cols, fmt))
        lines.append("")
    n3 = lambda x: _f(x, 3)
    tab("Experiment 1 - BFS / DFS", "exp1_bfs_dfs.csv", ["graph", "V", "E", "algo", "visited", "examined_edges", "mean_ms", "median_ms", "std_ms"], {"mean_ms": n3, "median_ms": n3, "std_ms": n3})
    tab("Experiment 2 - Dijkstra / A* (Balanced preset)", "exp2_dijkstra_astar.csv", ["instance", "V", "preset", "algo", "expanded", "relaxed", "heap_push", "heap_pop", "cost", "mean_ms"], {"mean_ms": n3})
    tab("Experiment 2 - fewer/equal/more", "exp2_fewer_equal_more.csv", ["case", "fewer", "equal", "more", "note"])
    tab("Experiment 3 - DP vs greedy", "exp3_dp_greedy.csv", ["m", "B", "dp_benefit", "greedy_benefit", "dp_states", "dp_mean_ms", "greedy_mean_ms"], {"dp_mean_ms": n3, "greedy_mean_ms": n3})
    tab("Experiment 3 - greedy strictly worse", "exp3_greedy_worse_freq.csv", ["m", "B", "trials", "greedy_strictly_worse", "freq", "mean_gap_when_worse"], {"freq": n3, "mean_gap_when_worse": n3})
    tab("Experiment 3 - refuel DP", "exp3_refuel_dp.csv", ["scale", "capacity_units", "stops_m", "feasible", "states", "mean_ms"], {"mean_ms": n3})
    tab("Experiment 4 - heap scaling", "exp4_heap_scaling.csv", ["events", "insert_total_ms", "insert_avg_us", "drain_total_ms", "heap_push", "heap_pop", "order_matches_sorted_oracle"], {"insert_total_ms": n3, "insert_avg_us": n3, "drain_total_ms": n3})
    tab("Experiment 4 - lazy cancellation", "exp4_lazy_cancellation.csv", ["events", "cancel_ratio", "stored_after_cancel", "live", "dead_entries_held_in_memory", "drain_ms"], {"drain_ms": n3})
    tab("Experiment 5 - sorting", "exp5_sorting.csv", ["n", "input", "algo", "comparisons", "swaps", "mean_ms", "median_ms"], {"mean_ms": n3, "median_ms": n3})
    tab("Experiment 5 - top-k", "exp5_topk.csv", ["n", "k", "topk_heap_ms", "topk_heap_cmp", "heapify_extract_ms", "full_merge_sort_ms", "full_merge_cmp"], {"topk_heap_ms": n3, "heapify_extract_ms": n3, "full_merge_sort_ms": n3})
    tab("Supplement - measured space (tracemalloc peak)", "exp_space.csv", ["algo", "size_label", "size", "peak_kib", "own_working_kib", "theory"])
    tab("Supplement - model fits (spread of log(y/f(x)); smaller = better fit)", "exp_fits.csv", ["series", "quantity", "points", "loglog_slope", "spread_const", "spread_logn", "spread_n", "spread_nlogn", "spread_n2", "best_model"])
    with open(os.path.join(os.path.dirname(K.RAW), "summary.md"), "w") as f:
        f.write("\n".join(lines))
