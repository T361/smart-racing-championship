"""Act 4b: event priority queue (hand-written heap), lazy cancellation, overlapping effects."""
from dataclasses import dataclass
from . import rules
from .heap import BinaryHeap
from .counters import Counters

# type -> priority (exact, Section 4.5)
PRIORITY = {"block": 1, "block_expire": 1, "clear_block": 1, "shortcut_close": 2, "shortcut_open": 2,
            "oil": 3, "oil_expire": 3, "speed": 4, "speed_expire": 4,
            "station_off": 5, "station_on": 5, "nitro_spawn": 6, "nitro_expire": 6}


@dataclass
class Event:
    """One scheduled race event; heap key = (trigger_time, priority, seq)."""
    id: int
    type: str
    trigger_time: float
    priority: int
    seq: int
    target: int                  # edge id or vertex id depending on type
    duration: float = None
    magnitude: float = None
    cancelled: bool = False
    ref: int = None              # effect id for expiry events

    def key(self):
        """Heap key (triggerTime, priority, insertionSequence): lower fires first, sequence breaks every tie."""
        return (self.trigger_time, self.priority, self.seq)


class EventQueue:
    """Min-heap keyed by (triggerTime, priority, insertionSequence).  Cancellation is LAZY:
    the event is only flagged; it stays in the heap (memory) until it reaches the top (simple,
    O(1) cancel, but cancelled entries occupy space until popped)."""

    def __init__(self, graph, counters=None):
        self.g = graph
        self.c = counters or Counters()
        self.heap = BinaryHeap(counters=self.c)
        self._seq = 0
        self._id = 0
        self.by_id = {}
        self.log = []            # (time, message)
        self.rejected = []
        self.max_heap_size = 0
        self.nitro_expiry = {}   # vertex id -> expiry event id (for "until collected")

    def __len__(self):
        return len(self.heap)

    def live_count(self):
        """Number of NOT-cancelled events still in the heap. O(n)."""
        return sum(1 for _, e in self.heap.items() if not e.cancelled)

    def schedule(self, type, trigger_time, target, duration=None, magnitude=None, ref=None):
        """Validate then push.  Returns the Event or None if rejected (logged, never raises)."""
        if type not in PRIORITY:
            self.rejected.append((trigger_time, type, target, "unknown event type")); return None
        why = self._validate_static(type, target)
        if why:
            self.rejected.append((trigger_time, type, target, why)); return None
        self._id += 1
        self._seq += 1
        ev = Event(self._id, type, round(trigger_time, rules.T_ROUND), PRIORITY[type], self._seq,
                   target, duration, magnitude, False, ref)
        self.by_id[ev.id] = ev
        self.heap.push(ev.key(), ev)
        self.max_heap_size = max(self.max_heap_size, len(self.heap))
        return ev

    def _validate_static(self, type, target):
        g = self.g
        if type in ("block", "clear_block", "shortcut_close", "shortcut_open", "oil", "speed"):
            if target not in g.edges:
                return "edge does not exist"
            if type in ("shortcut_close", "shortcut_open") and not g.edges[target].is_shortcut:
                return "edge is not a shortcut"
        elif type in ("station_off", "station_on"):
            if target not in g.vertices or g.vertices[target].type != "FuelStation":
                return "not a fuel station"
        elif type == "nitro_spawn":
            if target not in g.vertices or g.vertices[target].type != "NitroPickup":
                return "not a nitro pickup"
        return None

    def cancel(self, event_id):
        """Lazy cancellation: only flag the event (O(1)); it is discarded when it reaches the heap top."""
        ev = self.by_id.get(event_id)
        if ev is None or ev.cancelled:
            return False
        ev.cancelled = True
        return True

    def _drop_cancelled(self):
        while len(self.heap) and self.heap.peek()[1].cancelled:
            self.heap.pop()

    def peek_time(self):
        """Trigger time of the next live event (drops cancelled tops) or None. Amortised O(log n)."""
        self._drop_cancelled()
        return self.heap.peek()[1].trigger_time if len(self.heap) else None

    def upcoming(self, n=5):
        """Next n live events (for the HUD timeline).  O(n log n) on a copy of the heap."""
        live = [e for _, e in self.heap.items() if not e.cancelled]
        out = []
        while live and len(out) < n:          # repeated min-selection (n is tiny)
            m = live[0]
            for e in live:
                if e.key() < m.key():
                    m = e
            out.append(m)
            live.remove(m)
        return out

    def pop_due(self, t):
        """Pop every live event with trigger_time <= t, in heap order."""
        out = []
        while True:
            self._drop_cancelled()
            if not len(self.heap) or self.heap.peek()[1].trigger_time > t:
                return out
            out.append(self.heap.pop()[1])

    # ------------------------------------------------------------------ applying events
    def apply(self, ev, now):
        """Apply one event to the graph; returns a human string, or None if rejected as invalid
        in the CURRENT state.  Expiry events are scheduled deterministically here."""
        g, t = self.g, ev.type
        msg = None
        if t == "block":
            exp = now + ev.duration if ev.duration else None
            xid = g.add_effect(ev.target, "block", 1.0, exp)        # overlapping blockages are independent
            if ev.duration:
                self.schedule("block_expire", exp, ev.target, ref=xid)
            msg = f"Road {ev.target} blocked"
        elif t == "block_expire":
            if not g.remove_effect(ev.ref):
                return self._rej(ev, now, "effect already gone")
            msg = f"Road {ev.target} reopened" + (" (still blocked by another effect)" if g.edges[ev.target].eff_blocked else "")
        elif t == "clear_block":
            xs = [x for x in g.effects_on(ev.target, "block") if x.expires_at is None]   # clears "until cleared" blockages only
            if not xs:
                return self._rej(ev, now, "nothing to clear")
            for x in xs:
                g.remove_effect(x.id)
            msg = f"Road {ev.target} cleared"
        elif t == "shortcut_close":
            if g.effects_on(ev.target, "shortcut_close"):
                return self._rej(ev, now, "shortcut already closed")
            g.add_effect(ev.target, "shortcut_close", 1.0, None)
            msg = f"Shortcut {ev.target} closed"
        elif t == "shortcut_open":
            xs = g.effects_on(ev.target, "shortcut_close")
            if not xs:
                return self._rej(ev, now, "shortcut already open")
            for x in xs:
                g.remove_effect(x.id)
            msg = f"Shortcut {ev.target} open"
        elif t in ("oil", "speed"):
            dur = ev.duration or (rules.OIL_DURATION if t == "oil" else rules.SPEED_DURATION)
            mag = ev.magnitude if ev.magnitude is not None else (rules.OIL_LEVELS if t == "oil" else rules.SPEED_CAP_DEFAULT)
            xid = g.add_effect(ev.target, t, mag, now + dur)
            self.schedule(t + "_expire", now + dur, ev.target, ref=xid)
            msg = ("Oil spill on road %d" if t == "oil" else "Speed restriction on road %d") % ev.target
        elif t in ("oil_expire", "speed_expire"):
            if not g.remove_effect(ev.ref):
                return self._rej(ev, now, "effect already gone")
            msg = "Oil cleared on road %d" % ev.target if t == "oil_expire" else "Speed limit lifted on road %d" % ev.target
        elif t == "station_off":
            if not g.vertices[ev.target].active:
                return self._rej(ev, now, "station already off")
            g.set_vertex_active(ev.target, False)
            self.schedule("station_on", now + (ev.duration or rules.STATION_DURATION), ev.target)
            msg = f"Fuel station {ev.target} closed"
        elif t == "station_on":
            if g.vertices[ev.target].active:
                return self._rej(ev, now, "station already on")
            g.set_vertex_active(ev.target, True)
            msg = f"Fuel station {ev.target} reopened"
        elif t == "nitro_spawn":
            if g.vertices[ev.target].active:
                return self._rej(ev, now, "pickup already active")
            g.set_vertex_active(ev.target, True)
            x = self.schedule("nitro_expire", now + (ev.duration or rules.NITRO_BONUS_DURATION), ev.target)
            self.nitro_expiry[ev.target] = x.id
            msg = f"Nitro booster at {ev.target}"
        elif t == "nitro_expire":
            if not g.vertices[ev.target].active:
                return self._rej(ev, now, "booster already collected")
            g.set_vertex_active(ev.target, False)
            self.nitro_expiry.pop(ev.target, None)
            msg = f"Nitro booster at {ev.target} expired"
        self.log.append((now, msg))
        return msg

    def collect_nitro_bonus(self, vertex):
        """A racer collected an event-spawned booster: deactivate it and LAZILY cancel its expiry."""
        xid = self.nitro_expiry.pop(vertex, None)
        if xid is not None:
            self.cancel(xid)
            self.g.set_vertex_active(vertex, False)
            return True
        return False

    def _rej(self, ev, now, why):
        self.rejected.append((now, ev.type, ev.target, why))
        self.log.append((now, f"rejected {ev.type} on {ev.target}: {why}"))
        return None

    def load_script(self, script):
        """script = list of dicts {time,type,target,duration?,magnitude?}; invalid ones are rejected."""
        n = 0
        for d in script:
            if self.schedule(d["type"], d["time"], d["target"], d.get("duration"), d.get("magnitude")):
                n += 1
        return n
