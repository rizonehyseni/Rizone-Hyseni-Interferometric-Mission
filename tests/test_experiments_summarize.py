import json

import numpy as np
import pytest

from src.experiments.leaderboard import rank
from src.experiments.summarize import best_so_far, load_runs, main, summary_rows


def write_run(root, instance, algorithm, seed, score):
    path = root / instance / algorithm / f"seed_{seed}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "algorithm": algorithm,
        "instance": instance,
        "x": [0.0] * 6,
        "score": score,
        "esa_score": score,
        "evaluations": 100,
        "seconds": 1.0,
        "seed": seed,
        "budget_seconds": 1.0,
        "history": [[1, 0.1, score / 2], [50, 0.5, score]],
    }
    path.write_text(json.dumps(record))


def test_rank():
    assert rank("tiny-observatory-in-dro", 63 / 441) == 1
    assert rank("tiny-observatory-in-dro", 0.1) == 8
    assert rank("large-observatory-in-halo", 1.5794) == 3
    assert rank("large-observatory-in-dro", 1.8947) == 6


def test_best_so_far():
    record = {"history": [[1, 0.1, 0.2], [5, 0.5, 0.4]]}
    values = best_so_far(record, np.array([0.0, 0.1, 0.3, 0.5, 1.0]))
    assert np.isnan(values[0])
    assert values[1:].tolist() == [0.2, 0.2, 0.4, 0.4]


def test_summary_rows(tmp_path):
    for seed, score in enumerate([1.0, 1.2, 1.4]):
        write_run(tmp_path, "large-observatory-in-dro", "hybrid", seed, score)
    rows = summary_rows(load_runs(tmp_path))
    assert len(rows) == 1
    row = rows[0]
    assert row["runs"] == 3
    assert row["best"] == 1.4
    assert row["mean"] == pytest.approx(1.2)
    assert row["std"] == pytest.approx(0.2)
    assert row["rank_best"] == 7


def test_main_writes_tables_and_figures(tmp_path):
    runs = tmp_path / "runs"
    for instance in ["tiny-observatory-in-dro", "large-observatory-in-halo"]:
        for algorithm in ["greedy", "hybrid"]:
            for seed in range(2):
                write_run(runs, instance, algorithm, seed, 0.1 + 0.05 * seed)
    main(["--runs", str(runs), "--tables", str(tmp_path), "--figures", str(tmp_path / "fig")])
    assert (tmp_path / "summary.csv").exists()
    assert "| Hibridi |" in (tmp_path / "summary.md").read_text()
    assert (tmp_path / "fig" / "convergence.png").exists()
    assert (tmp_path / "fig" / "final_scores.png").exists()
