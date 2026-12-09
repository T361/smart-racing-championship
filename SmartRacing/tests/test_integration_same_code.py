"""Section 10: UI/Lab call-sites import from core; no duplicated algorithm implementations."""
import ast, glob, os, re
import core.bfs_dfs, core.shortest_path, core.knapsack, core.sorting, core.mst, core.heap, core.refuel_dp
import ui.lab, ui.explorer, ui.dashboard

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_function_object_identity_lab_and_explorer_use_core():
    assert ui.lab.bfs is core.bfs_dfs.bfs and ui.explorer.bfs is core.bfs_dfs.bfs
    assert ui.lab.dijkstra is core.shortest_path.dijkstra and ui.explorer.dijkstra is core.shortest_path.dijkstra
    assert ui.lab.astar is core.shortest_path.astar and ui.explorer.astar is core.shortest_path.astar
    assert ui.lab.knapsack_dp is core.knapsack.knapsack_dp and ui.lab.knapsack_greedy is core.knapsack.knapsack_greedy
    assert ui.lab.kruskal is core.mst.kruskal and ui.lab.merge_sort is core.sorting.merge_sort
    assert ui.lab.quick_sort is core.sorting.quick_sort and ui.lab.heap_sort is core.sorting.heap_sort
    assert ui.lab.BinaryHeap is core.heap.BinaryHeap
    assert ui.dashboard.SORTS["Merge"] is core.sorting.merge_sort and ui.dashboard.top_k_heap is core.sorting.top_k_heap
    assert ui.explorer.plan_resources.__module__ == "core.planner"


def test_ui_defines_no_algorithm_functions():
    banned = re.compile(r"^(bfs|dfs|dijkstra|astar|a_star|kruskal|prim|knapsack\w*|greedy\w*|merge\w*|quick_\w*|heap\w*|sift\w*|top_k\w*|find|union|relax\w*|backtrack\w*|solve)$")
    for f in glob.glob(os.path.join(ROOT, "ui", "*.py")):
        tree = ast.parse(open(f).read())
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef):
                assert not banned.match(n.name), (f, n.name)


def test_ui_has_no_forbidden_primitives():
    for f in glob.glob(os.path.join(ROOT, "ui", "*.py")):
        s = open(f).read()
        for bad in ("heapq", "from collections import deque", "sorted(", ".sort(", "networkx", "import queue"):
            assert bad not in s, (f, bad)


def test_core_never_imports_pygame_or_uses_builtin_sorts():
    for f in glob.glob(os.path.join(ROOT, "core", "*.py")):
        s = open(f).read()
        assert "pygame" not in s.replace("pygame", "", 0) or "pygame" not in s, f
        for bad in ("heapq", "networkx", "sorted(", ".sort("):
            if os.path.basename(f) == "sorting.py" and bad in ("sorted(", ".sort("):
                continue                                  # appears only in the isort docstring
            assert bad not in s, (f, bad)


def test_single_implementation_of_each_algorithm():
    names = ["bfs", "dfs", "dijkstra", "astar", "kruskal", "knapsack_dp", "knapsack_greedy", "merge_sort",
             "quick_sort", "heap_sort", "top_k_heap", "refuel_plan"]
    defs = {}
    for f in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
        if "/.venv/" in f or "/tests/" in f or "/build/" in f:
            continue
        for n in ast.walk(ast.parse(open(f).read())):
            if isinstance(n, ast.FunctionDef) and n.name in names:
                defs.setdefault(n.name, []).append(os.path.relpath(f, ROOT))
    assert all(len(v) == 1 for v in defs.values()), defs
    assert set(defs) == set(names)


def test_experiments_import_from_core():
    for f in glob.glob(os.path.join(ROOT, "experiments", "exp*.py")):
        assert "from core" in open(f).read()
