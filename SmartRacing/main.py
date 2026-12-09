"""Smart Racing Championship - entry point.  `python main.py` (add --smoke for a headless self-test)."""
import os
import sys


def smoke():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from ui.app import App
    from ui.menu import MenuScene
    from ui.explorer import ExplorerScene
    from ui.lab import LabScene
    from ui.race import RaceScene
    app = App()
    for make in (lambda: MenuScene(app), lambda: ExplorerScene(app, "circuit_1", "quick"),
                 lambda: RaceScene(app, "circuit_1", "quick", "Balanced"), lambda: LabScene(app)):
        app.goto(make())
        for _ in range(3):
            app.frame(0.05, [])
        if app.error:
            print("SMOKE FAILED:", app.error)
            return 1
    print("SMOKE OK: menu, explorer, race and lab each rendered frames")
    return 0


if __name__ == "__main__":
    if "--smoke" in sys.argv:
        sys.exit(smoke())
    from ui.app import main
    main()
