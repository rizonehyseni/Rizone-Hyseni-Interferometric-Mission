import numpy as np
import pytest

from src.algorithms.common import Tracker
from src.algorithms.random_search import random_search
from src.core.instances import load_instance


def test_tracker_requires_budget():
    with pytest.raises(ValueError):
        Tracker()


def test_tracker_keeps_best():
    tracker = Tracker(max_evals=3)
    assert tracker.record([1.0], 0.2)
    assert not tracker.record([2.0], 0.1)
    assert tracker.record([3.0], 0.5)
    assert tracker.done()
    assert tracker.best_score == 0.5
    assert tracker.best_x.tolist() == [3.0]
    assert [h[0] for h in tracker.history] == [1, 3]


def test_respects_eval_budget():
    inst = load_instance("tiny-observatory-in-dro")
    result = random_search(inst, np.random.default_rng(0), max_evals=50)
    assert result.evaluations == 50


def test_respects_time_budget():
    inst = load_instance("tiny-observatory-in-dro")
    result = random_search(inst, np.random.default_rng(0), max_seconds=0.2)
    assert result.seconds < 1.0


@pytest.mark.parametrize("scale", [1.0, 0.01])
def test_reported_score_matches_esa(scale):
    inst = load_instance("tiny-observatory-in-dro")
    result = random_search(inst, np.random.default_rng(1), max_evals=100, scale=scale)
    lower, upper = inst.bounds()
    assert ((result.x >= lower) & (result.x <= upper)).all()
    assert result.score == inst.score(result.x)


def test_history_is_increasing():
    inst = load_instance("tiny-observatory-in-dro")
    result = random_search(inst, np.random.default_rng(2), max_evals=200, scale=0.01)
    scores = [h[2] for h in result.history]
    assert scores == sorted(scores)
    assert scores[-1] == result.score


def test_same_seed_same_result():
    inst = load_instance("tiny-observatory-in-dro")
    a = random_search(inst, np.random.default_rng(3), max_evals=50)
    b = random_search(inst, np.random.default_rng(3), max_evals=50)
    assert np.array_equal(a.x, b.x)
