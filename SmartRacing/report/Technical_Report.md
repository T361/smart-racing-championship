
# 2. Introduction and problem statement

**Smart Racing Championship** is a 2D top-down racing game whose rules, opponents, planning tools, visualisation and measurements are all driven by hand-written algorithms. A circuit is a weighted graph *G = (V, E)*: intersections, checkpoints, the start/finish line, fuel stations and nitro pickups are vertices, roads are edges. The player plans routes, manages fuel and nitro, reacts to road events (closures, oil, speed limits, station outages) and competes against three deterministic computer opponents over a three-race championship. The project is an *algorithms* project: the assessment criteria are correct modelling, algorithm implementation, integration into gameplay, complexity analysis, testing and measured results - not graphics.


## 2.1 Problem statement

Given a changing road network, (1) explore it (reachability, cycles, dead ends, alternative routes), (2) find optimal routes under a normalised scalar cost while respecting mandatory checkpoint order, (3) choose pickups and refuel stops under budgets, (4) keep the track consistent while events fire in a deterministic order, generate new valid circuits, and (5) rank racers with one total order using three sorting algorithms and heap-based top-k retrieval. Twelve algorithm families are mandatory; each must have a real role in gameplay and the Algorithm Lab must call the very same implementation.


## 2.2 Contributions of this submission

- Twelve algorithms written from scratch (no heapq, no builtin sort in any project code path, no networkx): BFS, DFS, Dijkstra, A*, 0/1 knapsack DP (+ refuel DP and a 2-constraint variant), greedy, backtracking with forward checking, Kruskal with union-find, binary heap / event queue, merge sort, 3-way quick sort, heap sort (+ size-k top-k).
- A deterministic event-driven race engine (laps, ordered checkpoints, fuel, nitro, events, wait/recover/DNF policy) shared by the game, the Lab, the tests and the experiments.
- Three hand-authored circuits (compact loop with cross-link, figure-eight with a critical bridge, one-way city with a highway), a track validator and an automatic track generator (Challenge 1).
- Five pygame screens, an Algorithm Lab that replays recorded steps of the real core functions, multi-objective route planning (Challenge 2) and live top-k analytics (Challenge 3).
- 159 test functions expanding to 1276 test cases (97% line coverage of core/), five reproducible experiments and this report.


## 2.3 Honesty protocol

