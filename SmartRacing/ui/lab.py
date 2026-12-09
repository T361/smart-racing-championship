"""Screen 4: Algorithm Lab.  Every algorithm is run by calling the SAME core function that the game
uses, with `observer=steps.append`; the Lab only replays the recorded steps (no re-implementation)."""
from core.sorting import isort
import pygame
from . import common as C
from .common import Button, text, panel, draw_tooltip, W, H, Transform
from .menu import BaseScene
from core import rules
from core.bfs_dfs import bfs, dfs
from core.backtracking import solve
from core.costs import CostModel, Norm
from core.counters import Counters
from core.gen_data import random_graph, random_items, random_array
from core.heap import BinaryHeap
from core.knapsack import knapsack_dp, knapsack_greedy
from core.mst import kruskal
from core.shortest_path import dijkstra, astar
from core.sorting import merge_sort, quick_sort, heap_sort, top_k_heap
from core.track_gen import build_candidate, place_checkpoints
from core.track_io import load_track, TRACK_FILES
from core.graph import Graph

ALGOS = ["BFS", "DFS", "Dijkstra", "A*", "Knapsack DP", "Greedy knapsack", "Kruskal MST", "Backtracking",
         "Heap / event queue", "Merge sort", "Quick sort", "Heap sort", "Top-k (size-k heap)"]
TIPS = {"BFS": "Queue-based; fewest edges. O(V+E).", "DFS": "Stack-based; discovery/finish times, cycles. O(V+E).",
        "Dijkstra": "Heap + lazy deletion; optimal for non-negative costs. O((V+E) log V).",
        "A*": "Dijkstra guided by h = min cost/distance ratio x Euclid; consistent, closed set.",
        "Knapsack DP": "dp[i][b] = max(dp[i-1][b], dp[i-1][b-c]+v). O(mB), pseudo-polynomial.",
        "Greedy knapsack": "Sort by v/c; not optimal in general (try the A/B/C example).",
        "Kruskal MST": "Sort edges, union-find; accept edges joining different components.",
        "Backtracking": "Place checkpoints under constraints with pruning + forward checking.",
        "Heap / event queue": "Binary min-heap keyed by (time, priority, seq). O(log n) push/pop.",
        "Merge sort": "Stable O(n log n), O(n) buffer.", "Quick sort": "3-way partition, ninther pivot; O(n^2) worst.",
        "Heap sort": "In-place O(n log n), not stable.", "Top-k (size-k heap)": "O(n log k): keep the k best, root = worst of them."}
cmp_int = lambda a, b: (a > b) - (a < b)


