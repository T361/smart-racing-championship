"""Runs the whole suite with coverage and writes results/test_report.txt, coverage.txt, test_counts.json, collected_tests.txt."""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
py = sys.executable
col = subprocess.run([py, "-m", "pytest", "--collect-only", "-q"], capture_output=True, text=True).stdout
ids = [l for l in col.splitlines() if "::" in l]
funcs = {l.split("::")[1].split("[")[0] for l in ids}
per = {}
for l in ids:
    per[l.split("::")[0].replace("tests/", "")] = per.get(l.split("::")[0].replace("tests/", ""), 0) + 1
open("results/collected_tests.txt", "w").write("\n".join(sorted(funcs)))
out = subprocess.run([py, "-m", "pytest", "-q", "--cov=core", "--cov-report=term"], capture_output=True, text=True)
txt = out.stdout + out.stderr
open("results/test_report.txt", "w").write(txt)
m = re.search(r"(\d+) passed", txt)
assert m and "failed" not in txt.split("\n")[-3:].__str__(), txt[-500:]
cov_lines = [l for l in txt.splitlines() if l.startswith("core/")]
open("results/coverage.txt", "w").write("\n".join(l for l in txt.splitlines() if l.startswith(("Name", "core/", "TOTAL", "---"))))
rows = []
for l in cov_lines:
    p = l.split()
    rows.append([p[0], p[1], p[2], p[3]])
tot = next(l for l in txt.splitlines() if l.startswith("TOTAL")).split()
json.dump({"functions": len(funcs), "cases": int(m.group(1)), "coverage": tot[3], "cov_stmts": tot[1], "cov_miss": tot[2],
           "cov_rows": rows, "per_file": dict(sorted(per.items()))}, open("results/test_counts.json", "w"), indent=1)
print("functions", len(funcs), "cases", m.group(1), "coverage", tot[3])
