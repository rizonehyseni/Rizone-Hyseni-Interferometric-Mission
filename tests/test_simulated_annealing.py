import numpy as np
import pytest

from src.algorithms.common import Tracker
from src.algorithms.greedy import STATE_BOUND
from src.algorithms.simulated_annealing import propose, simulated_annealing
from src.core.instances import INSTANCE_FILES, load_instance


def test_tracker_progress():
    tracker = Tracker(max_evals=10)
    assert tracker.progress() == 0.0
    tracker.count(5)
    assert tracker.progress() == 0.5
    tracker.count(10)
    assert tracker.progress() == 1.0


def test_propose_within_bounds():
    rng = np.random.default_rng(0)
    state = STATE_BOUND * 0.99
    for _ in range(200):
        assert (np.abs(propose(state, rng, restart_prob=0.1)) <= STATE_BOUND).all()


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_reported_score_matches_esa(name):
    inst = load_instance(name)
    x0 = np.zeros(inst.dimension)
    result = simulated_annealing(inst, np.random.default_rng(1), None, max_evals=2000, x0=x0)
    assert result.evaluations == 2000
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)
    assert result.score >= inst.score(x0)


def test_same_seed_same_result():
    inst = load_instance("tiny-observatory-in-dro")
    x0 = np.zeros(inst.dimension)
    a = simulated_annealing(inst, np.random.default_rng(2), None, max_evals=500, x0=x0)
    b = simulated_annealing(inst, np.random.default_rng(2), None, max_evals=500, x0=x0)
    assert np.array_equal(a.x, b.x)


def test_respects_time_budget():
    inst = load_instance("large-observatory-in-dro")
    result = simulated_annealing(inst, np.random.default_rng(3), max_seconds=1.0)
    assert result.seconds < 3.0


def test_improves_on_large_instance():
    inst = load_instance("large-observatory-in-dro")
    x0 = np.zeros(inst.dimension)
    result = simulated_annealing(inst, np.random.default_rng(4), None, max_evals=5000, x0=x0)
    assert result.score > 10 * inst.score(x0)
