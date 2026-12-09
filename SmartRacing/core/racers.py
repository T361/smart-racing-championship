"""Racer record and the deterministic strategies (3 opponents + human controller)."""
from .sorting import isort
import math
from dataclasses import dataclass, field
from . import rules
from .costs import CostModel
from .shortest_path import dijkstra, plan_route


@dataclass
class Racer:
    """Racer record: brief's fields plus engine-internal state (route, nitro timer, status)."""
    id: int
    name: str
    is_human: bool
    strategy_type: str
    current_vertex: int
    fuel: float = rules.MAX_FUEL
    nitro_charges: int = rules.INITIAL_NITRO
    lap: int = 1
    next_checkpoint: int = 1
    total_time: float = 0.0
    # ---- engine-internal
    nitro_active_until: float = -1.0
    status: str = "Ready"          # Ready Racing Refuelling Waiting Finished DNF
    lap_start_time: float = 0.0
    lap_times: list = field(default_factory=list)
    route: list = field(default_factory=list)
    route_idx: int = 0
    route_version: int = -1
    t_ready: float = 0.0
    edge: tuple = None             # (src, dst, edge_id, t0, t1, fuel_used)
    collected: set = field(default_factory=set)
    finish_time: float = None
    dnf_reason: str = ""
    message: str = ""
    wait_version: int = -1
    cps_total: int = 0
    last_replan: float = -1.0
    replans: int = 0
    stops: int = 0
    state: dict = field(default_factory=dict)
    strategy: object = None
    color: tuple = (255, 255, 255)

    @property
    def cp_done(self):
        """Checkpoints already completed in the current lap."""
        return self.next_checkpoint - 1

    def nitro_active(self, t):
        """True while a nitro boost is running at time t."""
        return t < self.nitro_active_until


def locate(graph, route, v, cp_done):
    """Smallest index i with route[i]==v and exactly cp_done checkpoints visited in order up to i."""
    cnt = 0
    for i, x in enumerate(route):
        if graph.vertices[x].checkpoint_order == cnt + 1:
            cnt += 1
        if x == v and cnt == cp_done:
            return i
    return None


class Strategy:
    """Shared fixed rules: refuel policy and nitro policy are IDENTICAL for every racer."""
    name = "base"
    manual = False

    # ---- planning (overridden)
    def plan_normal(self, r, eng):
        """Strategy-specific route from the current vertex (list of vertices) or None (wait)."""
        raise NotImplementedError

    def needs_replan(self, r, eng):
        """Should this racer re-plan after the graph changed?"""
        return True

    def refuel_prefers_route(self):
        """Whether the first station on the own route is preferred when refuelling."""
        return True

    # ---- common
    def fuel_need(self, r, eng, route, idx0=0):
        """Fuel needed to reach the next ACTIVE station on `route` (from index idx0), looking past
        the lap boundary through the fixed main route if the lap ends first."""
        g = eng.graph
        seq = list(route[idx0:])
        if r.lap < eng.laps and eng.meta.get("main_route"):
            seq += list(eng.meta["main_route"][1:])
        need = 0.0
        for a, b in zip(seq, seq[1:]):
            e = g.edge_between(a, b, include_blocked=True)
            if e is None:
                break
            need += g.fuel_use(e)
            vb = g.vertices[b]
            if vb.type == "FuelStation" and vb.active:
                break
        return need

    def make_route(self, r, eng):
        """Plan the route (ordered checkpoints) and insert a refuel detour when fuel is low."""
        normal = self.plan_normal(r, eng)
        goal = self.refuel_goal(r, eng, normal)
        if goal is not None and goal != r.current_vertex and not (normal and goal in normal[1:]):
            res = dijkstra(eng.graph, r.current_vertex, goal, eng.dist_model)
            if res.found:
                return res.vertices
        return normal

    def refuel_goal(self, r, eng, route=None):
        """Needed when fuel < 25% OR fuel cannot reach the next station on the planned route.
        Opponents 1/2: first active reachable station on their own route, else nearest.
        Others: nearest reachable (by distance) station."""
        g = eng.graph
        low = r.fuel < rules.LOW_FUEL_FRAC * rules.MAX_FUEL
        if not low and route and len(route) > 1:
            low = self.fuel_need(r, eng, route) * 1.05 > r.fuel
        if not low:
            return None
        v = g.vertices[r.current_vertex]
        if v.type == "FuelStation" and v.active:
            return None
        dist = dijkstra(g, r.current_vertex, None, eng.dist_model).dist_map
        stations = [s for s in g.vertices_of_type("FuelStation") if g.vertices[s].active and s in dist]
        stations = isort(stations, key=lambda s: (dist[s], s))
        if self.refuel_prefers_route() and route:
            on_route = [x for x in route[1:] if x in stations]
            if on_route:
                stations = [on_route[0]] + [s for s in stations if s != on_route[0]]
        for s in stations:
            p = dijkstra(g, r.current_vertex, s, eng.dist_model)
            if p.found and p.fuel <= r.fuel + 1e-9:
                return s
        return None

    def refuel_amount(self, r, eng):
        """At an ACTIVE station: buy to full if < 25%, otherwise enough to reach the next station
        on the remaining route (or the next lap's first one) with a 50% safety margin."""
        room = rules.MAX_FUEL - r.fuel
        if room <= 1e-9:
            return 0.0
        if r.fuel < rules.LOW_FUEL_FRAC * rules.MAX_FUEL:
            return min(rules.REFUEL_MAX, room)
        need = self.fuel_need(r, eng, r.route, r.route_idx) * 1.5 + 3.0
        return max(0.0, min(rules.REFUEL_MAX, room, need - r.fuel))

    def wants_nitro(self, r, eng, e):
        """Fixed nitro rule (identical for all bots): long, easy road and comfortable fuel."""
        return (r.nitro_charges > 0 and not r.nitro_active(eng.time)
                and e.base_time >= rules.NITRO_MIN_EDGE_TIME
                and e.difficulty <= rules.NITRO_MAX_DIFFICULTY and not e.eff_blocked
                and r.fuel >= rules.NITRO_MIN_FUEL)


