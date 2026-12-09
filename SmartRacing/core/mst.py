"""Act 4a: Kruskal's MST with union-find (path compression + union by rank)."""
import time
from .counters import Counters


class UnionFind:
    """Disjoint sets with path compression and union by rank: near-constant amortised find/union."""
    def __init__(self, items):
        self.p = {x: x for x in items}
        self.r = {x: 0 for x in items}

    def find(self, x):
        """Representative of x's set (with path compression)."""
        root = x
        while self.p[root] != root:
            root = self.p[root]
        while self.p[x] != root:                    # path compression
            self.p[x], x = root, self.p[x]
        return root

    def union(self, a, b):
        """Merge two sets by rank; False if they were already joined."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.r[ra] < self.r[rb]:
            ra, rb = rb, ra
        self.p[rb] = ra                              # union by rank
        if self.r[ra] == self.r[rb]:
            self.r[ra] += 1
        return True


def kruskal(vertices, edges, sort_fn, counters=None, observer=None):
    """edges = [(w, u, v, id)].  sort_fn = the project's own merge sort (no builtin sort).
    Returns (mst_edges, total_weight, is_spanning_tree).  If the candidate graph is NOT
    connected the result is a minimum spanning FOREST and is_spanning_tree is False."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    uf = UnionFind(vertices)
    out, total = [], 0.0
    for w, u, v, i in sort_fn(list(edges), lambda a, b: (a[0] > b[0]) - (a[0] < b[0]) or (a[3] > b[3]) - (a[3] < b[3])):
        c.examined_edges += 1
        if uf.union(u, v):
            out.append((w, u, v, i))
            total += w
            if observer:
                observer({"algo": "Kruskal", "kind": "accept", "edge": i, "u": u, "v": v, "weight": w})
        elif observer:
            observer({"algo": "Kruskal", "kind": "reject", "edge": i, "u": u, "v": v, "weight": w})
    c.wall_time_ns += time.perf_counter_ns() - t0
    return out, total, len(out) == len(list(vertices)) - 1
