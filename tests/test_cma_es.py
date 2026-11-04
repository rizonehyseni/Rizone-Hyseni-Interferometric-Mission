import numpy as np
import pytest

from src.algorithms.cma_es import cma_es
from src.core.instances import INSTANCE_FILES, load_instance


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_reported_score_matches_esa(name):
    inst = load_instance(name)
    result = cma_es(inst, np.random.default_rng(0), None, max_evals=300)
    lower, upper = inst.bounds()
    assert ((result.x >= lower) & (result.x <= upper)).all()
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)
    assert 300 <= result.evaluations < 300 + 4 + 3 * np.log(inst.dimension) + 1


def test_respects_time_budget():
    inst = load_instance("tiny-observatory-in-dro")
    result = cma_es(inst, np.random.default_rng(1), max_seconds=0.5)
    assert result.seconds < 2.0


def test_same_seed_same_result():
    inst = load_instance("tiny-observatory-in-dro")
    a = cma_es(inst, np.random.default_rng(2), None, max_evals=200)
    b = cma_es(inst, np.random.default_rng(2), None, max_evals=200)
    assert np.array_equal(a.x, b.x)
