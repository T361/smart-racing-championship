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
    for f in ("environment.json", "exp1_bfs_dfs.csv", "exp2_dijkstra_astar.csv", "exp3_dp_greedy.csv", "exp4_heap_scaling.csv", "exp5_sorting.csv"):
        assert f in names
    assert len(os.listdir(K.CHARTS)) >= 5
    env = json.load(open(os.path.join(K.RAW, "environment.json")))
    assert env["python"] and env["cpu"]
