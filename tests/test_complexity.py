import json
import math

import numpy as np
import pytest

from src.core.evaluator import IncrementalEvaluator
from src.experiments.complexity import log10_comb, main, measure, scaled_instance, start_point


@pytest.mark.parametrize("n", [3, 12])
def test_scaled_instance_matches_esa(n):
    inst = scaled_instance(n)
    x = start_point(inst, np.random.default_rng(0))
    assert inst.n_sat == n and inst.dimension == 6 * n
    assert IncrementalEvaluator(inst, x).score == pytest.approx(inst.score(x), abs=1e-12)


def test_log10_comb():
    assert log10_comb(10, 3) == pytest.approx(math.log10(120))


def test_measure_and_plot(tmp_path):
    work = {"random_search": {"max_evals": 2}, "greedy": {"candidates": 2},
            "simulated_annealing": {"max_evals": 5}, "hybrid": {"max_evals": 5}}
    data = measure(sizes=[3, 6], workload=work)
    assert all(len(t) == 2 and min(t) > 0 for t in data["algorithms"].values())
    data_path = tmp_path / "complexity.json"
    data_path.write_text(json.dumps(data))
    main(["--plot-only", "--data", str(data_path), "--figures", str(tmp_path)])
    assert (tmp_path / "complexity.png").stat().st_size > 0
