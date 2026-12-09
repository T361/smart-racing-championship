"""Act 5a: Merge, Quick (3-way) and Heap sort + top-k, ALL driven by one comparator cmp(a,b)->-1/0/1."""
import time
from .counters import Counters
from .heap import BinaryHeap, sift_down


def merge_sort(items, cmp, counters=None, observer=None):
    """Stable top-down merge sort, O(n log n) all cases, O(n) auxiliary buffer."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    a = list(items)
    n = len(a)
    buf = [None] * n

    def rec(lo, hi):                                  # sorts a[lo:hi]
        if hi - lo < 2:
            return
        mid = (lo + hi) // 2
        rec(lo, mid)
        rec(mid, hi)
        i, j, k = lo, mid, lo
        while i < mid and j < hi:
            c.comparisons += 1
            if observer:
                observer({"algo": "Merge sort", "kind": "compare", "i": i, "j": j, "array": list(a), "lo": lo, "hi": hi})
            if cmp(a[j], a[i]) < 0:                   # strict: equal keeps left first (stable)
                buf[k] = a[j]
                j += 1
            else:
                buf[k] = a[i]
                i += 1
            k += 1
        while i < mid:
            buf[k] = a[i]; i += 1; k += 1
        while j < hi:
            buf[k] = a[j]; j += 1; k += 1
        a[lo:hi] = buf[lo:hi]
        if observer:
            observer({"algo": "Merge sort", "kind": "merged", "array": list(a), "lo": lo, "hi": hi})
    rec(0, n)
    c.wall_time_ns += time.perf_counter_ns() - t0
    return a


def _med3(a, i, j, k, cmp, c):
    """Index of the median of a[i], a[j], a[k] (3 comparisons)."""
    c.comparisons += 3
    if cmp(a[i], a[j]) < 0:
        return j if cmp(a[j], a[k]) < 0 else (k if cmp(a[i], a[k]) < 0 else i)
    return i if cmp(a[i], a[k]) < 0 else (k if cmp(a[j], a[k]) < 0 else j)


def _pivot(a, lo, hi, cmp, c):
    """Deterministic pivot: median-of-3 for small ranges, Tukey's ninther (median of 3 medians-of-3,
    spread over the range) for n >= 40, which defuses sorted / reversed / organ-pipe patterns."""
    n = hi - lo + 1
    mid = lo + n // 2
    if n < 40:
        return a[_med3(a, lo, mid, hi, cmp, c)]
    d = n // 8
    m1 = _med3(a, lo, lo + d, lo + 2 * d, cmp, c)
    m2 = _med3(a, mid - d, mid, mid + d, cmp, c)
    m3 = _med3(a, hi - 2 * d, hi - d, hi, cmp, c)
    return a[_med3(a, m1, m2, m3, cmp, c)]


def quick_sort(items, cmp, counters=None, observer=None):
    """In-place 3-way (Dutch flag) quick sort; pivot = median-of-3 (n<40) or Tukey ninther (deterministic);
    recurse on the SMALLER side, loop on the larger => stack depth O(log n).  Average O(n log n),
    worst O(n^2) (only for adversarial inputs crafted against the ninther), duplicates handled by 3-way split."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    a = list(items)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        while lo < hi:
            piv = _pivot(a, lo, hi, cmp, c)
            lt, i, gt = lo, lo, hi
            while i <= gt:
                c.comparisons += 1
                r = cmp(a[i], piv)
                if observer:
                    observer({"algo": "Quick sort", "kind": "compare", "i": i, "lt": lt, "gt": gt, "array": list(a)})
                if r < 0:
                    a[lt], a[i] = a[i], a[lt]; c.swaps += 1; lt += 1; i += 1
                elif r > 0:
                    a[gt], a[i] = a[i], a[gt]; c.swaps += 1; gt -= 1
                else:
                    i += 1
            # a[lo:lt] < piv, a[lt:gt+1] == piv, a[gt+1:hi+1] > piv
            if lt - lo < hi - gt:
                stack.append((lo, lt - 1)) if lt - 1 > lo else None
                lo = gt + 1
            else:
                stack.append((gt + 1, hi)) if hi > gt + 1 else None
                hi = lt - 1
    c.wall_time_ns += time.perf_counter_ns() - t0
    return a


def heap_sort(items, cmp, counters=None, observer=None):
    """In-place heap sort (max-heap via inverted comparator), O(n log n), not stable."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    a = list(items)
    n = len(a)
    less = lambda x, y: cmp(x, y) > 0               # "less" = worse-ranked on top => max-heap
    for i in range(n // 2 - 1, -1, -1):
        sift_down(a, i, n, less, c)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        c.swaps += 1
        sift_down(a, 0, end, less, c)
        if observer:
            observer({"algo": "Heap sort", "kind": "extract", "end": end, "array": list(a)})
    c.wall_time_ns += time.perf_counter_ns() - t0
    return a


def top_k_heap(items, k, cmp, counters=None, observer=None):
    """Size-k heap: keep the k best seen; root = worst of the best.  O(n log k), O(k) space.
    Result ordered best-first (extraction of the k-heap, then reversed)."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    if k <= 0:
        return []
    h = BinaryHeap(less=lambda x, y: cmp(x, y) > 0, counters=c, observer=observer)   # root = WORST kept
    for it in items:
        if len(h) < k:
            h.push(it, it)
        else:
            c.comparisons += 1
            if cmp(it, h.peek()[0]) < 0:
                h.pop()
                h.push(it, it)
    out = []
    while len(h):
        out.append(h.pop()[0])
    out.reverse()
    c.wall_time_ns += time.perf_counter_ns() - t0
    return out


def top_k_extract(items, k, cmp, counters=None):
    """heapify O(n) then k extract-min O(k log n)."""
    c = counters or Counters()
    t0 = time.perf_counter_ns()
    h = BinaryHeap(less=lambda x, y: cmp(x, y) < 0, counters=c)
    h.heapify([(it, it) for it in items])
    out = []
    for _ in range(min(k, len(h))):
        out.append(h.pop()[0])
    c.wall_time_ns += time.perf_counter_ns() - t0
    return out


def isort(items, key=None):
    """Convenience wrapper around OUR merge sort for small id lists / tuples (keeps the builtin
    sorted()/list.sort() out of every code path of the project; only test oracles use them)."""
    if key is None:
        return merge_sort(list(items), lambda a, b: (a > b) - (a < b))
    return merge_sort(list(items), lambda a, b: (key(a) > key(b)) - (key(a) < key(b)))
