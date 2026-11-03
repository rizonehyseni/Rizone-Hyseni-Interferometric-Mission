import numpy as np
import pytest

from src.algorithms.greedy import STATE_BOUND, greedy, random_state
from src.algorithms.random_search import random_search
from src.core.evaluator import IncrementalEvaluator
from src.core.instances import INSTANCE_FILES, load_instance


def test_random_state_within_bounds():
    rng = np.random.default_rng(0)
    for _ in range(100):
        state = random_state(rng)
        assert state.shape == (6,)
        assert (np.abs(state) <= STATE_BOUND).all()


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_reported_score_matches_esa(name):
    inst = load_instance(name)
    result = greedy(inst, np.random.default_rng(1), candidates=20)
    assert result.evaluations == 1 + (inst.n_sat - 1) * 20
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)


def test_total_tie_breaker():
    inst = load_instance("tiny-observatory-in-dro")
    ev = IncrementalEvaluator(inst, np.zeros(inst.dimension))
    assert ev.total == pytest.approx(9 / ev.area)


def test_beats_random_search_on_tiny():
    inst = load_instance("tiny-observatory-in-dro")
    g = greedy(inst, np.random.default_rng(2), candidates=200)
    r = random_search(inst, np.random.default_rng(2), max_evals=g.evaluations, scale=0.01)
    assert g.score > r.score


def test_respects_time_budget():
    inst = load_instance("large-observatory-in-dro")
    result = greedy(inst, np.random.default_rng(3), candidates=10_000, max_seconds=0.5)
    assert result.seconds < 2.0
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)
