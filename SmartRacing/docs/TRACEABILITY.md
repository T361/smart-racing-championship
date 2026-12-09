# TRACEABILITY - requirement -> file / function / test / report section

| Requirement (brief / spec) | Implementation | Test | Report |
|---|---|---|---|
| 3 circuits, >=10 ordered checkpoints, >=2 shortcuts, cycle, dead end, difficulty 1-5, services, events | data/tracks/circuit_{1,2,3}.json, events_N.json, scripts/author_circuits.py | test_hand_authored_circuits_satisfy_spec | 3.5 |
| Validator (Section 6) | core/validator.py validate_track | test_validator_flags_* , test_invalid_candidates_rejected_with_specific_reasons | 3.5 |
| Graph, dynamic updates, version | core/graph.py | tests/test_graph.py | 3.1-3.2 |
| Cost model + presets differ | core/costs.py, rules.PRESETS | test_presets_select_different_routes_hard_requirement, test_displayed_cost_equals_optimised_cost | 3.3 |
| BFS / DFS | core/bfs_dfs.py | tests/test_bfs_dfs.py | 5.1-5.2 |
| Dijkstra / A* / ordered planner | core/shortest_path.py | tests/test_routing.py | 5.3-5.5 |
| Knapsack DP, greedy, refuel DP, planner, validate_plan | core/knapsack.py, refuel_dp.py, planner.py | tests/test_resources.py | 5.6-5.7 |
| Backtracking, Kruskal, generator | core/backtracking.py, mst.py, track_gen.py | tests/test_mst_gen.py | 5.8-5.9 |
| Event heap, lazy cancel, overlapping effects | core/events.py, heap.py | tests/test_events.py | 5.10 |
| Sorting, top-k, one comparator, scoring | core/sorting.py, scoring.py | tests/test_heap_sorting.py, test_race.py | 5.11-5.14 |
| Opponents (3 deterministic) + human | core/racers.py | test_baseline_no_events_each_bot_deterministic_and_distinct, test_human_scripted_manual_input_sequence | 3.4 |
| Race rules, laps, fuel, nitro, DNF, recovery | core/race_engine.py, rules.py, docs/RULES_FROZEN.md | tests/test_race.py | 2.2, 3.4 |
| Determinism | seeded RNG, ms rounding | test_determinism_two_runs_identical_logs, test_tick_mode_equals_event_mode | 2.3 |
| 5 GUI screens | ui/*.py | tests/test_ui_smoke.py | 9.3 |
| Lab uses same code | ui/lab.py observers | tests/test_integration_same_code.py | 6 |
| 5 experiments, CSVs, charts | experiments/exp1..5, run_all.py | test_run_all_quick_regenerates_everything | 8 |
| Challenges 1-3 | track_gen.py + Explorer; Explorer multi-objective; Dashboard live sim | test_generated_tracks_pass_validator; UI smoke | 9.2 |
| >=150 tests, >=90% coverage | tests/, results/test_report.txt | - | 7 |
| Report PDF, 10 parts, >=35 pages | scripts/build_report.py | scripts/verify_report.py | - |
| README, RULES_FROZEN, DECISIONS, CRITIQUES, VIVA_GUIDE, ASSETS | docs/, README.md | test_rules_frozen | - |
| ZIP name 24I-3106_24I-3166_24I-3015_B.zip, verified | scripts/package.py | extract-and-test in package.py | - |
