"""Act 1: BFS and iterative DFS.  All functions accept counters and an optional observer."""
from .sorting import isort
import time
from collections import deque
from .counters import Counters


def bfs(graph, source, target=None, counters=None, observer=None, stop_early=True):
    """Queue-based BFS. Minimises EDGE COUNT only (not distance/time/cost). O(V+E), O(V) space.
    Returns dict(reachable=set, parent=dict, parent_edge=dict, dist=dict, path=[...] or None,
    unreachable=bool)."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()                 # timed region includes visited/parent array setup
    parent, pedge, dist = {source: None}, {source: None}, {source: 0}
    q = deque([source])
    c.visited += 1
    if observer is not None:
        observer({"algo": "BFS", "kind": "visit", "vertex": source, "queue": list(q), "visited": set(parent)})
    while q:
        u = q.popleft()
        c.expanded += 1
        if observer is not None:
            observer({"algo": "BFS", "kind": "pop", "vertex": u, "queue": list(q), "visited": set(parent)})
        if stop_early and target is not None and u == target:
            break
        for e, v in graph.neighbors(u):
            c.examined_edges += 1
            if v not in parent:
                parent[v], pedge[v], dist[v] = u, e.id, dist[u] + 1
                c.visited += 1
                q.append(v)
                if observer is not None:
                    observer({"algo": "BFS", "kind": "discover", "vertex": v, "edge": e.id, "queue": list(q), "visited": set(parent)})
    path = None
    if target is not None and target in parent:
        path, x = [], target
        while x is not None:
            path.append(x)
            x = parent[x]
        path.reverse()
    c.wall_time_ns += time.perf_counter_ns() - t0
    return {"reachable": set(parent), "parent": parent, "parent_edge": pedge, "dist": dist,
            "path": path, "unreachable": target is not None and target not in parent}


def reachable_checkpoints(graph, source, counters=None):
    """Checkpoints reachable from source as [(order, vertex)] using BFS. O(V+E)."""
    r = bfs(graph, source, counters=counters)["reachable"]
    return isort((graph.vertices[v].checkpoint_order, v) for v in r if graph.vertices[v].checkpoint_order)


def dfs(graph, source=None, counters=None, observer=None, respect_direction=True):
    """Iterative DFS over all vertices (no recursion limit). Returns discovery/finish times,
    order, parent, cycle flag (back edge via a DIFFERENT edge id than the parent edge, so parallel
    edges form a cycle) and the list of cycle-closing edge ids.
    respect_direction=False treats every edge as undirected (undirected cycle semantics).
    O(V+E) time, O(V) space."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    disc, fin, parent, order, cyc_edges = {}, {}, {}, [], []
    cyc_set = set()
    onstack = set()
    clock = 0
    roots = [source] if source is not None else list(graph.vertices)
    for root in roots:
        if root in disc:
            continue
        clock += 1
        disc[root], parent[root] = clock, (None, None)
        order.append(root)
        c.visited += 1
        onstack.add(root)
        stack = [(root, iter(_arcs(graph, root, respect_direction)))]
        if observer is not None:
            observer({"algo": "DFS", "kind": "discover", "vertex": root, "stack": [root]})
        while stack:
            u, it = stack[-1]
            advanced = False
            for e, v in it:
                c.examined_edges += 1
                if v not in disc:
                    clock += 1
                    disc[v], parent[v] = clock, (u, e.id)
                    order.append(v)
                    c.visited += 1
                    onstack.add(v)
                    stack.append((v, iter(_arcs(graph, v, respect_direction))))
                    if observer is not None:
                        observer({"algo": "DFS", "kind": "discover", "vertex": v, "edge": e.id, "stack": [s[0] for s in stack]})
                    advanced = True
                    break
                if e.id != parent[u][1]:
                    if (respect_direction and v in onstack) or (not respect_direction):
                        if e.id not in cyc_set:
                            cyc_set.add(e.id)
                            cyc_edges.append(e.id)
                            if observer is not None:
                                observer({"algo": "DFS", "kind": "cycle", "vertex": v, "edge": e.id})
            if not advanced:
                clock += 1
                fin[u] = clock
                onstack.discard(u)
                c.expanded += 1
                stack.pop()
                if observer is not None:
                    observer({"algo": "DFS", "kind": "finish", "vertex": u, "stack": [s[0] for s in stack]})
    c.wall_time_ns += time.perf_counter_ns() - t0
    return {"disc": disc, "fin": fin, "order": order, "parent": parent,
            "has_cycle": bool(cyc_edges), "cycle_edges": cyc_edges}


