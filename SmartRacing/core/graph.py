"""Track graph: adjacency lists, in-place dynamic updates, effect store (Sections 3.1-3.5)."""
from .sorting import isort
import math
from dataclasses import dataclass, field
from . import rules

VTYPES = ("Start", "Finish", "Checkpoint", "Intersection", "FuelStation", "NitroPickup", "DeadEnd")
STATUSES = ("Open", "Blocked", "Restricted")
EFFECT_KINDS = ("block", "shortcut_close", "oil", "speed")


@dataclass
class Vertex:
    """Track vertex: id, coordinates, type, checkpoint order, service availability."""
    id: int
    x: float
    y: float
    type: str = "Intersection"
    checkpoint_order: int = None
    active: bool = True


@dataclass
class Edge:
    """Road: attributes from the brief plus the EFFECTIVE state recomputed from active effects."""
    id: int
    src: int
    dst: int
    distance: float
    base_time: float
    fuel_cost: float
    difficulty: int = 1
    status: str = "Open"
    is_shortcut: bool = False
    directed: bool = False
    speed_cap: float = 1.0            # base cap used when status == Restricted
    # ---- effective state, recomputed from ALL active effects (Section 3.5)
    eff_blocked: bool = False
    eff_oil: float = 0.0              # MAX over active oil spills
    eff_cap: float = 1.0              # MIN over active speed restrictions / base cap

    def other(self, u):
        """The endpoint of this edge that is not u."""
        return self.dst if u == self.src else self.src


@dataclass
class Effect:
    """One temporary effect (oil, speed cap, blockage, shortcut closure) with its own id and expiry."""
    id: int
    edge_id: int
    kind: str
    magnitude: float
    expires_at: float = None


