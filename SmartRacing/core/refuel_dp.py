"""Act 3b: refuelling DP.  dp[j][f] = minimum additional stop time on ARRIVAL at stop j with f
fuel units.  Transition at an ACTIVE station: buy a in [0, min(C-f, A)]; stopTime(0)=0, else the
fixed STOP_TIME.  No purchase at the destination or at non-station/inactive stops.
Direct complexity O(m * C * A) <= O(m C^2); states with f unreachable stay INF."""
import math
import time
from . import rules
from .counters import Counters

INF = math.inf


def refuel_plan(segments, stations, fuel0, capacity=None, max_buy=None, stop_time=None,
                scale=1, counters=None):
    """segments[j] = fuel (real units) needed from stop j to stop j+1 (j=0..m-1);
    stations[j] = True if stop j (0..m-1) is an ACTIVE station.  fuel0 = actual starting fuel.
    scale = discrete units per real unit (1 = integers, 10 = tenths -> C=1000, max buy=400).
    Segment needs are rounded UP (conservative).  Returns dict(feasible, buys{j:units_real},
    stop_time, final_fuel, states)."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    C = int(round((capacity if capacity is not None else rules.MAX_FUEL) * scale))
    A = int(round((max_buy if max_buy is not None else rules.REFUEL_MAX) * scale))
    st = rules.STOP_TIME if stop_time is None else stop_time
    m = len(segments)
    need = [int(math.ceil(s * scale - 1e-9)) for s in segments]
    f0 = min(C, int(math.floor(fuel0 * scale + 1e-9)))
    dp = [[INF] * (C + 1) for _ in range(m + 1)]
    par = [[None] * (C + 1) for _ in range(m + 1)]
    dp[0][f0] = 0.0
    for j in range(m):
        for f in range(C + 1):
            cur = dp[j][f]
            if cur == INF:
                continue
            amax = min(C - f, A) if stations[j] else 0
            for a in range(0, amax + 1):
                c.dp_states += 1
                g = f + a - need[j]
                if g < 0:
                    continue
                nt = cur + (st if a > 0 else 0.0)
                if nt < dp[j + 1][g]:
                    dp[j + 1][g] = nt
                    par[j + 1][g] = (f, a)
    best, bf = INF, None
    for f in range(C + 1):                    # ties: more leftover fuel is safer
        if dp[m][f] < best or (dp[m][f] == best and bf is not None and f > bf):
            best, bf = dp[m][f], f
    c.wall_time_ns += time.perf_counter_ns() - t0
    if bf is None or best == INF:
        return {"feasible": False, "buys": {}, "stop_time": INF, "final_fuel": None,
                "states": c.dp_states}
    buys, f = {}, bf
    for j in range(m, 0, -1):
        pf, a = par[j][f]
        if a > 0:
            buys[j - 1] = a / scale
        f = pf
    return {"feasible": True, "buys": buys, "stop_time": best, "final_fuel": bf / scale,
            "states": c.dp_states}


def refuel_bruteforce(segments, stations, fuel0, capacity, max_buy, stop_time):
    """Oracle: enumerate every integer purchase combination on tiny instances."""
    m = len(segments)
    best = [INF]

    def rec(j, fuel, t):
        if t >= best[0]:
            return
        if j == m:
            best[0] = t
            return
        amax = min(capacity - fuel, max_buy) if stations[j] else 0
        for a in range(0, int(amax) + 1):
            g = fuel + a - segments[j]
            if g >= 0:
                rec(j + 1, g, t + (stop_time if a > 0 else 0))

    rec(0, fuel0, 0.0)
    return best[0]