def _arcs(graph, u, respect_direction):
    if respect_direction:
        return graph.neighbors(u)
    return ((graph.edges[eid], graph.edges[eid].other(u)) for eid in graph.adj[u]
            if not graph.edges[eid].eff_blocked)


def has_cycle(graph, respect_direction=False):
    """True if the graph has a cycle (undirected semantics unless respect_direction). One DFS, O(V+E)."""
    return dfs(graph, respect_direction=respect_direction)["has_cycle"]


def connected_components(graph, counters=None):
    """Undirected components (directions ignored, blocked edges ignored)."""
    seen, comps = set(), []
    for s in list(graph.vertices):
        if s in seen:
            continue
        comp, stack = [], [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            comp.append(u)
            for e, v in _arcs(graph, u, False):
                if counters:
                    counters.examined_edges += 1
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        comps.append(isort(comp))
    return comps


def find_bridges(graph):
    """Bridges of the undirected graph via DFS low-link (iterative). Parallel edges are not bridges."""
    disc, low, bridges, t = {}, {}, [], 0
    for root in list(graph.vertices):
        if root in disc:
            continue
        t += 1
        disc[root] = low[root] = t
        stack = [(root, None, iter(_arcs(graph, root, False)))]
        while stack:
            u, pe, it = stack[-1]
            moved = False
            for e, v in it:
                if e.id == pe:
                    continue
                if v not in disc:
                    t += 1
                    disc[v] = low[v] = t
                    stack.append((v, e.id, iter(_arcs(graph, v, False))))
                    moved = True
                    break
                low[u] = min(low[u], disc[v])
            if not moved:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if low[u] > disc[p]:
                        bridges.append(pe)
    return isort(bridges)


def dead_ends(graph, finish=None):
    """Brief's definition: a non-mandatory vertex from which the finish cannot be reached
    without reversing.  v is a dead end iff, for EVERY edge e that can bring a racer into v,
    the finish is unreachable from v once e is removed.  O(V * deg * (V+E))."""
    finish = finish if finish is not None else graph.finish_vertex()
    res = []
    for v in list(graph.vertices):
        vx = graph.vertices[v]
        if vx.type in ("Start", "Finish") or vx.checkpoint_order:
            continue
        arrivals = [e for eid in graph.adj[v] for e in [graph.edges[eid]]
                    if not (e.directed and e.src == v)]
        if not arrivals:
            continue
        if all(not _reach_without(graph, v, finish, e.id) for e in arrivals):
            res.append(v)
    return res


def _reach_without(graph, s, t, banned):
    seen, q = {s}, deque([s])
    while q:
        u = q.popleft()
        if u == t:
            return True
        for e, v in graph.neighbors(u, include_blocked=True):
            if e.id != banned and v not in seen:
                seen.add(v)
                q.append(v)
    return False


def enumerate_routes(graph, source, target, main_edges=None, max_routes=20, max_length=None,
                     counters=None):
    """Bounded DFS over SIMPLE paths. Returns (routes, truncated). An alternative differs from
    main_edges (set of edge ids) by >= 1 edge.  Worst case exponential -> limits are mandatory."""
    max_length = max_length or len(graph.vertices)
    routes, truncated = [], False
    seen = {source}
    path_v, path_e = [source], []
    stack = [iter(list(graph.neighbors(source)))]
    while stack:
        advanced = False
        for e, v in stack[-1]:
            if counters:
                counters.examined_edges += 1
            if v in seen or len(path_e) + 1 > max_length:
                if v not in seen:
                    truncated = True
                continue
            path_v.append(v)
            path_e.append(e.id)
            if v == target:
                if main_edges is None or set(path_e) != set(main_edges):
                    routes.append((list(path_v), list(path_e)))
                    if len(routes) >= max_routes:
                        return routes, True
                path_v.pop()
                path_e.pop()
                continue
            seen.add(v)
            stack.append(iter(list(graph.neighbors(v))))
            advanced = True
            break
        if not advanced:
            stack.pop()
            if path_v:
                x = path_v.pop()
                seen.discard(x)
                if path_e:
                    path_e.pop()
    return routes, truncated
