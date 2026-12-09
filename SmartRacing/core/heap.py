"""Hand-written binary min-heap (the ONLY heap used in the project).

Entries are (key, item). `less(k1, k2)` defaults to ``k1 < k2``; a custom
comparator lets top-k use the championship order.  Push/pop are O(log n),
peek O(1), heapify O(n).  `sift_down` is shared with heap sort.
"""


def _default_less(a, b):
    return a < b


def sift_down(arr, i, n, less, counters=None):
    """Restore the heap property below index i in arr[:n] (entries compare via less)."""
    while True:
        l = 2 * i + 1
        if l >= n:
            return
        r = l + 1
        m = l
        if r < n:
            if counters is not None:
                counters.comparisons += 1
            if less(arr[r], arr[l]):
                m = r
        if counters is not None:
            counters.comparisons += 1
        if less(arr[m], arr[i]):
            arr[i], arr[m] = arr[m], arr[i]
            if counters is not None:
                counters.swaps += 1
            i = m
        else:
            return


class BinaryHeap:
    """Hand-written binary min-heap of (key, item); push/pop O(log n), peek O(1), heapify O(n)."""
    def __init__(self, less=None, counters=None, observer=None):
        self._less = less or _default_less
        self._a = []
        self.counters = counters
        self.observer = observer          # optional step callback (Lab visualisation)

    def _lt(self, x, y):  # entries are (key, item)
        return self._less(x[0], y[0])

    def __len__(self):
        return len(self._a)

    def push(self, key, item=None):
        """Insert (key, item) with sift-up. O(log n)."""
        a = self._a
        a.append((key, item))
        if self.counters is not None:
            self.counters.heap_push += 1
        i = len(a) - 1
        while i > 0:
            p = (i - 1) // 2
            if self.counters is not None:
                self.counters.comparisons += 1
            if self._lt(a[i], a[p]):
                a[i], a[p] = a[p], a[i]
                i = p
            else:
                break
        if self.observer is not None:
            self.observer({"algo": "Heap", "kind": "push", "key": key, "heap": [k for k, _ in a]})

    def peek(self):
        """Smallest entry without removing it. O(1)."""
        return self._a[0]

    def pop(self):
        """Remove and return the smallest entry (sift-down). O(log n)."""
        a = self._a
        top = a[0]
        last = a.pop()
        if a:
            a[0] = last
            sift_down(a, 0, len(a), self._lt, self.counters)
        if self.counters is not None:
            self.counters.heap_pop += 1
        if self.observer is not None:
            self.observer({"algo": "Heap", "kind": "pop", "key": top[0], "heap": [k for k, _ in a]})
        return top

    def heapify(self, pairs):
        """Bottom-up build in O(n) from a list of (key, item)."""
        self._a = list(pairs)
        n = len(self._a)
        for i in range(n // 2 - 1, -1, -1):
            sift_down(self._a, i, n, self._lt, self.counters)

    def is_valid(self):
        """Check the heap property for every parent/child pair (used by tests). O(n)."""
        a = self._a
        return all(not self._lt(a[i], a[(i - 1) // 2]) for i in range(1, len(a)))

    def items(self):
        """Copy of the raw (key, item) array in heap order."""
        return list(self._a)
