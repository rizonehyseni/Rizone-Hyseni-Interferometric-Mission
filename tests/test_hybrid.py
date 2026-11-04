import numpy as np
import pytest

from src.algorithms.greedy import STATE_BOUND, random_state
from src.algorithms.hybrid import PositionProposer, hybrid, position_map
from src.algorithms.simulated_annealing import simulated_annealing
from src.core.dynamics import positions
from src.core.instances import INSTANCE_FILES, load_instance


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_position_map_matches_dynamics(name):
    inst = load_instance(name)
    m = position_map(inst)
    rng = np.random.default_rng(0)
    for _ in range(20):
        state = random_state(rng)
        expected = positions(inst, state.reshape(1, 6))[:, 0].ravel()
        assert np.allclose(m @ state, expected)


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_pseudo_inverse_recovers_state_change(name):
    # Një zhvendosje e realizueshme e = M d duhet të kthehet saktësisht në d.
    inst = load_instance(name)
    m = position_map(inst)
    proposer = PositionProposer(inst)
    d = np.random.default_rng(1).normal(size=6) * 1e-3
    assert np.allclose(proposer.pinv @ (m @ d), d)


def test_proposals_within_bounds():
    inst = load_instance("large-observatory-in-halo")
    proposer = PositionProposer(inst)
    rng = np.random.default_rng(2)
    state = STATE_BOUND * 0.99
    for _ in range(300):
        assert (np.abs(proposer(state, rng)) <= STATE_BOUND).all()


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_reported_score_matches_esa(name):
    inst = load_instance(name)
    result = hybrid(inst, np.random.default_rng(3), None, max_evals=2000, x0=np.zeros(inst.dimension))
    assert result.algorithm == "hybrid"
    assert result.evaluations == 2000
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)


def test_beats_simulated_annealing_with_same_budget():
    inst = load_instance("large-observatory-in-dro")
    x0 = np.zeros(inst.dimension)
    h = hybrid(inst, np.random.default_rng(4), None, max_evals=5000, x0=x0)
    s = simulated_annealing(inst, np.random.default_rng(4), None, max_evals=5000, x0=x0)
    assert h.score > s.score
