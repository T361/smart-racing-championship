# VIVA GUIDE - Smart Racing Championship

Everyone must be able to explain everything. Each module below: plain-language idea, key functions, why that complexity,
likely viva questions with model answers. A 5-minute demo script is at the end.

## 0. The one-paragraph story
A circuit is a graph (vertices = intersections / checkpoints / services, edges = roads). BFS/DFS inspect it, Dijkstra/A*
find cheapest routes for a scalar cost, DP/greedy choose nitro pickups and refuel stops, a min-heap schedules road events,
Kruskal + backtracking generate new circuits, and merge/quick/heap sort rank the championship with ONE comparator.
The race engine, the Explorer and the Algorithm Lab all call the same `core/` functions.

## 1. Graph (`core/graph.py`)
Adjacency lists: O(V+E) memory, O(deg) neighbour iteration (a matrix is O(V^2) and wasteful for sparse roads).
`block_edge / unblock_edge / set_restricted / set_vertex_active` change one object (O(1)) and bump `graph.version`, so a
route can detect that it is stale. Temporary effects (oil, speed limits, closures) are stored independently in
`graph.effects`; `_refresh` recomputes the edge's effective state from ALL of them: MAX oil, MIN speed cap, blocked if ANY
block. Expiring one effect therefore cannot erase another.
**Q: how do overlapping effects work?** Each has its own id and expiry; effective state = recomputed from the remaining ones
(tests: two oil spills with different expiry; a speed restriction overlapping a blockage).

