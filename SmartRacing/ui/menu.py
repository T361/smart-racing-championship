"""Screen 1: Main Menu (+ Instructions, Settings, circuit chooser)."""
import pygame
from . import common as C
from .common import Button, text, panel, text_block, draw_tooltip, W, H
from core.rules import PRESETS


class BaseScene:
    def __init__(self, app):
        self.app = app
        self.buttons = []

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.click(e.pos):
                    break
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.back()

    def back(self):
        self.app.goto(MenuScene(self.app))

    def update(self, dt):
        pass

    def draw_buttons(self, surf):
        m = self.app.mouse()
        for b in self.buttons:
            b.draw(surf, m)
        draw_tooltip(surf, self.buttons, m)


class MenuScene(BaseScene):
    def __init__(self, app):
        super().__init__(app)
        self.sel = 0
        items = [("Start Championship", self.start_champ, "3 races on circuits 1-3 with points, standings and a champion."),
                 ("Quick Race", self.quick, "Pick any circuit (including the generated one) and race once."),
                 ("Algorithm Lab", self.lab, "Step through BFS, DFS, Dijkstra, A*, DP, Greedy, Kruskal, Backtracking, heap and sorting - the SAME core code the game uses."),
                 ("Instructions", self.instr, "Rules, controls and how the algorithms are used."),
                 ("Settings", self.settings, "Laps, default preset, events, sound, seed, time limit, counters."),
                 ("Quit", self.quit, "")]
        for i, (lab, cb, tip) in enumerate(items):
            self.buttons.append(Button((440, 250 + i * 62, 400, 50), lab, cb, tip))

    def start_champ(self):
        from .explorer import ExplorerScene
        s = self.app.session
        s.reset_championship()
        self.app.goto(ExplorerScene(self.app, "circuit_1", "championship"))

    def quick(self):
        self.app.goto(CircuitChooser(self.app))

    def lab(self):
        from .lab import LabScene
        self.app.goto(LabScene(self.app))

    def instr(self):
        self.app.goto(InstructionsScene(self.app))

    def settings(self):
        self.app.goto(SettingsScene(self.app))

    def quit(self):
        self.app.running = False

    def handle(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(self.buttons)
            elif e.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % len(self.buttons)
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.buttons[self.sel].cb()
            elif e.key == pygame.K_ESCAPE:
                return
            return
        super().handle(e)

    def draw(self, surf):
        C.text(surf, "SMART RACING", (W // 2, 70), 96, C.ACCENT, True, "tc")
        C.text(surf, "CHAMPIONSHIP", (W // 2, 140), 64, C.TEXT, True, "tc")
        C.text(surf, "The Algorithmic Racing Challenge  -  Design and Analysis of Algorithms", (W // 2, 205), 26, C.DIM, False, "tc")
        for i, b in enumerate(self.buttons):
            b.color = (70, 80, 40) if i == self.sel else C.PANEL2
        self.draw_buttons(surf)
        C.text(surf, "Up/Down + Enter, or click.   Esc = back everywhere.", (W // 2, 650), 22, C.DIM, False, "tc")
        C.text(surf, "24I-3106 Salman Asad   24I-3166 Bilal Tahir   24I-3015 Taimoor Shaukat   |   Section B", (W // 2, 685), 22, C.DIM, False, "tc")


class CircuitChooser(BaseScene):
    def __init__(self, app):
        super().__init__(app)
        from core.track_io import load_track
        self.keys = app.session.circuits()
        for i, k in enumerate(self.keys):
            try:
                title = load_track(k).meta.get("title", k)
            except Exception:
                title = k
            self.buttons.append(Button((400, 220 + i * 70, 480, 54), title, (lambda k=k: self.go(k)), "Race this circuit once."))
        self.buttons.append(Button((400, 220 + len(self.keys) * 70, 480, 54), "Back", self.back))

    def go(self, k):
        from .explorer import ExplorerScene
        self.app.session.reset_championship()
        self.app.goto(ExplorerScene(self.app, k, "quick"))

    def draw(self, surf):
        C.text(surf, "Quick Race: choose a circuit", (W // 2, 120), 52, C.ACCENT, True, "tc")
        if "generated" not in self.keys:
            C.text(surf, "(Generate a 4th circuit from the Track Explorer: 'Generate Track')", (W // 2, 170), 24, C.DIM, False, "tc")
        self.draw_buttons(surf)


class InstructionsScene(BaseScene):
    TXT = ("GOAL: finish all laps first. A lap counts only after ALL mandatory checkpoints (blue numbered circles) are visited in order and you cross the checkered finish line.\n"
           "PLAN: in the Track Explorer use BFS/DFS to inspect the graph, Dijkstra/A* to compare routes under four cost presets, and the Resource panel (DP vs Greedy) for nitro and refuel advice.\n"
           "RACE: cars follow graph edges. Fuel (100 max) is used per road (x1.1 per difficulty level); buy up to 40 at a fuel station (3 s stop). Nitro: up to 3 charges, 1.5x speed for 4 s but 2x fuel. Oil, closures, speed limits and station outages arrive from a priority queue of events; routes are recalculated without restarting.\n"
           "KEYS (race): P pause   1/2/3 speed 1x/2x/4x   A autopilot/manual   Arrows or click = choose road   N nitro   F refuel prompt (+/-, Enter)   R re-plan   Tab route overlay   C camera   Esc leave.\n"
           "SCORING: 25-18-15-12-10-8-6-4-2-1, +1 fastest lap. Ties: more wins, lower sum of positions, faster best lap, lower racer id. DNF and unfinished racers score 0.\n"
           "NO ML: opponents follow fixed rules - Main Mike (fixed route + detour table), Shortcut Sue (takes the shortcut while open), Direct Dan (min-distance Dijkstra).")

    def __init__(self, app):
        super().__init__(app)
        self.buttons.append(Button((560, 650, 160, 44), "Back", self.back))

    def draw(self, surf):
        C.text(surf, "Instructions", (W // 2, 40), 52, C.ACCENT, True, "tc")
        panel(surf, pygame.Rect(90, 110, 1100, 520))
        text_block(surf, self.TXT, pygame.Rect(110, 125, 1060, 490), 25, C.TEXT, 28)
        self.draw_buttons(surf)


class SettingsScene(BaseScene):
    def __init__(self, app):
        super().__init__(app)
        s = app.session.settings
        rows = [("Laps", lambda: s.__setattr__("laps", 3 if s.laps == 2 else 2), lambda: s.laps),
                ("Default preset", lambda: s.__setattr__("preset", list(PRESETS)[(list(PRESETS).index(s.preset) + 1) % 4]), lambda: s.preset),
                ("Events on", lambda: s.__setattr__("events_on", not s.events_on), lambda: "ON" if s.events_on else "OFF"),
                ("Sound", lambda: s.__setattr__("sound", not s.sound), lambda: "ON" if s.sound else "OFF (no audio assets)"),
                ("Seed (generator)", lambda: s.__setattr__("seed", s.seed + 1), lambda: s.seed),
                ("Time limit (s)", lambda: s.__setattr__("time_limit", {300: 600, 600: 900, 900: 1800, 1800: 300}.get(s.time_limit, 900)), lambda: s.time_limit),
                ("Show counters", lambda: s.__setattr__("show_counters", not s.show_counters), lambda: "ON" if s.show_counters else "OFF")]
        self.rows = rows
        for i, (lab, cb, val) in enumerate(rows):
            self.buttons.append(Button((760, 150 + i * 62, 220, 46), "Change", cb, "Click to cycle the value."))
        self.buttons.append(Button((560, 620, 160, 46), "Back", self.back))

    def draw(self, surf):
        C.text(surf, "Settings", (W // 2, 50), 52, C.ACCENT, True, "tc")
        for i, (lab, cb, val) in enumerate(self.rows):
            C.text(surf, lab, (300, 160 + i * 62), 30)
            C.text(surf, val(), (520, 160 + i * 62), 30, C.ACCENT)
        self.draw_buttons(surf)
