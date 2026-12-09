"""Regenerate every experiment: `python -m experiments.run_all [--quick]` (full mode feeds the report)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # allow `python experiments/run_all.py`
from experiments import common as K
from experiments import exp1_bfs_dfs, exp2_paths, exp3_dp_greedy, exp4_events, exp5_sorting, exp_space


def main(quick=False):
    K.write_env()
    facts = {}
    for name, mod in (("exp1", exp1_bfs_dfs), ("exp2", exp2_paths), ("exp3", exp3_dp_greedy), ("exp4", exp4_events), ("exp5", exp5_sorting), ("space", exp_space)):
        t0 = time.time()
        facts[name] = mod.run(quick)
        print(f"{name} done in {time.time() - t0:.1f}s", flush=True)
    facts["mode"] = "quick" if quick else "full"
    from experiments import summary
    summary.write()
    with open(K.RAW + "/facts.json", "w") as f:
        json.dump(facts, f, indent=1, default=str)
    return facts


if __name__ == "__main__":
    main("--quick" in sys.argv)
