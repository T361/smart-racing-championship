# BUILD LOG

| Phase | What was done | Tests / evidence | Issues -> fixes |
|---|---|---|---|
| P0 | scaffold, git, RULES_FROZEN (commit in FROZEN_COMMIT.txt), DECISIONS | pytest runs | - |
| P1-P2 | graph, heap, counters, BFS/DFS | tests/test_graph.py, test_bfs_dfs.py, test_heap_sorting.py | - |
| P3 | costs, Dijkstra, A*, ordered planner | A* = Dijkstra on 120 random graphs + 3 circuits x 4 presets | - |
| P4 | knapsack, greedy, refuel DP, planner, validate_plan | DP = exhaustive (120), refuel = brute force (100) | - |
| P5 | Kruskal, backtracking, generator, validator | 20 generated seeds valid, invalid rejected | validator ALT_ROUTES on circuits 1/2 -> second pit road |
| P6 | event queue | ties, cancel, overlap, 10k oracle | block-expiry bug (critique R2-1) |
| P7 | racers, engine, scoring, sorting | determinism, tick = event mode, fuzz 500 | strict refuel rule DNF in 3 laps -> D-14 |
| P8 | 3 circuits + validation | all pass | - |
| P9 | 5 UI screens, Lab, challenges | UI smoke tests; 28 screenshots | stale Explorer state -> fixed |
| P10 | experiments 1-5 | `python experiments/run_all.py` regenerates all CSV/charts | quadratic observer bug (R3-1) -> fixed, rerun |
| P11 | challenges 1-3 | tests + screenshots | - |
| P12 | report PDF | `scripts/verify_report.py`: pages, images, TOC, 10 sections, no placeholders | TOC listed its own title -> style fixed |
| P13 | critique rounds 1-5 | docs/CRITIQUES.md | see there |
| P14 | PyInstaller build, package, verification | `scripts/package.py` output below | `--add-data` path -> fixed |

## Definition of done (Section 21) - evidence
- [x] 3 playable circuits, validator pass: `test_hand_authored_circuits_satisfy_spec`
- [x] human + 3 deterministic opponents, 2+ laps, DNF and recovery: `tests/test_race.py`
- [x] 5 GUI screens, every function reachable: `tests/test_ui_smoke.py`, report 9.3
- [x] 12 algorithms by hand, Lab = same code: `tests/test_integration_same_code.py`
- [x] cost normalisation documented; displayed = optimised; presets differ: RULES_FROZEN, tests
- [x] event heap (time, priority, seq), lazy cancel, overlap, validation, expiry: `tests/test_events.py`
- [x] scoring table, one comparator for all sorts and top-k: `tests/test_heap_sorting.py`
- [x] 5 experiments with raw CSV, charts, interpretation, one command: `results/raw`, report section 8
- [x] 3 challenges: report 9.2, tests, screenshots
- [x] >= 150 tests, >= 90% coverage: 159 test functions / 1276 cases, 97% (`results/test_report.txt`)
- [x] report PDF, 10 parts, >= 35 pages, no placeholders: 42 pages (`scripts/verify_report.py`)
- [x] README, RULES_FROZEN, DECISIONS, CRITIQUES (5 rounds), TRACEABILITY, VIVA_GUIDE, ASSETS present
- [x] executable (Linux one-dir) + run scripts verified headlessly
- [x] ZIP on Desktop, integrity-checked, extract-tested (see package output / sidecar .sha256)

Known honest limitations: see report 9.1.

## Final package (scripts/package.py)
ZIP `24I-3106_24I-3166_24I-3015_B.zip` on the Desktop, 54.1 MB, testzip OK, manifest OK, extracted copy: smoke OK, executable smoke OK, PDF 42 pages, `pytest -q` 1276 passed, no network/process primitives in core/ui/main.py.
SHA-256 (also in the sidecar `.zip.sha256` on the Desktop): a78cd9c3421e92a572a104b5a7210f973cb1efa6ef94332a9509880b0cf02194
(This line was added after packaging, so the in-ZIP copy of BUILD_LOG does not contain it.)
