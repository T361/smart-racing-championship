"""Screen 5: Championship Dashboard (results, standings via Merge/Quick/Heap sort, top-k, live analytics)."""
import math
import random
import time
import pygame
from . import common as C
from .common import Button, text, panel, draw_tooltip, W, H
from .menu import BaseScene
from core import rules
from core.counters import Counters
from core.scoring import ChampionshipEntry, compare, update_championship
from core.sorting import merge_sort, quick_sort, heap_sort, top_k_heap
from core.track_io import TRACK_FILES

SORTS = {"Merge": merge_sort, "Quick": quick_sort, "Heap": heap_sort}


class DashboardScene(BaseScene):
    def __init__(self, app, race):
        super().__init__(app)
        self.race = race
        s = app.session
        self.results = race.results
        self.names = {r.id: r.name for r in race.engine.racers}
        self.engine = race.engine
        s.history.append((race.track.meta.get("title", race.track.name), self.results))
        if race.mode == "championship":
            update_championship(s.entries, self.results)
            s.race_index += 1
        else:
            s.entries = {}
            update_championship(s.entries, self.results)
        self.sort_name = "Merge"
        self.k = 3
        self.live = False
        self.sim_n = 10000
        self.sim = None
        self.sim_t = 0.0
        self.final = race.mode == "championship" and s.race_index >= 3
        self.timing = {}
        self.refresh()
        champ_done = self.final
        self.buttons = [Button((20 + i * 100, 332, 92, 30), n, (lambda n=n: self.pick(n)), f"Rank the standings with {n} sort (same comparator as the others).") for i, n in enumerate(SORTS)]
        self.buttons += [Button((330, 332, 30, 30), "-", lambda: self.bump_k(-1)), Button((420, 332, 30, 30), "+", lambda: self.bump_k(1))]
        self.b_live = Button((20, 640, 180, 32), "Live sim n=10,000", self.toggle_live, "Top-k via size-k heap vs full sort on 10,000 synthetic racers, updating live.")
        self.buttons.append(self.b_live)
        if race.mode == "championship" and not champ_done:
            self.buttons.append(Button((900, 660, 180, 40), "Next Race", self.next_race, "Plan and run the next circuit."))
        elif race.mode == "championship":
            self.buttons.append(Button((900, 660, 180, 40), "Final Champion", self.show_champion, "Declare the champion."))
        self.buttons.append(Button((1090, 660, 170, 40), "Main Menu", self.back))

    def entries(self):
        return list(self.app.session.entries.values())

    def refresh(self):
        es = self.entries()
        self.rank = {}
        for n, fn in SORTS.items():
            c = Counters()
            t0 = time.perf_counter_ns()
            out = fn(es, compare, c)
            self.rank[n] = (out, c, time.perf_counter_ns() - t0)
        self.agree = len({tuple(e.racer_id for e in v[0]) for v in self.rank.values()}) == 1

    def pick(self, n):
        self.sort_name = n

    def bump_k(self, d):
        self.k = max(1, min(len(self.entries()), self.k + d))

    def toggle_live(self):
        self.live = not self.live
        self.b_live.on = self.live
        if self.live:
            rng = random.Random(5)
            self.sim = [ChampionshipEntry(i, rng.randint(0, 400), rng.randint(0, 6), rng.randint(10, 60), 40 + rng.random() * 30)
                        for i in range(self.sim_n)]
            self.sim_rng = rng

    def next_race(self):
        from .explorer import ExplorerScene
        s = self.app.session
        self.app.goto(ExplorerScene(self.app, TRACK_FILES[min(s.race_index, 2)], "championship"))

    def show_champion(self):
        self.final_banner = True

    def update(self, dt):
        if self.live and self.sim:
            self.sim_t += dt
            if self.sim_t > 0.5:
                self.sim_t = 0
                for _ in range(max(1, self.sim_n // 20)):
                    e = self.sim_rng.choice(self.sim)
                    e.total_points += self.sim_rng.randint(1, 25)
                ch, cm = Counters(), Counters()
                t0 = time.perf_counter_ns()
                self.sim_top = top_k_heap(self.sim, self.k, compare, ch)
                t1 = time.perf_counter_ns()
                merge_sort(self.sim, compare, cm)
                t2 = time.perf_counter_ns()
                self.sim_stats = (t1 - t0, ch.comparisons, t2 - t1, cm.comparisons)

    # ------------------------------------------------------------------ draw
    def draw(self, surf):
        s = self.app.session
        text(surf, "Championship Dashboard", (14, 10), 34, C.ACCENT, True)
        title = s.history[-1][0]
        text(surf, f"{title}   ({'Championship race %d/3' % min(s.race_index, 3) if self.race.mode == 'championship' else 'Quick race'})", (360, 16), 24, C.TEXT)
        # race results
        panel(surf, pygame.Rect(10, 46, 760, 276), "Race results")
        hdr = ["Pos", "Racer", "Status", "Time", "Fastest lap", "Bonus", "Pts"]
        xs = [24, 74, 250, 360, 470, 600, 680]
        for h, x in zip(hdr, xs):
            text(surf, h, (x, 76), 21, C.DIM, True)
        for i, r in enumerate(self.results):
            y = 100 + i * 26
            col = C.ACCENT if r.racer_id == 0 else C.TEXT
            vals = [r.finish_position, self.names[r.racer_id], r.status, C.fmt_t(r.finish_time) if r.status == "Finished" else "--",
                    C.fmt_t(r.fastest_lap) if r.fastest_lap != math.inf else "--", f"+{r.bonus_points}" if r.bonus_points else "0", r.points_awarded]
            for v, x in zip(vals, xs):
                text(surf, v, (x, y), 22, col)
        # per-racer stats
        text(surf, "Stats: " + "  |  ".join(f"{r.name.split()[0]}: stops {r.stops}, replans {r.replans}" + (f", {r.dnf_reason[:22]}" if r.dnf_reason else "") for r in self.engine.racers), (24, 214), 18, C.DIM)
        for i, r in enumerate(self.engine.racers):
            laps = ", ".join(f"{t:.1f}" for t in r.lap_times)
            text(surf, f"{r.name}: laps [{laps}]", (24, 236 + i * 20), 19, C.DIM)
        # standings
        panel(surf, pygame.Rect(10, 330 + 36, 760, 262), None)
        text(surf, f"Standings ({self.sort_name} sort)", (20, 372), 24, C.ACCENT, True)
        out, c, ns = self.rank[self.sort_name]
        y = 404
        for i, e in enumerate(out, 1):
            text(surf, f"{i}. {self.names[e.racer_id]}", (24, y), 22, C.ACCENT if e.racer_id == 0 else C.TEXT)
            text(surf, f"{e.total_points} pts  wins {e.wins}  sumpos {e.sum_of_finish_positions}  best lap " + (f"{e.best_fastest_lap:.1f}s" if e.best_fastest_lap != math.inf else "--"), (260, y), 21, C.DIM)
            y += 24
        agree = f"Merge/Quick/Heap agree: {'YES' if self.agree else 'NO!'}   comparisons M {self.rank['Merge'][1].comparisons} Q {self.rank['Quick'][1].comparisons} H {self.rank['Heap'][1].comparisons}   time(us) M {self.rank['Merge'][2] // 1000} Q {self.rank['Quick'][2] // 1000} H {self.rank['Heap'][2] // 1000}"
        text(surf, agree, (24, 566 + 40), 19, C.GOOD if self.agree else C.BAD)
        # top-k
        panel(surf, pygame.Rect(780, 46, 490, 300), "Top-k (size-k heap)")
        es = self.entries()
        ch, cm = Counters(), Counters()
        t0 = time.perf_counter_ns()
        top = top_k_heap(es, self.k, compare, ch)
        t1 = time.perf_counter_ns()
        merge_sort(es, compare, cm)
        t2 = time.perf_counter_ns()
        for i, e in enumerate(top, 1):
            text(surf, f"{i}. {self.names[e.racer_id]}  {e.total_points} pts", (794, 78 + i * 26), 23, C.TEXT)
        text(surf, f"k={self.k} of n={len(es)}: heap {ch.comparisons} cmp / {(t1 - t0) // 1000} us", (794, 250), 20, C.DIM)
        text(surf, f"full merge sort: {cm.comparisons} cmp / {(t2 - t1) // 1000} us", (794, 272), 20, C.DIM)
        text(surf, "O(n log k) vs O(n log n): the heap wins for small k; near k=n they converge.", (794, 296), 18, C.DIM)
        text(surf, f"k = {self.k}", (394, 346), 22, C.TEXT, True, "tc")
        # history + live analytics
        panel(surf, pygame.Rect(780, 356, 490, 290), "History / live analytics")
        y = 388
        for t, res in s.history[-4:]:
            w = next((self.names[r.racer_id] for r in res if r.finish_position == 1), "-")
            text(surf, f"{t[:34]}: winner {w}", (794, y), 20, C.TEXT)
            y += 22
        if self.live and getattr(self, "sim_stats", None):
            a, b, c2, d = self.sim_stats
            text(surf, f"LIVE n={self.sim_n}, k={self.k}", (794, y + 8), 22, C.ACCENT, True)
            text(surf, f"heap top-k: {a // 1000} us, {b} comparisons", (794, y + 34), 21, C.GOOD)
            text(surf, f"full merge sort: {c2 // 1000} us, {d} comparisons", (794, y + 58), 21, C.BAD)
            text(surf, f"speed-up x{c2 / max(1, a):.1f} time, x{d / max(1, b):.1f} comparisons", (794, y + 82), 21, C.TEXT)
            text(surf, "leader: racer %d (%d pts)" % (self.sim_top[0].racer_id, self.sim_top[0].total_points), (794, y + 106), 20, C.DIM)
        elif self.live:
            text(surf, "computing...", (794, y + 8), 22, C.DIM)
        else:
            text(surf, "Press 'Live sim' to update top-k on 10,000 synthetic racers.", (794, y + 8), 19, C.DIM)
        m = self.app.mouse()
        for b in self.buttons:
            b.draw(surf, m)
        draw_tooltip(surf, self.buttons, m)
        if getattr(self, "final_banner", False):
            order = self.rank["Merge"][0]
            pygame.draw.rect(surf, (10, 10, 14), (240, 200, 800, 300), 0, 14)
            pygame.draw.rect(surf, C.ACCENT, (240, 200, 800, 300), 4, 14)
            text(surf, "CHAMPION", (640, 230), 56, C.ACCENT, True, "tc")
            text(surf, self.names[order[0].racer_id], (640, 300), 70, C.TEXT, True, "tc")
            text(surf, f"{order[0].total_points} points, {order[0].wins} wins", (640, 385), 34, C.DIM, False, "tc")
            text(surf, "Runner-up: " + self.names[order[1].racer_id] if len(order) > 1 else "", (640, 440), 26, C.DIM, False, "tc")