class MainRouteFollower(Strategy):
    """Opponent 1: fixed main route + fixed detour table; otherwise wait/recover."""
    name = "Main-route follower"

    def route_for(self, r, eng):
        """The fixed lap route this opponent follows."""
        return eng.meta["main_route"]

    def plan_normal(self, r, eng):
        """Strategy-specific route from the current vertex (list of vertices) or None (wait)."""
        g, meta = eng.graph, eng.meta
        route = self.route_for(r, eng)
        cur = r.current_vertex
        i = locate(g, route, cur, r.cp_done)
        if cur == g.start_vertex() and r.lap == 1 and r.cp_done == 0 and i is None:
            seq = [cur] + list(route)                      # start connector S -> finish line
        elif i is None:
            alt = self.route_for_alt(r, eng)
            j = locate(g, alt, cur, r.cp_done) if alt is not route else None
            if j is not None:
                seq = alt[j:]
            else:                                          # off-route: rejoin at next required checkpoint
                tgt = g.checkpoint_vertex(r.next_checkpoint) if r.next_checkpoint <= eng.n_cp else g.finish_vertex()
                p = dijkstra(g, cur, tgt, eng.dist_model)
                if not p.found:
                    return None
                k = locate(g, route, tgt, r.next_checkpoint if r.next_checkpoint <= eng.n_cp else 0)
                if r.next_checkpoint > eng.n_cp:
                    k = len(route) - 1
                seq = p.vertices + (list(route[k + 1:]) if k is not None else [])
        else:
            seq = list(route[i:])
        if len(seq) < 2:
            return seq
        e = g.edge_between(seq[0], seq[1])
        if e is None:                                      # next road closed: fixed detour table
            det = meta["detours"].get((seq[0], seq[1]))
            if det and all(g.edge_between(a, b) for a, b in zip(det, det[1:])):
                seq = list(det) + seq[2:]
            else:
                return None                                # wait / recover
        return seq

    def route_for_alt(self, r, eng):
        """Fallback fixed route used to re-locate after a closure."""
        return eng.meta["main_route"]

    def needs_replan(self, r, eng):
        """Should this racer re-plan after the graph changed?"""
        if r.route_idx + 1 >= len(r.route):
            return True
        return eng.graph.edge_between(r.route[r.route_idx], r.route[r.route_idx + 1]) is None


class ShortcutTaker(MainRouteFollower):
    """Opponent 2: designated shortcut whenever open and legal; falls back to the main route."""
    name = "Shortcut taker"

    def route_for(self, r, eng):
        """The fixed lap route this opponent follows."""
        sc = eng.meta.get("bot_shortcut_edge")
        if sc is not None and not eng.graph.edges[sc].eff_blocked and eng.meta.get("shortcut_route"):
            return eng.meta["shortcut_route"]
        return eng.meta["main_route"]

    def route_for_alt(self, r, eng):
        """Fallback fixed route used to re-locate after a closure."""
        return eng.meta["main_route"]

    def needs_replan(self, r, eng):
        """Should this racer re-plan after the graph changed?"""
        sc = eng.meta.get("bot_shortcut_edge")
        is_open = sc is not None and not eng.graph.edges[sc].eff_blocked
        if r.state.get("sc_open") != is_open:
            r.state["sc_open"] = is_open
            return True
        return super().needs_replan(r, eng)


