import json
import os
import experiments.common as K
from experiments import run_all


def test_run_all_quick_regenerates_everything(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "RAW", str(tmp_path / "raw")); monkeypatch.setattr(K, "CHARTS", str(tmp_path / "charts"))
    os.makedirs(K.RAW); os.makedirs(K.CHARTS)
    facts = run_all.main(quick=True)
    assert facts["mode"] == "quick" and facts["exp1"]["all_verified"] and facts["exp4"]["ties_ok"]
    names = os.listdir(K.RAW)
    for f in ("environment.json", "exp1_bfs_dfs.csv", "exp2_dijkstra_astar.csv", "exp3_dp_greedy.csv", "exp4_heap_scaling.csv", "exp5_sorting.csv", "exp_space.csv", "exp_fits.csv"):
        assert f in names
    assert len(os.listdir(K.CHARTS)) >= 5
    env = json.load(open(os.path.join(K.RAW, "environment.json")))
    assert env["python"] and env["cpu"]
    fits = {(r["series"], r["quantity"]): r for r in K.read_csv("exp_fits.csv")}
    assert fits[("BFS, sparse E~2V", "examined edges vs V+E")]["best_model"] == "n"          # exact linear work
    assert fits[("Merge sort", "peak memory vs n")]["best_model"] in ("n", "n log n")        # O(n) auxiliary buffer
    sp = [r for r in K.read_csv("exp_space.csv") if r["algo"] == "Knapsack DP value-only (m=100)"]
    tb = [r for r in K.read_csv("exp_space.csv") if r["algo"] == "Knapsack DP table (m=100)"]
    assert float(tb[-1]["peak_kib"]) > 2 * float(sp[-1]["peak_kib"])                         # table >> rolling array
