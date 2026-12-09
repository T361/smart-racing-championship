"""Discrete-event race simulation.  The UI advances it with advance_to(t) in small ticks; headless
runs call run().  BOTH use the same event loop, so they are identical bit for bit.

Order inside one time step t (documented, tested):
  1. pop and apply EVERY event with trigger time <= t in heap order (time, priority, seq);
  2. wake Waiting racers if the graph version changed;
  3. racers whose action is due at t act in racer-id order (arrive -> checkpoint/lap/pickup/
     station -> depart); each racer re-plans AT MOST ONCE per step.
Cars already on an edge finish it (edge state is sampled when the traversal starts).
Racers do not collide (graph-based simulation).
"""
import math
from . import rules
from .costs import CostModel, Norm
from .events import EventQueue
from .scoring import rank_race
from .sorting import isort, merge_sort

EPS = 1e-9


class RaceEngine:
    """Event-driven race simulation shared by the UI tick loop, headless runs, tests and experiments."""
    def __init__(self, track, racers, laps=None, time_limit=None, events=None, race_id=1,
                 use_track_events=True):
        self.track = track
        self.graph = track.graph.copy()
        self.meta = track.meta
        self.n_cp = len(self.graph.checkpoint_orders())
        self.norm = Norm.from_graph(self.graph)
        self.dist_model = CostModel(self.graph, (1, 0, 0, 0, 0), self.norm)
        self.laps = laps or track.meta.get("laps", rules.LAPS)
        self.time_limit = time_limit or track.meta.get("time_limit", rules.TIME_LIMIT)
        self.race_id = race_id
        self.events = EventQueue(self.graph)
        script = events if events is not None else (track.events if use_track_events else [])
        self.events.load_script(script)
        self.racers = isort(racers, key=lambda x: x.id)      # id order = action order
        self.time = 0.0
        self.log = []
        self.steps = 0
        self.watchdog = False
        self.human_manual = False
        self.banners = []                      # (time, text) for the HUD
        self.pending_station = {}
        start = self.graph.start_vertex()
        for r in racers:
            r.current_vertex, r.fuel, r.nitro_charges = start, rules.MAX_FUEL, rules.INITIAL_NITRO
            r.lap, r.next_checkpoint, r.status, r.t_ready = 1, 1, "Ready", 0.0
        self._wanted_nitro_bonus = None

    # ------------------------------------------------------------------ logging
    def _log(self, kind, rid, msg):
        self.log.append((round(self.time, 3), kind, rid, msg))

    # ------------------------------------------------------------------ main loop
    @property
    def active(self):
        """Racers that have neither finished nor DNF'd."""
        return [r for r in self.racers if r.status not in ("Finished", "DNF")]

    def done(self):
        """True when every racer is Finished or DNF."""
        return not self.active

    def _next_time(self):
        cands = []
        et = self.events.peek_time()
        if et is not None:
            cands.append(et)
        cands += [r.t_ready for r in self.racers if r.status not in ("Finished", "DNF", "Waiting") and r.t_ready is not None]
        return min(cands) if cands else None

    def advance_to(self, target):
        """Process every event/racer action with time <= target (same loop for UI ticks and headless runs)."""
        while not self.done():
            nt = self._next_time()
            if nt is None or nt > target + EPS:
                break
            nt = max(nt, self.time)
            self.time = nt
            self._step(nt)
            self.steps += 1
            if self.steps > rules.MAX_SIM_STEPS:
                self.watchdog = True
                for r in self.active:
                    self._dnf(r, "watchdog: step limit")
                break
        if not self.done():
            self.time = max(self.time, min(target, self.time_limit))
        return self.time

    def run(self):
        """Headless: event-driven until everyone finishes/DNFs or the time limit passes."""
        self.advance_to(self.time_limit)
        self.finalize()
        return self

    def finalize(self):
        """Mark racers still running at the time limit as Unfinished."""
        for r in self.racers:
            if r.status not in ("Finished", "DNF"):
                r.total_time = self.time_limit
                r.message = "Time limit"
                r.status_final = "Unfinished"

    # ------------------------------------------------------------------ one time step
    def _step(self, t):
        g = self.graph
        for r in self.racers:
            if r.status not in ("Finished", "DNF"):
                r.total_time = t                       # live elapsed time (waiting counts)
        v0 = g.version
        while True:
            due = self.events.pop_due(t)
            if not due:
                break
            for ev in due:
                msg = self.events.apply(ev, t)
                if msg:
                    self.banners.append((t, msg))
                    self._log("event", -1, msg)
        # wake waiting racers when the graph changed
        for r in self.racers:
            if r.status == "Waiting" and not r.state.get("await_input") and g.version != r.wait_version:
                r.status, r.t_ready = "Ready", t
        for r in self.racers:
            if r.status in ("Finished", "DNF", "Waiting") or r.t_ready is None or r.t_ready > t + EPS:
                continue
            self._act(r, t)
        # permanent disconnection: waiting racers and no future events -> DNF
        if self.events.live_count() == 0:
            for r in self.racers:
                if r.status == "Waiting" and not r.state.get("await_input"):
                    self._dnf(r, "permanently disconnected (no route, no future reopening)")

    def _dnf(self, r, why):
        r.status, r.dnf_reason, r.message = "DNF", why, "DNF: " + why
        r.total_time = self.time
        r.t_ready = None
        r.edge = None
        self._log("dnf", r.id, why)
        self.banners.append((self.time, f"{r.name} DNF: {why}"))

    # ------------------------------------------------------------------ racer actions
    def _act(self, r, t):
        g = self.graph
        if r.status == "Racing":
            src, dst, eid, t0, t1, fu = r.edge
            r.current_vertex, r.edge = dst, None
            r.route_idx += 1
            self._arrive(r, t, dst)
            if r.status in ("Finished", "DNF", "Refuelling"):
                return
        elif r.status == "Refuelling":
            r.status = "Ready"
        self._depart(r, t)

    def _arrive(self, r, t, v):
        g = self.graph
        vx = g.vertices[v]
        if vx.checkpoint_order is not None and vx.checkpoint_order == r.next_checkpoint:
            r.next_checkpoint += 1
            r.cps_total += 1
            self._log("checkpoint", r.id, f"cp{vx.checkpoint_order}")
        if vx.type == "Finish" and r.next_checkpoint == self.n_cp + 1:
            lt = round(t - r.lap_start_time, rules.T_ROUND)
            r.lap_times.append(lt)
            self._log("lap", r.id, f"lap {r.lap} done {lt}")
            r.lap_start_time = t
            r.collected.clear()
            if r.lap >= self.laps:
                r.status, r.finish_time, r.total_time, r.t_ready = "Finished", t, t, None
                r.message = "Finished"
                self._log("finish", r.id, f"finished t={t}")
                return
            r.lap += 1
            r.next_checkpoint = 1
            r.route_version = -1                         # force a plan for the new lap
        if vx.type == "NitroPickup" and vx.active and v not in r.collected and r.nitro_charges < rules.MAX_NITRO:
            r.nitro_charges += 1
            r.collected.add(v)
            self.events.collect_nitro_bonus(v)
            self._log("nitro", r.id, f"collected at {v}")
        if vx.type == "FuelStation" and vx.active:
            self._station(r, t, v)

    def _station(self, r, t, v):
        if r.strategy.manual and r.is_human:
            amt = None
            r.state["at_station"] = v
            if amt is None:
                r.status, r.t_ready = "Waiting", None
                r.state["await_station"] = True
                r.state["await_input"] = True
                r.message = "At fuel station: choose amount (+/- then Enter)"
                return
        amt = r.strategy.refuel_amount(r, self)
        self._buy(r, t, amt)

    def _buy(self, r, t, amt):
        amt = max(0.0, min(amt, rules.REFUEL_MAX, rules.MAX_FUEL - r.fuel))
        if amt > EPS:
            r.fuel = min(rules.MAX_FUEL, r.fuel + amt)
            r.status, r.t_ready = "Refuelling", round(t + rules.STOP_TIME, rules.T_ROUND)
            r.stops += 1
            r.message = f"Refuelling +{amt:.0f}"
            self._log("refuel", r.id, f"+{amt:.1f} -> {r.fuel:.1f}")

    # human input hooks -------------------------------------------------------------
    def human_refuel(self, r, amount):
        """Manual mode: buy `amount` fuel (clamped to the rules) and continue."""
        r.state.pop("await_input", None)
        r.state.pop("await_station", None)
        r.status = "Ready"
        r.t_ready = self.time
        self._buy(r, self.time, amount)
        if r.status == "Ready":
            r.t_ready = self.time

    def human_choose(self, r, next_vertex):
        """Manual mode: take the road to next_vertex if it is currently legal; returns False otherwise."""
        e = self.graph.edge_between(r.current_vertex, next_vertex)
        if e is None:
            return False
        r.state.pop("await_input", None)
        r.route, r.route_idx, r.route_version = [r.current_vertex, next_vertex], 0, self.graph.version
        r.status, r.t_ready = "Ready", self.time
        r.state["manual_next"] = True
        return True

    # ------------------------------------------------------------------ departure
    def _depart(self, r, t):
        g = self.graph
        strat = r.strategy
        need_plan = r.route_version == -1 or r.route_idx + 1 >= len(r.route)
        if not need_plan and r.route_version != g.version:
            if strat.needs_replan(r, self):
                need_plan = True
            else:
                r.route_version = g.version
        if r.state.pop("manual_next", False):
            need_plan = False
        if need_plan:                                   # ONE recalculation per racer per step
            r.last_replan = t
            r.replans += 1
            r.state.setdefault('replan_log', []).append(t)
            route = strat.make_route(r, self)
            r.route_version = g.version
            if route is None or len(route) < 2:
                if r.is_human and strat.manual:
                    r.status, r.t_ready = "Waiting", None
                    r.state["await_input"] = True
                    r.message = "Choose next road (arrows / click)"
                    return
                r.status, r.wait_version, r.t_ready = "Waiting", g.version, None
                r.message = "No valid route: waiting for the road to reopen"
                self._log("wait", r.id, "no valid route")
                self.banners.append((t, f"{r.name}: no valid route, waiting"))
                return
            if r.route and r.route != route:
                self._log("reroute", r.id, f"{len(route) - 1} edges from v{r.current_vertex}")
            r.route, r.route_idx = route, 0
        cur, nxt = r.route[r.route_idx], r.route[r.route_idx + 1]
        e = g.edge_between(cur, nxt)
        if e is None:                       # edge closed since planning: re-plan once more
            r.route_version = -1
            if r.state.get("retry_t") == t:
                r.status, r.wait_version, r.t_ready = "Waiting", g.version, None
                return
            r.state["retry_t"] = t
            return self._depart(r, t)
        need = g.fuel_use(e)
        if r.fuel + EPS < need:
            vx = g.vertices[cur]
            if vx.type == "FuelStation" and vx.active and rules.MAX_FUEL - r.fuel > EPS and r.state.get("emerg") != t:
                r.state["emerg"] = t                      # emergency purchase at this station
                self._buy(r, t, min(rules.REFUEL_MAX, rules.MAX_FUEL - r.fuel))
                if r.status == "Refuelling":
                    return
            return self._dnf(r, "out of fuel, no reachable station")
        if strat.wants_nitro(r, self, e):
            r.nitro_charges -= 1
            r.nitro_active_until = round(t + rules.NITRO_DURATION, rules.T_ROUND)
            self._log("nitro_on", r.id, f"edge {e.id}")
        dur, fuel = self._traverse(e, t, r.nitro_active_until)
        r.fuel = max(0.0, r.fuel - fuel)
        t1 = round(t + dur, rules.T_ROUND)
        r.edge = (cur, nxt, e.id, t, t1, fuel)
        r.status, r.t_ready = "Racing", t1
        r.message = ""

    def _traverse(self, e, t, nitro_until):
        """Duration and fuel under the piecewise nitro model (2x fuel on the nitro portion)."""
        T = self.graph.eff_time(e)
        f = self.graph.fuel_use(e)
        rem = max(0.0, nitro_until - t)
        if rem <= 0 or T <= 0:
            return T, f
        cover = rem * rules.NITRO_MULT
        if T <= cover:
            return T / rules.NITRO_MULT, f * rules.NITRO_FUEL_MULT
        frac = cover / T
        return rem + (T - cover), f * (1.0 + (rules.NITRO_FUEL_MULT - 1.0) * frac)

    # ------------------------------------------------------------------ results / display
    def position(self, r, t=None):
        """(x, y, heading) for drawing, interpolated along the current edge."""
        t = self.time if t is None else t
        g = self.graph
        if r.edge:
            s, d, eid, t0, t1, fu = r.edge
            f = 0.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
            a, b = g.vertices[s], g.vertices[d]
            return (a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, math.atan2(b.y - a.y, b.x - a.x))
        v = g.vertices[r.current_vertex]
        return (v.x, v.y, 0.0)

    def rows(self):
        """Per-racer rows (status, time, laps, checkpoints, lap times) for ranking."""
        out = []
        for r in self.racers:
            if r.status == "Finished":
                st, tm = "Finished", r.finish_time
            elif r.status == "DNF":
                st, tm = "DNF", r.total_time
            else:
                st, tm = "Unfinished", self.time_limit if self.time >= self.time_limit - EPS else self.time
            out.append({"id": r.id, "status": st, "time": tm, "laps": len(r.lap_times),
                        "cps": len(r.lap_times) * self.n_cp + (r.next_checkpoint - 1),
                        "lap_times": list(r.lap_times)})
        return out

    def results(self, sort_fn=None):
        """Final ranked RaceResult list via the project's own merge sort and the Section-5 comparator."""
        from .sorting import merge_sort, isort
        return rank_race(self.rows(), self.race_id, sort_fn or merge_sort)

    def standings_live(self):
        """Live order (finished first by time; then by laps/checkpoints) -- uses the same comparator."""
        from .scoring import race_compare
        from .sorting import merge_sort
        rows = self.rows()
        for row in rows:
            if row["status"] == "Unfinished":
                row["status"] = "Unfinished"
        return merge_sort(rows, race_compare)
