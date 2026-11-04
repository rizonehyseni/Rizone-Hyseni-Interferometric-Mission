import json

from src.experiments.run import main, planned_runs, run_path


def test_branch_and_bound_only_on_tiny():
    runs = list(planned_runs(["branch_and_bound"], ["tiny-observatory-in-dro", "large-observatory-in-dro"], [0]))
    assert runs == [("branch_and_bound", "tiny-observatory-in-dro", 0)]


def test_writes_verified_results_and_resumes(tmp_path, capsys):
    args = [
        "--algorithms", "random_search", "greedy",
        "--instances", "tiny-observatory-in-dro",
        "--seeds", "2", "--seconds", "0.3", "--workers", "2",
        "--out", str(tmp_path),
    ]
    main(args)
    assert "4 ekzekutime" in capsys.readouterr().out
    for algorithm in ["random_search", "greedy"]:
        for seed in [0, 1]:
            record = json.loads(run_path(tmp_path, "tiny-observatory-in-dro", algorithm, seed).read_text())
            assert record["algorithm"] == algorithm
            assert record["seed"] == seed
            assert len(record["x"]) == 30
            assert record["score"] == record["esa_score"]
    main(args)  # ekzekutimet ekzistuese anashkalohen
    assert "0 ekzekutime" in capsys.readouterr().out
