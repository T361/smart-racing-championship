"""Headless screenshots for the report (SDL dummy driver, pygame image.save)."""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("SR_GENERATED_DIR", __import__("tempfile").mkdtemp())
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
from ui.app import App
from ui.menu import MenuScene, InstructionsScene, SettingsScene
from ui.explorer import ExplorerScene
from ui.race import RaceScene
from ui.lab import LabScene
from ui.dashboard import DashboardScene

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "report", "figures")
os.makedirs(OUT, exist_ok=True)
app = App()


def shot(name):
    app.frame(0.016, [])
    assert app.error is None, (name, app.error)
    pygame.image.save(app.canvas, os.path.join(OUT, name + ".png"))


app.goto(MenuScene(app)); shot("screen1_menu")
app.goto(InstructionsScene(app)); shot("screen1_instructions")
app.goto(SettingsScene(app)); shot("screen1_settings")
ex = ExplorerScene(app, "circuit_1", "quick"); app.goto(ex)
ex.run(ex.act_bfs); shot("screen2_bfs")
ex.run(ex.act_dfs); shot("screen2_dfs")
ex.run(ex.act_compare); shot("screen2_compare")
ex.start, ex.dest = 7, 9
ex.run(ex.act_presets); shot("screen2_presets_differ")
ex.run(ex.act_resources); shot("screen2_resources")
ex.start, ex.dest = ex.g.start_vertex(), ex.g.finish_vertex()
ex.run(lambda: ex.act_path("astar"))
eid = ex.g.edge_between(*ex.layers[0][0][:2]).id if len(ex.layers[0][0]) > 1 else None
ex.g.block_edge(ex.g.edge_between(ex.layers[0][0][1], ex.layers[0][0][2]).id) if len(ex.layers[0][0]) > 2 else None
ex.last(); shot("screen2_closure_reroute")
ex.reset_roads(); ex.start, ex.dest = 7, 9; ex.toggle_multi(); ex.bump_w(1, 0.45); shot("screen2_multiobjective")
ex.toggle_multi(); ex.seed = 3; ex.generate(); shot("screen2_generate_track")
ex3 = ExplorerScene(app, "circuit_3", "quick"); app.goto(ex3); ex3.run(ex3.act_plan); shot("screen2_circuit3_plan")
ex2 = ExplorerScene(app, "circuit_2", "quick"); app.goto(ex2); ex2.run(ex2.act_dfs); shot("screen2_circuit2_bridge")
race = RaceScene(app, "circuit_1", "championship", "Balanced"); app.goto(race)
race.speed = 4
for i in range(2000):
    app.frame(0.1, [])
    if race.engine.time > 38 and not os.path.exists(os.path.join(OUT, "screen3_race_events.png")):
        shot("screen3_race_events")
    if race.finished:
        break
shot("screen3_race_finished")
race.follow = True; race.finished = False; shot("screen3_race_follow")
race.finished = True
race.results = race.engine.results()
dash = DashboardScene(app, race); app.goto(dash); dash.toggle_live(); app.frame(0.6, [])
shot("screen5_dashboard")
lab = LabScene(app); app.goto(lab)
for algo, frac, nm in (("BFS", 0.5, "bfs"), ("Dijkstra", 0.6, "dijkstra"), ("A*", 0.6, "astar"), ("Knapsack DP", 0.6, "dp"), ("Greedy knapsack", 1.0, "greedy"),
                       ("Kruskal MST", 0.7, "kruskal"), ("Backtracking", 0.6, "backtracking"), ("Heap / event queue", 0.5, "heap"),
                       ("Merge sort", 0.5, "merge"), ("Quick sort", 0.5, "quick"), ("Top-k (size-k heap)", 0.5, "topk")):
    lab.pick(algo); lab.idx = max(0, int((len(lab.steps) - 1) * frac)); shot("screen4_lab_" + nm)
print("screens written to", OUT, len(os.listdir(OUT)))