Every number in sections 7 and 8 is produced by running the real code: raw measurements are written to <font face='Courier'>results/raw/*.csv</font> by <font face='Courier'>python experiments/run_all.py</font> and the tables and charts in this document are generated from those files by <font face='Courier'>scripts/build_report.py</font>. Nothing was estimated or typed by hand. Where measurements disagree with a theoretical expectation, the report says so. Features are claimed only where a test or a screenshot demonstrates them.

**Table 1: Project at a glance**

| Item | Value |
|---|---|
| Course / section | Design and Analysis of Algorithms, Section B |
| Group | 24I-3106 Salman Asad, 24I-3166 Bilal Tahir, 24I-3015 Taimoor Shaukat |
| Source version | git commit c07b07d (frozen rules: docs/RULES_FROZEN.md, commit 1d9d539d32) |
| Language / libraries | Python 3.12.3; pygame-ce, matplotlib, numpy, reportlab, pypdf, pytest (see ASSETS_AND_ACKNOWLEDGEMENTS.md) |
| Deadline | 05 December 2026, 11:59 PM |


# 3. System architecture and game flow

The code base is split strictly into <font face='Courier'>core/</font> (pure Python: algorithms and the simulation engine, no pygame import) and <font face='Courier'>ui/</font> (pygame screens that only draw, collect input and replay steps). Experiments, tests and the Lab import the same <font face='Courier'>core/</font> functions; an automated test (<font face='Courier'>tests/test_integration_same_code.py</font>) checks function-object identity, that <font face='Courier'>ui/</font> defines no algorithm functions and that every algorithm has exactly one implementation in the repository.

![Figure 1: Module diagram. Everything an algorithm needs lives in core/; ui/, experiments/ and tests/ only call it.](figures/diagram_modules.png)

*Figure 1: Module diagram. Everything an algorithm needs lives in core/; ui/, experiments/ and tests/ only call it.*

**Supporting data structures versus algorithms.** The report keeps the two apart: the *algorithms* are BFS, DFS, Dijkstra, A*, knapsack DP (and refuel DP), greedy, backtracking, Kruskal, merge sort, quick sort and heap sort. The *supporting data structures* are the adjacency-list graph, the binary heap / priority queue (used by Dijkstra, A*, the event scheduler, heap sort and top-k), union-find (Kruskal) and the effect store. Item 9 of the mandatory list, 'Heap / priority queue', is the data structure plus its two roles: race-event scheduling and top-k retrieval.


## 3.1 Screen flow

The five required screens are reached from the Main Menu. Championship mode walks the circuits in the fixed order 1, 2, 3 (Explorer, Race, Dashboard for each) and declares the champion after race 3; Quick Race lets the player pick any circuit including the generated one; the Algorithm Lab is reachable from the menu.

![Figure 2: Screen flow. Every screen has a persistent Esc/Back; keyboard and mouse are both supported.](figures/diagram_screen_flow.png)

*Figure 2: Screen flow. Every screen has a persistent Esc/Back; keyboard and mouse are both supported.*


## 3.2 The race loop

The engine is purely event-driven. At every instant it first applies *all* events whose trigger time has been reached (in heap order), then wakes waiting racers if the graph version changed, then lets each racer whose action is due act in racer-id order. A racer re-plans at most once per time step. The UI simply calls <font face='Courier'>advance_to(t + 0.05 s)</font> every tick; headless runs call <font face='Courier'>run()</font>. Both use the same loop, so their results are identical bit for bit (test <font face='Courier'>test_tick_mode_equals_event_mode</font>).

![Figure 3: The race loop (identical for the UI tick mode and the headless mode).](figures/diagram_race_loop.png)

*Figure 3: The race loop (identical for the UI tick mode and the headless mode).*

```
def _step(self, t):                       # core/race_engine.py (abridged)
    for ev in self.events.pop_due(t):     # 1. every due event, heap order (time, priority, seq)
        self.events.apply(ev, t)          #    (expiry events are scheduled here, deterministically)
    for r in self.racers:                 # 2. wake Waiting racers if graph.version changed
        if r.status == "Waiting" and graph.version != r.wait_version: r.status = "Ready"
    for r in self.racers:                 # 3. racers due at t, in id order
        if r.t_ready <= t: self._act(r, t)    # arrive -> checkpoint/lap/pickup/station -> depart (plan once)
    if self.events.live_count() == 0:     # 4. recovery policy: nobody can reopen a road any more
        DNF every racer that is still Waiting for a route
```


## 3.3 Determinism

- All randomness uses random.Random(seed) instances (never the global generator): track generation, synthetic data, experiments.
- Event order is the total order (triggerTime, priority, insertionSequence). Racer actions at equal times are processed in racer-id order. Dijkstra ties use (cost, vertex id).
- All durations are rounded to milliseconds (T_ROUND = 3), so float drift cannot make two runs diverge. Python dictionaries keep insertion order, so iteration is deterministic.
- Test: every circuit is raced twice with its scripted events and the complete logs (races and event log) are compared; another test compares tick-stepping with event mode.


# 4. Graph/data models, assumptions, cost normalisation and game rules


## 4.1 Track graph

A circuit is stored as adjacency lists (O(V+E) memory, O(deg) neighbour iteration; an adjacency matrix would need O(V<super>2</super>) memory, which is wasteful for sparse road networks). Undirected roads appear in both endpoint lists; one-way roads are traversable only from *from* to *to*. Every dynamic update (block, unblock, restrict, activate/deactivate a service) changes one object in O(1) and increments <font face='Courier'>graph.version</font>, which routes and heuristics use to detect staleness.

**Table 2: Vertex fields (exactly as in the brief).**

| Vertex field | Type | Meaning |
|---|---|---|
| id | int | unique identifier |
| x, y | float | map coordinates (also used by the A* heuristic) |
| type | enum | Start, Finish, Checkpoint, Intersection, FuelStation, NitroPickup, DeadEnd |
| checkpointOrder | int | None | required order 1..N for a mandatory checkpoint |
| active | bool | service availability (fuel station / pickup) |

**Table 3: Edge fields and validation rules.**

| Edge field | Type | Meaning / validation |
|---|---|---|
| id | int | unique; events refer to roads by id |
| from, to | int | endpoints must exist; self-loops are rejected; parallel edges are allowed |
| distance | float >= 0 | road length; must be >= Euclidean distance (A* precondition) - auto-corrected and logged otherwise |
| baseTime | float >= 0 | travel time at normal speed (s) |
| fuelCost | float >= 0 | base fuel; actual use = fuelCost x (1 + 0.1 (difficulty - 1)) |
| difficulty | int 1..5 | validated on insert |
| status | enum | Open, Blocked, Restricted (base state) |
| isShortcut | bool | designated shortcut |
| directed | bool | False = both directions; True = one-way from -> to |

**Table 4: Other records (core/racers.py, core/scoring.py, core/events.py).**

| Record | Fields |
|---|---|
| Racer | id, name, isHuman, strategyType, currentVertex, fuel, nitroCharges, lap, nextCheckpoint, totalTime (+ engine internals: status, route, nitroActiveUntil, lapTimes, ...) |
| RaceResult | raceId, racerId, finishPosition, finishTime, fastestLap, bonusPoints, pointsAwarded (+ status, laps, checkpoints) |
| ChampionshipEntry | racerId, totalPoints, wins, sumOfFinishPositions, bestFastestLap |
| Event | eventId, type, triggerTime, priority, insertionSequence, targetEdgeOrVertex, duration, cancelled (+ magnitude, ref) |


## 4.2 Effective edge state with overlapping effects

Temporary effects are stored *independently* as (effectId, edgeId, kind, magnitude, expiresAt). The effective state of an edge is recomputed from the base status plus *all* active effects in a documented order: **blocked** if the base status is Blocked or any block / shortcut-close effect is active; **oil level** = MAX over active oil spills; **speed cap** = MIN (strictest) over active restrictions. Expiring one effect removes only that effect and re-applies the rest, so it can never erase another one that is still active. Tests: two overlapping oil spills with different expiries, a speed restriction overlapping a blockage, a timed and a permanent blockage (a regression found in critique round 2) and a shortcut re-open that must not clear a blockage.


## 4.3 Cost normalisation and presets

The scalar optimised by Dijkstra and A* and shown to the player is *cost(e) = w<sub>d</sub> D' + w<sub>t</sub> T' + w<sub>f</sub> F' + w<sub>r</sub> R' + w<sub>o</sub> O'* with all weights &ge; 0. The five attributes have different units, so each is divided by a per-circuit reference before mixing: D' = distance / (max edge distance), T' = effective time / (max base time), F' = fuel use / (max fuel use) - references computed by <font face='Courier'>Norm.from_graph</font> with a guard for 0. The effective time is *baseTime / speedMultiplier* where the multiplier is min(speed cap, 1/(1 + 0.25 x oil levels)); R' = (difficulty - 1)/4 + 0.25 x oil levels; O' = min(1, 0.6 [oil active] + 0.4 [speed cap &lt; 1]). Because oil and restrictions only raise costs, the A* heuristic constant is recomputed whenever the graph version changes (and the same code path is correct if a cost ever drops, e.g. when oil expires - tested).

**Table 5: Presets and weights (frozen in docs/RULES_FROZEN.md).**

| Preset | wd | wt | wf | wr | wo | Rationale |
|---|---|---|---|---|---|---|
| Balanced | 0.25 | 0.25 | 0.20 | 0.15 | 0.15 | moderate weights everywhere |
| Speed | 0.15 | 0.55 | 0.05 | 0.10 | 0.15 | time dominates, fuel almost free |
| Economy | 0.10 | 0.15 | 0.55 | 0.10 | 0.10 | fuel dominates |
| Safety | 0.10 | 0.10 | 0.10 | 0.35 | 0.35 | difficulty and obstacles dominate |

**Hard requirement - different presets select different routes.** Circuit 1 contains a hand-designed zone between checkpoint 4 (vertex 7) and checkpoint 5 (vertex 9) with four parallel roads: a fast, hard, thirsty direct road; an economical inner road (slow, low fuel, medium difficulty); a safe outer road (difficulty 1); and the normal ring. Test <font face='Courier'>test_presets_select_different_routes_hard_requirement</font> asserts that Speed, Economy and Safety choose three different routes, and the Explorer's 'Presets differ' view draws them in colour (section 8, Figure 20).

**Table 6: Circuit 1, vertex 7 to vertex 9: the optimum under each preset (computed by this report build, not typed).**

| Preset | Route (vertices) | Time (s) | Fuel | Max difficulty | Scalar cost (own preset) |
|---|---|---|---|---|---|
| Balanced | 7 - 26 - 9 | 9.2 | 6.2 | 1 | 0.693 |
| Speed | 7 - 9 | 3.9 | 14.9 | 5 | 0.621 |
| Economy | 7 - 27 - 9 | 11.0 | 1.6 | 3 | 0.513 |
| Safety | 7 - 26 - 9 | 9.2 | 6.2 | 1 | 0.284 |


## 4.4 Game rules (frozen)

**Table 7: Game rules and policies.**

| Rule | Frozen value / policy |
|---|---|
| Fuel | max 100, full tank at start; per road fuelCost x (1 + 0.1 (difficulty-1)); a purchase of up to 40 units per stop (limited by free space) costs a fixed 3 s, only at an ACTIVE station |
| Nitro | max 3 charges (1 at the start), +1.5x speed for 4 s, 2x fuel on the boosted portion of a road; one charge per activation; pickups cannot exceed capacity (the pickup stays if full) |
| Laps | 2 (configurable 2/3). A lap counts only when all mandatory checkpoints were visited in order AND the Finish vertex is reached; a later checkpoint merely traversed is not counted until its turn |
| Shortcuts | usable only while the edge is open (a shortcut closure is a status effect like a blockage) |
| Finish order | finish time, ties by lower racer id; time limit 900 s: unfinished racers ranked by laps, checkpoints, elapsed time, id |
| Points | 25-18-15-12-10-8-6-4-2-1; +1 fastest-lap bonus for the best finisher lap (top-10 finishers only); DNF and time-limit-unfinished racers receive 0 points (stated identically everywhere) |
| Recovery policy | no valid route -> WAIT at the vertex and re-check whenever the graph version changes (waiting time counts); no live event left -> DNF 'permanently disconnected'; out of fuel with no reachable active station -> DNF; an on-screen message is always shown |
| Collisions | none (graph-based simulation, documented assumption) |
| Same rules | identical for the player and the opponents |

**Table 8: Race events; heap key (triggerTime, priority, insertionSequence).**

| Event | Priority | Effect | Duration |
|---|---|---|---|
| Road blockage | 1 | road Blocked, excluded from routing | until cleared (or a given duration) |
| Shortcut open/close | 2 | toggle the shortcut road | until reversed |
| Oil spill | 3 | +2 difficulty levels (speed x 1/1.5), higher R' and O' | 20 s |
| Speed restriction | 4 | speed cap 0.5 | 15 s |
| Fuel station availability | 5 | station deactivated, then reactivated | 30 s |
| Nitro booster | 6 | pickup vertex activated (consumed by the first collector) | until collected or 25 s |


## 4.5 The circuits

**Table 9: The three hand-authored circuits and the generated circuit (statistics computed from the JSON files; validator result for all: PASS).**

| Circuit | Topology | V | E | Checkpoints | Shortcuts | Stations | Nitro | Dead ends | One-way | Bridges | Events |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Circuit 1: Compact Loop | compact loop with central cross-link | 28 | 37 | 10 | 4 | 4 | 4 | 2 | 0 | 2 | 10 |
| Circuit 2: Figure-Eight | two loops joined by a critical bridge edge | 28 | 35 | 10 | 3 | 5 | 5 | 1 | 0 | 2 | 10 |
| Circuit 3: One-way City | grid-like city, one-way streets, long highway | 45 | 79 | 10 | 3 | 5 | 5 | 2 | 50 | 2 | 10 |
| Generated circuit (seed 2) | generated: MST + extra edges + backtracking | 38 | 56 | 10 | 3 | 4 | 5 | 4 | 3 | 5 | 5 |

Circuit 1 is a compact ring with a central cross-link (vertices 5-22-21-23-15) and a pit lane with two roads onto the finish line. Circuit 2 is a figure-eight: two loops joined by one critical bridge edge (edge 28, used by every lap in both directions), which makes it the natural test for 'closure with no detour' - racers must wait, and become DNF if the road never reopens. Circuit 3 is a 7x6 city grid with alternating one-way streets and a long highway through the middle. All three have difficulty levels 1 to 5, three or four shortcuts that skip a bulge (high speed, high difficulty, high fuel), dead-end stubs, cycles, and a scripted event list in <font face='Courier'>data/tracks/events_N.json</font>. The validator checks connectivity, ordered directed reachability of every checkpoint leg and of the lap return, cycle and dead-end presence, shortcut/station/nitro counts, difficulty span, at least two start-finish routes and a feasible lap fuel plan (using the refuel DP).


# 5. Algorithm design

Each subsection gives the purpose, the data structures (supporting structures are named separately from the algorithm), pseudocode that mirrors the code, a correctness argument and the time/space complexity with the caveats required by the brief. All algorithms accept a <font face='Courier'>Counters</font> object and an optional <font face='Courier'>observer(step_dict)</font> callback; with <font face='Courier'>observer=None</font> the overhead is one <font face='Courier'>if</font> per step (measured in section 8.2). Symbols: V vertices, E edges, m items, B budget, n records.


## 5.1 Breadth-first search (BFS)

**Table 10: 5.1 summary**

| Purpose | reachability from a source and the path with the fewest edges; reachable-checkpoint list; 'unreachable' reporting |
|---|---|
| Data structures | queue (collections.deque), visited/parent/dist dictionaries over an adjacency-list graph |
| Complexity | time O(V + E), auxiliary space O(V) |
| Code | core/bfs_dfs.py: bfs(), reachable_checkpoints() |

```
BFS(G, s, t):
    parent[s] = None; dist[s] = 0; Q = queue(s)
    while Q not empty:
        u = dequeue(Q)
        if t given and u == t: stop (optional early exit)
        for each traversable edge (u, v)            # respects direction and Blocked status
            if v not in parent: parent[v] = u; dist[v] = dist[u] + 1; enqueue(Q, v)
    return reachable = keys(parent), path to t by following parent, unreachable = (t not in parent)
```

**Correctness argument.** Invariant: when a vertex is dequeued all vertices with a smaller edge distance have already been dequeued, because the queue holds vertices in non-decreasing dist and each edge adds exactly 1. So the first time a vertex is discovered its dist is the minimum number of edges. Every vertex and every adjacency entry is touched once, hence O(V+E).

**Caveats.** BFS minimises the *number of edges*, nothing else. In the brief's example S-T has length 10 in one edge while S-A-B-T has three edges of length 2 (total 6): BFS returns the 10-unit road (test <font face='Courier'>test_brief_example_bfs_min_edges_not_min_distance</font>). It must not be used for the weighted route cost; the Explorer therefore always shows BFS next to Dijkstra.


## 5.2 Depth-first search (DFS)

**Table 11: 5.2 summary**

| Purpose | traversal order, discovery/finish times, cycle detection, connected components, bridges (low-link), dead ends, bounded alternative-route enumeration |
|---|---|
| Data structures | explicit stack of neighbour iterators (no recursion, so a 10,000-vertex path works), disc/fin/parent arrays, on-stack set |
| Complexity | one DFS: O(V + E) time, O(V) space. Enumerating all simple paths: exponential worst case (bounded: max 20 routes, length <= V) |
| Code | core/bfs_dfs.py: dfs(), has_cycle(), connected_components(), find_bridges(), dead_ends(), enumerate_routes() |

```
DFS(G):                                       # iterative
    for each root r not discovered:
        push r with iterator over arcs(r); disc[r] = ++clock
        while stack not empty:
            (u, it) = top
            for each arc (u, v, edge e) from it:
                if v undiscovered: disc[v] = ++clock; parent[v] = (u, e.id); push v; break
                if e.id != parent edge of u and (v on stack, or undirected mode): record cycle edge e
            if iterator exhausted: fin[u] = ++clock; pop
enumerate_routes(G, s, t, main_edges, max_routes, max_length):      # DFS over SIMPLE paths
    extend the path vertex by vertex, never revisiting a vertex on the current path;
    when t is reached and edge-set != main_edges: record; stop after max_routes (report truncation)
dead_ends(G, finish): v (not Start/Finish/Checkpoint) is a dead end iff for EVERY road e that can bring a
    racer into v, finish is unreachable from v once e is removed
```

**Correctness argument.** Parenthesis structure: disc[u] &lt; disc[v] &lt; fin[v] &lt; fin[u] for descendants, so a non-tree arc to a vertex still on the stack is a back edge and closes a cycle (directed case); in the undirected case any non-parent edge to a visited vertex closes a cycle - comparing edge *ids* instead of parent vertices makes parallel roads count as a cycle. Bridges use low[u] = min(disc[u], disc[w] over back edges, low[child]) and (p,u) is a bridge iff low[u] &gt; disc[p].

**Caveats.** One traversal is O(V+E) but the number of simple start-finish paths can be exponential in the worst case, so the Explorer's alternative-route panel imposes a route limit and prints a TRUNCATED notice. Dead-end analysis is O(V x deg x (V+E)); acceptable for tracks of tens of vertices and documented as such.


## 5.3 Dijkstra's algorithm

**Table 12: 5.3 summary**

| Purpose | optimal path for the non-negative scalar cost; used for route planning, recalculation after events, opponent 3 and the presets |
|---|---|
| Data structures | hand-written binary min-heap with key (cost, vertex id) and LAZY DELETION; g-cost and parent dictionaries; done set |
| Complexity | O((V + E) log V) with the binary heap; O(V) space |
| Code | core/shortest_path.py: dijkstra() |

```
Dijkstra(G, s, t, model):
    g[s] = 0; push (0, s)
    while heap not empty:
        (d, u) = pop()
        if u done or d > g[u]: continue                  # stale entry (lazy deletion)
        done.add(u)
        if u == t: stop
        for each traversable edge (u, v):
            nd = d + model.cost(edge)                    # the SAME scalar shown to the player
            if nd < g.get(v, inf): g[v] = nd; parent[v] = (u, edge.id); push (nd, v)
    return path, cost, distance, time, fuel, counters
```

**Correctness argument.** Greedy-choice invariant: when u is popped its g-value is final. Suppose not; take the first vertex y on a better path that is outside the done set - its predecessor x is done, so g[y] &le; g[x] + cost(x,y) was relaxed, and non-negative costs give g[y] &le; (better length) &lt; g[u], so y would have been popped before u. Contradiction. Stale entries only waste a pop; they never change an answer.

**Caveats.** Requires non-negative edge costs (all weights are &ge; 0 and every normalised term is &ge; 0). Equal-cost paths are resolved deterministically by (cost, vertex id) and adjacency order. Verified against a Bellman-Ford oracle on random directed graphs and on a 5,000-vertex path (tests).


## 5.4 A* search

**Table 13: 5.4 summary**

| Purpose | heuristic-guided optimal path; default for single-target legs |
|---|---|
| Data structures | same heap; closed set; heuristic h(u) = ratio x Euclid(u, target) with ratio = min over edges (distance &gt; 0) of cost(e)/distance(e) |
| Complexity | worst case comparable to Dijkstra O((V+E) log V); practical expansions depend on the heuristic and tie-breaking |
| Code | core/shortest_path.py: astar(); core/costs.py: CostModel.heuristic_ratio() |

```
A*(G, s, t, model, h, reopen_closed):
    g[s] = 0; push (g[s] + h(s), g[s], s)
    while heap not empty:
        (f, gk, u) = pop()
        if gk > g[u] or (u in closed and not reopen_closed): continue
        closed.add(u); if u == t: stop
        for each traversable edge (u, v):
            if v in closed and not reopen_closed: continue
            nd = g[u] + model.cost(edge)
            if nd < g.get(v, inf): g[v] = nd; parent[v] = u; push (nd + h(v), nd, v)
```

**Correctness argument.** **Which case is supported:** the default heuristic is admissible *and consistent*. Every road has distance &ge; Euclid (enforced on insert) and cost &ge; ratio x distance by the definition of the ratio, so h(u) &le; ratio x Euclid(u,v) + h(v) &le; cost(u,v) + h(v). With a consistent heuristic f-values never decrease along a path, a closed vertex's g is final and the closed set is safe. If the ratio is 0 or an edge has distance 0 and cost 0, h = 0. For admissible but inconsistent heuristics the implementation offers <font face='Courier'>reopen_closed=True</font>; the test <font face='Courier'>test_astar_inconsistent_heuristic_needs_reopen</font> finds graphs where the closed-set version is suboptimal while reopening always returns the optimum.

**Caveats.** A* is *not* required to expand fewer vertices and does not always do so (section 8.2 reports fewer / equal / more honestly). The ratio is recomputed whenever <font face='Courier'>graph.version</font> changes, so events that raise (or later lower) costs cannot leave a stale, possibly inadmissible constant.


## 5.5 Checkpoint-ordered route planning (Act 2 requirement)

**Table 14: 5.5 summary**

| Purpose | a route must never skip a mandatory checkpoint; it is recomputed from the live state after every relevant graph change |
|---|---|
| Data structures | Dijkstra/A* per leg; RoutePlan with legs |
| Complexity | O(L (V+E) log V) for L = remaining checkpoints + 1 legs |
| Code | core/shortest_path.py: plan_route() |

```
plan_route(G, model, current, cp_done, N, finish):
    targets = [cp(k) for k in cp_done+1 .. N] + [finish]
    route = [current]
    for t in targets:                      # one shortest-path search per leg
        leg = search(G, route.last, t, model)
        if leg not found: return infeasible(t)
        route += leg.vertices[1:]
    return route, summed cost/distance/time/fuel
```

**Correctness argument.** Each leg is optimal for its own endpoints; concatenation respects the required order by construction. A leg that merely passes through a later checkpoint vertex does not mark it visited - the engine only counts the *next required* checkpoint (test <font face='Courier'>test_ordered_checkpoint_plan_never_skips</font>). The concatenation of optimal legs is not necessarily the optimal ordered tour overall, because the route may not reuse choices across legs, but it is exactly what the rules require.

**Caveats.** A shortest path straight to the finish is not sufficient while checkpoints remain; the planner is re-run from the racer's current vertex and checkpoint progress after every closure or cost update.


## 5.6 Dynamic programming: 0/1 knapsack, refuelling DP, two-constraint knapsack

**Table 15: 5.6 summary**

| Purpose | recommend optional nitro pickups under a detour budget (knapsack) and where/how much fuel to buy (refuel DP) |
|---|---|
| Data structures | tables dp[i][b] (knapsack, O(mB)), dp[j][f] with parent pointers (refuel), 3-D table for two budgets |
| Complexity | knapsack O(mB) time and space (O(B) value-only variant), pseudo-polynomial; refuel O(m C A) &le; O(m C2); 2-constraint O(m B1 B2) |
| Code | core/knapsack.py: knapsack_dp(), knapsack_value_only(), knapsack_2d(); core/refuel_dp.py: refuel_plan(); core/planner.py |

```
knapsack_dp(items, B):                    # dp[i][b]: best benefit with the first i items and budget b
    dp[0][b] = 0 for all b
    for i in 1..m: for b in 0..B:
        dp[i][b] = dp[i-1][b]                                      # skip item i
        if c_i <= b and dp[i-1][b - c_i] + v_i > dp[i][b]:         # strict: ties do NOT take the item
            dp[i][b] = dp[i-1][b - c_i] + v_i
    traceback from (m, B): item i was taken iff dp[i][b] != dp[i-1][b]; then b -= c_i
refuel_plan(segments d_j, station flags, fuel0, C, max_buy A, stop time):
    dp[0][fuel0] = 0                              # minimum extra stop time on ARRIVAL at stop j with f units
    for j in 0..m-1: for f with dp[j][f] finite:
        for a in 0..min(C - f, A) if station j is active else {0}:
            g = f + a - d_j;  if g >= 0: dp[j+1][g] = min(dp[j+1][g], dp[j][f] + (stop_time if a > 0 else 0))
    answer: min over f of dp[m][f]  (no purchase at the destination); reconstruct by parent pointers
```

**Correctness argument.** Optimal substructure: the best solution for (i, b) either skips item i (best for (i-1, b)) or takes it (best for (i-1, b-c_i) plus v_i); the recurrence takes the maximum of the two, base case dp[0][b] = 0. The refuel DP is a shortest-path/DP over (stop, fuel) states: arriving at stop j+1 with g units depends only on the state at stop j and the purchase a. Both DPs are checked against exhaustive oracles on hundreds of random cases.

**Caveats.** **Item cost semantics:** cost = round(10 x (1.0 x extra detour seconds + 0.5 x extra detour fuel)) - a 'scaled detour penalty' in tenths; fuel, time and nitro are never treated as interchangeable without this definition. Nitro capacity is a second, independent constraint, so the recommendation uses the explicit two-constraint DP. Pseudo-polynomial: B is a number, not an input length. Refuel scaling: fractional fuel needs a unit - the default is 1 (segment needs rounded UP, conservative); scale 10 (tenths: C = 1000, A = 400) multiplies the state space by 10 and the transitions by about 100 (measured in section 8.3). Unreachable states stay at infinity. A plan is accepted only after <font face='Courier'>validate_plan()</font> replays it in the race engine.


## 5.7 Greedy knapsack heuristic

**Table 16: 5.7 summary**

| Purpose | benefit-to-cost pickup selection (comparison panel, optional bot heuristic) |
|---|---|
| Data structures | own insertion sort by exact cross-multiplied ratio (no floats) |
| Complexity | O(m2) with the insertion sort used here (O(m log m) with a merge sort); O(m) scan |
| Code | core/knapsack.py: knapsack_greedy() |

```
greedy(items, B):
    take every zero-cost item with positive benefit first (always feasible, always useful)
    skip zero-cost zero-benefit items
    order the rest by value/cost descending, ties by lower id
    for item in order: if cost <= budget_left: take it           # keep scanning after a miss
```

**Correctness argument.** It is a feasible heuristic with *no* optimality guarantee. Brief's example A(6,30) B(5,24) C(5,24), budget 10: ratios 5.0, 4.8, 4.8; greedy takes A (benefit 30) and nothing else fits, DP takes B+C (48). Two further team-made cases ([60 for cost 10, 36 for 6, 36 for 6] with B = 12 gives greedy 60 versus 72; [12/3, 7/2, 7/2, 7/2] with B = 6 gives 19 versus 21) are tests, and Experiment 3 measures how often greedy is strictly worse on random instances.

**Caveats.** Ties and zero-cost handling are documented above; the greedy value can never exceed the DP optimum (asserted in every random test).


## 5.8 Backtracking with forward checking

**Table 17: 5.8 summary**

| Purpose | constraint-based placement of ordered checkpoints, fuel stations and nitro pickups in the track generator |
|---|---|
| Data structures | recursion over variable slots, partial-assignment list, candidate domains, constraint callbacks |
| Complexity | exponential worst case O(prod |Di|); pruning reduces explored nodes |
| Code | core/backtracking.py: solve(); core/track_gen.py: place_checkpoints(), place_services() |

```
solve(domains, ok, forward, prune):
    rec(i):
        if i == n: record solution; return first_only
        for val in domains[i]:
            nodes += 1
            if prune and not ok(assign[:i], i, val): continue         # constraint violated -> cut this branch
            assign[i] = val
            if prune and not forward(assign[:i+1], i): continue       # forward check: a later variable has no value left
            if rec(i + 1): return True
        return False
```

**Correctness argument.** **Pruning rules and why each is safe** (each is a *necessary* condition of a valid placement, so no valid solution lives in a pruned subtree): (1) checkpoints must be all different; (2) strictly increasing angle around the centroid - a loop's checkpoints are visited in angular order, so a placement violating it is not a feasible walk; (3) consecutive spacing in [90, 460] px - closer/farther pairs cannot give sensible legs; (4) no checkpoint on a degree-1 vertex; forward check: enough candidates must remain at larger angles. Stations: at most 40 fuel between consecutive stops (tank range is never exceeded) and at least 2 edges apart; forward check: remaining stations must still fit before the lap end. Nitro: distinct vertices at least 100 px apart, never on dead ends. Critical bridge edges are never blocked or one-wayed by the generator.

**Caveats.** Worst case is exponential (a product of domain sizes); the Lab and a test show pruned versus unpruned node counts on the same instance (N-queens and a 4-checkpoint placement). With pruning disabled the same constraints are only checked at complete assignments (generate-and-test).


## 5.9 Kruskal's minimum spanning tree (union-find)

**Table 18: 5.9 summary**

| Purpose | undirected MST backbone of generated tracks |
|---|---|
| Data structures | edge list sorted by the project's merge sort; union-find with path compression and union by rank |
| Complexity | O(E log E) time for the sort + near-linear union-find; O(V) space |
| Code | core/mst.py: kruskal(), UnionFind |

```
kruskal(V, edges):
    sort edges by (weight, id) using merge sort; UF = union-find(V)
    for (w, u, v, id) in edges:
        if UF.find(u) != UF.find(v): UF.union(u, v); add edge to MST
    return MST, total weight, spanning = (|MST| == |V| - 1)
```

**Correctness argument.** Cut property: for any cut, a lightest crossing edge belongs to some MST. When Kruskal considers an edge joining two different components it is a lightest edge crossing the cut (component, rest) among the unprocessed edges, so adding it is safe; edges inside a component would close a cycle. Tested against Prim and a brute-force enumeration of spanning trees on small graphs, and the tree always has V-1 edges.

**Caveats.** An MST needs a *connected* candidate graph: otherwise the result is a minimum spanning *forest*, which is reported (spanning = False) and fails generation. An MST has no cycles and no alternative routes, so the generator adds extra edges; one-way roads are added only *after* the MST (the MST is undirected) and directed reachability is re-validated.


## 5.10 Binary heap / priority queue and the event scheduler

**Table 19: 5.10 summary**

| Purpose | frontier for Dijkstra/A*, race-event scheduling, heap sort, top-k retrieval (a data structure used by several algorithms) |
|---|---|
| Data structures | array-based binary min-heap of (key, item) with a pluggable comparator; EventQueue wraps it with the key (triggerTime, priority, insertionSequence) |
| Complexity | push/pop O(log n), peek O(1), build-heap O(n); space O(n) |
| Code | core/heap.py: BinaryHeap, sift_down(); core/events.py: EventQueue |

```
push(key, item): append; sift-up while key < parent key
pop(): result = a[0]; a[0] = last; shrink; sift-down (swap with the smaller child while child < node)
heapify(a): for i = n//2 - 1 down to 0: sift_down(i)                    # O(n)
EventQueue.schedule(type, t, target): validate target; seq += 1; push((t, priority(type), seq), event)
EventQueue.pop_due(t): while top.time <= t: drop cancelled tops (LAZY DELETION), pop and return the rest in heap order
```

**Correctness argument.** Heap property: every parent key &le; its children's keys; push and pop restore it along one root-leaf path (height log n). The invariant is asserted after random push/pop/cancel sequences, and popping 10,000 random events yields exactly the order of the sorted keys (oracle). Lower priority numbers fire first on equal times, the monotone insertion sequence breaks every remaining tie, so the order is a strict total order and fully deterministic.

**Caveats.** **Lazy deletion trade-off:** cancel() only flags an event (O(1), no heap surgery), the entry stays in the array until it reaches the top, so cancelled events occupy memory (Experiment 4 prints the number of dead entries for 0/10/50/90% cancellation). Same-time events are all applied before any re-routing; expiry events are scheduled deterministically when their cause is applied; an event whose target does not exist or is invalid in the current state is rejected and logged, never crashing the race.


## 5.11 Merge sort

**Table 20: 5.11 summary**

| Purpose | primary championship and race ranking |
|---|---|
| Data structures | auxiliary buffer of size n; the one comparator cmp(a,b) |
| Complexity | O(n log n) in all cases, O(n) extra space, stable |
| Code | core/sorting.py: merge_sort() |

```
merge_sort(a, cmp):
    rec(lo, hi): if hi - lo < 2: return
        mid = (lo + hi) // 2; rec(lo, mid); rec(mid, hi)
        merge: while both runs non-empty: take right element only if cmp(right, left) < 0 else left   # equal keeps left first
        copy the remainder; write back buf[lo:hi]
```

**Correctness argument.** Induction on n: both halves are sorted by the hypothesis and the merge outputs the smaller head repeatedly, so the result is sorted. Stability: ties take the left element first. Because the comparator ends with the unique racer id it is a strict total order, so the result is also unique.

**Caveats.** Needs O(n) auxiliary memory; Experiment 5 shows its running time is insensitive to the input shape.


## 5.12 Quick sort (3-way, ninther pivot)

**Table 21: 5.12 summary**

| Purpose | alternative ranking and comparison |
|---|---|
| Data structures | in-place array, explicit stack of ranges (smaller side first) |
| Complexity | average O(n log n), worst case O(n2), O(log n) stack |
| Code | core/sorting.py: quick_sort() |

```
quick_sort(a, cmp):
    stack = [(0, n-1)]
    while stack: (lo, hi) = pop
        while lo < hi:
            pivot = median-of-3 (n < 40) or Tukey ninther (median of three medians-of-3)   # deterministic
            3-way partition: a[lo:lt] < pivot, a[lt:gt+1] == pivot, a[gt+1:hi+1] > pivot
            push the LARGER side on the stack and continue with the smaller   # bounds the stack by log n
```

**Correctness argument.** Partition invariant: after the Dutch-flag pass everything left of lt is smaller, between lt and gt equal, right of gt larger; the equal block is in its final place and only the outer parts are sorted recursively. Equal keys cost O(n) instead of degrading, which matters for ties in the championship table.

**Caveats.** **Worst case:** if the pivot is always the minimum or maximum the partition is 1 : n-1 and the cost is n + (n-1) + ... = O(n<super>2</super>). A first-element pivot on already sorted input does exactly that - Experiment 5 contrasts a naive first-pivot demonstration with our ninther version. The ninther removes the sorted, reverse-sorted and organ-pipe cases (an earlier plain median-of-three version still needed 17.4M comparisons on sorted input at n = 100,000; see the critique log, R3-2) but not every adversarial input (the test <font face='Courier'>test_naive_first_pivot_quicksort_is_quadratic_on_sorted_input_but_ours_is_not</font>).


## 5.13 Heap sort

**Table 22: 5.13 summary**

| Purpose | third ranking implementation |
|---|---|
| Data structures | in-place array, shared sift_down with the BinaryHeap |
| Complexity | O(n log n) all cases, O(1) extra space, not stable |
| Code | core/sorting.py: heap_sort(), core/heap.py: sift_down() |

```
heap_sort(a, cmp):
    build a max-heap (worst-ranked on top) with sift_down from n//2-1 down to 0        # O(n)
    for end = n-1 down to 1: swap(a[0], a[end]); sift_down(a, 0, end)                    # n extractions, O(log n) each
```

**Correctness argument.** After build-heap the root is the maximum of the whole array; each swap puts the current maximum in its final position and shrinks the heap by one; sift_down restores the property for the rest. The comparator is inverted so the final order is best-first under the championship order.

**Caveats.** Not stable (equal elements may swap) - irrelevant for the championship because the comparator is a total order.


## 5.14 Top-k retrieval

**Table 23: 5.14 summary**

| Purpose | live championship analytics (Challenge 3) and the Dashboard top-k panel |
|---|---|
| Data structures | size-k heap whose root is the WORST of the k best seen; alternative: heapify + k extractions |
| Complexity | size-k heap O(n log k) time, O(k) space; heapify variant O(n + k log n) |
| Code | core/sorting.py: top_k_heap(), top_k_extract() |

```
top_k_heap(items, k, cmp):
    H = min-heap ordered so that the root is the WORST kept element
    for x in items: if |H| < k: push x
                    elif cmp(x, root) < 0 (x ranks better than the worst kept): pop; push x
    return H drained and reversed (best first)
```

**Correctness argument.** Invariant: after processing a prefix H contains the k best elements of that prefix (with the comparator's total order), because an element that is worse than the worst kept one can never be among the k best later either. Result equals the first k of the full sort for all k from 0 to n+1 (tested, with duplicates and ties).

**Caveats.** Small k: O(n log k) beats O(n log n). As k approaches n the heap does ~n log n work with a larger constant than merge sort, so the advantage disappears; Experiment 5 measures where.


# 6. Integration: where each algorithm is invoked in gameplay

Design principle: every mandatory algorithm has a functional role in the real game, and the Algorithm Lab calls the same function with an <font face='Courier'>observer</font> that records steps for replay (the Lab never re-implements anything). The table lists the gameplay and Lab call sites; the identity of the function objects is asserted by <font face='Courier'>tests/test_integration_same_code.py</font>.

**Table 24: Integration matrix (file and function names).**

| Algorithm | Gameplay call site (file: function) | Lab call site |
|---|---|---|
| BFS | ui/explorer.py act_bfs (reachability, min-edge route, reachable checkpoints); core/validator.py (directed reachability of every leg); core/bfs_dfs.reachable_checkpoints | ui/lab.py build(): bfs(..., observer) |
| DFS | ui/explorer.py act_dfs/act_alt (cycles, components, dead ends, bridges, bounded alternatives); validator (cycle, dead end, alternative routes) | dfs(..., observer) |
| Dijkstra | ui/explorer.py act_path/act_compare/act_presets; core/shortest_path.plan_route; racers.MinDistanceRouter (opponent 3), refuel detours, every re-plan after an event | dijkstra(..., observer) |
| A* | ui/explorer.py act_path; plan_route default; HumanController autopilot; planner.plan_resources | astar(..., observer) |
| DP knapsack / refuel | core/planner.plan_resources (pre-race nitro recommendation, refuel stops, validate_plan); core/validator.fuel_plan_for_route (lap fuel feasibility); Explorer 'Resources' panel | knapsack_dp(..., observer) |
| Greedy | Explorer 'Resources' panel (side by side with DP); planner | knapsack_greedy(..., observer) |
| Backtracking | core/track_gen.place_checkpoints / place_services (Challenge 1, validator-checked placement); Explorer 'Generate Track' | solve(..., observer) via place_checkpoints |
| Kruskal | core/track_gen.build_candidate / generate_track (MST backbone) | kruskal(..., observer) |
| Heap / priority queue | core/events.EventQueue (race scheduler); Dijkstra/A* frontier; heap_sort; top_k_heap; Race HUD 'upcoming events' (peek) | BinaryHeap(observer=...), top_k_heap(observer) |
| Merge sort | scoring.rank_race (race results), Dashboard standings (default), standings_live, Kruskal edge sort, isort helper | merge_sort(..., observer) |
| Quick sort | ui/dashboard.py (alternative ranking button), experiments | quick_sort(..., observer) |
| Heap sort | ui/dashboard.py (third ranking), experiments | heap_sort(..., observer) |

A second guard, <font face='Courier'>test_ui_defines_no_algorithm_functions</font>, parses every file in <font face='Courier'>ui/</font> and fails if a function with an algorithm-like name exists; <font face='Courier'>test_ui_has_no_forbidden_primitives</font> fails on <font face='Courier'>heapq</font>, <font face='Courier'>sorted(</font>, <font face='Courier'>.sort(</font>, <font face='Courier'>deque</font> or <font face='Courier'>networkx</font> in <font face='Courier'>ui/</font>; <font face='Courier'>test_single_implementation_of_each_algorithm</font> asserts that each of the twelve algorithm function names is defined exactly once in the repository.


# 7. Testing strategy, test cases and results

The suite has **159 test functions that expand to 1276 test cases** through parametrisation (seeds, circuits, presets, input shapes); all pass. Line coverage of <font face='Courier'>core/</font> measured with <font face='Courier'>pytest --cov=core</font> is **97%** (target 90%). The raw output is in <font face='Courier'>results/test_report.txt</font> and <font face='Courier'>results/coverage.txt</font>. Algorithms are checked against independent oracles (Floyd-Warshall for BFS, Bellman-Ford for Dijkstra, exhaustive 2<super>m</super> enumeration for knapsack, brute-force purchase enumeration for the refuel DP, Prim and enumeration of all spanning trees for Kruskal, Python's <font face='Courier'>sorted</font> with <font face='Courier'>cmp_to_key</font> for the sorts and an event-key sort for the heap - the builtin sort appears only in test oracles and experiment verification).


## 7.1 Strategy

- Unit tests per module (graph, heap, sorting, BFS/DFS, routing, resources, events, MST/backtracking/generation).
- Property-based / randomised tests with explicit seeds (no external dependency): A* = Dijkstra cost on 120 random graphs and on all circuits x 4 presets, DP = exhaustive on 120 instances, refuel DP = brute force on 100, sorts = oracle on 1000+ cases, heap invariants after random operations.
- Integration tests: complete 2- and 3-lap races on all circuits with and without events; ordered checkpoints; determinism (twice, full logs); tick mode = event mode; closure mid-race without restart; wait-then-recover; permanent disconnection DNF; fuel starvation DNF; time-limit ranking; human controller by scripted inputs; a full three-race championship.
- Fuzzing: 500 random event scripts (including invalid events) x circuits with invariants checked every 7 simulated seconds: fuel in [0, 100], nitro in [0, 3], (lap, checkpoint) progress monotone, time non-decreasing, watchdog never trips. A further 144 runs on generated tracks were executed during critique round 2.
- UI smoke tests (SDL dummy driver): every screen renders frames, every Explorer button runs, every Lab algorithm steps and renders on both data sources, race keyboard input, window resize and Esc spam, on-screen error recovery.
- Experiments smoke test: run_all.py --quick regenerates every CSV and chart into a temporary directory.

**Table 25: Traceability from the brief's minimum test coverage (section 9.1) to named tests; the build fails if a name does not exist.**

| Area | Requirement | Named tests (all verified to exist and pass) |
|---|---|---|
| Graph | single vertex, invalid values, self-loops, parallel edges, directed/undirected, dynamic updates without rebuild, version counter | test_single_vertex,test_invalid_edge_fields,test_self_loop_rejected,test_parallel_edges_allowed,test_directed_edge_one_way,test_undirected_both_ways,test_block_unblock_without_rebuild_and_version,test_restricted_edge_remains_traversable_but_slower,test_vertex_activation_bumps_version |
| Graph | disconnected, cyclic, branching, dead end | test_components,test_dfs_cycle_triangle_and_tree,test_dead_end_definition,test_bridges,test_enumerate_routes_limit_and_truncation |
| Graph | overlapping effects | test_overlapping_oil_uses_max_and_expiry_keeps_other,test_strictest_speed_cap_and_blockage_overlap,test_base_block_not_erased_by_effect_expiry |
| Routing | source = target, unreachable, blocked edge, equal-cost, zero weight | test_source_is_target,test_unreachable,test_blocked_edge_excluded_and_recalc_immediate,test_equal_cost_paths_deterministic,test_zero_weight_edges |
| Routing | A* = Dijkstra, Bellman-Ford oracle, inconsistent heuristic, long route | test_astar_equals_dijkstra_cost_random,test_dijkstra_vs_bellman_ford,test_astar_dijkstra_on_circuits_all_presets,test_astar_inconsistent_heuristic_needs_reopen,test_long_route_5000 |
| Routing | ordered checkpoints, no skipping, preset differences, displayed = optimised cost, graph change during race | test_ordered_checkpoint_plan_never_skips,test_presets_select_different_routes_hard_requirement,test_displayed_cost_equals_optimised_cost,test_plan_recomputed_from_live_state_after_block,test_road_closure_midrace_reroutes_without_restart |
| BFS/DFS | brief example, min edge count vs Floyd-Warshall, 10k path, cycles | test_brief_example_bfs_min_edges_not_min_distance,test_bfs_min_edges_vs_floyd_warshall,test_dfs_10k_path_no_recursion_error,test_dfs_parallel_edges_form_cycle,test_dfs_directed_cycle_semantics |
| Resources | brief example, team cases, DP = exhaustive, edge cases | test_brief_example_greedy_30_dp_48,test_team_cases_greedy_strictly_worse,test_dp_equals_exhaustive_random,test_knapsack_edge_cases |
| Resources | insufficient fuel, full tank, unavailable station, capacity limit, infeasible plan, plan validity in engine | test_refuel_insufficient_fuel_infeasible,test_refuel_full_tank_needs_no_stop,test_refuel_unavailable_station_blocks_plan,test_refuel_capacity_limit_and_max_buy,test_refuel_dp_equals_bruteforce,test_plan_valid_in_engine_no_dnf_and_matches_prediction,test_validate_plan_catches_infeasible_plan |
| Events | simultaneous, deterministic ties, cancellation, expiry, missing target, overlapping, 10k oracle | test_simultaneous_events_fire_in_priority_order,test_equal_priority_uses_insertion_sequence,test_lazy_cancel_before_pop_and_not_after,test_oil_expiry_scheduled_and_restores_state,test_missing_target_rejected_not_crash,test_overlapping_oil_spills_different_expiry,test_restriction_overlapping_blockage,test_overlapping_blockages_expire_independently,test_pop_order_equals_sorted_oracle_10k |
| Events | one recomputation per tick | test_fuel_nitro_bounds_and_replan_once_per_tick |
| Sorting | empty/singleton/random/sorted/reverse/duplicates, same comparator, id tie-break, top-k | test_sorts_agree_with_oracle,test_comparator_is_total_order_on_ids,test_final_racer_id_tiebreak_case,test_topk_equals_prefix_for_all_k,test_stability_of_merge_sort,test_quicksort_adversarial_and_no_deep_recursion |
| MST / generation | Kruskal = Prim = brute force, V-1 edges, forest flag, 20 generated seeds, invalid rejected | test_kruskal_equals_prim_and_bruteforce,test_disconnected_gives_forest_and_flag,test_generated_tracks_pass_validator,test_invalid_candidates_rejected_with_specific_reasons,test_validator_flags_disconnected_no_cycle_no_fuel_plan_and_bridge,test_pruning_reduces_nodes_same_answer |
| Integration | complete races, laps, order, DNF, wait/recover, time limit, human, championship, determinism | test_complete_two_lap_race_all_finish,test_three_laps_configurable,test_checkpoints_visited_in_order_each_lap,test_fuel_starvation_dnf,test_permanent_disconnection_is_dnf_not_silent_freeze,test_bridge_closure_wait_then_recover_counts_waiting_time,test_time_limit_ranking_and_zero_points,test_human_scripted_manual_input_sequence,test_full_three_race_championship_standings_all_sorts_agree,test_determinism_two_runs_identical_logs,test_tick_mode_equals_event_mode,test_fuzz_random_event_scripts_hold_invariants |
| UI / integration of code | 5 screens render, Lab, same code | test_menu_screens_render,test_explorer_renders_and_every_button_works,test_race_screen_runs_to_finish_and_dashboard,test_lab_every_algorithm_steps_and_renders,test_function_object_identity_lab_and_explorer_use_core,test_single_implementation_of_each_algorithm |


## 7.2 Results

**Table 26: Passing test cases per file (from the last full run).**

| Test file | Test cases |
|---|---|
| test_bfs_dfs.py | 43 |
| test_events.py | 19 |
| test_experiments_quick.py | 1 |
| test_graph.py | 22 |
| test_heap_sorting.py | 85 |
| test_integration_same_code.py | 6 |
| test_mst_gen.py | 74 |
| test_race.py | 534 |
| test_resources.py | 256 |
| test_routing.py | 199 |
| test_rules_frozen.py | 2 |
| test_ui_smoke.py | 35 |
| TOTAL | 1276 |

**Table 27: Line coverage of core/ (pytest-cov).**

| Module (core/) | Statements | Missed | Cover |
|---|---|---|---|
| core/__init__.py | 0 | 0 | 100% |
| core/backtracking.py | 32 | 1 | 97% |
| core/bfs_dfs.py | 205 | 3 | 99% |
| core/costs.py | 49 | 2 | 96% |
| core/counters.py | 19 | 2 | 89% |
| core/events.py | 177 | 9 | 95% |
| core/gen_data.py | 25 | 0 | 100% |
| core/graph.py | 188 | 6 | 97% |
| core/heap.py | 72 | 0 | 100% |
| core/knapsack.py | 102 | 1 | 99% |
| core/mst.py | 39 | 0 | 100% |
| core/planner.py | 100 | 4 | 96% |
| core/race_engine.py | 285 | 12 | 96% |
| core/racers.py | 224 | 8 | 96% |
| core/refuel_dp.py | 62 | 0 | 100% |
| core/rules.py | 35 | 0 | 100% |
| core/scoring.py | 78 | 0 | 100% |
| core/shortest_path.py | 125 | 0 | 100% |
| core/sorting.py | 127 | 0 | 100% |
| core/track_gen.py | 241 | 9 | 96% |
| core/track_io.py | 50 | 3 | 94% |
| core/validator.py | 84 | 7 | 92% |
| TOTAL | 2319 | 67 | 97% |


# 8. The five experiments

**Common protocol.** Fixed seeds; the same input instance for competing algorithms; one warm-up run plus seven timed runs per configuration (five for the largest sizes of Experiments 4 and 5, still above the required minimum); mean, median and standard deviation are recorded. Correctness checks run in a *separate, untimed* pass. Timing uses <font face='Courier'>time.perf_counter_ns</font> with <font face='Courier'>gc.disable()</font> inside the timed region and <font face='Courier'>gc.collect()</font> between runs. The timed region includes initialisation of the visited/distance structures and heaps but excludes graph construction, rendering and file I/O. All experiments run with <font face='Courier'>observer=None</font>. Theory (O-bounds) and measurement are kept apart: slopes of log-log fits are given as illustrations only and no complexity is inferred from a single timing.

**Table 28: Hardware/software environment (results/raw/environment.json).**

| Item | Value |
|---|---|
| OS | Linux-7.0.0-42-generic-x86_64-with-glibc2.39 |
| CPU | 13th Gen Intel(R) Core(TM) i7-1355U |
| RAM | 31.0 GiB |
| Python | 3.12.3 |
| Libraries | pygame 2.5.8, matplotlib 3.11.2, numpy 2.5.1, reportlab 5.1.0, pytest 9.1.1, pypdf 6.18.1 |
| Build mode | interpreted CPython source (not PyInstaller) |
| GC / timer | gc.disable() during timed region, gc.collect() between runs; time.perf_counter_ns |
| Timed region | includes allocation of visited/dist arrays and heaps; excludes graph construction, rendering and file I/O |


## 8.1 Experiment 1 - BFS and DFS

**Table 29: Experiment 1 design.**

| Objective | check the growth of BFS and DFS against O(V+E) and record visited vertices and examined edges |
|---|---|
| Input generation | seeded random connected geometric graphs (random tree + extra random edges, distance >= Euclid) with sparse E~2V, dense E~10V and E~V log2 V, plus the three circuits |
| Dataset sizes | V in {100, 500, 1000, 5000, 10000, 50000} for each density (up to 780,000 edges); circuits with 28 to 45 vertices |
| Procedure | 1 warm-up + 7 timed runs per (graph, algorithm); counters from one separate counted run; verification pass afterwards |
| Metrics | mean/median/std runtime (ms), visited vertices, examined edges; verification of BFS edge counts, components and cycle result |

**Table 30: Experiment 1 results (subset; the complete table is results/raw/exp1_bfs_dfs.csv and results/summary.md).**

| Graph | V | E | Algo | Visited | Examined edges | Mean ms | Median ms | Std ms |
|---|---|---|---|---|---|---|---|---|
| sparse E~2V | 1000 | 1999 | BFS | 1000 | 3998 | 1.406 | 1.389 | 0.031 |
| sparse E~2V | 1000 | 1999 | DFS | 1000 | 3998 | 2.229 | 2.236 | 0.042 |
| sparse E~2V | 10000 | 19999 | BFS | 10000 | 39998 | 23.220 | 22.787 | 2.011 |
| sparse E~2V | 10000 | 19999 | DFS | 10000 | 39998 | 35.908 | 35.362 | 2.287 |
| sparse E~2V | 50000 | 99997 | BFS | 50000 | 199994 | 197.765 | 191.446 | 8.469 |
| sparse E~2V | 50000 | 99997 | DFS | 50000 | 199994 | 253.179 | 250.652 | 8.649 |
| dense E~10V | 1000 | 9991 | BFS | 1000 | 19982 | 7.065 | 6.167 | 2.257 |
| dense E~10V | 1000 | 9991 | DFS | 1000 | 19982 | 9.123 | 8.810 | 0.816 |
| dense E~10V | 10000 | 99990 | BFS | 10000 | 199980 | 147.069 | 142.895 | 11.424 |
| dense E~10V | 10000 | 99990 | DFS | 10000 | 199980 | 195.063 | 193.656 | 6.443 |
| dense E~10V | 50000 | 499984 | BFS | 50000 | 999968 | 893.230 | 893.801 | 11.798 |
| dense E~10V | 50000 | 499984 | DFS | 50000 | 999968 | 1318.628 | 1299.507 | 82.552 |
| E~V log2 V | 1000 | 9956 | BFS | 1000 | 19912 | 7.111 | 6.152 | 2.744 |
| E~V log2 V | 1000 | 9956 | DFS | 1000 | 19912 | 9.219 | 8.982 | 0.765 |
| E~V log2 V | 10000 | 132859 | BFS | 10000 | 265718 | 215.113 | 208.944 | 27.814 |
| E~V log2 V | 10000 | 132859 | DFS | 10000 | 265718 | 265.645 | 264.058 | 3.931 |
| E~V log2 V | 50000 | 780459 | BFS | 50000 | 1560918 | 1458.724 | 1442.583 | 48.945 |
| E~V log2 V | 50000 | 780459 | DFS | 50000 | 1560918 | 2084.128 | 2086.635 | 17.214 |
| circuit | 28 | 37 | BFS | 28 | 74 | 0.061 | 0.057 | 0.009 |
| circuit | 28 | 37 | DFS | 28 | 74 | 0.080 | 0.079 | 0.003 |
| circuit | 28 | 35 | BFS | 28 | 70 | 0.060 | 0.056 | 0.013 |
| circuit | 28 | 35 | DFS | 28 | 70 | 0.074 | 0.072 | 0.004 |
| circuit | 45 | 79 | BFS | 45 | 108 | 0.076 | 0.075 | 0.003 |
| circuit | 45 | 79 | DFS | 45 | 158 | 0.117 | 0.116 | 0.006 |

![Figure 4: Experiment 1: runtime versus V+E (log-log) and versus examined edges.](../results/charts/exp1_bfs_dfs.png)

*Figure 4: Experiment 1: runtime versus V+E (log-log) and versus examined edges.*

**Interpretation.** BFS visits every reachable vertex once and examines exactly 2E adjacency entries on undirected graphs, and DFS visits every vertex once - the counters in the table confirm this linear work for every size. The fitted log-log slopes of runtime against V+E range from 1.12 to 1.25; a purely linear algorithm would give 1.0. The excess is consistent with cache effects (50,000-vertex graphs with hundreds of thousands of dictionary entries no longer fit in cache) and with Python allocation overhead, not with super-linear algorithmic work, since the examined-edge counts grow exactly linearly. DFS and BFS runtimes are of the same order; DFS is slightly slower per edge because it creates one iterator per vertex.

**Verification** (untimed): for every instance BFS distances equal unit-weight Dijkstra distances (an independent algorithm), the component count equals a union-find count and the DFS cycle flag equals the edge-count criterion; all 21 instances passed.

**Limitations.** Wall-clock times in interpreted Python include interpreter overhead and garbage-collector/allocator behaviour; timer resolution is not an issue at these durations. Random graphs are not road-like. **Conclusion.** The measured work (visited, examined edges) matches the O(V+E) analysis exactly; measured time grows slightly faster than linearly for the reasons above.

*A defect found by this experiment:* the first full run of Experiment 1 did not finish in two hours. The cause was a real bug - BFS and DFS built their observer snapshots (copies of the queue and visited set) before checking whether an observer was attached, making them quadratic even with observer=None, plus a list-membership test in cycle recording. After the fix a 10,000-vertex DFS dropped from 88 s to 0.2 s (critique round 3).


## 8.2 Experiment 2 - Dijkstra and A*

**Table 31: Experiment 2 design.**

| Objective | compare optimal-cost search with and without heuristic guidance; verify equal optimal costs; report where A* expands fewer, equal or more vertices |
|---|---|
| Input generation | seeded random geometric graphs (three edges per vertex on average) with documented coordinates in a 1000 x 1000 square; source = vertex 0, target = the vertex farthest from it; the three circuits (start to checkpoint 6); all four presets |
| Dataset sizes | V in {50, 100, 500, 1000, 5000, 20000}; 400 random small graphs (40-160 vertices) for the fewer/equal/more count; a 30x30 uniform grid with many ties |
| Procedure | three variants on the same instance: Dijkstra, A* with the ratio heuristic, A* with h = 0 (deliberately weak); 1 warm-up + 7 runs; costs compared in an untimed pass (assertion) |
| Metrics | runtime, expanded vertices, relaxed edges, heap pushes/pops, final cost |

**Table 32: Experiment 2 results, Balanced preset (all four presets are in results/raw/exp2_dijkstra_astar.csv).**

| Instance | V | Algorithm | Expanded | Relaxed | Heap push | Heap pop | Cost | Mean ms |
|---|---|---|---|---|---|---|---|---|
| random | 500 | Dijkstra | 411 | 681 | 682 | 482 | 0.9765 | 22.76 |
| random | 500 | A* (ratio heuristic) | 229 | 624 | 625 | 254 | 0.9765 | 9.45 |
| random | 500 | A* (h=0, weak) | 411 | 681 | 682 | 482 | 0.9765 | 8.13 |
| random | 5000 | Dijkstra | 4845 | 6746 | 6747 | 6307 | 1.2193 | 131.67 |
| random | 5000 | A* (ratio heuristic) | 3922 | 6864 | 6865 | 4602 | 1.2193 | 103.10 |
| random | 5000 | A* (h=0, weak) | 4845 | 6746 | 6747 | 6307 | 1.2193 | 169.49 |
| random | 20000 | Dijkstra | 14605 | 26486 | 26487 | 16714 | 1.1378 | 778.08 |
| random | 20000 | A* (ratio heuristic) | 6858 | 21951 | 21952 | 7234 | 1.1378 | 299.77 |
| random | 20000 | A* (h=0, weak) | 14605 | 26486 | 26487 | 16714 | 1.1378 | 457.88 |
| circuit_1 | 28 | Dijkstra | 23 | 26 | 27 | 23 | 2.5227 | 0.53 |
| circuit_1 | 28 | A* (ratio heuristic) | 18 | 20 | 21 | 19 | 2.5227 | 0.47 |
| circuit_1 | 28 | A* (h=0, weak) | 23 | 26 | 27 | 23 | 2.5227 | 0.46 |
| circuit_2 | 28 | Dijkstra | 23 | 25 | 26 | 24 | 2.1074 | 0.35 |
| circuit_2 | 28 | A* (ratio heuristic) | 16 | 22 | 23 | 16 | 2.1074 | 0.39 |
| circuit_2 | 28 | A* (h=0, weak) | 23 | 25 | 26 | 24 | 2.1074 | 0.28 |
| circuit_3 | 45 | Dijkstra | 33 | 38 | 39 | 35 | 1.6536 | 0.44 |
| circuit_3 | 45 | A* (ratio heuristic) | 14 | 26 | 27 | 15 | 1.6536 | 0.35 |
| circuit_3 | 45 | A* (h=0, weak) | 33 | 38 | 39 | 35 | 1.6536 | 0.56 |

![Figure 5: Experiment 2: expanded vertices and runtime versus V (Balanced preset, random graphs).](../results/charts/exp2_dijkstra_astar.png)

*Figure 5: Experiment 2: expanded vertices and runtime versus V (Balanced preset, random graphs).*

**Table 33: How often A* (ratio heuristic) expanded fewer / equal / more vertices than Dijkstra.**

| Case | A* fewer | A* equal | A* more | Note |
|---|---|---|---|---|
| 400 random graphs | 384 | 16 | 0 | A* expansions vs Dijkstra |
| uniform grid (ties) | 0 | 1 | 0 | Dijkstra 900 vs A* 900 expanded |

**Interpretation.** Final costs were identical for every instance, preset and variant (the experiment asserts it), as the optimality argument predicts. With the consistent ratio heuristic A* expanded fewer vertices in 384 of 400 random graphs, equal in 16 and more in 0; at V = 20,000 it expanded 6858 versus 14605 for Dijkstra and ran in 299.8 ms versus 778.1 ms. With h = 0 A* degenerates to Dijkstra (same 14605 expansions; the small time difference is closed-set bookkeeping). On the uniform grid with distance-only cost A* expanded 900 vertices and Dijkstra 900: the target is the opposite corner and every vertex has f equal to the optimal cost, so tie-breaking lets A* expand everything - a concrete case of 'equal', which is why the project never claims that A* must expand fewer. The 'more' column is zero in this sample, but that is an observation about these instances, not a guarantee.

**Observer overhead (Section 12).** On a 2000-vertex graph Dijkstra takes 28.5 ms with <font face='Courier'>observer=None</font> and 101.2 ms with a do-nothing callback (x3.6), because the algorithm builds a snapshot (heap keys, done set) for every step when an observer is attached. Hence all experiments run with <font face='Courier'>observer=None</font>. The cost of the single <font face='Courier'>if observer</font> test is isolated separately: the same function is run (interleaved ABBA, GC off) from the original source and from a copy whose observer blocks are deleted from the source text. Dijkstra: 42.00 ms with the guard versus 38.28 ms without (+9.7 %, std 17.08 / 14.58 ms, 50 samples each); BFS (full): 10.73 ms with the guard versus 11.07 ms without (-3.1 %, std 4.44 / 4.88 ms, 50 samples each). The differences are smaller than the run-to-run standard deviation and have opposite signs for the two algorithms, so the guard is not reliably measurable at the level of whole-algorithm time: the specification's 'a single if' claim is verified in the only sense that matters, namely that it cannot be separated from noise.

**Limitations.** One source-target pair per graph; geometric random graphs favour Euclidean guidance more than a maze would; the ratio heuristic's strength depends on the preset (it is tiny when a preset has little distance weight). **Conclusion.** A* returned the same optimal costs as Dijkstra while expanding fewer vertices in most random instances and equal in tie-heavy ones; expansions are a property of heuristic and instance, not a theorem.


## 8.3 Experiment 3 - DP and greedy

**Table 34: Experiment 3 design.**

| Objective | measure the cost of the pseudo-polynomial DP, compare its benefit with greedy, count strictly-worse greedy cases, validate against exhaustive search, time the refuel DP |
|---|---|
| Input generation | seeded random items (cost 1..max(2, B/4), benefit 1..60); the supplied A/B/C example; random refuel segments of 8-22 fuel units with every stop a station |
| Dataset sizes | m in {5, 10, 20, 50, 100, 200} x B in {20, 50, 100, 500, 1000, 5000}; 1000 random instances per m (B = 100) for the greedy frequency; 400 instances m <= 14 vs exhaustive; refuel DP with m in {5, 10, 20, 40} at unit scale 1 and 10 |
| Procedure | 1 warm-up + 7 runs per timing; the DP state counter is compared with the formula m(B+1) in an untimed pass |
| Metrics | benefit, selected items, runtime, DP states, greedy-worse frequency and gap |

**Table 35: Experiment 3: DP versus greedy (subset of the 36 configurations).**

| m | B | DP benefit | Greedy benefit | DP states | m(B+1) | DP mean ms | Greedy mean ms |
|---|---|---|---|---|---|---|---|
| 20 | 100 | 388 | 387 | 2020 | 2020 | 0.25 | 0.063 |
| 20 | 1000 | 438 | 434 | 20020 | 20020 | 2.35 | 0.059 |
| 20 | 5000 | 389 | 383 | 100020 | 100020 | 10.32 | 0.062 |
| 100 | 100 | 999 | 999 | 10100 | 10100 | 1.25 | 0.461 |
| 100 | 1000 | 1104 | 1102 | 100100 | 100100 | 10.29 | 0.406 |
| 100 | 5000 | 1041 | 1027 | 500100 | 500100 | 46.90 | 0.419 |
| 200 | 100 | 1370 | 1369 | 20200 | 20200 | 2.29 | 1.489 |
| 200 | 1000 | 1537 | 1527 | 200200 | 200200 | 22.93 | 3.282 |
| 200 | 5000 | 1185 | 1175 | 1000200 | 1000200 | 95.20 | 3.501 |

![Figure 6: Experiment 3: DP runtime versus the number of states, and the frequency of strictly worse greedy results.](../results/charts/exp3_dp_greedy.png)

*Figure 6: Experiment 3: DP runtime versus the number of states, and the frequency of strictly worse greedy results.*

**Table 36: How often greedy is strictly worse than the DP optimum on random instances.**

| m | B | Instances | Greedy strictly worse | Frequency | Mean gap when worse |
|---|---|---|---|---|---|
| 5 | 100 | 1000 | 0 | 0.0 % | 0.00 % |
| 10 | 100 | 1000 | 235 | 23.5 % | 2.73 % |
| 20 | 100 | 1000 | 520 | 52.0 % | 1.87 % |
| 50 | 100 | 1000 | 597 | 59.7 % | 1.06 % |
| 100 | 100 | 1000 | 621 | 62.1 % | 0.67 % |
| 200 | 100 | 1000 | 560 | 56.0 % | 0.42 % |

**Table 37: Refuel DP timing across capacity scale and number of stops.**

| Unit scale | Capacity units | Stops m | States | Stop time (s) | Mean ms |
|---|---|---|---|---|---|
| 1 | 100 | 5 | 3919 | 0.0 | 0.62 |
| 1 | 100 | 10 | 18643 | 6.0 | 2.09 |
| 1 | 100 | 20 | 49424 | 15.0 | 5.29 |
| 1 | 100 | 40 | 112348 | 42.0 | 12.70 |
| 10 | 1000 | 5 | 287558 | 0.0 | 30.92 |
| 10 | 1000 | 10 | 1889208 | 6.0 | 195.83 |
| 10 | 1000 | 20 | 4536683 | 18.0 | 497.76 |
| 10 | 1000 | 40 | 10869611 | 39.0 | 1129.16 |

**Interpretation.** The DP state counter equals m(B+1) in all 36 configurations, and runtime grows with that product (the chart's points for different m lie on one rising band), while greedy stays near 3-4 ms because it sorts m items only. The supplied example gives greedy 30 and DP 48. On random instances greedy was strictly worse in up to 62% of cases but by a small relative gap (mean gap under 3% when worse): greedy is a good heuristic on average and wrong in the worst case - exactly the textbook picture. For m = 5 it was never worse in 1000 trials, so the team-made cases (section 5.7) are deliberate constructions. DP matched exhaustive search on all 400 small instances. The refuel DP at scale 10 (C = 1000) needs about 10-100 times more states than at scale 1 (C = 100), as predicted by the O(m C A) analysis: the unit scale is a real design cost, which is why the default is 1.

**Limitations.** Random costs are uniform; real pickups cluster. Timing includes the table allocation. **Conclusion.** DP is exact but pseudo-polynomial; greedy is fast and usually close, but not safe, so the game recommends from the DP and shows greedy only for comparison.


## 8.4 Experiment 4 - event priority queue

**Table 38: Experiment 4 design.**

| Objective | measure insertion and extraction cost of the hand-written heap, test ties, cancellation ratios (lazy deletion) and expiry chains, verify the pop order |
|---|---|
| Input generation | seeded random keys (time, priority 1-6, sequence); tie sets with equal time / equal time+priority / identical keys; 100,000 scheduled oil events with 0-90% cancelled; 20,000 oil spills with expiry events |
| Dataset sizes | events n in {100, 1k, 10k, 100k, 500k}; cancellation ratios {0, 10, 50, 90}% |
| Procedure | insertion timed alone; insertion+extraction timed together (7 runs, 5 for n > 100k); order compared with the sorted key list in an untimed pass |
| Metrics | total and average insertion/extraction time, heap pushes/pops, comparisons, dead entries held, drain time |

**Table 39: Experiment 4: heap scaling.**

| Events | Insert total ms | Insert avg us | Extract avg us | Heap pushes | Heap pops | Comparisons (insert) | Order = oracle |
|---|---|---|---|---|---|---|---|
| 100 | 0.1 | 0.90 | 1.34 | 100 | 100 | 218 | True |
| 1000 | 0.7 | 0.73 | 1.98 | 1000 | 1000 | 2193 | True |
| 10000 | 6.7 | 0.67 | 2.54 | 10000 | 10000 | 22436 | True |
| 100000 | 62.0 | 0.62 | 4.89 | 100000 | 100000 | 227888 | True |
| 500000 | 311.9 | 0.62 | 6.98 | 500000 | 500000 | 1140974 | True |

![Figure 7: Experiment 4: heap scaling and memory held by lazily cancelled events.](../results/charts/exp4_events.png)

*Figure 7: Experiment 4: heap scaling and memory held by lazily cancelled events.*

**Table 40: Lazy deletion: cancelled events stay in the heap until they reach the top.**

| Events | Cancel ratio | Stored after cancel | Live | Dead entries in memory | Drain ms |
|---|---|---|---|---|---|
| 100000 | 0 % | 100000 | 100000 | 0 | 754.6 |
| 100000 | 10 % | 100000 | 90000 | 10000 | 779.7 |
| 100000 | 50 % | 100000 | 50000 | 50000 | 739.7 |
| 100000 | 90 % | 100000 | 10000 | 90000 | 700.7 |

**Interpretation.** Insertion time per event is nearly constant (about 0.62-0.73 us) because a random push moves up only O(1) levels on average, while extraction costs more and grows slowly with n (from 1.34 us at n = 100 to 6.98 us at 500,000), consistent with the O(log n) pop. The log-log slope of the total insertion time is 0.96 (about 1 = linear total, i.e. near-constant average). Pop order equalled the sorted (time, priority, sequence) list for every size and for all three tie sets, so ties are fully deterministic. With lazy deletion the number of dead entries held equals the cancelled count exactly (e.g. 90,000 of 100,000) until they reach the top; draining time did not rise with cancellation (cancelled entries are discarded cheaply, and fewer live events are delivered): the cost of laziness is memory, not time. The expiry chain test scheduled 20000 oil spills; all expiry events fired in time order and the residual oil level on every edge was 0.0 (no effect left behind).

**Limitations.** Python tuple keys make comparisons costly; the absolute microseconds are not transferable. **Conclusion.** The measured behaviour matches heap theory, ties are deterministic, and lazy deletion trades memory for O(1) cancellation.


## 8.5 Experiment 5 - sorting and top-k

**Table 41: Experiment 5 design.**

| Objective | compare merge, quick and heap sort (runtime, comparisons, swaps) on five input shapes, compare full sorting with size-k heap retrieval, show the quick-sort worst case |
|---|---|
| Input generation | ChampionshipEntry records (seeded) compared with the championship comparator; shapes: random, sorted, reverse-sorted, duplicate-heavy (10 distinct point values), 'all-equal' (identical points, wins, positions and lap time - ordered only by the unique racer id, so it is effectively an already-sorted input) |
| Dataset sizes | n in {100, 1000, 10000, 100000} (plus a separate 1,000,000-record run for random and sorted input, 3 timed runs, because the full 5-shape grid at 1M would take hours in pure Python); k in {1, 5, 10, n/100, n/10, n/2, n-1} |
| Procedure | 7 runs (5 for n = 100,000); every output compared with sorted(key=cmp_to_key) in an untimed pass; top-k compared with the first k of the full sort |
| Metrics | runtime, comparisons, swaps, top-k time/comparisons, crossover k |

**Table 42: Experiment 5, n = 100,000 (other sizes in results/raw/exp5_sorting.csv).**

| Input | Algorithm | Comparisons | Swaps | Mean ms | Median ms |
|---|---|---|---|---|---|
| random | Merge | 1536467 | 0 | 827 | 777 |
| random | Quick (3-way, ninther) | 1856141 | 1592972 | 938 | 925 |
| random | Heap | 3019863 | 1575188 | 1543 | 1508 |
| sorted | Merge | 815024 | 0 | 581 | 576 |
| sorted | Quick (3-way, ninther) | 1773089 | 1503792 | 962 | 955 |
| sorted | Heap | 3112517 | 1650854 | 1250 | 1247 |
| reverse-sorted | Merge | 853904 | 0 | 479 | 476 |
| reverse-sorted | Quick (3-way, ninther) | 1777155 | 1506520 | 947 | 936 |
| reverse-sorted | Heap | 2926640 | 1497434 | 1240 | 1233 |
| duplicate-heavy (10 values) | Merge | 1480635 | 0 | 627 | 620 |
| duplicate-heavy (10 values) | Quick (3-way, ninther) | 1844602 | 1580854 | 960 | 958 |
| duplicate-heavy (10 values) | Heap | 3023771 | 1579558 | 1541 | 1518 |
| all-equal | Merge | 815024 | 0 | 501 | 480 |
| all-equal | Quick (3-way, ninther) | 1773089 | 1503792 | 848 | 848 |
| all-equal | Heap | 3112517 | 1650854 | 1706 | 1733 |

![Figure 8: Experiment 5: runtime versus n, input shapes at the largest n, and top-k versus a full sort.](../results/charts/exp5_sorting.png)

*Figure 8: Experiment 5: runtime versus n, input shapes at the largest n, and top-k versus a full sort.*

**Table 43: Top-k versus a full merge sort, n = 100,000.**

| k | Size-k heap ms | Size-k cmp | Heapify+extract ms | Full merge sort ms | Full merge cmp |
|---|---|---|---|---|---|
| 1 | 36 | 99999 | 117 | 637 | 1536240 |
| 5 | 36 | 100217 | 114 | 637 | 1536240 |
| 10 | 37 | 100650 | 121 | 637 | 1536240 |
| 1000 | 86 | 204051 | 133 | 637 | 1536240 |
| 10000 | 430 | 912347 | 295 | 637 | 1536240 |
| 50000 | 1359 | 2506110 | 954 | 637 | 1536240 |
| 99999 | 1785 | 3059920 | 1682 | 637 | 1536240 |

**Table 44: Quick-sort worst case on sorted input (naive pivot is a demonstration only).**

| n | Naive first-pivot comparisons | Ninther quick sort comparisons | n(n-1)/2 |
|---|---|---|---|
| 500 | 124750 | 5429 | 124750 |
| 1000 | 499500 | 11745 | 499500 |
| 2000 | 1999000 | 25245 | 1999000 |
| 4000 | 7998000 | 54005 | 7998000 |

**Table 45: Scale check, n = 1000000 records (3 timed runs).**

| Input | Algorithm | Comparisons | n log2 n | Mean ms | Std ms |
|---|---|---|---|---|---|
| random | Merge | 18674295 | 20000000 | 10561 | 436 |
| random | Quick (3-way, ninther) | 22128637 | 20000000 | 11832 | 48 |
| random | Heap | 36795100 | 20000000 | 24004 | 1065 |
| sorted | Merge | 9884992 | 20000000 | 7427 | 604 |
| sorted | Quick (3-way, ninther) | 20977383 | 20000000 | 14308 | 494 |
| sorted | Heap | 37692069 | 20000000 | 15194 | 71 |

**Interpretation.** On random input merge sort needs 1536467 comparisons (about n log2 n - n), quick sort 1856141 and heap sort 3019863, and in runtime merge (827 ms) &lt; quick (938 ms) &lt; heap (1543 ms) in this implementation. Merge sort's runtime barely changes with the input shape (sorted input is even cheaper), heap sort is shape-insensitive, as theory says. **A finding that led to a fix:** the first version of our quick sort used a plain median-of-three pivot and needed 17.4M comparisons (7.6 s) on sorted input at n = 100,000, about ten times its random-input cost, because the Dutch-flag partition scrambles a sorted array into a shape on which median-of-three keeps choosing unbalanced splits. It was not quadratic, but it was wrong to leave. The pivot is now Tukey's ninther (deterministic, so the determinism rule still holds); the table above shows sorted input at n = 100,000 now needs 1773089 comparisons (962 ms), about the same as random input (1856141). The naive first-pivot demonstration still shows the true O(n^2) behaviour (7998000 comparisons at n = 4000 versus 54005 for ours). A ninther can still be beaten by a crafted adversarial input; randomisation would fix that but conflicts with the determinism rule and was not adopted. For top-k, the size-k heap beats the full sort while k is small and loses once k is large: at n = 100,000 it is faster up to k = 10000 and slower from k = 50000, because it performs about n log k comparisons with a larger constant than merge sort, and a k close to n makes log k close to log n.

**Limitations.** Comparator calls through Python dictionaries of attributes dominate every number; 1M records were measured only for two input shapes (table above). **Conclusion.** All three sorts agree with the oracle on every input; merge sort is the robust default, heap-based top-k pays off for small k, and the quick-sort episode is a reminder that pivot rules matter.


## 8.6 Supplement - measured space and model-fit comparison (extends Experiments 1, 2, 3 and 5)

**Why.** Experiments 1-5 measure time and operation counts; the brief also asks for *space* complexity and for a comparison of the theoretical function with the measured growth. This supplement therefore (a) measures the peak heap memory of each algorithm with <font face='Courier'>tracemalloc</font> (seeded inputs, peak taken over one run, 'own working' memory = peak minus the cost of copying the input list) and (b) fits the measured series of Experiments 1, 2 and 5 against the constant, log n, n, n log n and n<super>2</super> models. A model is scored by the spread (standard deviation) of log(y / f(x)): a perfect model gives 0, because the constant factor is free. With only 4-6 points per series the fit separates orders of magnitude (n versus n<super>2</super>) reliably but n versus n log n only weakly, so the ranking is reported with that caveat.

![Figure 9: Supplement: tracemalloc peak versus problem size (log-log) for graph algorithms, the DP variants and the sorts/heap.](../results/charts/exp_space.png)

*Figure 9: Supplement: tracemalloc peak versus problem size (log-log) for graph algorithms, the DP variants and the sorts/heap.*

**Table 46: Measured peak memory (results/raw/exp_space.csv).**

| Algorithm | Size axis | Smallest size | Largest size | Peak KiB (small -> large) | Own working KiB (large) | Theory |
|---|---|---|---|---|---|---|
| BFS | V | 1000 | 32000 | 146 -> 4874 | 4874 | O(V) |
| DFS | V | 1000 | 32000 | 426 -> 16094 | 16094 | O(V) |
| Dijkstra | V | 1000 | 32000 | 160 -> 9179 | 9179 | O(V) |
| A* | V | 1000 | 32000 | 176 -> 9668 | 9668 | O(V) |
| Knapsack DP table (m=100) | B | 250 | 4000 | 456 -> 13615 | 13615 | O(mB) |
| Knapsack DP value-only (m=100) | B | 250 | 4000 | 10 -> 156 | 155 | O(B) |
| Merge sort | n | 5000 | 80000 | 157 -> 2501 | 1876 | O(n) aux |
| Quick sort | n | 5000 | 80000 | 41 -> 627 | 2 | O(log n) aux |
| Heap sort | n | 5000 | 80000 | 40 -> 626 | 1 | O(1) aux |
| Binary heap (n pushes) | n | 5000 | 80000 | 502 -> 9945 | 9945 | O(n) |

**Table 47: Model fits: spread of log(y / f(x)) per model, smaller is better (results/raw/exp_fits.csv).**

| Series | Quantity | Points | Log-log slope | const | log n | n | n log n | n^2 | Best |
|---|---|---|---|---|---|---|---|---|---|
| BFS, sparse E~2V | time vs V+E | 6 | 1.161 | 2.385 | 2.147 | 0.378 | 0.229 | 1.728 | n log n |
| BFS, sparse E~2V | examined edges vs V+E | 6 | 1.001 | 2.049 | 1.808 | 0.002 | 0.241 | 2.046 | n |
| DFS, sparse E~2V | time vs V+E | 6 | 1.122 | 2.303 | 2.065 | 0.294 | 0.182 | 1.804 | n log n |
| DFS, sparse E~2V | examined edges vs V+E | 6 | 1.001 | 2.049 | 1.808 | 0.002 | 0.241 | 2.046 | n |
| Dijkstra | time vs V+E (Balanced) | 6 | 1.015 | 2.137 | 1.875 | 0.285 | 0.357 | 2.074 | n |
| A* (ratio heuristic) | time vs V+E (Balanced) | 6 | 0.985 | 2.065 | 1.805 | 0.197 | 0.361 | 2.126 | n |
| Heap | time vs n (random) | 4 | 1.05 | 2.707 | 2.371 | 0.189 | 0.275 | 2.449 | n |
| Heap | comparisons vs n (random) | 4 | 1.157 | 2.979 | 2.639 | 0.409 | 0.068 | 2.172 | n log n |
| Merge | time vs n (random) | 4 | 1.062 | 2.739 | 2.404 | 0.225 | 0.271 | 2.419 | n |
| Merge | comparisons vs n (random) | 4 | 1.151 | 2.964 | 2.624 | 0.394 | 0.052 | 2.186 | n log n |
| Quick (3-way, ninther) | time vs n (random) | 4 | 1.103 | 2.841 | 2.503 | 0.275 | 0.123 | 2.309 | n log n |
| Quick (3-way, ninther) | comparisons vs n (random) | 4 | 1.12 | 2.884 | 2.545 | 0.312 | 0.031 | 2.265 | n log n |
| A* | peak memory vs V | 6 | 0.767 | 1.427 | 1.345 | 1.135 | 1.179 | 1.828 | n |
| BFS | peak memory vs V | 6 | 1.006 | 1.191 | 1.053 | 0.027 | 0.136 | 1.177 | n |
| Binary heap (n pushes) | peak memory vs n | 5 | 1.074 | 1.053 | 0.953 | 0.078 | 0.037 | 0.909 | n log n |
| DFS | peak memory vs V | 6 | 1.037 | 1.228 | 1.09 | 0.073 | 0.114 | 1.142 | n |
| Dijkstra | peak memory vs V | 6 | 0.884 | 1.289 | 1.181 | 0.765 | 0.803 | 1.521 | n |
| Heap sort | peak memory vs n | 5 | -0.0 | 0.0 | 0.1 | 0.98 | 1.08 | 1.961 | 1 |
| Knapsack DP table (m=100) | peak memory vs B | 5 | 1.23 | 1.207 | 1.063 | 0.231 | 0.092 | 0.757 | n log n |
| Knapsack DP value-only (m=100) | peak memory vs B | 5 | 1.034 | 1.013 | 0.87 | 0.036 | 0.111 | 0.947 | n |
| Merge sort | peak memory vs n | 5 | 0.998 | 0.978 | 0.879 | 0.002 | 0.102 | 0.982 | n |
| Quick sort | peak memory vs n | 5 | 0.091 | 0.094 | 0.029 | 0.891 | 0.991 | 1.871 | log n |

**Interpretation (space).** BFS peak memory grows with slope 1.006 and DFS with 1.037 in V - linear, as O(V) predicts (visited/parent/dist maps, queue or stack). The full DP table grows with slope 1.23 in B (O(mB); the slightly super-linear slope is most likely because CPython shares cached small integers below 257 but allocates a new int object for every larger table value); the value-only rolling array grows with slope 1.034 but from a far smaller base - this is the space/time trade-off of section 5.6 made visible: the table is what lets the plan be reconstructed, the rolling array only returns the value. Merge sort's own working memory is linear (slope 0.998: the O(n) buffer), whereas quick sort (0.091) and heap sort (-0.0) are essentially flat beyond the copy of their input - O(log n) and O(1) auxiliary space. Dijkstra and A* show sub-linear measured memory (slopes 0.884 and 0.767) because the search stops at the target and, on these geometric graphs, touches only part of the graph; the worst case remains O(V).

**Interpretation (theory versus measurement).** The counted work of BFS and DFS is exactly linear (slope 1.001, best model *n*), but their wall-clock time is fitted marginally better by n log n (spread 0.229 against 0.378 for n). Since the operation count has no log factor, this is a memory-hierarchy effect (hash tables outgrowing the cache), not an algorithmic one - the reason counters are reported next to times. Dijkstra and A* time are best explained by n (slopes 1.015 / 0.985) rather than n log n over this size range: with E ~ 2V and early termination the log V heap factor is small and not separable from noise at six sizes. Merge, quick and heap sort *comparison counts* are best explained by n log n (spreads 0.052, 0.031, 0.068 versus 0.3-0.4 for n and above 2 for n<super>2</super>), which is the clean confirmation of the Theta(n log n) bound; their *times* are not separated by n versus n log n over a size range of only 800x (four sizes). **Limitations.** tracemalloc counts Python-level allocations only, not interpreter or C-extension memory; four to six sizes per series; the model comparison is descriptive, not a statistical test. **Conclusion.** Space behaviour matches the stated bounds for every algorithm, and where timing is ambiguous the exact operation counts settle which function applies.


# 9. Limitations, advanced challenges and future improvements


## 9.1 Known limitations

- Racers do not collide and share roads freely (graph model, documented assumption).
- Edge state is sampled when a traversal starts; a car already on a road finishes it even if it closes.
- The ninther pivot can still be beaten by a crafted adversarial input (section 8.5); the full sorting grid stops at n = 100,000 and n = 1,000,000 is measured for random and sorted input only.
- Pure-Python timings are dominated by interpreter overhead; absolute numbers are not transferable and slopes are only illustrative.
- The bare observer guard is not separable from measurement noise (section 8.2); an attached do-nothing callback costs x3.6.
- No audio is shipped (the setting exists but is inert); all graphics are procedural.
- The Linux executable cannot be cross-built for Windows; the run scripts are the portable path.
- The generated circuit is valid and completable by all bots but not hand-balanced.


## 9.2 Advanced challenges (all three implemented)

- Challenge 1 - automatic track generation. Explorer 'Generate Track' (seed field). The pipeline (Figure 'generation pipeline') places jittered-grid vertices, builds candidate roads, runs Kruskal, adds extra roads and three shortcuts, places checkpoints, stations and nitro pickups with backtracking, adds one-way roads after the MST, validates and retries up to 50 times with seed progression. The panel lists the stages and shows rejected candidates with the validator's reason: the raw MST is always rejected ('tree has no cycle'), further attempts are rejected for infeasible service placement or failed smoke races. The result is saved as a fourth circuit available in Quick Race. Tests: 20 seeds pass the validator; deliberately broken candidates are rejected with specific codes.
- Challenge 2 - multi-objective planning. The Explorer compares Balanced/Speed/Economy/Safety on the same pair in a table and overlay, with live weight editing (non-negative sliders). The weighted-scalar limits are stated on screen: a single weighted sum cannot find Pareto-optimal routes on non-convex parts of the Pareto front; the normalisation changes the result; units are incommensurable. Circuit 1's zone shows three different routes; raising the time weight flips the custom route (Figure 'multi-objective').
- Challenge 3 - live championship analytics. The Dashboard top-k panel uses the size-k heap on the standings with adjustable k and shows the full-sort time and comparison counts next to it; 'Live sim n=10,000' updates 10,000 synthetic racers every half second and shows the speed-up of heap top-k over a full merge sort (Experiment 5 explains the effect of k relative to n).

![Figure 10: Track generation pipeline (Challenge 1).](figures/diagram_generation_pipeline.png)

*Figure 10: Track generation pipeline (Challenge 1).*


## 9.3 Screenshots (captured headlessly with pygame image.save)

![Figure 11: Screen 1: Main Menu.](figures/screen1_menu.png)

*Figure 11: Screen 1: Main Menu.*

![Figure 12: Screen 1: Instructions.](figures/screen1_instructions.png)

*Figure 12: Screen 1: Instructions.*

![Figure 13: Screen 1: Settings.](figures/screen1_settings.png)

*Figure 13: Screen 1: Settings.*

![Figure 14: Screen 2, Track Explorer: BFS reachability (blue rings) and minimum-edge path.](figures/screen2_bfs.png)

*Figure 14: Screen 2, Track Explorer: BFS reachability (blue rings) and minimum-edge path.*

![Figure 15: Screen 2: DFS - cycle edges (magenta), dead ends (red rings), bridges (white).](figures/screen2_dfs.png)

*Figure 15: Screen 2: DFS - cycle edges (magenta), dead ends (red rings), bridges (white).*

![Figure 16: Screen 2: Compare Routes with the exact scalar cost.](figures/screen2_compare.png)

*Figure 16: Screen 2: Compare Routes with the exact scalar cost.*

![Figure 17: Screen 2: presets choose different routes (Challenge 2 / hard requirement).](figures/screen2_presets_differ.png)

*Figure 17: Screen 2: presets choose different routes (Challenge 2 / hard requirement).*

![Figure 18: Screen 2: resource recommendation - DP versus greedy, refuel plan, validate_plan.](figures/screen2_resources.png)

*Figure 18: Screen 2: resource recommendation - DP versus greedy, refuel plan, validate_plan.*

![Figure 19: Screen 2: a manual closure recalculates the route.](figures/screen2_closure_reroute.png)

*Figure 19: Screen 2: a manual closure recalculates the route.*

![Figure 20: Screen 2: multi-objective panel with editable weights (Challenge 2).](figures/screen2_multiobjective.png)

*Figure 20: Screen 2: multi-objective panel with editable weights (Challenge 2).*

![Figure 21: Screen 2: Generate Track - pipeline stages and rejected candidates (Challenge 1).](figures/screen2_generate_track.png)

*Figure 21: Screen 2: Generate Track - pipeline stages and rejected candidates (Challenge 1).*

![Figure 22: Circuit 2 analysed with DFS: the bridge edge is highlighted.](figures/screen2_circuit2_bridge.png)

*Figure 22: Circuit 2 analysed with DFS: the bridge edge is highlighted.*

![Figure 23: Circuit 3: checkpoint-ordered plan through the one-way city.](figures/screen2_circuit3_plan.png)

*Figure 23: Circuit 3: checkpoint-ordered plan through the one-way city.*

![Figure 24: Screen 3, Racing screen: HUD, standings, upcoming events from the heap, event banners and re-route notices.](figures/screen3_race_events.png)

*Figure 24: Screen 3, Racing screen: HUD, standings, upcoming events from the heap, event banners and re-route notices.*

![Figure 25: Screen 3: camera follow mode.](figures/screen3_race_follow.png)

*Figure 25: Screen 3: camera follow mode.*

![Figure 26: Screen 3: race finished.](figures/screen3_race_finished.png)

*Figure 26: Screen 3: race finished.*

![Figure 27: Screen 5, Championship Dashboard: results, standings (Merge/Quick/Heap agreement), top-k and live n = 10,000 analytics.](figures/screen5_dashboard.png)

*Figure 27: Screen 5, Championship Dashboard: results, standings (Merge/Quick/Heap agreement), top-k and live n = 10,000 analytics.*

![Figure 28: Screen 4, Algorithm Lab: BFS.](figures/screen4_lab_bfs.png)

*Figure 28: Screen 4, Algorithm Lab: BFS.*

![Figure 29: Lab: Dijkstra with heap contents.](figures/screen4_lab_dijkstra.png)

*Figure 29: Lab: Dijkstra with heap contents.*

![Figure 30: Lab: A*.](figures/screen4_lab_astar.png)

*Figure 30: Lab: A*.*

![Figure 31: Lab: knapsack DP table filling.](figures/screen4_lab_dp.png)

*Figure 31: Lab: knapsack DP table filling.*

![Figure 32: Lab: greedy knapsack on the A/B/C example (greedy 30 versus DP 48).](figures/screen4_lab_greedy.png)

*Figure 32: Lab: greedy knapsack on the A/B/C example (greedy 30 versus DP 48).*

![Figure 33: Lab: Kruskal accepted (green) and rejected (red) edges.](figures/screen4_lab_kruskal.png)

*Figure 33: Lab: Kruskal accepted (green) and rejected (red) edges.*

![Figure 34: Lab: backtracking placement with pruned candidates.](figures/screen4_lab_backtracking.png)

*Figure 34: Lab: backtracking placement with pruned candidates.*

![Figure 35: Lab: heap / event queue operations.](figures/screen4_lab_heap.png)

*Figure 35: Lab: heap / event queue operations.*

![Figure 36: Lab: merge sort.](figures/screen4_lab_merge.png)

*Figure 36: Lab: merge sort.*

![Figure 37: Lab: quick sort.](figures/screen4_lab_quick.png)

*Figure 37: Lab: quick sort.*

![Figure 38: Lab: top-k with a size-k heap.](figures/screen4_lab_topk.png)

*Figure 38: Lab: top-k with a size-k heap.*


## 9.4 Future improvements

- Add a 1M-record sorting run in a compiled language for comparison; consider an introsort fallback (switch to heap sort at depth 2 log n) to remove the adversarial case entirely.
- Model road capacity/overtaking so racers interact; add a second objective to the knapsack (risk).
- Bidirectional or landmark (ALT) heuristics for large generated tracks; incremental re-planning after local cost changes.
- A Windows executable build in CI and optional sound effects from CC0 sources.
- A Pareto-front view for the multi-objective planner instead of weighted scalarisation.


# 10. Conclusion and references/acknowledgements

The project delivers a playable, deterministic racing game whose twelve mandatory algorithms are written by hand, used in gameplay and visualised by the Lab from the same code. 159 test functions (1276 cases, 97% coverage of core/) protect the behaviour, five experiments measure it, and every number in this report is regenerated from the raw CSVs. The measurements confirmed the theory where it makes a prediction (linear BFS/DFS work, equal optimal costs for A* and Dijkstra, DP states = m(B+1), O(log n) heap operations, memory cost of lazy deletion) and exposed two things the group had not predicted - the quadratic observer bug and the weak behaviour of a median-of-three quick sort on large sorted input (fixed with a ninther) - both reported and repaired.


## 10.1 References

- T. H. Cormen, C. E. Leiserson, R. L. Rivest, C. Stein: Introduction to Algorithms, 4th ed., MIT Press, 2022 (BFS/DFS, shortest paths, MST and union-find, dynamic programming, greedy algorithms, heaps, sorting).
- P. E. Hart, N. J. Nilsson, B. Raphael: A formal basis for the heuristic determination of minimum cost paths, IEEE Trans. SSC 4(2), 1968 (A*).
- Course brief 'Smart Racing Championship', Design and Analysis of Algorithms, 2026.


## 10.2 Libraries and assets (acknowledgements)

**Table 48: Third-party libraries (none implements any of the twelve algorithms).**

| Library | Use | License |
|---|---|---|
| pygame-ce | window, drawing, input | LGPL 2.1 |
| matplotlib | experiment charts, diagrams | PSF-based |
| numpy | log-log slope fits | BSD-3 |
| reportlab | this PDF | BSD |
| pypdf | PDF verification | BSD-3 |
| pytest, pytest-cov | tests, coverage | MIT |
| PyInstaller | optional executable | GPL-2 + bootloader exception |

No images, audio or fonts were downloaded; all game graphics are drawn procedurally and the only font is pygame's built-in default (GNU FreeFont, GPL with font exception). Details: ASSETS_AND_ACKNOWLEDGEMENTS.md.
