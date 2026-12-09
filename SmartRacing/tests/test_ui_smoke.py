import os
import pygame
import pytest
from ui.app import App
from ui.menu import MenuScene, CircuitChooser, InstructionsScene, SettingsScene
from ui.explorer import ExplorerScene
from ui.race import RaceScene
from ui.lab import LabScene, ALGOS
from ui.dashboard import DashboardScene


@pytest.fixture(scope="module")
def app():
    a = App()
    yield a
    pygame.quit()


def frame(app, scene, n=2):
    app.goto(scene)
    app.error = None
    for _ in range(n):
        app.frame(0.016, [])
    assert app.error is None, app.error


def test_menu_screens_render(app):
    for S in (MenuScene, CircuitChooser, InstructionsScene, SettingsScene):
        frame(app, S(app))


@pytest.mark.parametrize("key", ["circuit_1", "circuit_2", "circuit_3"])
def test_explorer_renders_and_every_button_works(app, key):
    sc = ExplorerScene(app, key, "quick")
    frame(app, sc)
    for b in list(sc.buttons):
        if b.label in ("Back", "START RACE"):
            continue
        app.error = None
        b.cb()
        app.frame(0.016, [])
        assert app.error is None, (b.label, app.error)
    assert sc.out


def test_explorer_closure_reroute_and_unreachable(app):
    sc = ExplorerScene(app, "circuit_1", "quick"); frame(app, sc)
    sc.run(lambda: sc.act_path("dijkstra"))
    before = list(sc.layers[0][0])
    sc.g.block_edge(sc.g.edge_between(before[0], before[1]).id)
    sc.last()
    assert sc.layers and sc.layers[0][0] != before
    sc.start = 24
    for e in list(sc.g.neighbors(24)): sc.g.block_edge(e[0].id)
    sc.run(sc.act_bfs); assert any("UNREACHABLE" in l or "unreachable" in l for l in sc.out)


def test_race_screen_runs_to_finish_and_dashboard(app):
    app.session.reset_championship()
    sc = RaceScene(app, "circuit_1", "championship", "Balanced"); frame(app, sc)
    sc.speed = 4
    for _ in range(4000):
        app.frame(0.1, [])
        if sc.finished: break
    assert sc.finished and app.error is None
    d = DashboardScene(app, sc); frame(app, d); d.toggle_live(); app.frame(0.6, []); app.frame(0.016, [])
    assert app.error is None and d.agree


def test_race_keys_do_not_crash(app):
    sc = RaceScene(app, "circuit_2", "quick", "Speed"); frame(app, sc)
    for k in (pygame.K_p, pygame.K_p, pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_n, pygame.K_r, pygame.K_TAB, pygame.K_c, pygame.K_a, pygame.K_f, pygame.K_a):
        app.frame(0.05, [pygame.event.Event(pygame.KEYDOWN, key=k)])
    for _ in range(100): app.frame(0.1, [])
    assert app.error is None


@pytest.mark.parametrize("algo", ALGOS)
@pytest.mark.parametrize("source", ["track", "generated"])
def test_lab_every_algorithm_steps_and_renders(app, algo, source):
    sc = LabScene(app); sc.source = source; sc.pick(algo); frame(app, sc)
    assert sc.steps
    sc.step(); sc.toggle_play(); app.frame(0.5, []); sc.reset(); sc.idx = len(sc.steps) - 1; frame(app, sc, 1)


def test_window_resize_and_esc_spam(app):
    sc = MenuScene(app); frame(app, sc)
    pygame.display.set_mode((900, 500), pygame.RESIZABLE)
    for _ in range(30): app.frame(0.016, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)])
    pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    assert app.error is None


def test_scene_exception_is_shown_not_raised(app):
    class Boom(MenuScene):
        def draw(self, surf): raise RuntimeError("boom")
    app.goto(Boom(app)); app.frame(0.016, []); assert "boom" in app.error; app.error = None


def test_switching_to_autopilot_at_station_prompt_does_not_freeze(app):
    """Regression: manual -> station prompt -> back to autopilot used to leave the car waiting forever."""
    sc = RaceScene(app, "circuit_1", "quick", "Balanced"); frame(app, sc)
    sc.set_manual(True); sc.speed = 4
    for _ in range(3000):
        app.frame(0.1, [])
        if sc.human.state.get("await_station"): break
        if sc.human.state.get("await_input"):
            sc.engine.human_choose(sc.human, sc.choices()[0])
    assert sc.human.state.get("await_station"), "never reached a station in manual mode"
    sc.set_manual(False)
    assert not sc.human.state.get("await_station") and not sc.human.state.get("await_input")
    for _ in range(4000):
        app.frame(0.1, [])
        if sc.finished: break
    assert sc.finished and app.error is None
