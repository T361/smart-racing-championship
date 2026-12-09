# Smart Racing Championship

Design and Analysis of Algorithms - Section B - deadline 05 December 2026.
Group: **24I-3106 Salman Asad, 24I-3166 Bilal Tahir, 24I-3015 Taimoor Shaukat**.

A 2D top-down racing game whose gameplay, visualisation and experiments are driven by 12 hand-written algorithms
(BFS, DFS, Dijkstra, A*, DP knapsack/refuel, greedy, backtracking, Kruskal, heap/priority queue, merge, quick and heap sort).
No ML/RL; opponents follow fixed deterministic rules. The Algorithm Lab calls the SAME `core/` functions as gameplay.

## Features
- 3 hand-authored circuits (compact loop + cross-link, figure-eight with a critical bridge, one-way city with a highway), each with >= 10 ordered checkpoints, >= 2 shortcuts, cycles, dead ends, >= 3 fuel stations, >= 4 nitro pickups, difficulty 1-5 and scripted events; a validated generated 4th circuit.
- Human (autopilot or manual) + 3 deterministic opponents; fuel, nitro, laps, DNF and wait/recover policy.
- 5 screens: Main Menu, Track Explorer/Route Planner, Racing screen, Algorithm Lab, Championship Dashboard.
- Challenges: track generation, multi-objective planning (live weight editing), live top-k analytics (n = 10,000 simulation).
- 5 reproducible experiments, >= 150 tests (>= 90% coverage of `core/`), technical report PDF.

## Requirements
Python 3.11+ (developed on 3.12), `pygame-ce`, `matplotlib`, `numpy`, `reportlab`, `pytest`, `pytest-cov`, `pypdf` (see `requirements.txt`).

## Install and run
**Scripts path (guaranteed, any OS):** `./run.sh` (Linux/macOS) or `run.bat` (Windows). They create `.venv`, install `requirements.txt` and start `main.py`.
Manual: `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && python main.py`.
**Executable path:** if `Executable/` exists in the ZIP, run `Executable/SmartRacing/SmartRacing` (Linux `--onedir` build produced with `scripts/build_exe.sh`; a Windows .exe must be built on Windows with the same script, `pyinstaller --onedir --windowed`).
Headless self-test: `python main.py --smoke` (uses `SDL_VIDEODRIVER=dummy`).

## Controls
Menu: Up/Down/Enter or mouse, Esc = back. Explorer: left click = start, right click = destination, buttons on the right, Tab = next preset, Enter = start race.
Race: `P` pause, `1/2/3` speed 1x/2x/4x, `A` autopilot/manual, arrows or click = choose the next road (manual), `N` nitro, `F` refuel help (manual: `+/-` amount, Enter), `R` re-plan with the preset, `Tab` route overlay, `C` camera follow, `Esc` leave.
Lab: Step (Space/Right), Play/Pause (P), Reset (R), `-`/`+` speed.

## Tests, coverage, experiments, report
```
pytest -q                                   # all tests (about 30 s with the experiment smoke test)
pytest -q --cov=core                        # coverage (results/test_report.txt, results/coverage.txt)
python experiments/run_all.py --quick       # fast mode (writes to results/raw)
python experiments/run_all.py               # FULL mode used for the report (several minutes)
python scripts/build_report.py              # regenerates report/Technical_Report.pdf + .md from the CSVs
python scripts/capture_screens.py           # headless screenshots used in the report
```

## Folder map
`core/` pure algorithms and engine (no pygame) - `ui/` pygame screens - `data/tracks/` circuits, event scripts, generated track -
`experiments/` exp1-5 + `run_all.py` - `results/` raw CSVs, charts, summary, test report - `tests/` unit/integration/property/fuzz/UI-smoke tests -
`docs/` DECISIONS, RULES_FROZEN, BUILD_LOG, CRITIQUES, TRACEABILITY, VIVA_GUIDE - `report/` PDF + Markdown - `scripts/` authoring, build, report tooling.

## Known limitations
Racers do not collide (graph model). Pure-Python timings are dominated by interpreter overhead (see report section 8 limitations). No audio is shipped (the setting exists but is inert). The Linux executable cannot be cross-built for Windows. Sorting: full grid to n = 100,000, plus a 1,000,000-record check on random and sorted input. The generated circuit is playable but has not been hand-balanced.

## Troubleshooting
*No window / `pygame.error: No available video device`*: run on a machine with a display or set `SDL_VIDEODRIVER=dummy` for the smoke test. *`ModuleNotFoundError: pygame`*: activate `.venv` / run `run.sh`. *Black or tiny window*: the canvas is letter-boxed; resize the window. Errors inside a screen are shown in a red bar at the bottom instead of closing the game (set `SR_DEBUG=1` to print the traceback).

## Acknowledgements
See `ASSETS_AND_ACKNOWLEDGEMENTS.md` (libraries, licenses; no external assets).
