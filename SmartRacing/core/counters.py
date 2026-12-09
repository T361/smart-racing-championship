"""Operation counters shared by every algorithm (Section 11)."""
from dataclasses import dataclass, fields


@dataclass
class Counters:
    """Operation counters shared by all algorithms (visited, examined edges, heap ops, comparisons, dp states, ...)."""
    visited: int = 0
    examined_edges: int = 0
    expanded: int = 0
    relaxed: int = 0
    heap_push: int = 0
    heap_pop: int = 0
    comparisons: int = 0
    swaps: int = 0
    dp_states: int = 0
    nodes_explored: int = 0
    wall_time_ns: int = 0

    def reset(self):
        """Set every counter back to 0."""
        for f in fields(self):
            setattr(self, f.name, 0)

    def as_dict(self):
        """Counters as a plain dict (for CSV rows / UI panels)."""
        return {f.name: getattr(self, f.name) for f in fields(self)}
