"""Act 2: Dijkstra, A* and the checkpoint-ordered route planner."""
import math
import time
from dataclasses import dataclass, field
from .heap import BinaryHeap
from .counters import Counters


@dataclass
class PathResult:
    """Result of a search: path, exact scalar cost, distance, time, fuel, counters."""
    found: bool
    vertices: list = field(default_factory=list)
    edges: list = field(default_factory=list)     # edge ids
    cost: float = math.inf
    distance: float = 0.0
    time: float = 0.0
    fuel: float = 0.0
    counters: Counters = None
    dist_map: dict = None


def _build(graph, model, source, target, parent, g_cost, counters):
    if target not in g_cost:
        return PathResult(False, counters=counters, dist_map=g_cost)
    vs, es, x = [target], [], target
    while x != source:
        pu, eid = parent[x]
        es.append(eid)
        vs.append(pu)
        x = pu
    vs.reverse()
    es.reverse()
    d = sum(graph.edges[i].distance for i in es)
    t = sum(graph.eff_time(graph.edges[i]) for i in es)
    f = sum(graph.fuel_use(graph.edges[i]) for i in es)
    return PathResult(True, vs, es, g_cost[target], d, t, f, counters, g_cost)


def dijkstra(graph, source, target, model, counters=None, observer=None):
    """Dijkstra with the hand-written heap and LAZY DELETION (stale entries skipped on pop).
    Key (cost, vertex id) makes ties deterministic.  target=None computes all distances.
    O((V+E) log V)."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()                 # includes heap / dist-map initialisation
    heap = BinaryHeap(counters=c)
    g_cost, parent, done = {source: 0.0}, {}, set()
    heap.push((0.0, source), source)
    while len(heap):
        (d, _), u = heap.pop()
        if u in done or d > g_cost[u]:
            continue                                  # stale entry
        done.add(u)
        c.expanded += 1
        if observer:
            observer({"algo": "Dijkstra", "kind": "pop", "vertex": u, "cost": d,
                      "heap": [k[0] for k, _ in heap.items()], "done": set(done)})
        if u == target:
            break
        for e, v in graph.neighbors(u):
            c.examined_edges += 1
            nd = d + model.cost(e)
            if v not in g_cost or nd < g_cost[v]:
                g_cost[v] = nd
                parent[v] = (u, e.id)
                c.relaxed += 1
                heap.push((nd, v), v)
                if observer:
                    observer({"algo": "Dijkstra", "kind": "relax", "vertex": v, "edge": e.id,
                              "cost": nd, "done": set(done)})
    c.visited = len(g_cost)
    c.wall_time_ns += time.perf_counter_ns() - t0
    return _build(graph, model, source, target, parent, g_cost, c)


def astar(graph, source, target, model, counters=None, observer=None, heuristic=None,
          reopen_closed=False):
    """A*.  Default heuristic h(u)=ratio*euclid(u,target) is ADMISSIBLE and CONSISTENT, so the
    closed set is safe (no reopening).  reopen_closed=True is the safe mode for admissible but
    possibly inconsistent heuristics: a closed vertex is re-opened if a cheaper g is found."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    h = heuristic or model.heuristic(target)
    heap = BinaryHeap(counters=c)
    g_cost, parent, closed = {source: 0.0}, {}, set()
    heap.push((h(source), 0.0, source), source)
    while len(heap):
        (f, gk, _), u = heap.pop()
        if gk > g_cost[u] or (u in closed and not reopen_closed):
            continue
        closed.add(u)
        c.expanded += 1
        if observer:
            observer({"algo": "A*", "kind": "pop", "vertex": u, "cost": gk, "f": f,
                      "heap": [k[0] for k, _ in heap.items()], "done": set(closed)})
        if u == target:
            break
        for e, v in graph.neighbors(u):
            c.examined_edges += 1
            if v in closed and not reopen_closed:
                continue
            nd = g_cost[u] + model.cost(e)
            if v not in g_cost or nd < g_cost[v]:
                g_cost[v] = nd
                parent[v] = (u, e.id)
                c.relaxed += 1
                heap.push((nd + h(v), nd, v), v)
                if observer:
                    observer({"algo": "A*", "kind": "relax", "vertex": v, "edge": e.id, "cost": nd,
                              "done": set(closed)})
    c.visited = len(g_cost)
    c.wall_time_ns += time.perf_counter_ns() - t0
    return _build(graph, model, source, target, parent, g_cost, c)


@dataclass
class RoutePlan:
    """A checkpoint-ordered multi-leg plan with totals and the legs' PathResults."""
    feasible: bool
    vertices: list
    edges: list
    cost: float = 0.0
    distance: float = 0.0
    time: float = 0.0
    fuel: float = 0.0
    legs: list = field(default_factory=list)       # (target vertex, PathResult)
    failed_target: int = None


def plan_route(graph, model, start, cp_done, n_checkpoints, finish, algo="astar", counters=None):
    """Checkpoint-ORDERED planner: current -> checkpoint cp_done+1 -> ... -> checkpoint N -> finish.
    A leg that merely traverses a later checkpoint vertex does not count it (the engine only
    counts the next required one).  Recomputed from the live state after every graph change."""
    search = astar if algo == "astar" else dijkstra
    targets = [graph.checkpoint_vertex(k) for k in range(cp_done + 1, n_checkpoints + 1)] + [finish]
    cur, vs, es, legs = start, [start], [], []
    cost = dist = tm = fuel = 0.0
    for t in targets:
        r = search(graph, cur, t, model, counters=counters) if cur != t else PathResult(True, [cur])
        if cur == t:
            r.cost = 0.0
        if not r.found:
            return RoutePlan(False, vs, es, cost, dist, tm, fuel, legs, t)
        legs.append((t, r))
        vs += r.vertices[1:]
        es += r.edges
        cost += r.cost
        dist += r.distance
        tm += r.time
        fuel += r.fuel
        cur = t
    return RoutePlan(True, vs, es, cost, dist, tm, fuel, legs)


def route_cost(graph, model, edge_ids):
    """Exact scalar the algorithms optimise, summed over a route (displayed == optimised)."""
    return sum(model.cost(graph.edges[i]) for i in edge_ids)