class LabScene(BaseScene):
    def __init__(self, app):
        super().__init__(app)
        self.algo = "BFS"
        self.source = "track"            # track | generated
        self.circuit = 0
        self.idx = 0
        self.playing = False
        self.speed = 4                   # steps per second
        self.acc = 0.0
        self.steps, self.counters, self.result, self.ctx = [], Counters(), "", {}
        self.buttons = []
        for i, a in enumerate(ALGOS):
            self.buttons.append(Button((10, 50 + i * 36, 200, 32), a, (lambda a=a: self.pick(a)), TIPS[a]))
        self.b_src = Button((230, 52, 200, 32), "", self.flip_src, "Current circuit graph or generated random data.")
        self.b_circ = Button((440, 52, 160, 32), "", self.next_circuit, "Choose which circuit graph the graph algorithms run on.")
        self.ctl = [Button((230, 668, 90, 36), "Step", self.step), Button((330, 668, 100, 36), "Play", self.toggle_play),
                    Button((440, 668, 90, 36), "Reset", self.reset), Button((540, 668, 44, 36), "-", lambda: self.spd(-1)),
                    Button((590, 668, 44, 36), "+", lambda: self.spd(1)), Button((1150, 668, 120, 36), "Back", self.back)]
        self.build()

    # ------------------------------------------------------------ controls
    def pick(self, a):
        self.algo = a
        self.build()

    def flip_src(self):
        self.source = "generated" if self.source == "track" else "track"
        self.build()

    def next_circuit(self):
        self.circuit = (self.circuit + 1) % 3
        self.build()

    def step(self):
        self.idx = min(len(self.steps) - 1, self.idx + 1)

    def toggle_play(self):
        self.playing = not self.playing

    def reset(self):
        self.idx, self.playing = 0, False

    def spd(self, d):
        self.speed = max(1, min(64, self.speed * 2 if d > 0 else self.speed // 2))

    def update(self, dt):
        if self.playing and self.steps:
            self.acc += dt * self.speed
            while self.acc >= 1 and self.idx < len(self.steps) - 1:
                self.idx += 1
                self.acc -= 1
            if self.idx >= len(self.steps) - 1:
                self.playing = False
            self.acc = min(self.acc, 1)

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons + self.ctl + [self.b_src, self.b_circ]:
                if b.click(e.pos):
                    return
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.back()
            elif e.key in (pygame.K_RIGHT, pygame.K_SPACE):
                self.step()
            elif e.key == pygame.K_p:
                self.toggle_play()
            elif e.key == pygame.K_r:
                self.reset()

    # ------------------------------------------------------------ scenario build (calls core)
    def graph(self):
        if self.source == "track":
            tr = load_track(TRACK_FILES[self.circuit])
            return tr.graph, tr.graph.start_vertex(), tr.graph.checkpoint_vertex(6), tr
        g = random_graph(7, 18, 1.8, 800)
        return g, 0, 17, None

    def build(self):
        self.idx, self.playing, self.acc = 0, False, 0.0
        steps, c = [], Counters()
        obs = steps.append
        a, ctx = self.algo, {}
        if a in ("BFS", "DFS", "Dijkstra", "A*", "Kruskal MST"):
            g, s, t, tr = self.graph()
            ctx["g"] = g
            ctx["s"], ctx["t"] = s, t
            m = CostModel(g, "Balanced", Norm.from_graph(g))
            if a == "BFS":
                r = bfs(g, s, t, counters=c, observer=obs)
                self.result = f"min-edge path {len(r['path']) - 1 if r['path'] else 'none'} edges"
            elif a == "DFS":
                r = dfs(g, s, counters=c, observer=obs, respect_direction=False)
                self.result = f"cycle: {r['has_cycle']}, {len(r['order'])} vertices"
            elif a == "Dijkstra":
                r = dijkstra(g, s, t, m, counters=c, observer=obs)
                self.result = f"cost {r.cost:.4f}, {len(r.vertices) - 1} edges"
            elif a == "A*":
                r = astar(g, s, t, m, counters=c, observer=obs)
                self.result = f"cost {r.cost:.4f}, {len(r.vertices) - 1} edges"
            else:
                edges = [(e.distance, e.src, e.dst, e.id) for e in g.edges.values()]
                mst, tot, ok = kruskal(isort(g.vertices), edges, merge_sort, counters=c, observer=obs)
                self.result = f"MST weight {tot:.0f}, {len(mst)} edges, spanning={ok}"
            ctx["viz"] = "graph"
        elif a in ("Knapsack DP", "Greedy knapsack"):
            items = [("A", 6, 30), ("B", 5, 24), ("C", 5, 24)] if self.source == "track" else random_items(3, 6, 8, 40)
            B = 10 if self.source == "track" else 20
            ctx.update(items=items, B=B)
            if a == "Knapsack DP":
                v, sel, _ = knapsack_dp(items, B, counters=c, observer=obs)
                self.result = f"benefit {v}, items {sel}"
                ctx["viz"] = "dp"
            else:
                v, sel = knapsack_greedy(items, B, counters=c, observer=obs)
                dv = knapsack_dp(items, B)[0]
                self.result = f"greedy {v} vs DP optimum {dv}" + ("  (greedy is worse!)" if v < dv else "")
                ctx["viz"] = "greedy"
        elif a == "Backtracking":
            rng, pts, cand, mst, info = build_candidate(4, 4, 5)
            g = Graph()
            for v, (x, y) in pts.items():
                g.add_vertex(v, x, y)
            for w, u, v, i in cand:
                g.add_edge(i, u, v, w, 1, 1, 1)
            sol, c = place_checkpoints(g, pts, n=4, counters=c, observer=obs)
            ctx.update(g=g, viz="bt")
            self.result = f"placement {sol}, {c.nodes_explored} nodes explored"
        elif a == "Heap / event queue":
            h = BinaryHeap(counters=c, observer=obs)
            arr = random_array(5, 10)
            for i, k in enumerate(arr):
                h.push((k, i % 3 + 1, i), k)
            for _ in range(5):
                h.pop()
            ctx["viz"] = "heap"
            self.result = f"{c.heap_push} pushes, {c.heap_pop} pops"
        elif a in ("Merge sort", "Quick sort", "Heap sort"):
            arr = random_array(11, 16)
            fn = {"Merge sort": merge_sort, "Quick sort": quick_sort, "Heap sort": heap_sort}[a]
            out = fn(arr, cmp_int, counters=c, observer=obs)
            ctx.update(viz="array", n=len(arr))
            self.result = f"sorted: {out[:8]}...  comparisons {c.comparisons}"
        elif a == "Top-k (size-k heap)":
            arr = random_array(13, 20)
            out = top_k_heap(arr, 4, cmp_int, counters=c, observer=obs)
            ctx["viz"] = "heap"
            self.result = f"top-4 {out}  comparisons {c.comparisons}"
        self.steps, self.counters, self.ctx = steps, c, ctx
        self.b_src.label = "Data: " + ("circuit / sample" if self.source == "track" else "generated")
        self.b_circ.label = f"Circuit {self.circuit + 1}"

    # ------------------------------------------------------------ drawing the replay
    def draw(self, surf):
        text(surf, "Algorithm Lab", (230, 10), 34, C.ACCENT, True)
        for b in self.buttons:
            b.color = (70, 80, 40) if b.label == self.algo else C.PANEL2
        m = self.app.mouse()
        for b in self.buttons + self.ctl + [self.b_src, self.b_circ]:
            b.draw(surf, m)
        view = pygame.Rect(230, 94, 760, 560)
        pygame.draw.rect(surf, C.ASPHALT, view, border_radius=8)
        pygame.draw.rect(surf, C.LINE, view, 2, border_radius=8)
        st = self.steps[self.idx] if self.steps else {}
        v = self.ctx.get("viz")
        if v == "graph":
            self.draw_graph(surf, view, st)
        elif v == "dp":
            self.draw_dp(surf, view)
        elif v == "greedy":
            self.draw_greedy(surf, view)
        elif v == "bt":
            self.draw_bt(surf, view, st)
        elif v == "heap":
            self.draw_heap(surf, view, st)
        elif v == "array":
            self.draw_array(surf, view, st)
        text(surf, f"step {self.idx + 1}/{max(1, len(self.steps))}   speed {self.speed} steps/s   {'PLAYING' if self.playing else 'paused'}", (640, 676), 22, C.DIM)
        self.ctl[1].label = "Pause" if self.playing else "Play"
        panel(surf, pygame.Rect(1000, 50, 270, 604), "Counters")
        y = 84
        text(surf, f"{self.algo}", (1012, y), 24, C.TEXT, True)
        y += 26
        for ln in C.wrap(TIPS[self.algo], 246, 19):
            text(surf, ln, (1012, y), 19, C.DIM)
            y += 17
        y += 8
        for k, val in self.counters.as_dict().items():
            if k == "wall_time_ns":
                continue
            text(surf, f"{k}", (1012, y), 20, C.TEXT)
            text(surf, f"{val}", (1250, y), 20, C.ACCENT, anchor="tr")
            y += 21
        y += 6
        text(surf, "Result:", (1012, y), 21, C.ACCENT, True)
        y += 22
        for ln in C.wrap(self.result, 246, 19):
            text(surf, ln, (1012, y), 19, C.TEXT)
            y += 17
        text(surf, "Totals are for the whole run (same core call).", (1012, 628), 16, C.DIM)
        draw_tooltip(surf, self.buttons, m)

    def draw_graph(self, surf, view, st):
        g = self.ctx["g"]
        T = Transform(g, view, 30)
        C.draw_edges(surf, g, T, 3)
        kind = st.get("kind")
        marks = {}
        for k in ("visited", "done"):
            for x in st.get(k, ()):
                marks[x] = (80, 110, 170)
        if "stack" in st:
            for x in st["stack"]:
                marks[x] = (230, 160, 40)
        if "queue" in st:
            for x in st["queue"]:
                marks[x] = (90, 200, 140)
        if st.get("vertex") is not None:
            marks[st["vertex"]] = (255, 255, 255)
        if self.algo == "Kruskal MST":
            acc = [s["edge"] for s in self.steps[:self.idx + 1] if s["kind"] == "accept"]
            rej = [s["edge"] for s in self.steps[:self.idx + 1] if s["kind"] == "reject"]
            for eid in acc:
                e = g.edges[eid]
                pygame.draw.line(surf, (90, 230, 120), T.v(g, e.src), T.v(g, e.dst), 7)
            for eid in rej[-6:]:
                e = g.edges[eid]
                pygame.draw.line(surf, (235, 80, 80), T.v(g, e.src), T.v(g, e.dst), 3)
        elif st.get("edge") is not None:
            e = g.edges[st["edge"]]
            pygame.draw.line(surf, (255, 255, 255), T.v(g, e.src), T.v(g, e.dst), 6)
        C.draw_vertices(surf, g, T, True, marks)
        if "heap" in st:
            text(surf, "heap keys: " + ", ".join(f"{k:.2f}" if isinstance(k, float) else str(k) for k in st["heap"][:14]), (view.x + 10, view.bottom - 26), 20, C.TEXT)
        text(surf, f"{st.get('algo', '')}: {kind or ''}" + (f"  vertex {st['vertex']}" if "vertex" in st else ""), (view.x + 10, view.y + 6), 24, C.ACCENT)
        text(surf, "white=current  blue=visited/done  green=queue  orange=stack", (view.x + 10, view.y + 30), 18, C.DIM)

    def draw_dp(self, surf, view):
        items, B = self.ctx["items"], self.ctx["B"]
        cell = min(34, (view.w - 80) // (B + 2))
        grid = {}
        for s in self.steps[:self.idx + 1]:
            grid[(s["i"], s["b"])] = s["value"]
        text(surf, "dp[i][b] filling row by row (rows = items, columns = budget b)", (view.x + 10, view.y + 6), 22, C.ACCENT)
        for b in range(B + 1):
            text(surf, b, (view.x + 70 + b * cell, view.y + 44), 17, C.DIM, anchor="tc")
        for i in range(1, len(items) + 1):
            text(surf, f"{items[i - 1][0]} c{items[i - 1][1]} v{items[i - 1][2]}", (view.x + 8, view.y + 62 + (i - 1) * 40), 18, C.TEXT)
            for b in range(B + 1):
                r = pygame.Rect(view.x + 60 + b * cell, view.y + 58 + (i - 1) * 40, cell - 2, 34)
                done = (i, b) in grid
                pygame.draw.rect(surf, (60, 100, 70) if done else (45, 48, 56), r, border_radius=3)
                if done:
                    text(surf, grid[(i, b)], r.center, 16, C.TEXT, anchor="c")
        if self.idx == len(self.steps) - 1:
            text(surf, f"optimal benefit dp[m][B] = {grid.get((len(items), B))}", (view.x + 10, view.bottom - 36), 26, C.GOOD, True)

    def draw_greedy(self, surf, view):
        items = self.ctx["items"]
        text(surf, f"Greedy by value/cost, budget {self.ctx['B']}", (view.x + 10, view.y + 6), 24, C.ACCENT)
        for i, (id_, c, v) in enumerate(items):
            text(surf, f"{id_}: cost {c} value {v} ratio {v / c if c else 99:.2f}", (view.x + 20, view.y + 50 + i * 30), 24, C.TEXT)
        for j, s in enumerate(self.steps[:self.idx + 1]):
            col = C.GOOD if s["kind"] == "take" else C.BAD
            text(surf, f"{s['kind'].upper()} {s['item']}  (budget left {s['left']}, value {s['value']})", (view.x + 20, view.y + 260 + j * 28), 23, col)

    def draw_bt(self, surf, view, st):
        g = self.ctx["g"]
        T = Transform(g, view, 40)
        C.draw_edges(surf, g, T, 2)
        marks = {x: C.GOOD for x in st.get("assign", [])}
        if st.get("kind") == "prune":
            marks[st["value"]] = C.BAD
        C.draw_vertices(surf, g, T, False, marks)
        for k, v in enumerate(st.get("assign", []), 1):
            p = T.v(g, v)
            text(surf, k, p, 22, (10, 10, 10), True, "c")
        text(surf, f"{st.get('kind', '')}  slot {st.get('i', 0) + 1}  candidate v{st.get('value', '')}   (green=placed, red=pruned)", (view.x + 10, view.y + 6), 22, C.ACCENT)

    def draw_heap(self, surf, view, st):
        text(surf, f"{st.get('kind', '')} key {st.get('key', '')}", (view.x + 10, view.y + 6), 24, C.ACCENT)
        arr = st.get("heap", [])
        for i, k in enumerate(arr):
            lvl = (i + 1).bit_length() - 1
            pos = i + 1 - (1 << lvl)
            cnt = 1 << lvl
            x = view.x + view.w * (pos + 0.5) / cnt
            y = view.y + 80 + lvl * 85
            if i > 0:
                px = view.x + view.w * (((i - 1) // 2 + 1 - (1 << (((i - 1) // 2 + 1).bit_length() - 1))) + 0.5) / (1 << (((i - 1) // 2 + 1).bit_length() - 1))
                py = view.y + 80 + (((i - 1) // 2 + 1).bit_length() - 1) * 85
                pygame.draw.line(surf, C.LINE, (px, py), (x, y), 2)
            pygame.draw.circle(surf, (60, 100, 150) if i else C.ACCENT, (int(x), int(y)), 24)
            lab = str(k[0]) if isinstance(k, tuple) else str(k)
            text(surf, lab, (int(x), int(y)), 20, C.TEXT, True, "c")
        text(surf, "min-heap (root = smallest key; for top-k the root is the WORST kept)", (view.x + 10, view.bottom - 28), 20, C.DIM)

    def draw_array(self, surf, view, st):
        arr = st.get("array") or (self.steps[0].get("array") if self.steps else [])
        if not arr:
            return
        n = len(arr)
        bw = (view.w - 40) // n
        mx = max(arr)
        hi = {st.get("i"), st.get("j")} - {None}
        for i, val in enumerate(arr):
            h = int((view.h - 90) * val / mx)
            col = (240, 190, 60) if i in hi else (90, 140, 210)
            lo, hi_ = st.get("lo"), st.get("hi")
            if lo is not None and hi_ is not None and lo <= i < hi_ and i not in hi:
                col = (110, 190, 140)
            r = pygame.Rect(view.x + 20 + i * bw, view.bottom - 20 - h, bw - 4, h)
            pygame.draw.rect(surf, col, r)
            text(surf, val, (r.centerx, r.y - 6), 18, C.TEXT, anchor="c")
        text(surf, f"{st.get('algo', '')}: {st.get('kind', '')}   yellow = compared, green = active range", (view.x + 10, view.y + 6), 22, C.ACCENT)
