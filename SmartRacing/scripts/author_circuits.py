"""Authoring script for the 3 hand-designed circuits (run once; JSON in data/tracks is the artifact).
Coordinates, difficulty, shortcuts, services and one-way streets are written by hand below."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.graph import Graph
from core.costs import CostModel, Norm
from core.shortest_path import dijkstra

SPEED = {1: 70, 2: 60, 3: 50, 4: 42, 5: 35}
FUELK = 0.035
LAP_FUEL = 88.0
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "tracks")


class B:
    def __init__(self, fuelk=FUELK):
        self.g = Graph(); self.n = 0; self.fuelk = fuelk
    def v(self, id, x, y, t="Intersection", cp=None):
        self.g.add_vertex(id, round(x, 1), round(y, 1), t, cp)
    def e(self, u, v, diff=2, fac=1.1, short=False, directed=False, time=None, fuel=None, dist=None):
        eu = self.g.euclid(u, v)
        d = round(dist if dist is not None else eu * fac, 1)
        tm = time if time is not None else round(d / SPEED[diff], 2)
        fu = fuel if fuel is not None else round(d * self.fuelk, 2)
        self.n += 1
        self.g.add_edge(self.n, u, v, d, tm, fu, diff, "Open", short, directed)
        return self.n
    def eid(self, u, v):
        for e in self.g.edges.values():
            if {e.src, e.dst} == {u, v}:
                return e.id


def ring(cx, cy, rx, ry, i, n, off=90.0, scale=1.0):
    th = math.radians(off + i * 360.0 / n)
    return cx + rx * scale * math.cos(th), cy + ry * scale * math.sin(th)


def finish(b, name, main_route, sc_route, sc_edge, preset_demo, events, extra=None):
    g = b.g
    lap = sum(g.fuel_use(g.edge_between(u, v)) for u, v in zip(main_route, main_route[1:]))
    k = LAP_FUEL / lap                                    # calibrate: one lap needs ~LAP_FUEL units
    for e in g.edges.values():
        e.fuel_cost = round(e.fuel_cost * k, 3)
    norm = Norm.from_graph(g)
    dm = CostModel(g, (1, 0, 0, 0, 0), norm)
    detours = {}
    for u, v in zip(main_route, main_route[1:]):
        e = g.edge_between(u, v)
        if e is None:
            raise SystemExit(f"main route edge {u}->{v} missing in {name}")
        g.block_edge(e.id)
        for e2 in g.edges.values():          # block parallel edge too
            pass
        p = dijkstra(g, u, v, dm)
        g.unblock_edge(e.id)
        if p.found and len(p.vertices) > 2:
            detours[f"{u}-{v}"] = p.vertices
    meta = {"laps": 2, "time_limit": 900, "main_route": main_route, "shortcut_route": sc_route,
            "bot_shortcut_edge": sc_edge, "detours": detours, "preset_demo": preset_demo}
    if extra:
        meta.update(extra)
    d = {"name": name, "graph": g.to_dict(), **meta}
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(d, f, indent=1)
    with open(os.path.join(OUT, "events_" + name.split("_")[1] + ".json"), "w") as f:   # scripted event list
        json.dump(events, f, indent=1)
    print(name, len(g.vertices), "vertices", len(g.edges), "edges", len(detours), "detours")


# ---------------------------------------------------------------- circuit 1: compact loop + cross-link
def circuit1():
    b = B()
    R, cx, cy, rx, ry = 20, 640, 355, 520, 255
    bump = {2: 1.28, 6: 1.28, 12: 1.28}
    types = {0: "Finish", 4: "FuelStation", 10: "FuelStation", 14: "FuelStation", 18: "FuelStation",
             6: "NitroPickup", 12: "NitroPickup", 16: "NitroPickup"}
    for i in range(R):
        x, y = ring(cx, cy, rx, ry, i, R, scale=bump.get(i, 1.0))
        cp = (i + 1) // 2 if i % 2 == 1 else None
        t = "Checkpoint" if cp else types.get(i, "Intersection")
        b.v(i, x, y, t, cp)
    b.v(20, 760, 668, "Start")
    b.v(21, 640, 355)                                     # H hub
    b.v(22, 420, 355, "NitroPickup")                      # C1
    b.v(23, 860, 355)                                     # C2
    b.v(24, 150, 560, "DeadEnd")                          # dead-end stub off ring 5
    b.v(25, 1135, 300, "DeadEnd")                         # dead-end stub off ring 15
    b.v(26, 330, 85, "Intersection")                      # safe outer (preset demo)
    b.v(27, 406, 193, "Intersection")                     # economy inner
    diffs = [2, 3, 2, 4, 2, 3, 1, 5, 3, 2, 3, 4, 2, 3, 2, 1, 2, 3, 2, 2]
    sc = {(1, 3), (5, 7), (11, 13)}
    for i in range(R):
        j = (i + 1) % R
        b.e(i, j, diffs[i], 1.12)
    ids_sc = {}
    for (u, v) in sc:                                      # shortcuts: fast, hard, thirsty
        ids_sc[(u, v)] = b.e(u, v, 5, 1.0, True, time=round(b.g.euclid(u, v) / 62, 2),
                             fuel=round(b.g.euclid(u, v) * FUELK * 1.9, 2))
    b.e(20, 0, 1, 1.0); b.e(20, 19, 2, 1.1)                # pit lane: two ways onto the line
    # central cross-link: ring5 - C1 - H - C2 - ring15 (and spokes to 4/16 for alternatives)
    b.e(5, 22, 2, 1.05); b.e(22, 21, 1, 1.0); b.e(21, 23, 1, 1.0); b.e(23, 15, 2, 1.05)
    b.e(21, 0, 3, 1.1)                                     # south spoke to the line
    b.e(5, 24, 3, 1.2); b.e(15, 25, 3, 1.2)                # dead-end stubs
    # preset-demo zone between ring7 (cp4) and ring9 (cp5): fast / economy / safe / normal(ring8)
    b.e(7, 9, 5, 1.0, True, time=3.9, fuel=15.5)                       # FAST, thirsty, hard
    b.e(7, 27, 3, 1.0, time=5.5, fuel=1.0); b.e(27, 9, 3, 1.0, time=5.5, fuel=1.0)   # ECONOMY
    b.e(7, 26, 1, 1.0, time=4.6, fuel=4.5); b.e(26, 9, 1, 1.0, time=4.6, fuel=4.5)    # SAFE (smooth)
    main = list(range(0, 20)) + [0]
    sc_route = [0, 1, 3] + list(range(4, 20)) + [0]
    events = [
        {"time": 14, "type": "oil", "target": b.eid(2, 3)},
        {"time": 22, "type": "shortcut_close", "target": ids_sc[(1, 3)]},
        {"time": 30, "type": "block", "target": b.eid(8, 9), "duration": 18},
        {"time": 38, "type": "speed", "target": b.eid(10, 11)},
        {"time": 44, "type": "station_off", "target": 10, "duration": 30},
        {"time": 52, "type": "nitro_spawn", "target": 22},
        {"time": 60, "type": "shortcut_open", "target": ids_sc[(1, 3)]},
        {"time": 75, "type": "oil", "target": b.eid(14, 15)},
        {"time": 82, "type": "block", "target": b.eid(16, 17), "duration": 15},
        {"time": 90, "type": "oil", "target": b.eid(14, 15), "duration": 12},
    ]
    finish(b, "circuit_1", main, sc_route, ids_sc[(1, 3)], {"from": 7, "to": 9, "note": "fast / economy / safe / ring"}, events,
           {"title": "Circuit 1: Compact Loop", "topology": "compact loop with central cross-link"})
    return b


# ---------------------------------------------------------------- circuit 2: figure eight with bridge
def circuit2():
    b = B()
    cl, cr, cy, rx, ry = 370, 910, 355, 220, 225
    for i in range(12):                                   # left ring ids 0..11, right ring 12..23
        for base, cx in ((0, cl), (12, cr)):
            bumpv = 1.3 if (base == 0 and i in (6, 10)) or (base == 12 and i in (1,)) else 1.0
            x, y = ring(cx, cy, rx, ry, i, 12, off=0.0, scale=bumpv)
            cp = None; t = "Intersection"
            if base == 0 and i in (5, 7, 9, 11, 1):
                cp = {5: 1, 7: 2, 9: 3, 11: 4, 1: 10}[i]; t = "Checkpoint"
            if base == 12 and i in (8, 10, 0, 2, 4):
                cp = {8: 5, 10: 6, 0: 7, 2: 8, 4: 9}[i]; t = "Checkpoint"
            if cp is None:
                if (base, i) in ((0, 3),): t = "Finish"
                elif (base, i) in ((0, 2), (0, 8), (12, 7), (12, 11), (12, 3)): t = "FuelStation"
                elif (base, i) in ((0, 6), (0, 10), (12, 1), (12, 5), (12, 9)): t = "NitroPickup"
            b.v(base + i, x, y, t, cp)
    b.v(24, 300, 668, "Start")
    b.v(25, cl, cy, "Intersection")                       # left lobe centre
    b.v(26, cr, cy, "Intersection")                       # right lobe centre
    b.v(27, 120, 470, "DeadEnd")                          # dead-end stub off L? (left-bottom)
    diffs = [2, 3, 1, 4, 2, 5, 3, 2, 3, 4, 2, 1]
    sc = [(5, 7), (9, 11), (12, 14)]
    ids_sc = {}
    for base in (0, 12):
        for i in range(12):
            u, v = base + i, base + (i + 1) % 12
            b.e(u, v, diffs[(i + (3 if base else 0)) % 12], 1.12)
    for (u, v) in sc:
        ids_sc[(u, v)] = b.e(u, v, 5, 1.0, True, time=round(b.g.euclid(u, v) / 62, 2),
                             fuel=round(b.g.euclid(u, v) * FUELK * 1.9, 2))
    bridge = b.e(0, 18, 2, 1.0, time=2.4, fuel=1.2)       # the critical bridge edge (L0 - R6)
    b.e(24, 3, 1, 1.0); b.e(24, 4, 2, 1.1)
    b.e(25, 3, 2, 1.05); b.e(25, 9, 2, 1.05)              # left lobe cross chord (F <-> top)
    b.e(26, 15, 2, 1.05); b.e(26, 21, 2, 1.05)            # right lobe cross chord
    b.e(25, 27, 3, 1.3, dist=380)                         # long stub to the dead end
    # route: F(3) -> L4..L11 -> L0 -> bridge -> R6.. R11 R0..R5 R6 -> bridge -> L0 L1 L2 L3
    main = [3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 18] + [19, 20, 21, 22, 23, 12, 13, 14, 15, 16, 17, 18] + [0, 1, 2, 3]
    sc_route = [3, 4, 5, 7, 8, 9, 10, 11, 0, 18] + [19, 20, 21, 22, 23, 12, 14, 15, 16, 17, 18] + [0, 1, 2, 3]
    # NOTE (12,14) shortcut needs 12->14: check below
    events = [
        {"time": 12, "type": "oil", "target": b.eid(4, 5)},
        {"time": 25, "type": "shortcut_close", "target": ids_sc[(5, 7)]},
        {"time": 33, "type": "speed", "target": b.eid(8, 9)},
        {"time": 40, "type": "station_off", "target": 8, "duration": 30},
        {"time": 55, "type": "block", "target": b.eid(21, 22), "duration": 16},
        {"time": 62, "type": "shortcut_open", "target": ids_sc[(5, 7)]},
        {"time": 70, "type": "nitro_spawn", "target": 10},
        {"time": 85, "type": "oil", "target": b.eid(15, 16)},
        {"time": 95, "type": "block", "target": bridge, "duration": 10},
        {"time": 110, "type": "oil", "target": b.eid(1, 2)},
    ]
    finish(b, "circuit_2", main, sc_route, ids_sc[(5, 7)], {"from": 3, "to": 9},
           events, {"title": "Circuit 2: Figure-Eight", "topology": "two loops joined by a critical bridge edge",
                    "bridge_edge": bridge})
    return b


# ---------------------------------------------------------------- circuit 3: one-way city + highway
def circuit3():
    b = B(fuelk=0.027)
    C, Rw = 7, 6
    X0, DX, Y0, DY = 140, 166.7, 100, 104
    vid = lambda r, c: r * C + c
    cps = {(5, 6): 1, (3, 6): 2, (2, 4): 3, (2, 2): 4, (1, 4): 5, (0, 4): 6, (0, 1): 7, (2, 0): 8, (4, 0): 9, (5, 1): 10}
    stations = {(5, 5), (2, 5), (1, 3), (0, 2), (3, 0)}
    nitros = {(4, 6), (2, 3), (0, 3), (1, 0), (5, 2)}
    for r in range(Rw):
        for c in range(C):
            t = "Intersection"
            cp = cps.get((r, c))
            if cp: t = "Checkpoint"
            elif (r, c) == (5, 3): t = "Finish"
            elif (r, c) in stations: t = "FuelStation"
            elif (r, c) in nitros: t = "NitroPickup"
            b.v(vid(r, c), X0 + c * DX, Y0 + r * DY, t, cp)
    b.v(42, 60, 690, "Start")
    b.v(43, X0 + 5 * DX + 70, Y0 + 2 * DY + 75, "DeadEnd")
    b.v(44, X0 + 1 * DX - 70, Y0 + 3 * DY + 60, "DeadEnd")
    diff_cycle = [2, 1, 3, 2, 4, 1, 5, 2, 3]
    k = 0
    def dd():
        nonlocal k
        k += 1
        return diff_cycle[k % len(diff_cycle)]
    for r in range(Rw):                                    # horizontal streets
        for c in range(C - 1):
            u, v = vid(r, c), vid(r, c + 1)
            if r in (0, 5): b.e(u, v, dd(), 1.02)                       # perimeter two-way
            elif r in (1, 3): b.e(u, v, dd(), 1.02, directed=True)      # eastbound
            else: b.e(v, u, dd(), 1.02, directed=True)                  # westbound
    for c in range(C):                                     # vertical streets
        for r in range(Rw - 1):
            u, v = vid(r, c), vid(r + 1, c)
            if c in (0, 6): b.e(u, v, dd(), 1.02)                       # perimeter two-way
            elif c % 2 == 1: b.e(u, v, dd(), 1.02, directed=True)       # southbound
            else: b.e(v, u, dd(), 1.02, directed=True)                  # northbound
    b.e(42, vid(5, 3), 1, 1.0); b.e(42, vid(5, 0), 2, 1.1)
    s1 = b.e(vid(3, 6), vid(2, 5), 5, 1.0, True, True, time=3.2, fuel=3.4)      # one-way diagonal cut
    s2 = b.e(vid(0, 4), vid(0, 2), 5, 1.0, True, False, time=4.4, fuel=4.6)     # tunnel skipping (0,3)
    s3 = b.e(vid(2, 0), vid(4, 0), 5, 1.0, True, False, time=5.2, fuel=5.4)     # tunnel skipping (3,0)
    hw = b.e(vid(0, 3), vid(5, 3), 1, 1.0, False, False, time=7.0, fuel=11.0)   # the long highway
    b.e(vid(2, 5), 43, 3, 1.3); b.e(vid(3, 1), 44, 3, 1.3)
    route_rc = [(5, 3), (5, 4), (5, 5), (5, 6), (4, 6), (3, 6), (2, 6), (2, 5), (2, 4), (2, 3), (2, 2), (1, 2),
                (1, 3), (1, 4), (0, 4), (0, 3), (0, 2), (0, 1), (0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0),
                (5, 1), (5, 2), (5, 3)]
    main = [vid(*x) for x in route_rc]
    sc_route = [vid(*x) for x in [(5, 3), (5, 4), (5, 5), (5, 6), (4, 6), (3, 6), (2, 5), (2, 4), (2, 3), (2, 2), (1, 2),
                (1, 3), (1, 4), (0, 4), (0, 3), (0, 2), (0, 1), (0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0),
                (5, 1), (5, 2), (5, 3)]]
    events = [
        {"time": 10, "type": "oil", "target": b.eid(vid(5, 4), vid(5, 5))},
        {"time": 18, "type": "shortcut_close", "target": s1},
        {"time": 26, "type": "block", "target": b.eid(vid(2, 5), vid(2, 4)), "duration": 15},
        {"time": 33, "type": "speed", "target": b.eid(vid(2, 3), vid(2, 2))},
        {"time": 40, "type": "station_off", "target": vid(1, 3), "duration": 30},
        {"time": 50, "type": "nitro_spawn", "target": vid(1, 0)},
        {"time": 56, "type": "shortcut_open", "target": s1},
        {"time": 66, "type": "block", "target": b.eid(vid(0, 2), vid(0, 1)), "duration": 12},
        {"time": 80, "type": "oil", "target": b.eid(vid(2, 0), vid(1, 0))},
        {"time": 95, "type": "speed", "target": b.eid(vid(5, 0), vid(5, 1))},
    ]
    finish(b, "circuit_3", main, sc_route, s1, {"from": vid(0, 3), "to": vid(5, 3)}, events,
           {"title": "Circuit 3: One-way City", "topology": "grid-like city, one-way streets, long highway",
            "highway_edge": hw})
    return b


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2", "3"]
    if "1" in which: circuit1()
    if "2" in which: circuit2()
    if "3" in which: circuit3()
