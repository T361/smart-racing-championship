"""Act 3a: 0/1 knapsack (DP), greedy and exhaustive oracle.

Item = (id, cost:int>=0, value:int>=0).  Cost semantics ("scaled detour penalty"):
cost = round(SCALE * (DETOUR_ALPHA*extra_seconds + DETOUR_BETA*extra_fuel)) -- tenths of a
penalty unit, defined in docs/RULES_FROZEN.md.  Fuel/time/nitro are NEVER treated as
interchangeable without that definition.
"""
from .sorting import isort
import time
from .counters import Counters


def knapsack_dp(items, B, counters=None, observer=None):
    """dp[i][b] = dp[i-1][b] if c_i > b else max(dp[i-1][b], dp[i-1][b-c_i] + v_i).
    Base dp[0][b]=0.  Tie-break: do NOT take the item when equal.  O(mB) time and space.
    Returns (value, selected_ids sorted, table)."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    m = len(items)
    dp = [[0] * (B + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        _, ci, vi = items[i - 1]
        row, prev = dp[i], dp[i - 1]
        for b in range(B + 1):
            c.dp_states += 1
            best = prev[b]
            if ci <= b and prev[b - ci] + vi > best:
                best = prev[b - ci] + vi
            row[b] = best
            if observer:
                observer({"algo": "Knapsack DP", "kind": "cell", "i": i, "b": b, "value": best})
    sel, b = [], B
    for i in range(m, 0, -1):
        if dp[i][b] != dp[i - 1][b]:               # item i was taken
            sel.append(items[i - 1][0])
            b -= items[i - 1][1]
    c.wall_time_ns += time.perf_counter_ns() - t0
    return dp[m][B], isort(sel), dp


def knapsack_value_only(items, B):
    """Space-optimised O(B) variant (value only, no reconstruction)."""
    dp = [0] * (B + 1)
    for _, ci, vi in items:
        for b in range(B, ci - 1, -1):
            if dp[b - ci] + vi > dp[b]:
                dp[b] = dp[b - ci] + vi
    return dp[B]


def knapsack_2d(items, B1, B2, counters=None):
    """Two independent budgets (items = (id, c1, c2, v)): DP over TWO dimensions, O(m B1 B2).
    Used when detour budget AND nitro capacity both bind."""
    c = counters or Counters()
    m = len(items)
    dp = [[[0] * (B2 + 1) for _ in range(B1 + 1)] for _ in range(m + 1)]
    for i in range(1, m + 1):
        _, c1, c2, v = items[i - 1]
        for a in range(B1 + 1):
            for b in range(B2 + 1):
                c.dp_states += 1
                best = dp[i - 1][a][b]
                if c1 <= a and c2 <= b and dp[i - 1][a - c1][b - c2] + v > best:
                    best = dp[i - 1][a - c1][b - c2] + v
                dp[i][a][b] = best
    sel, a, b = [], B1, B2
    for i in range(m, 0, -1):
        if dp[i][a][b] != dp[i - 1][a][b]:
            sel.append(items[i - 1][0])
            a -= items[i - 1][1]
            b -= items[i - 1][2]
    return dp[m][B1][B2], isort(sel)


def knapsack_greedy(items, B, counters=None, observer=None):
    """Greedy by value/cost descending.  Zero-cost positive-benefit items are always taken
    first; zero-cost zero-benefit items are skipped; ratio ties -> lower id; scanning continues
    after a miss (smaller items may still fit).  A feasible heuristic, NOT optimal."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    chosen, left, value = [], B, 0
    free = isort(i for i in items if i[1] == 0 and i[2] > 0)
    for id_, ci, vi in free:
        chosen.append(id_)
        value += vi
    paid = [i for i in items if i[1] > 0]
    # sort by ratio desc (cross-multiplied, exact) with insertion sort-free merge via sorted-key
    # NOTE: this is the greedy's own ordering step (not the championship ranking path).
    paid = _order_by_ratio(paid, c)
    for id_, ci, vi in paid:
        ok = ci <= left
        if ok:
            chosen.append(id_)
            left -= ci
            value += vi
        if observer:
            observer({"algo": "Greedy", "kind": "take" if ok else "skip", "item": id_, "left": left, "value": value})
    c.wall_time_ns += time.perf_counter_ns() - t0
    return value, isort(chosen)


def _order_by_ratio(items, c):
    arr = list(items)
    for i in range(1, len(arr)):                     # insertion sort (hand-written)
        x = arr[i]
        j = i - 1
        while j >= 0:
            c.comparisons += 1
            a, b = arr[j], x
            lhs, rhs = a[2] * b[1], b[2] * a[1]      # compare v/c without floats
            if lhs < rhs or (lhs == rhs and a[0] > b[0]):
                arr[j + 1] = arr[j]
                j -= 1
            else:
                break
        arr[j + 1] = x
    return arr


def knapsack_exhaustive(items, B):
    """Oracle: enumerate all 2^m subsets (m <= 18)."""
    m = len(items)
    if m > 18:
        raise ValueError("exhaustive oracle limited to m<=18")
    best = (0, [])
    for mask in range(1 << m):
        cost = val = 0
        for i in range(m):
            if mask >> i & 1:
                cost += items[i][1]
                val += items[i][2]
        if cost <= B and val > best[0]:
            best = (val, [items[i][0] for i in range(m) if mask >> i & 1])
    return best[0], isort(best[1])
