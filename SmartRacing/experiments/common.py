"""Shared experiment protocol: fixed seeds, 1 warm-up + N timed runs, gc control, CSV + environment."""
import csv
import gc
import json
import math
import os
import platform
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "raw")
CHARTS = os.path.join(ROOT, "results", "charts")
os.makedirs(RAW, exist_ok=True)
os.makedirs(CHARTS, exist_ok=True)


def environment():
    cpu, ram = "unknown", "unknown"
    try:
        for ln in open("/proc/cpuinfo"):
            if ln.startswith("model name"):
                cpu = ln.split(":", 1)[1].strip()
                break
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemTotal"):
                ram = f"{int(ln.split()[1]) / 1048576:.1f} GiB"
                break
    except OSError:
        pass
    libs = {}
    for m in ("pygame", "matplotlib", "numpy", "reportlab", "pytest", "pypdf"):
        try:
            libs[m] = __import__(m).__version__ if hasattr(__import__(m), "__version__") else "?"
        except Exception:
            libs[m] = "not installed"
    return {"os": platform.platform(), "cpu": cpu, "ram": ram, "python": sys.version.split()[0],
            "libraries": libs, "build_mode": "interpreted CPython source (not PyInstaller)",
            "timer": "time.perf_counter_ns", "gc": "gc.disable() during timed region, gc.collect() between runs",
            "timed_region": "includes allocation of visited/dist arrays and heaps; excludes graph construction, rendering and file I/O"}


def write_env():
    with open(os.path.join(RAW, "environment.json"), "w") as f:
        json.dump(environment(), f, indent=1)


def timeit(fn, runs=7, warmup=1):
    """Returns list of wall times (ns) of fn() over `runs` timed runs after `warmup` warm-ups."""
    for _ in range(warmup):
        fn()
    out = []
    for _ in range(runs):
        gc.collect()
        gc.disable()
        t0 = time.perf_counter_ns()
        fn()
        out.append(time.perf_counter_ns() - t0)
        gc.enable()
    return out


def stats(ns):
    ms = [x / 1e6 for x in ns]
    return {"mean_ms": statistics.fmean(ms), "median_ms": statistics.median(ms),
            "std_ms": statistics.pstdev(ms) if len(ms) > 1 else 0.0, "min_ms": min(ms), "runs": len(ms)}


def write_csv(name, rows):
    path = os.path.join(RAW, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return path


def read_csv(name):
    with open(os.path.join(RAW, name)) as f:
        return list(csv.DictReader(f))


def loglog_slope(xs, ys):
    """Least-squares slope of log y on log x (illustration only)."""
    import numpy as np
    xs, ys = [math.log(x) for x in xs if x > 0], [math.log(y) for y in ys if y > 0]
    if len(xs) < 2 or len(xs) != len(ys):
        return float("nan")
    return float(np.polyfit(xs, ys, 1)[0])


def chart_setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 130, "axes.grid": True, "grid.alpha": 0.3, "font.size": 9})
    return plt


def md_table(rows, cols, fmt=None):
    fmt = fmt or {}
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        out.append("| " + " | ".join((fmt.get(c, str)(r[c]) if c in fmt else str(r[c])) for c in cols) + " |")
    return "\n".join(out)
