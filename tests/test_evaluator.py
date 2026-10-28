import numpy as np
import pytest

from src.core.evaluator import IncrementalEvaluator
from src.core.instances import INSTANCE_FILES, load_instance


def random_solution(inst, rng):
    """Zgjidhje e rastësishme me shkallë të ndryshme, që disa satelitë të mbeten brenda."""
    lower, upper = inst.bounds()
    return rng.uniform(lower, upper) * 10.0 ** rng.uniform(-3, 0)


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_initial_score_matches_esa(name):
    inst = load_instance(name)
    rng = np.random.default_rng(0)
    for _ in range(20):
        x = random_solution(inst, rng)
        ev = IncrementalEvaluator(inst, x)
        assert ev.score == pytest.approx(inst.score(x), abs=1e-12)


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_moves_match_esa(name):
    # Pas çdo lëvizjeje, rezultati inkremental duhet të jetë i barabartë me ESA-n.
    inst = load_instance(name)
    rng = np.random.default_rng(1)
    ev = IncrementalEvaluator(inst, random_solution(inst, rng) * 0.1)
    for _ in range(100):
        s = rng.integers(inst.n_sat)
        state = random_solution(inst, rng)[s::inst.n_sat]
        score = ev.move(s, state)
        assert score == pytest.approx(inst.score(ev.solution()), abs=1e-12)


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_move_back_restores_state(name):
    inst = load_instance(name)
    rng = np.random.default_rng(2)
    ev = IncrementalEvaluator(inst, random_solution(inst, rng))
    diff, score = ev.diff.copy(), ev.score
    old = ev.states[0].copy()
    ev.move(0, np.zeros(6))
    ev.move(0, old)
    assert ev.score == score
    assert (ev.diff == diff).all()


def test_solution_round_trip():
    inst = load_instance("tiny-observatory-in-dro")
    x = random_solution(inst, np.random.default_rng(3))
    assert np.array_equal(IncrementalEvaluator(inst, x).solution(), x)


def test_counters_stay_non_negative():
    inst = load_instance("large-observatory-in-dro")
    rng = np.random.default_rng(4)
    ev = IncrementalEvaluator(inst, random_solution(inst, rng))
    for _ in range(200):
        s = rng.integers(inst.n_sat)
        ev.move(s, random_solution(inst, rng)[s::inst.n_sat])
    assert (ev.diff >= 0).all()
    assert ev.nonzero.tolist() == [
        int(np.count_nonzero(ev.diff[i * ev.area:(i + 1) * ev.area])) for i in range(9)
    ]
