import json

import numpy as np
import pytest

from src.algorithms.simulated_annealing import energy_of, simulated_annealing
from src.core.evaluator import IncrementalEvaluator
from src.core.instances import INSTANCE_FILES, load_instance
from src.experiments.reheat import load_start, main


def test_time_values():
    inst = load_instance("tiny-observatory-in-dro")
    ev = IncrementalEvaluator(inst, np.zeros(inst.dimension))
    assert ev.time_values.tolist() == pytest.approx([3 / ev.area] * 3)
    assert ev.time_values.min() == pytest.approx(ev.score)


def test_soft_min_weights_weakest_time_most():
    inst = load_instance("large-observatory-in-dro")
    rng = np.random.default_rng(0)
    lower, upper = inst.bounds()
    ev = IncrementalEvaluator(inst, rng.uniform(lower, upper) * 0.05)
    low, mid, high = np.sort(ev.time_values)
    assert energy_of(ev, "soft_min", 0.3) == pytest.approx(low + 0.5 * mid + 0.25 * high)
    assert energy_of(ev, "total", 0.3) == pytest.approx(ev.score + 0.3 * ev.total)


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_soft_min_energy_matches_esa(name):
    inst = load_instance(name)
    x0 = np.zeros(inst.dimension)
    result = simulated_annealing(inst, np.random.default_rng(1), None, max_evals=2000, x0=x0, energy="soft_min")
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)
    assert result.score >= inst.score(x0)


def test_unknown_energy_raises():
    inst = load_instance("tiny-observatory-in-dro")
    with pytest.raises(ValueError):
        simulated_annealing(inst, np.random.default_rng(2), None, max_evals=10, x0=np.zeros(inst.dimension), energy="max")


def test_load_start_picks_best(tmp_path):
    for k, score in enumerate([0.1, 0.3, 0.2]):
        (tmp_path / f"seed_{k}.json").write_text(json.dumps({"esa_score": score, "x": [k]}))
    assert load_start(tmp_path)["x"] == [1]


def test_reheat_rounds_never_get_worse(tmp_path, capsys):
    inst = load_instance("tiny-observatory-in-dro")
    x0 = np.random.default_rng(3).uniform(*inst.bounds()) * 0.01
    start = tmp_path / "start.json"
    start.write_text(json.dumps({"esa_score": inst.score(x0), "x": x0.tolist()}))
    main(["--instance", inst.name, "--start", str(start), "--rounds", "2", "--seconds", "0.5",
          "--workers", "2", "--out", str(tmp_path)])
    scores = [json.loads((tmp_path / inst.name / f"round_{k}.json").read_text())["esa_score"] for k in (1, 2)]
    assert inst.score(x0) <= scores[0] <= scores[1]
    assert "Raundi 2" in capsys.readouterr().out
