import numpy as np
import pytest

from src.core.instances import INSTANCE_FILES, load_instance

EXPECTED = {
    "tiny-observatory-in-dro": (5, 11),
    "large-observatory-in-dro": (40, 21),
    "large-observatory-in-halo": (40, 21),
}


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_sizes(name):
    inst = load_instance(name)
    n_sat, grid_size = EXPECTED[name]
    assert inst.n_sat == n_sat
    assert inst.grid_size == grid_size
    assert inst.dimension == 6 * n_sat
    assert inst.stms.shape == (3, 6, 6)
    lower, upper = inst.bounds()
    assert lower.shape == upper.shape == (inst.dimension,)


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_first_stm_is_identity(name):
    inst = load_instance(name)
    assert np.allclose(inst.stms[0], np.eye(6))


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_all_at_mothership_score(name):
    # Të gjithë satelitët në të njëjtën pikë: 1 qelizë në çdo plan, 3 plane.
    inst = load_instance(name)
    g = inst.grid_size
    expected = 3 / (2 * g - 1) ** 2
    assert inst.score(np.zeros(inst.dimension)) == pytest.approx(expected)


def test_instance_is_cached():
    name = "tiny-observatory-in-dro"
    assert load_instance(name) is load_instance(name)


def test_unknown_instance_raises():
    with pytest.raises(ValueError):
        load_instance("nuk-ekziston")
