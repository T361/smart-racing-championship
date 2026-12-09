import random
from core.graph import Graph


def random_graph(seed, n=12, extra=8, directed_frac=0.0, connected=True, size=1000):
    rng = random.Random(seed)
    g = Graph()
    for i in range(n):
        g.add_vertex(i, rng.uniform(0, size), rng.uniform(0, size))
    eid = 0

    def add(u, v):
        nonlocal eid
        if u == v:
            return
        eid += 1
        d = g.euclid(u, v) * rng.uniform(1.0, 1.6) + rng.choice([0, 0, 3])
        g.add_edge(eid, u, v, d, rng.uniform(1, 10), rng.uniform(0.5, 8), rng.randint(1, 5),
                   directed=rng.random() < directed_frac)
    if connected:
        for i in range(1, n):
            add(i, rng.randrange(0, i))
    for _ in range(extra):
        add(rng.randrange(n), rng.randrange(n))
    return g


def line_graph(n):
    g = Graph()
    for i in range(n):
        g.add_vertex(i, i * 10.0, 0.0)
    for i in range(n - 1):
        g.add_edge(i + 1, i, i + 1, 10.0, 1.0, 1.0)
    return g


def bf_dist(g, src, weight):
    """Bellman-Ford oracle (no heap) on traversable arcs."""
    INF = float("inf")
    d = {v: INF for v in g.vertices}
    d[src] = 0.0
    for _ in range(len(g.vertices)):
        ch = False
        for u in g.vertices:
            if d[u] == INF:
                continue
            for e, v in g.neighbors(u):
                if d[u] + weight(e) < d[v] - 1e-12:
                    d[v] = d[u] + weight(e)
                    ch = True
        if not ch:
            break
    return d
