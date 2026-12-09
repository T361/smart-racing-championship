"""Track validator (Section 6): returns a structured list of violations; never silently passes."""
from dataclasses import dataclass
from . import rules
from .bfs_dfs import bfs, has_cycle, dead_ends, connected_components, enumerate_routes, find_bridges
from .costs import CostModel
from .refuel_dp import refuel_plan
from .shortest_path import plan_route, dijkstra


@dataclass
class Violation:
    """One structured validation failure (code + message)."""
    code: str
    message: str

    def __str__(self):
        return f"[{self.code}] {self.message}"


def lap_route(graph, start=None):
    """Distance-optimal ordered lap route from the finish line (used for the fuel-plan check)."""
    n = len(graph.checkpoint_orders())
    dm = CostModel(graph, (1, 0, 0, 0, 0))
    return plan_route(graph, dm, graph.finish_vertex(), 0, n, graph.finish_vertex(), "dijkstra")


def fuel_plan_for_route(graph, route, fuel0=rules.MAX_FUEL, scale=1):
    """Refuel DP on a vertex route: stops = start + every ACTIVE station on the route + end."""
    idx = [0] + [i for i in range(1, len(route) - 1) if graph.vertices[route[i]].type == "FuelStation"
                 and graph.vertices[route[i]].active] + [len(route) - 1]
    segs = []
    for a, b in zip(idx, idx[1:]):
        segs.append(sum(graph.fuel_use(graph.edge_between(route[i], route[i + 1], True))
                        for i in range(a, b)))
    stations = [False] + [True] * (len(idx) - 2)
    res = refuel_plan(segs, stations, fuel0, scale=scale)
    res["stop_vertices"] = [route[i] for i in idx[:-1]]
    res["segments"] = segs
    return res


def validate_track(graph, min_checkpoints=10, min_shortcuts=2, min_stations=3, min_nitro=4, laps_fuel=True):
    """Section-6 validator: returns a list of Violations (empty = valid); never silently passes."""
    v = []
    add = lambda c, m: v.append(Violation(c, m))
    orders = graph.checkpoint_orders()
    s, f = graph.start_vertex(), graph.finish_vertex()
    if s is None or f is None or len(graph.vertices_of_type("Start")) != 1 or len(graph.vertices_of_type("Finish")) != 1:
        add("START_FINISH", "need exactly one Start and one Finish vertex")
    if len(orders) < min_checkpoints:
        add("CHECKPOINTS", f"{len(orders)} checkpoints < {min_checkpoints}")
    if orders != list(range(1, len(orders) + 1)):
        add("CHECKPOINT_ORDER", "checkpoint orders must be unique and consecutive from 1")
    for e in graph.edges.values():
        if e.distance + 1e-9 < graph.euclid(e.src, e.dst):
            add("DISTANCE", f"edge {e.id}: distance < euclid (A* inadmissible)")
        if not 1 <= e.difficulty <= 5:
            add("DIFFICULTY", f"edge {e.id}: difficulty out of range")
    comps = connected_components(graph)
    if len(comps) != 1:
        add("DISCONNECTED", f"undirected graph has {len(comps)} components")
    if s is not None and f is not None and orders == list(range(1, len(orders) + 1)) and orders:
        seq = [s] + [graph.checkpoint_vertex(k) for k in orders] + [f]
        for a, b in zip(seq, seq[1:]):
            if b not in bfs(graph, a)["reachable"]:
                add("UNREACHABLE_LEG", f"no directed path v{a} -> v{b} (one-way trap or closure)")
        if seq[1] not in bfs(graph, f)["reachable"]:
            add("LAP_RETURN", "cannot return from finish line to checkpoint 1 for the next lap")
    if not has_cycle(graph, respect_direction=False):
        add("NO_CYCLE", "graph is a tree: no cycle, hence no alternative routes")
    if not dead_ends(graph, f):
        add("NO_DEAD_END", "no dead end present")
    if sum(1 for e in graph.edges.values() if e.is_shortcut) < min_shortcuts:
        add("SHORTCUTS", f"fewer than {min_shortcuts} shortcuts")
    if len(graph.vertices_of_type("FuelStation")) < min_stations:
        add("STATIONS", f"fewer than {min_stations} fuel stations")
    if len(graph.vertices_of_type("NitroPickup")) < min_nitro:
        add("NITRO", f"fewer than {min_nitro} nitro pickups")
    if len({e.difficulty for e in graph.edges.values()}) < 4:
        add("DIFFICULTY_SPAN", "difficulty levels do not span 1-5 (need >= 4 distinct)")
    if f is not None and s is not None and not any(x.code in ("UNREACHABLE_LEG", "DISCONNECTED") for x in v):
        routes, _ = enumerate_routes(graph, s, f, max_routes=3, max_length=len(graph.vertices))
        if len(routes) < 2:
            add("ALT_ROUTES", "fewer than 2 start-finish routes")
        if laps_fuel and orders:
            plan = lap_route(graph)
            if not plan.feasible:
                add("LAP_ROUTE", "no ordered lap route")
            else:
                fp = fuel_plan_for_route(graph, plan.vertices)
                if not fp["feasible"]:
                    add("FUEL_PLAN", "no feasible fuel plan for a full lap")
    blocked = [e.id for e in graph.edges.values() if e.status == "Blocked"]
    if blocked:                                   # a removed edge that WAS a critical bridge
        g2 = graph.copy()
        for b in blocked:
            g2.unblock_edge(b)
        for b in find_bridges(g2):
            if b in blocked:
                add("BRIDGE_REMOVED", f"critical bridge edge {b} is blocked/removed")
    return v
