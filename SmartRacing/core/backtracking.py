"""Act 4c: generic constraint backtracking with forward checking (counts nodes).

solve(domains, ok, forward=None, prune=True): assign variables 0..n-1 in order.
  ok(assign, i, value)  -> bool   consistency of value for variable i with assign[:i]  (PRUNING test)
  forward(assign, i)    -> bool   False if some FUTURE variable has lost every feasible value
With prune=False the SAME constraints are only checked when the assignment is complete
(generate-and-test), which shows the exponential worst case O(prod |D_i|) vs. the pruned search.
"""
from .counters import Counters


def solve(domains, ok, forward=None, prune=True, counters=None, node_limit=5_000_000, first_only=True, observer=None):
    """Backtracking CSP solver: assign variables in order, prune with ok(), forward-check; returns (solutions, counters). Worst case O(prod |D_i|)."""
    c = counters or Counters()
    n = len(domains)
    assign = [None] * n
    sols = []

    def rec(i):
        if c.nodes_explored > node_limit:
            return True
        if i == n:
            if not prune and not all(ok(assign[:j], j, assign[j]) for j in range(n)):
                return False
            sols.append(list(assign))
            return first_only
        for val in domains[i]:
            c.nodes_explored += 1
            if prune and not ok(assign[:i], i, val):
                if observer:
                    observer({"algo": "Backtracking", "kind": "prune", "i": i, "value": val, "assign": assign[:i]})
                continue                                   # prune this branch: constraint already violated
            assign[i] = val
            if observer:
                observer({"algo": "Backtracking", "kind": "assign", "i": i, "value": val, "assign": assign[:i + 1]})
            if prune and forward is not None and not forward(assign[:i + 1], i):
                assign[i] = None
                continue                                   # forward checking: a later variable is dead
            if rec(i + 1):
                return True
            assign[i] = None
        return False

    rec(0)
    return sols, c
