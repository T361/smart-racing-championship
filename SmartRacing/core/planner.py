"""Integration of Act 3 into gameplay: pre-race resource recommendation + validate_plan()."""
from .sorting import isort
from . import rules
from .costs import CostModel
from .knapsack import knapsack_dp, knapsack_greedy, knapsack_2d
from .race_engine import RaceEngine
from .racers import Racer, PlanFollower
from .shortest_path import dijkstra, plan_route
from .validator import fuel_plan_for_route

S = rules.SCALE


def _saving(e):
    """Seconds saved by spending ONE nitro charge on edge e (4 s of boost covers 6 s of normal time)."""
    T = e.base_time
    return 2.0 if T >= rules.NITRO_DURATION * rules.NITRO_MULT else T * (1 - 1 / rules.NITRO_MULT)


def resource_items(graph, route):
    """One item per ACTIVE nitro pickup.  cost = round(S*(alpha*extra_s + beta*extra_fuel)) (scaled
    detour penalty, integer tenths); value = round(S*seconds saved) minus the nitro fuel penalty."""
    tm, fm = CostModel(graph, (0, 1, 0, 0, 0)), CostModel(graph, (0, 0, 1, 0, 0))
    items, info = [], {}
    on = {v: i for i, v in enumerate(route)}
    for p in graph.vertices_of_type("NitroPickup"):
        if not graph.vertices[p].active:
            continue
        best = None
        if p in on:
            best = (0.0, 0.0, on[p])
        else:
            dfrom = {u: dijkstra(graph, u, p, tm) for u in set(route)}
            dto = {}
            for i in range(len(route) - 1):
                a, b = route[i], route[i + 1]
                ra = dfrom[a]
                rb = dijkstra(graph, p, b, tm)
                if not ra.found or not rb.found:
                    continue
                e = graph.edge_between(a, b)
                extra_t = ra.time + rb.time - graph.eff_time(e)
                extra_f = ra.fuel + rb.fuel - graph.fuel_use(e)
                if best is None or (extra_t, extra_f) < (best[0], best[1]):
                    best = (max(0.0, extra_t), max(0.0, extra_f), i)
        if best is None:
            continue
        pos = best[2]
        later = [graph.edge_between(a, b) for a, b in zip(route[pos:], route[pos + 1:])]
        sav = max((_saving(e) for e in later if e), default=0.0)
        nf = max((graph.fuel_use(e) for e in later if e), default=0.0) * 0.4
        cost = int(round(S * (rules.DETOUR_ALPHA * best[0] + rules.DETOUR_BETA * best[1])))
        val = max(0, int(round(S * sav - S * rules.DETOUR_BETA * nf * 0.1)))
        items.append((p, cost, val))
        info[p] = {"extra_time": best[0], "extra_fuel": best[1], "pos": pos}
    return items, info


def insert_detours(graph, route, picks, info):
    """Splice the chosen pickups into the route (shortest-TIME paths out and back)."""
    tm = CostModel(graph, (0, 1, 0, 0, 0))
    ins = {}
    for p in picks:
        ins.setdefault(info[p]["pos"], []).append(p)
    out = [route[0]]
    for i in range(len(route) - 1):
        cur = route[i]
        for p in isort(ins.get(i, [])):
            if p == cur:
                continue
            a = dijkstra(graph, cur, p, tm)
            out += a.vertices[1:]
            cur = p
        b = dijkstra(graph, cur, route[i + 1], tm) if cur != route[i + 1] else None
        out += b.vertices[1:] if b else []
    return out


def plan_resources(graph, budget=150, fuel0=rules.MAX_FUEL, nitro0=rules.INITIAL_NITRO, laps=1,
                   scale=1):
    """Returns the full recommendation: DP vs greedy (1-budget) and the final capacity-aware plan."""
    start, fin = graph.start_vertex(), graph.finish_vertex()
    n = len(graph.checkpoint_orders())
    dm = CostModel(graph, (0, 1, 0, 0, 0))
    base = plan_route(graph, dm, start, 0, n, fin, "astar")
    route = base.vertices
    items, info = resource_items(graph, route)
    dp_v, dp_sel, _ = knapsack_dp(items, budget)
    gr_v, gr_sel = knapsack_greedy(items, budget)
    cap = max(0, rules.MAX_NITRO - nitro0)
    items2 = [(i, c, 1, v) for i, c, v in items]
    v2, sel2 = knapsack_2d(items2, budget, cap)
    new_route = insert_detours(graph, route, sel2, info)
    fp = fuel_plan_for_route(graph, new_route, fuel0, scale)
    # map buys (stop vertex -> units) to route indices for the plan follower
    idx = [0] + [i for i in range(1, len(new_route) - 1)
                 if graph.vertices[new_route[i]].type == "FuelStation" and graph.vertices[new_route[i]].active]
    buys_idx = {idx[j]: a for j, a in fp["buys"].items()}
    return {"route": route, "items": items, "info": info, "budget": budget, "dp": (dp_v, dp_sel),
            "greedy": (gr_v, gr_sel), "capacity": cap, "recommended": (v2, sel2),
            "final_route": new_route, "refuel": fp, "buys_by_index": buys_idx}


def validate_plan(track, route, buys_by_index, predicted_stop_time=None, use_nitro=False, tol=1e-6):
    """Replay the plan in the REAL race engine (one racer, one lap, no events).  Checks that it
    finishes without DNF and that fuel / stop time match the planner's prediction."""
    r = Racer(0, "Plan", False, "Plan follower", track.graph.start_vertex())
    r.strategy = PlanFollower(route, buys_by_index, nitro_at=set(range(len(route))) if use_nitro else ())
    eng = RaceEngine(track, [r], laps=1, use_track_events=False)
    eng.run()
    g = eng.graph
    use = sum(g.fuel_use(g.edge_between(a, b)) for a, b in zip(route, route[1:]))
    bought = sum(buys_by_index.values())
    stop_actual = r.stops * rules.STOP_TIME
    viol = []
    if r.status != "Finished":
        viol.append("plan did not finish: " + (r.dnf_reason or r.status))
    if any(a > rules.REFUEL_MAX + tol for a in buys_by_index.values()):
        viol.append("purchase exceeds per-stop limit")
    res = {"ok": not viol, "violations": viol, "status": r.status, "time": r.total_time,
           "final_fuel": r.fuel, "predicted_final_fuel": rules.MAX_FUEL + bought - use,
           "stop_time": stop_actual, "predicted_stop_time": predicted_stop_time, "stops": r.stops}
    if not use_nitro and r.status == "Finished":
        res["fuel_match"] = abs(res["final_fuel"] - res["predicted_final_fuel"]) < 1e-3
        if predicted_stop_time is not None:
            res["stop_match"] = abs(stop_actual - predicted_stop_time) < tol
    return res
