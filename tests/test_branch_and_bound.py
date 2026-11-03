from itertools import combinations

import numpy as np
import pytest

from src.algorithms.branch_and_bound import branch_and_bound, candidate_states
from src.algorithms.common import Tracker
from src.core.dynamics import satellite_cells
from src.core.instances import load_instance

TINY = "tiny-observatory-in-dro"


def subset_score(points, subset, area):
    """Rezultati i një nëngrupi kandidatësh, me forcë brutale."""
    totals = []
    for k in range(3):
        total = 0
        for p in range(3):
            pts = [tuple(points[i, 3 * k + p]) for i in subset]
            total += len({(a[0] - b[0], a[1] - b[1]) for a in pts for b in pts})
        totals.append(total)
    return min(totals) / area


def test_tracker_count():
    tracker = Tracker(max_evals=10)
    tracker.count(4)
    tracker.record([0.0], 0.1)
    assert tracker.evaluations == 5


def test_candidates_stay_inside_grid():
    inst = load_instance(TINY)
    states, points = candidate_states(inst, np.random.default_rng(0), samples=5000)
    assert len(states) > 0
    for state in states[:50]:
        _, inside = satellite_cells(inst, state)
        assert inside.all()


def test_matches_brute_force_on_small_candidate_set():
    # Me pak kandidatë, B&B duhet të gjejë të njëjtin optimum si provimi i të gjitha nëngrupeve.
    inst = load_instance(TINY)
    samples = 50  # rreth 17 kandidatë: provimi i të gjitha nëngrupeve zgjat pak sekonda
    _, points = candidate_states(inst, np.random.default_rng(1), samples)
    area = (2 * inst.grid_size - 1) ** 2
    best = max(
        subset_score(points, subset, area)
        for size in range(1, inst.n_sat + 1)
        for subset in combinations(range(len(points)), size)
    )
    result = branch_and_bound(inst, np.random.default_rng(1), samples=samples, max_seconds=60)
    assert result.score == pytest.approx(best)
    assert result.score == pytest.approx(inst.score(result.x), abs=1e-12)


def test_reaches_theoretical_max_on_tiny():
    inst = load_instance(TINY)
    result = branch_and_bound(inst, np.random.default_rng(0), max_seconds=30)
    assert result.score == 63 / 441
    assert inst.score(result.x) == 63 / 441