class MinDistanceRouter(Strategy):
    """Opponent 3: min total distance, checkpoint-ordered Dijkstra, recomputed on every change."""
    name = "Min-distance router"

    def plan_normal(self, r, eng):
        """Strategy-specific route from the current vertex (list of vertices) or None (wait)."""
        g = eng.graph
        plan = plan_route(g, eng.dist_model, r.current_vertex, r.cp_done, eng.n_cp, g.finish_vertex(), "dijkstra")
        return plan.vertices if plan.feasible and len(plan.vertices) > 0 else None

    def refuel_prefers_route(self):
        """Whether the first station on the own route is preferred when refuelling."""
        return False


class HumanController(Strategy):
    """Human: autopilot follows the recommended (preset-cost A*) route; manual mode lets the
    player choose edges at vertices.  Obeys exactly the same engine constraints."""
    name = "Human"

    def __init__(self, preset="Balanced", manual=False):
        self.preset, self.manual = preset, manual
        self.queued_nitro = False

    def plan_normal(self, r, eng):
        """Strategy-specific route from the current vertex (list of vertices) or None (wait)."""
        if self.manual:
            return None
        g = eng.graph
        plan = plan_route(g, CostModel(g, self.preset, eng.norm), r.current_vertex, r.cp_done, eng.n_cp,
                          g.finish_vertex(), "astar")
        return plan.vertices if plan.feasible else None

    def refuel_prefers_route(self):
        """Whether the first station on the own route is preferred when refuelling."""
        return False

    def wants_nitro(self, r, eng, e):
        """Fixed nitro rule (identical for all bots): long, easy road and comfortable fuel."""
        if self.queued_nitro and r.nitro_charges > 0 and not r.nitro_active(eng.time):
            self.queued_nitro = False                  # player pressed N: use a charge at the next road
            return True
        return False if self.manual else super().wants_nitro(r, eng, e)


class PlanFollower(Strategy):
    """Replays a precomputed plan (route + {vertex: units to buy}) -- used by validate_plan."""
    name = "Plan follower"

    def __init__(self, route, buys, nitro_at=()):
        self.fixed, self.buys, self.nitro_at = list(route), dict(buys), set(nitro_at)

    def make_route(self, r, eng):
        """Plan the route (ordered checkpoints) and insert a refuel detour when fuel is low."""
        i = locate(eng.graph, self.fixed, r.current_vertex, r.cp_done)
        return self.fixed[i:] if i is not None else None

    def plan_normal(self, r, eng):
        """Strategy-specific route from the current vertex (list of vertices) or None (wait)."""
        return self.make_route(r, eng)

    def needs_replan(self, r, eng):
        """Should this racer re-plan after the graph changed?"""
        return False

    def refuel_amount(self, r, eng):
        """Units to buy at an active station (human uses the player's choice in manual mode)."""
        return self.buys.get(r.route_idx, 0.0)      # buys keyed by index into the fixed route

    def wants_nitro(self, r, eng, e):
        """Fixed nitro rule (identical for all bots): long, easy road and comfortable fuel."""
        return r.route_idx in self.nitro_at and super().wants_nitro(r, eng, e)


def make_racers(track, start_vertex, human_preset="Balanced", human_manual=False, with_human=True):
    """Standard grid: id 0 human (autopilot), 1..3 deterministic opponents."""
    cols = [(255, 214, 10), (230, 57, 70), (80, 200, 120), (90, 160, 255)]
    spec = [(0, "You", True, HumanController(human_preset, human_manual), "Human"),
            (1, "Main Mike", False, MainRouteFollower(), "Main-route follower"),
            (2, "Shortcut Sue", False, ShortcutTaker(), "Shortcut taker"),
            (3, "Direct Dan", False, MinDistanceRouter(), "Min-distance router")]
    out = []
    for id_, name, human, strat, st in spec:
        if human and not with_human:
            continue
        r = Racer(id_, name, human, st, start_vertex)
        r.strategy, r.color = strat, cols[id_]
        out.append(r)
    return out
