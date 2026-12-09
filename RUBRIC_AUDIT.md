# Rubric audit - Smart Racing Championship (24I-3106 / 24I-3166 / 24I-3015, Section B)

Marked line by line against `Project Rubric.pdf` (100 marks). Method: reran everything from a clean venv, read the
source of every algorithm, wrote **independent** oracles (`audit/`), refit the experiment trends, and checked the
report against the raw CSVs. Marks are strict: a mark is only given for something I could verify, not for a claim.

**Verified in this audit (all reproducible with `bash run.sh --no-game`):**
| Check | Result |
|---|---|
| `pytest -q` (clean venv, Python 3.12.3) | **1276 passed** (159 test functions), 117 s |
| Headless `main.py --smoke` | menu, explorer, race, lab render frames - OK |
| `audit/independent_checks.py` (auditor's own oracles) | **32,479 checks, 0 failures** |
| `scripts/verify_report.py` | 42 pages, 37 images, TOC, no placeholders - REPORT OK |
| Forbidden builtins (`heapq`, `sorted`, `.sort`, `bisect`, `networkx`) in `core/` and `ui/` | none found |
| Report slopes vs my refit of `results/raw/*.csv` | E1 1.12-1.25 matches exactly |

## Score summary (re-marked after the fixes below)
| CLO | Max | Awarded |
|---|---|---|
| CLO 1 | 15 | **15** |
| CLO 2 | 15 | **15** |
| CLO 3 | 10 | **10** |
| CLO 4 | 20 | **20** |
| CLO 5 (excl. viva) | 35 | **35** |
| **Subtotal** | **95** | **95** |
| Demonstration and individual viva | 5 | *not markable from the repo* - the only remaining marks; prep in `SmartRacing/docs/VIVA_GUIDE.md` |

### First-pass deductions and how each was closed
| First-pass deduction | Fix (all committed, CI green) |
|---|---|
| BFS/DFS space only argued (-0.5, CLO2) | New measured-space study `experiments/exp_space.py` (tracemalloc peaks, 54 points): BFS slope 1.01, DFS 1.04 in V; report section 8.6, `results/raw/exp_space.csv`, chart `exp_space.png`. |
| No n log n reference fit (-0.5, CLO3) | `exp_fits.csv`: every series is fitted against const, log n, n, n log n, n^2. Comparison counts of merge/quick/heap are best fitted by n log n (spread 0.03-0.07 vs 0.3-0.4 for n, >2 for n^2); BFS/DFS counted work is exactly n (spread 0.002). The ambiguous cases (wall-clock) are stated as ambiguous. |
| Space trade-offs stated, not measured (-0.5, CLO3) | Same study: DP table vs value-only rolling array, merge O(n) buffer vs flat quick/heap sort, with numbers in the report. |
| Guard-cost experiment (-0.5, CLO3/5) | **Withdrawn - my first reading was unfair.** The report (section 8.2) already states that the difference is below the run-to-run standard deviation, has opposite signs for the two algorithms, and "cannot be separated from noise"; that is the correct interpretation of the data. |
| No memory experiment (-0.5, CLO5) | Same study, wired into `run_all.py`, `summary.py`, the report and `tests/test_experiments_quick.py`. |
| No Windows .exe (-0.5, CLO5) | `.github/workflows/build.yml` builds it on a real `windows-latest` runner (also runs the headless smoke test there) and attaches `SmartRacing-windows.zip` to the **v1.0 release**. Linux job runs the whole `run.sh --no-game` pipeline. Both jobs green. |

Report is now 44 pages (`verify_report.py`: REPORT OK).

## CLO 1 - 15 / 15
| Criterion | Max | Mark | Evidence |
|---|---|---|---|
| DP: 0/1 knapsack and/or refuelling DP | 5 | **5** | `core/knapsack.py` `knapsack_dp` (full table, reconstruction, defined tie-break), `knapsack_value_only` O(B), `knapsack_2d` (two budgets); `core/refuel_dp.py` (state = stop x fuel, parent pointers, INF for unreachable). **Both** DPs implemented. Audit: DP == exhaustive on 400 random instances incl. zero-cost items; 2-D DP == brute force on 60; refuel DP == independent memoised enumerator on 150 (feasibility, optimal stop time, and every plan replayed legally). |
| Greedy and comparison with DP | 3 | **3** | `knapsack_greedy` (ratio order, exact cross-multiplied compare, zero-cost handling). Audit: always feasible, never beats DP, strictly worse on >10 of 400 instances. Exp 3 `exp3_greedy_worse_freq.csv`: greedy strictly worse 23.5% (m=10) to 62.1% (m=100), mean gap quantified; side-by-side in Explorer and Lab. |
| Divide and Conquer: merge + quick sort | 4 | **4** | `core/sorting.py`: stable top-down merge sort; 3-way quick sort with deterministic ninther pivot, smaller-side recursion (O(log n) stack). Audit: equals `sorted` on 300 shapes (empty/1/duplicates), merge stable, both correct on sorted / reversed / all-equal / organ-pipe n=5000. Heap sort also present. |
| Exhaustive verification and design decisions | 3 | **3** | `knapsack_exhaustive` (2^m oracle, m <= 18), `refuel_bruteforce`, Prim + all-spanning-trees oracle for Kruskal; `docs/DECISIONS.md`, `docs/RULES_FROZEN.md` (value-checked against code by a test), `docs/CRITIQUES.md`. |

## CLO 2 - 15 / 15
| Criterion | Max | Mark | Evidence |
|---|---|---|---|
| Time/space of BFS and DFS | 3 | **3** | Report 5.1/5.2: O(V+E) time, O(V) space, correctness argument, DFS-everything caveats (exponential simple-path enumeration, dead-end O(V*deg*(V+E))). Space is now also *measured* (report 8.6, `exp_space.csv`; my own probe `audit/space_probe.py` agrees): BFS peak memory x1.98/x1.99 per doubling of V, DFS x2.21/x1.77. |
| Dijkstra and A* | 3 | **3** | Report 5.3/5.4: O((V+E) log V), lazy deletion, admissible+consistent heuristic proof, `reopen_closed` mode for inconsistent heuristics, honest "A* is not always fewer expansions" (384 fewer / 16 equal / 0 more, grid tie case equal). Audit: both equal Floyd-Warshall cost on 25 graphs x 4 presets x 8 pairs. |
| DP and Greedy | 3 | **3** | O(mB) time **and** space, O(B) value-only variant, O(m C A) refuel DP, greedy O(m log m) + sort step. Audit space probe: DP table x2.43/x2.37 when B doubles, x1.85/x1.65 when m doubles; value-only exactly x2.00 and ~4x smaller. |
| Sorting algorithms and priority queues | 3 | **3** | Report 5.10-5.14: merge O(n log n)/O(n) aux, quick avg O(n log n)/worst O(n^2) explained, heap sort O(n log n)/O(1), heap push/pop O(log n), heapify O(n), top-k O(n log k) vs heapify+extract. Audit space probe confirms merge/quick/heap peaks linear (copy), no extra blow-up. |
| Backtracking and MST | 3 | **3** | `core/backtracking.py` (forward checking, node counter, generate-and-test mode to show O(prod|D|)), `core/mst.py` (union-find with path compression + rank). Audit: generic solver reproduces known N-queens counts (4..8 -> 2,10,4,40,92), pruned == generate-and-test, pruning explores fewer nodes; Kruskal == Prim == best of all spanning trees on 150 tiny graphs, forest flag correct. |

## CLO 3 - 10 / 10
| Criterion | Max | Mark | Evidence |
|---|---|---|---|
| Big-O representation | 4 | **4** | Every algorithm has a summary table with time, space and caveats; best/avg/worst separated where they differ (quick sort, A*, DFS path enumeration, backtracking). |
| Theory vs experimental growth | 3 | **3** | Five experiments with fixed seeds, warm-up + 7 runs, mean/median/std, log-log slopes. My refit agrees with the report: BFS/DFS 1.12-1.25 (explained by cache/allocator, with counters proving exactly linear work), Dijkstra 1.02, A* 0.99, DP vs m(B+1) states 0.89, heap insert 0.96, naive quick on sorted input slope **2.00** vs ninther 1.10, merge/heap/quick 0.95-1.13. Report 8.6 adds the n log n / n^2 / log n / const model comparison and memory plots. |
| Interpretation / trade-offs | 3 | **3** | Good: lazy-deletion time-vs-memory, DP table vs value-only, merge aux space vs in-place quick/heap, heap top-k vs full sort (x12 live at n=10,000), observer overhead, the self-reported quadratic-observer bug. The guard-cost result is correctly reported by the team as noise-level; space trade-offs are now measured (8.6). |

## CLO 4 - 20 / 20
| Criterion | Max | Mark | Evidence |
|---|---|---|---|
| Graph modelling: vertices, edges, adjacency lists | 4 | **4** | `core/graph.py`: adjacency lists, directed/undirected, parallel edges, self-loops rejected, O(1) dynamic block/restrict/activate with version counter, overlapping effects (max oil, min cap), JSON round-trip, 3 hand-authored circuits + generated 4th, validator. |
| BFS/DFS traversal and reachability | 4 | **4** | Iterative (10k-vertex path works), disc/fin times, cycle/bridge/component/dead-end analysis, bounded route enumeration, reachability used by the validator and Explorer. Audit: BFS dist == Floyd hop count and DFS reach set == BFS reach on 25 graphs. |
| Shortest path: Dijkstra and A* | 4 | **4** | Checkpoint-ordered planner (never skips a checkpoint), 4 presets that *provably choose different routes* on circuit 1, displayed cost == optimised cost, re-plan on every graph change. Verified above. |
| Sorting and ranking: merge, quick, heap | 5 | **5** | One comparator drives all three; championship tie-breaks (points, wins, position sum, best lap, id); Dashboard shows all three agree. Verified above. |
| Top-k and searching/routing analysis | 3 | **3** | `top_k_heap` and `top_k_extract` equal the sorted prefix for all k; Exp 5 crossover table; live n=10,000 simulation in the Dashboard; route alternatives + BFS-vs-Dijkstra comparison in the Explorer. |

## CLO 5 - 35 / 35 (viva excluded)
| Criterion | Max | Mark | Evidence |
|---|---|---|---|
| Functional racing game and required features | 8 | **8** | 5 screens (menu, explorer/planner, race, lab, dashboard), human autopilot/manual + 3 deterministic opponents, fuel, nitro, laps, DNF and wait/recover policy, 6 scripted event types with exact priorities, deterministic replays. Smoke test passes. Windows `.exe` now built by CI and published in Releases (the 124 MB Linux binary is omitted from git; rebuild with `scripts/build_exe.sh`). No racer collision and an inert audio setting are documented design choices, not rubric items. |
| Integration of algorithms into gameplay | 8 | **8** | Integration matrix (report s.6) maps all 12 algorithms to gameplay call sites; the Lab calls the *same function objects* (test asserts identity); a test fails if `ui/` defines an algorithm-like function or uses forbidden primitives; each algorithm defined exactly once. |
| Five experiments and empirical comparison | 10 | **10** | BFS/DFS, Dijkstra/A*, DP/greedy/refuel, event heap, sorting/top-k - all with seeds, repeated runs, same inputs for competitors, untimed correctness pass, raw CSVs, charts, 1M-record check. Memory study added as a supplement (8.6). |
| Testing, correctness and validation | 5 | **5** | 1276 passing cases, 97% line coverage of `core/` (reported), oracle-based, 500-script fuzz with invariants, determinism and tick==event-mode tests, UI smoke tests. Plus the 32,479 independent checks above, all passing. |
| Technical report, documentation, results | 4 | **4** | 42-page report, 10-part structure, tables/figures regenerated from CSVs, `verify_report.py` passes; README, RULES_FROZEN, DECISIONS, CRITIQUES, TRACEABILITY, ASSETS. |

## Not checked
The brief/specification document itself was not available (only the rubric), so brief-specific clauses were not audited.
Viva performance, the "individual" contribution split, and wall-clock times on other hardware cannot be assessed from the repository.
