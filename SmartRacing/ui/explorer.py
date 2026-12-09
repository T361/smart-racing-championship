"""Screen 2: Track Explorer / Route Planner.  Every analysis below is a call into core/."""
import math
import os
import pygame
from . import common as C
from .common import Button, text, panel, text_block, draw_tooltip, W, H, Transform
from .menu import BaseScene
from .session import PRESET_ORDER
from core import rules
from core.bfs_dfs import bfs, dfs, connected_components, dead_ends, find_bridges, enumerate_routes, reachable_checkpoints
from core.costs import CostModel, Norm
from core.counters import Counters
from core.planner import plan_resources, validate_plan
from core.shortest_path import dijkstra, astar, plan_route, route_cost
from core.track_gen import generate_track, rejected_demo
from core.track_io import load_track, save_track, generated_path, Track

CANVAS = pygame.Rect(10, 50, 870, 660)
LAYER_COLS = [(255, 255, 255), (255, 90, 90), (90, 220, 120), (90, 170, 255), (255, 200, 60)]


class ExplorerScene(BaseScene):
    def __init__(self, app, key, mode="quick", track=None):
        super().__init__(app)
        self.mode = mode
        self.key = key
        self.sel_mode = "select"
        self.s = app.session.settings
        self.preset = self.s.preset
        self.weights = list(rules.PRESETS["Balanced"])
        self.multi = False
        self.seed = self.s.seed
        self.alt = []
        self.alt_i = 0
        self.last = None
        self.set_track(track or app.session.track(key))
        self.make_buttons()
        self.out = ["Left click = start vertex, right click = destination.", "Pick an algorithm button."]

    # ---------------------------------------------------------------- state
    def set_track(self, tr):
        self.track = tr
        self.g = tr.graph.copy()
        self.norm = Norm.from_graph(self.g)
        self.T = Transform(self.g, CANVAS)
        self.start, self.dest = self.g.start_vertex(), self.g.finish_vertex()
        self.layers, self.marks, self.hl = [], {}, {}
        self.alt, self.alt_i, self.main_path, self.last = [], 0, [], None

    def model(self, w=None):
        return CostModel(self.g, w or (self.preset if not self.multi else tuple(self.weights)), self.norm)

    def clear(self):
        self.layers, self.marks, self.hl = [], {}, {}

    # ---------------------------------------------------------------- buttons
    def make_buttons(self):
        B = []
        x0, x1, y, dy = 900, 1085, 58, 33

        def add(i, col, label, cb, tip=""):
            B.append(Button((x0 if col == 0 else x1, y + i * dy, 175, 29), label, cb, tip))
        add(0, 0, "BFS", lambda: self.run(self.act_bfs), "Breadth-first search: reachability and the path with the fewest EDGES (not the cheapest).")
        add(0, 1, "DFS", lambda: self.run(self.act_dfs), "Depth-first search: components, cycles, bridges and dead ends.")
        add(1, 0, "Dijkstra", lambda: self.run(lambda: self.act_path("dijkstra")), "Optimal path for the displayed scalar cost (non-negative weights).")
        add(1, 1, "A*", lambda: self.run(lambda: self.act_path("astar")), "Heuristic-guided search; same optimal cost, possibly fewer or more expansions.")
        add(2, 0, "Compare Routes", lambda: self.run(self.act_compare), "Side-by-side candidate routes with distance, time, fuel, difficulty and exact scalar cost.")
        add(2, 1, "Presets differ", lambda: self.run(self.act_presets), "Show where Balanced / Speed / Economy / Safety choose different routes.")
        self.b_preset = Button((x0, y + 3 * dy, 175, 29), "", self.cycle_preset, "Cycle the active cost preset.")
        B.append(self.b_preset)
        add(3, 1, "Alt routes", lambda: self.run(self.act_alt), "Bounded DFS enumeration of simple alternative routes (limit 20).")
        add(4, 0, "Resources DP/Greedy", lambda: self.run(self.act_resources), "Knapsack DP vs Greedy nitro pickups, plus the refuel DP plan (validated in the race engine).")
        add(4, 1, "Ordered checkpoints", lambda: self.run(self.act_plan), "Checkpoint-ordered route plan: one search per leg, never skipping a checkpoint.")
        self.b_close = Button((x0, y + 5 * dy, 175, 29), "Toggle closure", self.toggle_closure, "Then click a road to block/unblock it and watch the route update.")
        B.append(self.b_close)
        add(5, 1, "Reset roads", self.reset_roads, "Undo manual closures.")
        add(6, 0, "Multi-objective", self.toggle_multi, "Edit weights live (Challenge 2) and see which route each weighting picks.")
        add(6, 1, "Generate Track", self.generate, "Build a new circuit: MST + extra edges + backtracking, validated; saved as circuit 4.")
        B.append(Button((x0, y + 7 * dy, 50, 29), "-", lambda: self.bump_seed(-1)))
        B.append(Button((x0 + 125, y + 7 * dy, 50, 29), "+", lambda: self.bump_seed(1)))
        self.b_start = Button((x1, y + 7 * dy, 175, 29), "START RACE", self.start_race, "Go to the Racing screen.", color=(60, 110, 50))
        B.append(self.b_start)
        B.append(Button((x0, y + 8 * dy, 175, 29), "Next alt route", self.next_alt))
        B.append(Button((x1, y + 8 * dy, 175, 29), "Back", self.back))
        self.buttons = B
        self.wbtn = []
        for i in range(5):
            self.wbtn.append(Button((330, 530 + i * 24, 24, 20), "-", lambda i=i: self.bump_w(i, -0.05)))
            self.wbtn.append(Button((362, 530 + i * 24, 24, 20), "+", lambda i=i: self.bump_w(i, 0.05)))

    def run(self, fn):
        self.last = fn
        fn()

    def cycle_preset(self):
        self.preset = PRESET_ORDER[(PRESET_ORDER.index(self.preset) + 1) % 4] if self.preset in PRESET_ORDER else "Balanced"
        self.weights = list(rules.PRESETS[self.preset])
        if self.last:
            self.last()

    def toggle_closure(self):
        self.sel_mode = "closure" if self.sel_mode == "select" else "select"
        self.out = ["Closure mode: click a road to block / unblock it." if self.sel_mode == "closure" else "Closure mode off."]

    def reset_roads(self):
        self.g = self.track.graph.copy()
        self.out = ["All roads restored."]
        if self.last:
            self.last()

    def bump_seed(self, d):
        self.seed = max(1, self.seed + d)
        self.s.seed = self.seed

    def bump_w(self, i, d):
        self.weights[i] = round(max(0.0, self.weights[i] + d), 2)
        self.act_multi()

    def toggle_multi(self):
        self.multi = not self.multi
        if self.multi:
            self.run(self.act_multi)
        else:
            self.clear()
            self.out = ["Multi-objective panel closed."]

    def next_alt(self):
        if self.alt:
            self.alt_i = (self.alt_i + 1) % len(self.alt)
            self.show_alt()

    # ---------------------------------------------------------------- actions (all call core/)
    def summary(self, r, m):
        mx = max((self.g.edges[i].difficulty for i in r.edges), default=0)
        return (f"dist {r.distance:.0f}  time {r.time:.1f}s  fuel {r.fuel:.1f}  maxdiff {mx}  cost {route_cost(self.g, m, r.edges):.3f}")

    def act_bfs(self):
        self.clear()
        c = Counters()
        r = bfs(self.g, self.start, self.dest, counters=c, stop_early=False)
        for v in r["reachable"]:
            self.marks[v] = (70, 90, 130)
        cps = reachable_checkpoints(self.g, self.start)
        total = len(self.g.checkpoint_orders())
        self.out = [f"BFS from v{self.start}: {len(r['reachable'])}/{len(self.g.vertices)} vertices reachable.",
                    f"Reachable checkpoints: {len(cps)}/{total}" + ("" if len(cps) == total else "  (some UNREACHABLE)")]
        if r["unreachable"]:
            self.out.append(f"Destination v{self.dest} is UNREACHABLE (blocked / one-way).")
        else:
            self.layers.append((r["path"], LAYER_COLS[0]))
            d = sum(self.g.edge_between(a, b).distance for a, b in zip(r["path"], r["path"][1:]))
            self.out.append(f"Min-edge path: {len(r['path']) - 1} edges, distance {d:.0f}.")
            self.out.append("BFS minimises edge COUNT only - compare with Dijkstra.")
        self.out.append(f"visited {c.visited}  examined edges {c.examined_edges}  (O(V+E))")

    def act_dfs(self):
        self.clear()
        c = Counters()
        r = dfs(self.g, counters=c, respect_direction=False)
        comps = connected_components(self.g)
        de = dead_ends(self.g)
        br = find_bridges(self.g)
        for e in r["cycle_edges"]:
            self.hl[e] = (255, 80, 200)
        for v in de:
            self.marks[v] = C.BAD
        for b in br:
            self.hl[b] = (255, 255, 255)
        self.out = [f"DFS: {len(comps)} component(s); cycle: {'YES' if r['has_cycle'] else 'no'} ({len(r['cycle_edges'])} closing edges, magenta).",
                    f"Dead ends (red rings): {de if de else 'none'}",
                    f"Critical bridge edges (white): {br if br else 'none'}",
                    f"visited {c.visited}  examined {c.examined_edges}"]

    def act_path(self, algo):
        self.clear()
        m = self.model()
        c = Counters()
        r = (dijkstra if algo == "dijkstra" else astar)(self.g, self.start, self.dest, m, counters=c)
        name = "Dijkstra" if algo == "dijkstra" else "A*"
        if not r.found:
            self.out = [f"{name}: destination v{self.dest} unreachable from v{self.start}."]
            return
        self.layers.append((r.vertices, C.PRESET_COL.get(self.preset, (255, 255, 255))))
        self.out = [f"{name} ({'custom' if self.multi else self.preset}) v{self.start} -> v{self.dest}:", self.summary(r, m),
                    f"expanded {c.expanded}  relaxed {c.relaxed}  heap push/pop {c.heap_push}/{c.heap_pop}"]
        if algo == "astar":
            d = dijkstra(self.g, self.start, self.dest, m, counters=Counters())
            self.out.append(f"Dijkstra cost {d.cost:.4f} == A* cost {r.cost:.4f}: {'OK' if abs(d.cost - r.cost) < 1e-9 else 'MISMATCH'}")

    def act_compare(self):
        self.clear()
        m = self.model()
        cands = []
        b = bfs(self.g, self.start, self.dest)
        if b["path"]:
            es = [self.g.edge_between(x, y).id for x, y in zip(b["path"], b["path"][1:])]
            from core.shortest_path import PathResult
            cands.append(("BFS min-edge", b["path"], es))
        for nm, w in (("Dijkstra: distance", (1, 0, 0, 0, 0)), ("Dijkstra: time", (0, 1, 0, 0, 0)), ("Dijkstra: " + (self.preset if not self.multi else "custom"), None)):
            r = dijkstra(self.g, self.start, self.dest, self.model(w) if w else m)
            if r.found:
                cands.append((nm, r.vertices, r.edges))
        if not cands:
            self.out = ["No route exists between the selected vertices."]
            return
        rows = []
        for nm, vs, es in cands:
            d = sum(self.g.edges[i].distance for i in es)
            t = sum(self.g.eff_time(self.g.edges[i]) for i in es)
            f = sum(self.g.fuel_use(self.g.edges[i]) for i in es)
            rows.append((route_cost(self.g, m, es), nm, d, t, f, vs))
        best = min(r[0] for r in rows)
        self.out = ["Candidate            dist  time  fuel   cost (active weights)"]
        for i, (cost, nm, d, t, f, vs) in enumerate(rows):
            self.layers.append((vs, LAYER_COLS[i % 5]))
            self.out.append(f"{'*' if cost == best else ' '}{nm[:19]:19} {d:5.0f} {t:5.1f} {f:5.1f}  {cost:.3f}")
        self.out.append("* = lowest exact scalar cost (the value Dijkstra optimises).")

    def act_presets(self):
        self.clear()
        d = self.track.meta.get("preset_demo")
        if d and self.start == self.g.start_vertex() and self.dest == self.g.finish_vertex():
            self.start, self.dest = d["from"], d["to"]
        paths = {}
        self.out = [f"Presets v{self.start} -> v{self.dest}:      time  fuel  maxdiff"]
        for i, p in enumerate(PRESET_ORDER):
            r = dijkstra(self.g, self.start, self.dest, CostModel(self.g, p, self.norm))
            if not r.found:
                continue
            paths[p] = tuple(r.vertices)
            self.layers.append((r.vertices, C.PRESET_COL[p]))
            mx = max(self.g.edges[e].difficulty for e in r.edges)
            self.out.append(f"{p:9}{r.time:6.1f} {r.fuel:6.1f}   {mx}   via {r.vertices[1:-1][:4]}")
        k = len(set(paths.values()))
        self.out.append(f"{k} distinct routes among 4 presets. Colours: white=Balanced red=Speed green=Economy blue=Safety")

    def act_alt(self):
        self.clear()
        m = self.model()
        main = dijkstra(self.g, self.start, self.dest, m)
        main_e = set(main.edges) if main.found else None
        routes, trunc = enumerate_routes(self.g, self.start, self.dest, main_e, max_routes=rules.MAX_ROUTES)
        self.alt = routes
        self.alt_i = 0
        self.alt_head = f"{len(routes)} alternative simple routes" + (f" (TRUNCATED at the limit of {rules.MAX_ROUTES}/length limit)" if trunc else " (complete)")
        self.main_path = main.vertices if main.found else []
        self.show_alt()

    def show_alt(self):
        self.layers = [(self.main_path, (255, 255, 255))] if getattr(self, "main_path", None) else []
        if self.alt:
            vs, es = self.alt[self.alt_i]
            self.layers.append((vs, (255, 120, 220)))
            d = sum(self.g.edges[i].distance for i in es)
            self.out = [self.alt_head, f"Showing #{self.alt_i + 1}: {len(es)} edges, distance {d:.0f} (magenta); main route white.", "Use 'Next alt route' to cycle."]
        else:
            self.out = [getattr(self, "alt_head", "No alternatives found.")]

    def act_resources(self):
        self.clear()
        p = plan_resources(self.g)
        names = {i: f"v{i}" for i, _, _ in p["items"]}
        self.out = [f"Pickups (cost = scaled detour penalty, benefit = tenths of s saved), budget {p['budget']}:"]
        for i, c, v in p["items"][:5]:
            self.out.append(f"  v{i}: cost {c}  benefit {v}")
        dv, ds = p["dp"]
        gv, gs = p["greedy"]
        self.out.append(f"DP: {dv} {['v%d' % x for x in ds]}   Greedy: {gv} {['v%d' % x for x in gs]}" + ("  (greedy worse)" if gv < dv else "  (equal)"))
        rv, rs = p["recommended"]
        self.out.append(f"Recommended (budget AND nitro capacity {p['capacity']}): {['v%d' % x for x in rs]}")
        fp = p["refuel"]
        self.out.append("Refuel DP: " + (("buy " + ", ".join(f"{a:.0f}@v{fp['stop_vertices'][j]}" for j, a in fp["buys"].items()) + f"; stop time {fp['stop_time']:.0f}s") if fp["feasible"] else "INFEASIBLE") if fp["buys"] or not fp["feasible"] else "Refuel DP: no stop needed on one lap.")
        v = validate_plan(Track(self.track.name, self.g, self.track.meta), p["final_route"], p["buys_by_index"], fp["stop_time"])
        self.out.append(f"validate_plan in race engine: {'OK, no DNF, fuel/time match' if v['ok'] and v.get('fuel_match', True) else 'FAILED ' + str(v['violations'])}")
        self.layers.append((p["final_route"], (90, 220, 120)))
        for i in rs:
            self.marks[i] = C.GOOD

    def act_plan(self):
        self.clear()
        m = self.model()
        n = len(self.g.checkpoint_orders())
        plan = plan_route(self.g, m, self.start, 0, n, self.g.finish_vertex())
        if not plan.feasible:
            self.out = [f"No ordered route: leg to v{plan.failed_target} impossible."]
            return
        self.layers.append((plan.vertices, C.PRESET_COL.get(self.preset, (255, 255, 255))))
        self.out = [f"Ordered plan from v{self.start}: {len(plan.legs)} legs (cp1..cp{n}, finish).", f"total {self.summary(plan, m)}"]
        for t, r in plan.legs[:6]:
            self.out.append(f"  leg to v{t}: {len(r.edges)} edges, cost {r.cost:.3f}")

    def act_multi(self):
        self.clear()
        rows = []
        for i, (nm, w) in enumerate([(p, rules.PRESETS[p]) for p in PRESET_ORDER] + [("Custom", tuple(self.weights))]):
            m = CostModel(self.g, w, self.norm)
            r = dijkstra(self.g, self.start, self.dest, m)
            if r.found:
                self.layers.append((r.vertices, C.PRESET_COL[nm]))
                rows.append((nm, tuple(r.vertices), r))
        self.out = [f"Multi-objective v{self.start}->v{self.dest} (weights: d,t,f,r,o = {tuple(self.weights)}):"]
        for nm, vs, r in rows:
            self.out.append(f"{nm:9}{r.time:5.1f}s {r.fuel:5.1f}f  {len(vs) - 1} edges")
        base = next((vs for nm, vs, r in rows if nm == "Balanced"), None)
        cus = next((vs for nm, vs, r in rows if nm == "Custom"), None)
        self.out.append("Custom route " + ("DIFFERS from Balanced: the weights flipped the choice." if base != cus else "equals Balanced (edit the weights)."))
        self.out.append("Limit: one scalar cannot reach non-convex Pareto points; results depend on the normalisation; units are incommensurable.")

    def generate(self):
        self.clear()
        tr, log, rej = generate_track(self.seed)
        if tr is None:
            self.out = ["Generation FAILED all retries (see rejected list)."] + [f"attempt {a}: {v[0][:60]}" for a, v in rej[:4]]
            return
        try:
            os.makedirs(os.path.dirname(generated_path()), exist_ok=True)
            save_track(tr, generated_path())
            saved = "saved as circuit 4 'generated'"
        except OSError as ex:
            saved = f"could not save ({ex.__class__.__name__}); playable this session only"
        self.set_track(tr)
        self.key = "generated"
        self.out = [f"Generated seed {self.seed}: {saved}.", "Pipeline: " + " > ".join(s for s, _ in log)]
        self.out += [f"{s}: {m}" for s, m in log[:6]]
        shown = [r for r in rej if r[0] == -1] + [r for r in rej if r[0] >= 0][:2]
        for a, v in shown[:3]:
            self.out.append(f"REJECTED candidate{'' if a < 0 else ' #%d' % (a + 1)}: {v[0][:110]}")

    def start_race(self):
        from .race import RaceScene
        self.app.goto(RaceScene(self.app, self.key if self.key != "generated" else "generated", self.mode, self.preset, track=self.track))

    # ---------------------------------------------------------------- input / draw
    def nearest_vertex(self, pos):
        best, bd = None, 18
        for v in self.g.vertices.values():
            d = math.hypot(self.T(v.x, v.y)[0] - pos[0], self.T(v.x, v.y)[1] - pos[1])
            if d < bd:
                best, bd = v.id, d
        return best

    def nearest_edge(self, pos):
        best, bd = None, 12
        for e in self.g.edges.values():
            a, b = self.T.v(self.g, e.src), self.T.v(self.g, e.dst)
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = dx * dx + dy * dy or 1
            t = max(0, min(1, ((pos[0] - a[0]) * dx + (pos[1] - a[1]) * dy) / L))
            d = math.hypot(a[0] + t * dx - pos[0], a[1] + t * dy - pos[1])
            if d < bd:
                best, bd = e.id, d
        return best

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN:
            for b in self.buttons + (self.wbtn if self.multi else []):
                if b.click(e.pos):
                    return
            if CANVAS.collidepoint(e.pos):
                if self.sel_mode == "closure" and e.button == 1:
                    eid = self.nearest_edge(e.pos)
                    if eid is not None:
                        ed = self.g.edges[eid]
                        (self.g.unblock_edge if ed.eff_blocked else self.g.block_edge)(eid)
                        self.out = [f"Road {eid} {'unblocked' if not ed.eff_blocked else 'BLOCKED'}."]
                        if self.last:
                            self.last()
                            self.out.insert(0, f"Road {eid} {'blocked' if ed.eff_blocked else 'unblocked'} -> route recalculated:")
                    return
                v = self.nearest_vertex(e.pos)
                if v is not None:
                    if e.button == 1:
                        self.start = v
                    elif e.button == 3:
                        self.dest = v
                    if self.last:
                        self.last()
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.back()
            elif e.key == pygame.K_RETURN:
                self.start_race()
            elif e.key == pygame.K_TAB:
                self.cycle_preset()

    def back(self):
        from .menu import MenuScene
        self.app.goto(MenuScene(self.app))

    def draw(self, surf):
        title = self.track.meta.get("title", self.track.name)
        text(surf, f"Track Explorer - {title}", (14, 12), 32, C.ACCENT, True)
        if self.mode == "championship":
            text(surf, f"Championship race {self.app.session.race_index + 1}/3", (520, 18), 24, C.TEXT)
        pygame.draw.rect(surf, C.ASPHALT, CANVAS, border_radius=8)
        pygame.draw.rect(surf, C.LINE, CANVAS, 2, border_radius=8)
        C.draw_edges(surf, self.g, self.T)
        for eid, col in self.hl.items():
            e = self.g.edges[eid]
            pygame.draw.line(surf, col, self.T.v(self.g, e.src), self.T.v(self.g, e.dst), 9)
        for vs, col in self.layers:
            C.draw_path(surf, self.g, self.T, vs, col, 7)
        marks = dict(self.marks)
        marks[self.start] = (255, 255, 255)
        marks[self.dest] = (255, 80, 80)
        C.draw_vertices(surf, self.g, self.T, True, marks)
        text(surf, f"start v{self.start} (white ring)   destination v{self.dest} (red ring)   preset: {self.preset if not self.multi else 'custom'}", (20, 668), 21, C.DIM)
        legend_y = 690
        for d in range(1, 6):
            pygame.draw.rect(surf, C.DIFF_COL[d], (20 + (d - 1) * 60, legend_y, 14, 10))
            text(surf, f"d{d}", (38 + (d - 1) * 60, legend_y - 4), 18, C.DIM)
        text(surf, "dashed = shortcut   arrow = one-way   X = closed   orange = oil/limit", (330, legend_y - 4), 18, C.DIM)
        panel(surf, pygame.Rect(890, 46, 380, 664))
        self.b_preset.label = f"Preset: {self.preset if not self.multi else 'Custom'}"
        self.b_close.on = self.sel_mode == "closure"
        m = self.app.mouse()
        for b in self.buttons:
            b.draw(surf, m)
        text(surf, f"seed {self.seed}", (987, 58 + 7 * 33 + 5), 21, C.TEXT, anchor="tc")
        panel_out = pygame.Rect(898, 58 + 9 * 33 + 6, 366, 710 - (58 + 9 * 33 + 10))
        pygame.draw.rect(surf, (20, 22, 27), panel_out, border_radius=6)
        y = panel_out.y + 6
        for ln in self.out:
            for sub in C.wrap(ln, panel_out.w - 12, 19):
                if y + 17 > panel_out.bottom:
                    break
                text(surf, sub, (panel_out.x + 6, y), 19, C.TEXT)
                y += 17
        if self.multi:
            pygame.draw.rect(surf, (18, 20, 25), (20, 510, 440, 136), border_radius=6)
            pygame.draw.rect(surf, C.ACCENT, (20, 510, 440, 136), 1, border_radius=6)
            for i, nm in enumerate(["distance", "time", "fuel", "difficulty", "obstacle"]):
                text(surf, f"w_{nm[:4]}", (30, 530 + i * 24), 19, C.TEXT)
                C.bar(surf, (120, 534 + i * 24, 190, 14), self.weights[i], C.ACCENT)
                text(surf, f"{self.weights[i]:.2f}", (395, 530 + i * 24), 19, C.TEXT)
            for b in self.wbtn:
                b.draw(surf, m)
        draw_tooltip(surf, self.buttons, m)
