import numpy as np
import pytest

from src.core.dynamics import cells, decode, satellite_cells
from src.core.instances import INSTANCE_FILES, load_instance

PLANES = ((0, 1), (0, 2), (1, 2))  # XY, XZ, YZ


def score_from_cells(c, inside, grid_size):
    """Rezultati i llogaritur me forcë brutale nga qelizat (referencë për testet)."""
    area = (2 * grid_size - 1) ** 2
    fills = []
    for k in range(c.shape[0]):
        total = 0
        for a, b in PLANES:
            pts = {(i[a], i[b]) for i in c[k][inside[k]]}
            diffs = {(p[0] - q[0], p[1] - q[1]) for p in pts for q in pts}
            total += len(diffs) / area
        fills.append(total)
    return min(fills)


def random_solutions(inst, rng, count):
    """Zgjidhje të rastësishme me shkallë të ndryshme, që disa satelitë të mbeten brenda."""
    lower, upper = inst.bounds()
    for _ in range(count):
        scale = 10.0 ** rng.uniform(-3, 0)
        yield rng.uniform(lower, upper) * scale


def test_decode_layout():
    x = np.arange(12.0)  # N = 2: [x1 x2 y1 y2 z1 z2 vx1 vx2 vy1 vy2 vz1 vz2]
    states = decode(x, 2)
    assert states.tolist() == [[0, 2, 4, 6, 8, 10], [1, 3, 5, 7, 9, 11]]


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_zero_vector_is_center_cell(name):
    inst = load_instance(name)
    c, inside = cells(inst, np.zeros(inst.dimension))
    assert inside.all()
    assert (c == inst.grid_size // 2).all()


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_cells_inside_grid(name):
    inst = load_instance(name)
    rng = np.random.default_rng(0)
    for x in random_solutions(inst, rng, 50):
        c, inside = cells(inst, x)
        assert c.shape == (3, inst.n_sat, 3)
        assert ((c[inside] >= 0) & (c[inside] < inst.grid_size)).all()


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_satellite_cells_matches_full(name):
    inst = load_instance(name)
    rng = np.random.default_rng(1)
    x = next(random_solutions(inst, rng, 1))
    c, inside = cells(inst, x)
    states = decode(x, inst.n_sat)
    for s in range(inst.n_sat):
        cs, ins = satellite_cells(inst, states[s])
        assert (ins == inside[:, s]).all()
        assert (cs[ins] == c[:, s][ins]).all()


@pytest.mark.parametrize("name", INSTANCE_FILES)
def test_score_matches_esa(name):
    inst = load_instance(name)
    rng = np.random.default_rng(2)
    for x in random_solutions(inst, rng, 30):
        c, inside = cells(inst, x)
        ours = score_from_cells(c, inside, inst.grid_size)
        assert ours == pytest.approx(inst.score(x), abs=1e-12)
