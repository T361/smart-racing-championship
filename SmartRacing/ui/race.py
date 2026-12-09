"""Screen 3: Racing screen (HUD, events timeline, manual/autopilot control)."""
import math
import pygame
from . import common as C
from .common import Button, text, panel, draw_tooltip, W, H, Transform
from .menu import BaseScene
from core import rules
from core.race_engine import RaceEngine
from core.racers import make_racers
from core.costs import CostModel
from core.shortest_path import plan_route
from .session import PRESET_ORDER

MAP = pygame.Rect(10, 50, 900, 660)
TICK = 0.05                       # fixed internal UI tick (the engine itself is event-driven)


class ZoomT(Transform):
    def __init__(self, base, zoom, fx, fy):
        self.__dict__.update(base.__dict__)
        self.s = base.s * zoom
        cx, cy = base(fx, fy)
        self.ox = base.ox + (MAP.centerx - cx)
        self.oy = base.oy + (MAP.centery - cy)
        self.ox = MAP.centerx - (fx - base.x0) * self.s
        self.oy = MAP.centery - (fy - base.y0) * self.s


class RaceScene(BaseScene):
    def __init__(self, app, key, mode, preset, track=None):
        super().__init__(app)
        self.key, self.mode, self.preset = key, mode, preset
        self.track = track or app.session.track(key)
        s = app.session.settings
        racers = make_racers(self.track, self.track.graph.start_vertex(), preset, False)
        self.engine = RaceEngine(self.track, racers, laps=s.laps, time_limit=s.time_limit,
                                 use_track_events=s.events_on, race_id=app.session.race_index + 1)
        self.human = racers[0]
        self.g = self.engine.graph
        self.T0 = Transform(self.g, MAP)
        self.speed, self.paused, self.acc = 1, False, 0.0
        self.overlay, self.follow = 1, False          # overlay modes: 0 off, 1 my route, 2 compare presets
        self.cmp_routes, self.cmp_t = {}, -99.0
        self.refuel_amt = 40.0
        self.finished = False
        self.recorded = False
        self.msgs = []
        self.log_seen = 0
        self.buttons = [Button((930, 668, 160, 34), "Pause (P)", self.toggle_pause),
                        Button((1100, 668, 160, 34), "Leave (Esc)", self.back)]

    # ---------------------------------------------------------------- input
    def toggle_pause(self):
        self.paused = not self.paused

    def back(self):
        from .menu import MenuScene
        self.app.goto(MenuScene(self.app))

    def to_dashboard(self):
        from .dashboard import DashboardScene
        self.app.goto(DashboardScene(self.app, self))

    def set_manual(self, manual):
        h, eng = self.human, self.engine
        h.strategy.manual = manual
        if not manual and h.state.get("await_station"):       # switched to autopilot at a station prompt: buy what the autopilot would
            eng.human_refuel(h, h.strategy.refuel_amount(h, eng))
        elif not manual and h.state.get("await_input"):
            h.state.pop("await_input", None)
            h.status, h.t_ready, h.route_version = "Ready", eng.time, -1

    def choices(self):
        h = self.human
        if h.status == "Waiting" and h.state.get("await_input") and not h.state.get("await_station"):
            return [v for e, v in self.g.neighbors(h.current_vertex)]
        return []

    def handle(self, e):
        eng, h = self.engine, self.human
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.click(e.pos):
                    return
            if self.finished:
                self.to_dashboard()
                return
            for v in self.choices():
                p = self.T(self.g.vertices[v].x, self.g.vertices[v].y)
                if math.hypot(p[0] - e.pos[0], p[1] - e.pos[1]) < 24:
                    eng.human_choose(h, v)
                    return
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                self.back()
            elif k == pygame.K_p:
                self.toggle_pause()
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.speed = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 4}[k]
            elif k == pygame.K_a:
                self.set_manual(not h.strategy.manual)
            elif k == pygame.K_n:
                h.strategy.queued_nitro = True
                self.note("Nitro queued: used at the next road" if h.nitro_charges else "No nitro charges!")
            elif k == pygame.K_r:
                self.set_manual(False)
                h.route_version = -1
                self.note("Re-planning with preset " + self.preset)
            elif k == pygame.K_TAB:
                self.overlay = (self.overlay + 1) % 3
                self.note(['Route overlay off', 'Overlay: my route', 'Overlay: preset route comparison'][self.overlay])
            elif k == pygame.K_c:
                self.follow = not self.follow
            elif k == pygame.K_f:
                self.note("At a station in MANUAL mode: +/- then Enter." if h.strategy.manual else "Autopilot refuels automatically (press A for manual).")
            elif h.state.get("await_station"):
                if k in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_UP, pygame.K_KP_PLUS):
                    self.refuel_amt = min(rules.REFUEL_MAX, self.refuel_amt + 5)
                elif k in (pygame.K_MINUS, pygame.K_DOWN, pygame.K_KP_MINUS):
                    self.refuel_amt = max(0.0, self.refuel_amt - 5)
                elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    eng.human_refuel(h, self.refuel_amt)
            elif self.choices() and k in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                d = {pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}[k]
                cur = self.T(self.g.vertices[h.current_vertex].x, self.g.vertices[h.current_vertex].y)
                best, bs = None, -2
                for v in self.choices():
                    p = self.T(self.g.vertices[v].x, self.g.vertices[v].y)
                    L = math.hypot(p[0] - cur[0], p[1] - cur[1]) or 1
                    sc = ((p[0] - cur[0]) * d[0] + (p[1] - cur[1]) * d[1]) / L
                    if sc > bs:
                        best, bs = v, sc
                if best is not None:
                    eng.human_choose(h, best)
            elif k in (pygame.K_RETURN, pygame.K_SPACE) and self.finished:
                self.to_dashboard()

    def note(self, s):
        self.msgs.append((self.engine.time, s))

    # ---------------------------------------------------------------- update
    def update(self, dt):
        eng = self.engine
        if self.finished:
            return
        if not self.paused:
            self.acc += dt * self.speed
            n = 0
            while self.acc >= TICK and n < 60:
                eng.advance_to(eng.time + TICK)
                self.acc -= TICK
                n += 1
        if eng.done() or eng.time >= eng.time_limit:
            eng.finalize()
            self.finished = True
            if not self.recorded:
                self.recorded = True
                self.results = eng.results()
        for t, k, rid, m in eng.log[self.log_seen:]:
            if k == "reroute" and rid == 0:
                self.note("Route recalculated: " + m)
        self.log_seen = len(eng.log)

    @property
    def T(self):
        if self.follow:
            x, y, _ = self.engine.position(self.human)
            return ZoomT(self.T0, 1.9, x, y)
        return self.T0

    # ---------------------------------------------------------------- draw
    def draw(self, surf):
        eng, h, g = self.engine, self.human, self.g
        T = self.T
        text(surf, f"Race {self.app.session.race_index + 1 if self.mode == 'championship' else 1} - {self.track.meta.get('title', self.track.name)}", (14, 12), 30, C.ACCENT, True)
        clip = surf.get_clip()
        pygame.draw.rect(surf, C.ASPHALT, MAP, border_radius=8)
        surf.set_clip(MAP)
        C.draw_edges(surf, g, T, 6)
        if self.overlay == 1 and h.route and h.status not in ("Finished", "DNF"):
            C.draw_path(surf, g, T, h.route[h.route_idx:], (255, 214, 10), 4)
        elif self.overlay == 2 and h.status not in ("Finished", "DNF"):
            if eng.time - self.cmp_t > 1.0 or not self.cmp_routes:
                self.cmp_t = eng.time
                nxt = h.route[h.route_idx + 1] if h.route and h.route_idx + 1 < len(h.route) else h.current_vertex
                self.cmp_routes = {}
                for pr in PRESET_ORDER:
                    plan = plan_route(g, CostModel(g, pr, eng.norm), nxt if h.status == "Racing" else h.current_vertex, h.cp_done, eng.n_cp, g.finish_vertex(), "astar")
                    if plan.feasible:
                        self.cmp_routes[pr] = plan
            for i, (pr, plan) in enumerate(self.cmp_routes.items()):
                C.draw_path(surf, g, T, plan.vertices, C.PRESET_COL[pr], 5 - i)
                text(surf, f"{pr}: {plan.time:.0f}s {plan.fuel:.0f}f", (MAP.x + 12, MAP.bottom - 28 - i * 20), 19, C.PRESET_COL[pr], True)
        ch = {v: C.INFO for v in self.choices()}
        C.draw_vertices(surf, g, T, True, ch)
        for r in [x for x in eng.racers if not x.is_human] + [x for x in eng.racers if x.is_human]:
            x, y, ang = eng.position(r)
            p = T(x, y)
            C.draw_car(surf, p, ang, r.color, r.name, 11, r.is_human)
            if r.nitro_active(eng.time):
                pygame.draw.circle(surf, (80, 200, 255), p, 20, 2)
            if r.status == "Waiting" and not r.state.get("await_input"):
                text(surf, "waiting", (p[0], p[1] + 20), 18, C.BAD, True, "c")
            if r.status == "Refuelling":
                text(surf, "refuel", (p[0], p[1] + 20), 18, C.GOOD, True, "c")
            if r.status == "DNF":
                text(surf, "DNF", (p[0], p[1] + 20), 20, C.BAD, True, "c")
        surf.set_clip(clip)
        pygame.draw.rect(surf, C.LINE, MAP, 2, border_radius=8)
        # banners (event + re-route notifications)
        y = MAP.y + 8
        for t, s_ in [b for b in eng.banners if eng.time - b[0] < 7][-3:] + [m for m in self.msgs if eng.time - m[0] < 5][-2:]:
            r = text(surf, s_, (MAP.centerx, y), 24, (255, 220, 120), True, "tc")
            pygame.draw.rect(surf, (60, 30, 10), r.inflate(14, 4), 0, 4)
            text(surf, s_, (MAP.centerx, y), 24, (255, 220, 120), True, "tc")
            y += 28
        if h.message and h.status not in ("Finished",):
            col = C.BAD if ("DNF" in h.message or "No valid" in h.message) else C.INFO
            text(surf, h.message, (MAP.centerx, MAP.bottom - 30), 26, col, True, "tc")
        if self.paused:
            text(surf, "PAUSED", (MAP.centerx, MAP.centery), 80, C.ACCENT, True, "c")
        if self.finished:
            pygame.draw.rect(surf, (0, 0, 0), (MAP.x + 200, MAP.y + 250, 500, 150), 0, 10)
            text(surf, "RACE FINISHED", (MAP.centerx, MAP.y + 280), 50, C.ACCENT, True, "tc")
            text(surf, "Click or press Enter for results", (MAP.centerx, MAP.y + 345), 28, C.TEXT, False, "tc")
        self.draw_hud(surf)
        m = self.app.mouse()
        self.buttons[0].label = "Resume (P)" if self.paused else "Pause (P)"
        for b in self.buttons:
            b.draw(surf, m)

    def draw_hud(self, surf):
        eng, h, g = self.engine, self.human, self.g
        panel(surf, pygame.Rect(920, 46, 350, 618))
        x, y = 932, 54
        text(surf, f"Clock {C.fmt_t(eng.time)}   x{self.speed}", (x, y), 28, C.TEXT, True)
        y += 30
        lap = min(h.lap, eng.laps)
        text(surf, f"Lap {lap}/{eng.laps}   next checkpoint {min(h.next_checkpoint, eng.n_cp)}" + ("  -> FINISH" if h.next_checkpoint > eng.n_cp else ""), (x, y), 22, C.TEXT)
        y += 26
        C.bar(surf, (x, y, 326, 20), h.fuel / rules.MAX_FUEL, C.BAD if h.fuel < 25 else C.GOOD, label=f"Fuel {h.fuel:.0f}/{rules.MAX_FUEL:.0f}")
        y += 28
        for i in range(rules.MAX_NITRO):
            col = (30, 190, 220) if i < h.nitro_charges else (50, 56, 66)
            pygame.draw.polygon(surf, col, [(x + 12 + i * 34, y), (x + 24 + i * 34, y + 12), (x + 12 + i * 34, y + 24), (x + i * 34, y + 12)])
        if h.nitro_active(eng.time):
            C.bar(surf, (x + 110, y + 3, 216, 18), (h.nitro_active_until - eng.time) / rules.NITRO_DURATION, (80, 200, 255), label="NITRO 1.5x")
        else:
            text(surf, "nitro charges (N to use)", (x + 110, y + 3), 20, C.DIM)
        y += 34
        text(surf, "Mode: " + ("MANUAL (arrows/click, F refuel)" if h.strategy.manual else "AUTOPILOT (A = manual)"), (x, y), 20, C.ACCENT)
        y += 24
        if h.state.get("await_station"):
            text(surf, f"REFUEL: {self.refuel_amt:.0f} units  (+/- , Enter)", (x, y), 24, C.GOOD, True)
        y += 26
        text(surf, "Standings", (x, y), 24, C.ACCENT, True)
        y += 24
        names = {r.id: r for r in eng.racers}
        for i, row in enumerate(eng.standings_live(), 1):
            r = names[row["id"]]
            st = "FIN" if row["status"] == "Finished" else ("DNF" if row["status"] == "DNF" else f"L{min(r.lap, eng.laps)} c{r.next_checkpoint - 1}")
            text(surf, f"{i}. {r.name}", (x, y), 21, r.color if not r.is_human else C.ACCENT)
            text(surf, st, (x + 220, y), 21, C.DIM)
            text(surf, f"{r.fuel:.0f}f", (x + 292, y), 21, C.DIM)
            y += 21
        y += 6
        text(surf, "Upcoming events (heap peek)", (x, y), 22, C.ACCENT, True)
        y += 22
        up = eng.events.upcoming(4)
        for ev in up:
            text(surf, f"t={ev.trigger_time:5.1f}  p{ev.priority}  {ev.type}  #{ev.target}", (x, y), 19, C.TEXT)
            y += 18
        if not up:
            text(surf, "none scheduled", (x, y), 19, C.DIM)
            y += 18
        y += 6
        if self.app.session.settings.show_counters:
            c = eng.events.c
            text(surf, f"events heap {len(eng.events)} (max {eng.events.max_heap_size})  push {c.heap_push} pop {c.heap_pop}  replans {h.replans}", (x, y), 17, C.DIM)
            y += 18
        # minimap
        mm = pygame.Rect(x, 540, 326, 118)
        pygame.draw.rect(surf, (20, 22, 27), mm, border_radius=6)
        T = Transform(g, mm, 8)
        for e in g.edges.values():
            pygame.draw.line(surf, (90, 96, 110) if not e.eff_blocked else (150, 40, 40), T.v(g, e.src), T.v(g, e.dst), 2)
        for r in eng.racers:
            px, py, _ = eng.position(r)
            pygame.draw.circle(surf, r.color, T(px, py), 4)
        text(surf, "minimap", (mm.x + 4, mm.y + 2), 16, C.DIM)