class Graph:
    """Adjacency-list track graph with O(1) in-place updates and a version counter. O(V+E) memory."""
    def __init__(self):
        self.vertices = {}
        self.edges = {}
        self.adj = {}                 # vertex id -> list of edge ids incident (both ends)
        self.version = 0
        self.effects = {}
        self._edge_effects = {}       # edge id -> set(effect id)
        self._next_effect = 1
        self.corrections = []         # log of auto-corrected distances

    # ------------------------------------------------------------ construction
    def add_vertex(self, id, x, y, type="Intersection", checkpoint_order=None, active=True):
        """Insert a vertex (unique id, valid type). O(1)."""
        if id in self.vertices:
            raise ValueError(f"duplicate vertex {id}")
        if type not in VTYPES:
            raise ValueError(f"bad vertex type {type}")
        self.vertices[id] = Vertex(id, float(x), float(y), type, checkpoint_order, active)
        self.adj[id] = []
        self.version += 1
        return self.vertices[id]

    def euclid(self, u, v):
        """Straight-line distance between two vertices (A* lower bound). O(1)."""
        a, b = self.vertices[u], self.vertices[v]
        return math.hypot(a.x - b.x, a.y - b.y)

    def add_edge(self, id, src, dst, distance, base_time, fuel_cost, difficulty=1,
                 status="Open", is_shortcut=False, directed=False, speed_cap=1.0, strict=False):
        """Insert and validate a road (endpoints, non-negative values, difficulty 1..5, distance >= euclid; auto-corrected and logged). O(1)."""
        if id in self.edges:
            raise ValueError(f"duplicate edge {id}")
        if src not in self.vertices or dst not in self.vertices:
            raise ValueError("edge endpoint does not exist")
        if src == dst:
            raise ValueError("self-loops are rejected")
        if distance < 0 or base_time < 0 or fuel_cost < 0:
            raise ValueError("negative edge attribute")
        if difficulty not in (1, 2, 3, 4, 5):
            raise ValueError("difficulty must be 1..5")
        if status not in STATUSES:
            raise ValueError("bad status")
        e_d = self.euclid(src, dst)
        if distance < e_d - 1e-9:           # A* precondition distance >= euclid
            if strict:
                raise ValueError("distance < euclid (A* admissibility)")
            self.corrections.append((id, distance, e_d))
            distance = e_d
        e = Edge(id, src, dst, float(distance), float(base_time), float(fuel_cost),
                 int(difficulty), status, bool(is_shortcut), bool(directed), float(speed_cap))
        self.edges[id] = e
        self.adj[src].append(id)
        self.adj[dst].append(id)
        self._refresh(id)
        self.version += 1
        return e

    # ------------------------------------------------------------ queries
    def neighbors(self, u, include_blocked=False):
        """Yield (edge, v) for every edge traversable FROM u (direction + status respected)."""
        for eid in self.adj[u]:
            e = self.edges[eid]
            if e.directed and e.src != u:
                continue
            if e.eff_blocked and not include_blocked:
                continue
            yield e, e.dst if e.src == u else e.src

    def edge_between(self, u, v, include_blocked=False):
        """Cheapest-id traversable edge u->v (deterministic), or None."""
        best = None
        for e, w in self.neighbors(u, include_blocked):
            if w == v and (best is None or e.id < best.id):
                best = e
        return best

    def checkpoint_vertex(self, order):
        """Vertex holding mandatory checkpoint number `order`, or None. O(V)."""
        for v in self.vertices.values():
            if v.checkpoint_order == order:
                return v.id
        return None

    def checkpoint_orders(self):
        """Sorted list of all checkpoint orders. O(V log V)."""
        return isort(v.checkpoint_order for v in self.vertices.values() if v.checkpoint_order)

    def vertices_of_type(self, t):
        """Ids of all vertices of a type, in insertion order. O(V)."""
        return [v.id for v in self.vertices.values() if v.type == t]

    def finish_vertex(self):
        """The Finish (lap boundary) vertex or None."""
        f = self.vertices_of_type("Finish")
        return f[0] if f else None

    def start_vertex(self):
        """The Start vertex or None."""
        s = self.vertices_of_type("Start")
        return s[0] if s else None

    # ------------------------------------------------------------ effective state
    def speed_mult(self, e):
        """Effective speed multiplier = min(speed cap, 1/(1+0.25*oil))."""
        oil_mult = 1.0 / (1.0 + rules.OIL_SLOW * e.eff_oil)
        return min(e.eff_cap, oil_mult)

    def eff_time(self, e):
        """Effective travel time = baseTime / speed multiplier."""
        return e.base_time / self.speed_mult(e)

    def fuel_use(self, e):
        """Fuel for one traversal = fuelCost * (1 + 0.1*(difficulty-1))."""
        return e.fuel_cost * (1.0 + rules.FUEL_DIFF_STEP * (e.difficulty - 1))

    def _refresh(self, eid):
        """Recompute effective state from base status + ALL active effects (documented order):
        blocked = base Blocked OR any block/shortcut_close effect; oil = MAX; cap = MIN."""
        e = self.edges[eid]
        blocked = e.status == "Blocked"
        oil = 0.0
        cap = e.speed_cap if e.status == "Restricted" else 1.0
        for xid in self._edge_effects.get(eid, ()):
            x = self.effects[xid]
            if x.kind in ("block", "shortcut_close"):
                blocked = True
            elif x.kind == "oil":
                oil = max(oil, x.magnitude)
            elif x.kind == "speed":
                cap = min(cap, x.magnitude)
        e.eff_blocked, e.eff_oil, e.eff_cap = blocked, oil, cap

    def add_effect(self, edge_id, kind, magnitude=1.0, expires_at=None):
        """Register an independent temporary effect and recompute the edge's effective state. O(#effects on the edge)."""
        if edge_id not in self.edges:
            raise KeyError(edge_id)
        if kind not in EFFECT_KINDS:
            raise ValueError(kind)
        x = Effect(self._next_effect, edge_id, kind, magnitude, expires_at)
        self._next_effect += 1
        self.effects[x.id] = x
        self._edge_effects.setdefault(edge_id, set()).add(x.id)
        self._refresh(edge_id)
        self.version += 1
        return x.id

    def remove_effect(self, effect_id):
        """Remove one effect by id; the remaining effects are re-applied (never erases another). Returns False if already gone."""
        x = self.effects.pop(effect_id, None)
        if x is None:
            return False
        self._edge_effects[x.edge_id].discard(effect_id)
        self._refresh(x.edge_id)
        self.version += 1
        return True

    def effects_on(self, edge_id, kind=None):
        """Active effects on an edge (optionally one kind), ordered by id."""
        return isort((self.effects[i] for i in self._edge_effects.get(edge_id, ())
                       if kind is None or self.effects[i].kind == kind), key=lambda x: x.id)

    # ------------------------------------------------------------ O(1) dynamic updates
    def block_edge(self, eid):
        """Permanently set the base status Blocked (O(1), bumps version); routing skips the edge."""
        self.edges[eid].status = "Blocked"
        self._refresh(eid)
        self.version += 1

    def unblock_edge(self, eid):
        """Set the base status back to Open (O(1), bumps version)."""
        self.edges[eid].status = "Open"
        self._refresh(eid)
        self.version += 1

    def set_restricted(self, eid, speed_cap=rules.RESTRICTED_CAP):
        """Mark an edge Restricted: traversable but slower (speed cap). O(1)."""
        e = self.edges[eid]
        e.status, e.speed_cap = "Restricted", speed_cap
        self._refresh(eid)
        self.version += 1

    def set_vertex_active(self, vid, active):
        """Activate/deactivate a service vertex without rebuilding anything. O(1)."""
        self.vertices[vid].active = bool(active)
        self.version += 1

    # ------------------------------------------------------------ (de)serialisation
    def to_dict(self):
        """Plain-dict form (JSON-ready) of the base graph."""
        return {
            "vertices": [{"id": v.id, "x": v.x, "y": v.y, "type": v.type,
                          "checkpointOrder": v.checkpoint_order, "active": v.active}
                         for v in self.vertices.values()],
            "edges": [{"id": e.id, "from": e.src, "to": e.dst, "distance": e.distance,
                       "baseTime": e.base_time, "fuelCost": e.fuel_cost, "difficulty": e.difficulty,
                       "status": e.status, "isShortcut": e.is_shortcut, "directed": e.directed}
                      for e in self.edges.values()],
        }

    @classmethod
    def from_dict(cls, d):
        """Build a Graph from the dict form (inverse of to_dict)."""
        g = cls()
        for v in d["vertices"]:
            g.add_vertex(v["id"], v["x"], v["y"], v["type"], v.get("checkpointOrder"), v.get("active", True))
        for e in d["edges"]:
            g.add_edge(e["id"], e["from"], e["to"], e["distance"], e["baseTime"], e["fuelCost"],
                       e["difficulty"], e.get("status", "Open"), e.get("isShortcut", False),
                       e.get("directed", False))
        return g

    def copy(self):
        """Independent copy of the base graph (effects are not copied)."""
        return Graph.from_dict(self.to_dict())
