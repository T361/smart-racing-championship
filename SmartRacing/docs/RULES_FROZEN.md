# RULES_FROZEN - every tunable parameter (frozen before the report experiments/tests were run)

Frozen on: 2026-11-13. Freeze commit: see `docs/FROZEN_COMMIT.txt` (the commit that introduced this file).
`core/rules.py` is the single source of truth; a test (`tests/test_rules_frozen.py`) re-reads this table and
compares it to the constants, so the document and the code cannot drift apart.

## Fuel, nitro, laps (Section 4.3)
| Parameter | Value | Where |
|---|---|---|
| Maximum fuel | 100 units, full tank at start | `MAX_FUEL` |
| Fuel per edge | `fuelCost x (1 + 0.1 x (difficulty - 1))` (base difficulty; oil does not change fuel) | `Graph.fuel_use` |
| Fuel purchase | up to 40 units per stop, limited by free tank space, fixed 3 s stop for any positive purchase, only at an ACTIVE station | `REFUEL_MAX`, `STOP_TIME` |
| Nitro capacity / initial | 3 charges / 1 charge at the start | `MAX_NITRO`, `INITIAL_NITRO` |
| Nitro effect | 1.5x speed for 4 s, one charge per activation, 2x fuel on the boosted PORTION of an edge | `NITRO_MULT`, `NITRO_DURATION`, `NITRO_FUEL_MULT` |
| Nitro pickups | one charge per pickup per racer per lap while the pickup is active and the tank has room (pickup stays if full); an event-spawned booster is consumed by the first racer who collects it | engine `_arrive` |
| Laps | 2 (configurable 2 or 3) | `LAPS` |
| Lap rule | all mandatory checkpoints visited IN ORDER, then the Finish vertex is reached; a later checkpoint merely traversed does not count | engine `_arrive` |
| Start / finish | distinct vertices: the Start vertex is a pit-lane vertex joined to the Finish line; the lap boundary is the Finish vertex | `docs/DECISIONS.md` D-04 |
| Time limit | 900 s (settings: 300/600/900/1800) | `TIME_LIMIT` |

## Cost model (Section 3.3 / 4)
`cost(e) = w_d D' + w_t T' + w_f F' + w_r R' + w_o O'`, all weights >= 0.
- D' = distance / max edge distance of the circuit; T' = effective time / max base time; F' = fuel use / max fuel use. (reference values `Norm.from_graph`, guard 0 -> 1)
- Effective time `T = baseTime / speedMultiplier`, speedMultiplier = `min(speed cap, 1 / (1 + 0.25 x oil levels))`.
- R' = `(difficulty-1)/4 + 0.25 x oil levels` ; O' = `min(1, 0.6 [oil active] + 0.4 [speed cap < 1])`.
| Preset | w_d | w_t | w_f | w_r | w_o | Rationale |
|---|---|---|---|---|---|---|
| Balanced | 0.25 | 0.25 | 0.20 | 0.15 | 0.15 | moderate everywhere |
| Speed | 0.15 | 0.55 | 0.05 | 0.10 | 0.15 | time dominates, fuel nearly free |
| Economy | 0.10 | 0.15 | 0.55 | 0.10 | 0.10 | fuel dominates |
| Safety | 0.10 | 0.10 | 0.10 | 0.35 | 0.35 | difficulty and obstacles dominate |
Circuit 1 (pair v7 -> v9) is hand-designed so that Speed, Economy and Safety choose three different routes (test `test_presets_select_different_routes_hard_requirement`).

## Events (Section 4.5, priorities exact)
| Event | Priority | Duration | Magnitude |
|---|---|---|---|
| Road blockage | 1 | until cleared (`clear_block`) or optional duration | - |
| Shortcut open/close | 2 | until reversed | - |
| Oil spill | 3 | 20 s | +2 difficulty levels (speed x 1/1.5) |
| Speed restriction | 4 | 15 s | cap 0.5 |
| Fuel station availability | 5 | 30 s off, then back on | - |
| Nitro booster | 6 | until collected or 25 s | - |
Heap key `(triggerTime, priority, insertionSequence)`; all events with the same trigger time are applied in heap order before any re-routing; overlapping effects are stored independently; effective state = MAX oil, MIN speed cap, blocked if ANY block/shortcut-close effect; expiring one effect recomputes from the rest.

## Scoring and ranking (Section 4.6)
Points 25-18-15-12-10-8-6-4-2-1. Bonus: +1 for the single fastest lap among FINISHERS, only if that racer finishes in the top 10. DNF and time-limit-unfinished racers receive **0 points** everywhere (UI, tests, report). Championship comparator: higher points, higher wins, lower sum of finishing positions, lower best fastest lap, lower racer id. Race order: finish time then lower id; unfinished: laps, checkpoints, elapsed time, id; DNF last.

## Recovery policy (identical for every racer)
If no valid route to the next required checkpoint exists the racer WAITS at its vertex and re-checks every time the graph version changes (an event fired). Waiting time counts toward total time. If no live event remains in the queue (no future reopening) the racer is DNF ("permanently disconnected"). Fuel: if the next road costs more fuel than the tank holds and no reachable active station exists the racer is DNF ("out of fuel"). The screen always shows a banner / message; nothing freezes silently. Cars already on a road when it closes finish that road.

## Opponents (fixed rules, no learning)
1. **Main Mike** - fixed `main_route` and a fixed `detours` table stored in the track JSON; no usable detour -> wait.
2. **Shortcut Sue** - `shortcut_route` while the designated shortcut edge is open; when it closes she re-locates on the main route.
3. **Direct Dan** - checkpoint-ordered Dijkstra with distance-only cost, recomputed on every graph change.
Refuelling (all bots and the autopilot): below 25% fuel go to the first eligible station on the own route (opponents 1-2) or the nearest reachable station by distance (opponent 3, autopilot); at a station buy to full when below 25%, otherwise just enough (x1.5 + 3 margin) to reach the next station on the route. Nitro (all bots): use a charge when the next road has base time >= 6 s, difficulty <= 2 and fuel >= 30.

## Resource planner (Act 3)
- Item cost = `round(10 x (1.0 x extra detour seconds + 0.5 x extra detour fuel))` (tenths of a "detour penalty"); item benefit = tenths of seconds saved by one nitro charge on the best later road minus a small nitro-fuel penalty. Budget default 150 (= 15.0 penalty units).
- DP scale: fuel unit 1 (integers) by default; scale 10 (tenths: C = 1000, max buy = 400) is supported and timed in Experiment 3.
- Capacity (<= 3 charges) is enforced by the 2-constraint knapsack; every plan is replayed by `validate_plan()` in the real engine.

## Other
Fixed internal UI tick 0.05 s (the engine is event-driven; tick and event modes are bit-identical, tested). All durations rounded to milliseconds (no float drift). Simulation watchdog 3,000,000 steps. Track generation: at most 50 retries with seed progression `seed*1000 + attempt`.