## 2. BFS / DFS (`core/bfs_dfs.py`)
BFS = queue + visited + parent; O(V+E) time, O(V) space; finds the path with the FEWEST EDGES, nothing else.
**Q: why does BFS fail for weighted routes?** The brief's example: S-T direct has 1 edge but length 10; S-A-B-T has 3 edges
of length 2 (total 6). BFS returns the 1-edge path. Dijkstra minimises weight.
DFS is iterative (explicit stack of iterators, no recursion limit - tested on a 10,000-vertex path). It gives
discovery/finish times, cycles (a back edge via a DIFFERENT edge id than the parent edge, so parallel edges form a cycle),
components, bridges (low-link), dead ends (brief's definition) and a bounded simple-path enumeration (max 20 routes).
**Q: is DFS path enumeration polynomial?** No - one DFS is O(V+E) but the number of simple paths can be exponential, so the
panel imposes a route limit and says when it truncated.

## 3. Dijkstra and A* (`core/shortest_path.py`, `core/costs.py`)
Dijkstra: hand-written binary heap, key `(cost, vertex id)` (ties deterministic), LAZY DELETION (skip an entry whose cost
is larger than the best known). Greedy-choice invariant: when a vertex is popped its distance is final, because every
other frontier vertex is at least as far and edge costs are non-negative. O((V+E) log V).
A*: same loop with priority g + h, h(u) = (min cost/distance ratio over all edges) x Euclid(u, target). Admissible because
every edge has distance >= Euclid (enforced on insert) and cost >= ratio x distance; consistent because
h(u) <= ratio x Euclid(u,v) + h(v) <= cost(u,v) + h(v). Consistent => the closed set is safe, no reopening.
`reopen_closed=True` is the safe mode for admissible-but-inconsistent heuristics (tested: closed-set A* can be wrong, reopening is not).
**Q: why may A* expand MORE nodes than Dijkstra?** It never promises fewer: with a weak heuristic (h = 0) it IS Dijkstra,
with ties the order differs, and for cost presets where the ratio is tiny the guidance is tiny. We report fewer/equal/more
frequencies in Experiment 2 honestly. Optimality (equal cost) is what A* guarantees.
**Q: why must the cost be normalised?** Distance (px), time (s), fuel (units) and difficulty have different scales; each is divided by a per-circuit reference (max edge value) so weights compare like with like. Displayed cost == optimised cost (`route_cost` sums `model.cost(e)`; tested).
Ordered checkpoints: `plan_route` runs one search per leg (current -> cp k -> ... -> finish); a later checkpoint that is only traversed does not count until its turn.

## 4. Knapsack DP, greedy and the refuel DP (`core/knapsack.py`, `core/refuel_dp.py`, `core/planner.py`)
dp[i][b] = best benefit using the first i items with budget b: `dp[i][b] = dp[i-1][b]` if c_i > b else
`max(dp[i-1][b], dp[i-1][b-c_i] + v_i)`; base dp[0][b] = 0; traceback recovers items (ties: do NOT take). O(mB) time and space;
O(B) space if only the value is needed. Pseudo-polynomial: B is a NUMBER, not its bit length.
**Q: why does greedy fail?** A(6,30) ratio 5, B(5,24), C(5,24) ratio 4.8, budget 10: greedy takes A (30) then nothing fits; DP takes B+C = 48.
**Q: what do the costs mean?** Cost = scaled detour penalty = round(10 x (1.0 x extra seconds + 0.5 x extra fuel)); we never treat fuel, time and nitro as interchangeable without that definition. Nitro capacity (<= 3) is a second constraint, handled by the 2-constraint knapsack.
Refuel DP: dp[j][f] = minimum extra stop time on arrival at stop j with f fuel units; at an active station buy a in [0, min(C-f, 40)] (stop time 3 s if a > 0); no purchase at the destination; start from the actual fuel. O(m C A). Unit 1 = integers; scale 10 makes C = 1000 and multiplies the state space by 10 (and the transitions by ~100).
`validate_plan` replays the recommendation in the real engine: no DNF, fuel and stop time match the prediction.

## 5. Heap, events (`core/heap.py`, `core/events.py`)
Binary min-heap in an array: parent (i-1)//2; push = sift-up, pop = move last to root + sift-down: O(log n); peek O(1); heapify O(n).
Event key `(triggerTime, priority, insertionSequence)`: lower priority number wins ties, the monotone sequence makes everything else deterministic.
**Q: why lazy deletion?** Cancel = set a flag, O(1); the dead entry is dropped when it reaches the top. Simple, but dead events occupy memory until popped (Experiment 4 prints how many).
Same-time events are all applied (heap order) BEFORE any re-routing; each racer re-plans at most once per time step (tested via `replan_log`).

## 6. MST, backtracking, generation (`core/mst.py`, `core/backtracking.py`, `core/track_gen.py`)
Kruskal: sort edges, add an edge if its ends are in different union-find components. Correct by the CUT PROPERTY: the lightest edge crossing any cut belongs to some MST. O(E log E). Disconnected input => minimum spanning FOREST (flag returned, generation rejected).
An MST has no cycles, so extra edges are added for alternatives/shortcuts; one-way roads are added AFTER the MST and the validator re-checks directed reachability.
Backtracking places checkpoints (increasing angle around the centroid = feasible loop walk, spacing window, all different), fuel stations (max fuel gap, min separation along the lap) and nitro pickups. Pruning rules are NECESSARY conditions, so cutting those branches loses no valid solution; forward checking stops when a later variable has no candidate left. Worst case is exponential (product of domain sizes); the pruned search explores far fewer nodes (test and Lab show it).

## 7. Sorting and top-k (`core/sorting.py`, `core/scoring.py`)
ONE comparator `compare(a,b)`: points desc, wins desc, sum of positions asc, best fastest lap asc, racer id asc. It is a strict total order (id is unique). Merge sort (stable, O(n log n), O(n) buffer), 3-way quick sort (median-of-three pivot, smaller side first => O(log n) stack, O(n^2) worst case; 3-way handles duplicates), heap sort (build-heap O(n), in-place, not stable). Top-k: size-k heap O(n log k) (root = worst of the best), or heapify + k extracts O(n + k log n); both equal the first k of the full sort for every k (tested k = 0..n+1).
**Q: why does quick sort degrade?** If the pivot is always the min or max the partition is 1 : n-1, giving n + (n-1) + ... = O(n^2). A naive first-element pivot on sorted input does this (Experiment 5 shows the counts); median-of-three fixes sorted/reverse inputs, not every adversarial input.

## 8. Engine, determinism, recovery (`core/race_engine.py`, `core/racers.py`)
Event-driven loop: next time = min(next event, next racer action). At each time: apply events -> wake waiting racers -> racers act in id order. Seeded RNG only (`random.Random(seed)`), times rounded to ms, dict insertion order, no global state => identical logs (test runs every circuit twice and compares the full log; another test compares tick-stepping with event mode).
Recovery: no route => wait and re-check on every graph change; no live event left => DNF with a reason; out of fuel with no reachable station => DNF. Waiting time counts.
Opponents: Main Mike (fixed route + fixed detour table), Shortcut Sue (shortcut while open, falls back when it closes), Direct Dan (min-distance Dijkstra, recomputed on every change). All obey checkpoint order, fuel and roads.

## 9. Likely questions (short answers)
- *Why adjacency list?* Sparse roads, O(V+E).  - *Complexity of Dijkstra here?* O((V+E) log V) with our binary heap and lazy deletion.
- *Is A* optimal here?* Yes: consistent heuristic; the closed set is safe.  - *What if an event lowers a cost?* The heuristic ratio is recomputed whenever `graph.version` changes.
- *How are equal-cost paths chosen?* Heap key (cost, vertex id) and adjacency order: deterministic.
- *Where is each algorithm used in the game?* Table in the report section 6 / `docs/TRACEABILITY.md`.
- *Experiments: what do you NOT claim?* We never infer complexity from one timing; slopes are illustrations; Python overhead and timer noise are limitations.

## 10. 5-minute demo script (split: S = Salman, B = Bilal, T = Taimoor)
1. (T, 0:00) `./run.sh` -> Main Menu. Click **Algorithm Lab**, pick **Dijkstra**, press Step several times, point at the heap keys and counters; pick **Merge sort**, Play. Esc.
2. (S, 0:50) Menu -> **Quick Race** -> Circuit 1. In the Explorer click **BFS** (reachable checkpoints, min-edge path), **DFS** (cycle edges magenta, dead ends red), then **Presets differ** (v7->v9: three different routes), **Compare Routes**.
3. (S, 2:00) **Toggle closure**, click a road on the route: the route recalculates. **Reset roads**.
4. (B, 2:20) **Resources DP/Greedy**: DP vs greedy benefits, refuel plan, "validated in race engine". Press **START RACE**.
5. (B, 2:50) Race: autopilot runs; point at HUD (fuel, nitro, standings, upcoming events). Press 3 (4x), watch an event banner and a "Route recalculated" notice; press **A** for manual and pick a road with the arrow keys; **N** for nitro.
6. (T, 3:50) Race ends -> **Dashboard**: points table, Merge/Quick/Heap agree, change **k**, click **Live sim n=10,000** (heap top-k vs full sort).
7. (T, 4:30) Explorer -> **Generate Track**: pipeline stages and the REJECTED candidate with its reason. Done.
Fallback if the window misbehaves: `python main.py --smoke` and the screenshots in the report (section 9).
