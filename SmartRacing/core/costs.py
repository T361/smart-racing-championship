"""Cost model: cost(e) = w_d D' + w_t T' + w_f F' + w_r R' + w_o O' (Section 4)."""
import math
from . import rules
from .graph import Graph

PRESETS = rules.PRESETS


class Norm:
    """Reference values; each normalized term lies in about [0,1] on that circuit."""
    def __init__(self, d=1.0, t=1.0, f=1.0, r=1.0, o=1.0):
        self.d, self.t, self.f, self.r, self.o = d or 1.0, t or 1.0, f or 1.0, r or 1.0, o or 1.0

    @classmethod
    def from_graph(cls, g: Graph):
        """Reference values = max distance / base time / fuel use over the circuit's edges (guard 0 -> 1). O(E)."""
        es = list(g.edges.values())
        if not es:
            return cls()
        return cls(max(e.distance for e in es), max(e.base_time for e in es),
                   max(g.fuel_use(e) for e in es))


class CostModel:
    """Scalar edge cost = weighted sum of normalised terms; the SAME object is used for optimising and for displaying costs."""
    def __init__(self, graph, weights="Balanced", norm=None):
        self.g = graph
        self.weights = rules.PRESETS[weights] if isinstance(weights, str) else tuple(weights)
        if min(self.weights) < 0:
            raise ValueError("weights must be non-negative")
        self.norm = norm or Norm.from_graph(graph)
        self._ratio = (None, None)

    def terms(self, e):
        """The five normalised terms (D', T', F', R', O') of one edge under the CURRENT effective state. O(1)."""
        g, n = self.g, self.norm
        oil = e.eff_oil
        obstacle = min(1.0, (0.6 if oil > 0 else 0.0) + (0.4 if e.eff_cap < 1.0 else 0.0))
        return (e.distance / n.d, g.eff_time(e) / n.t, g.fuel_use(e) / n.f,
                (e.difficulty - 1) / 4.0 + rules.OIL_R * oil, obstacle)

    def cost(self, e):
        """cost(e) = w_d D' + w_t T' + w_f F' + w_r R' + w_o O'. Non-negative, O(1)."""
        w = self.weights
        t = self.terms(e)
        return w[0] * t[0] + w[1] * t[1] + w[2] * t[2] + w[3] * t[3] + w[4] * t[4]

    def heuristic_ratio(self):
        """min cost/distance over edges with distance>0 (cached per graph.version).
        0 if any edge has distance 0 and cost 0 (then h=0, documented)."""
        if self._ratio[0] == self.g.version:
            return self._ratio[1]
        ratio = math.inf
        for e in self.g.edges.values():
            c = self.cost(e)
            if e.distance > 0:
                ratio = min(ratio, c / e.distance)
            elif c == 0:
                ratio = 0.0
                break
        if ratio == math.inf:
            ratio = 0.0
        self._ratio = (self.g.version, ratio)
        return ratio

    def heuristic(self, target):
        """A* heuristic h(u) = ratio * euclid(u, target); admissible and consistent (see heuristic_ratio)."""
        r = self.heuristic_ratio()
        g = self.g
        return (lambda u: r * g.euclid(u, target)) if r > 0 else (lambda u: 0.0)
