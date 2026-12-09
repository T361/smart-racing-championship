"""Seeded synthetic data for the Algorithm Lab and the experiments (never the global RNG)."""
import random
from .graph import Graph


def random_graph(seed, n, edges_per_vertex=2.0, size=1000.0):
    """Random connected geometric graph: a random tree plus extra edges; distance >= euclid."""
    rng = random.Random(seed)
    g = Graph()
    for i in range(n):
        g.add_vertex(i, rng.uniform(0, size), rng.uniform(0, size))
    k = 0

    def add(u, v):
        nonlocal k
        if u == v:
            return
        k += 1
        d = g.euclid(u, v) * rng.uniform(1.0, 1.5)
        g.add_edge(k, u, v, d, d / rng.uniform(30, 70), d * rng.uniform(0.02, 0.05), rng.randint(1, 5))
    for i in range(1, n):
        add(i, rng.randrange(i))
    for _ in range(int(n * (edges_per_vertex - 1.0))):
        add(rng.randrange(n), rng.randrange(n))
    return g


def random_items(seed, m, max_cost=20, max_value=60):
    """Seeded knapsack items (id, cost, value)."""
    rng = random.Random(seed)
    return [(i, rng.randint(1, max_cost), rng.randint(1, max_value)) for i in range(m)]


def random_array(seed, n, hi=99):
    """Seeded integer array for sorting demos."""
    rng = random.Random(seed)
    return [rng.randint(1, hi) for _ in range(n)]
