"""CMA-ES nga pygmo: optimizues i përgjithshëm "black-box", vetëm për krahasim.

CMA-ES mëson një shpërndarje normale shumëdimensionale (mesatare dhe matricë
kovariance 6N x 6N) dhe e zhvendos drejt zgjidhjeve më të mira. Nuk di asgjë për
strukturën e problemit dhe vlerëson çdo zgjidhje të plotë me ESA-n, pa vlerësuesin
inkremental. Kostoja për gjeneratë: lambda vlerësime O(N + G^3) plus O((6N)^2) për
përditësimin e kovariancës. Funksioni i problemit është me shkallë (numëron qeliza),
ndaj shpesh s'ka "drejtim" për t'u ndjekur; kjo shpjegon rezultatin e dobët.
"""

import numpy as np
import pygmo as pg

from src.algorithms.common import Result, Tracker
from src.core.instances import Instance


def cma_es(
    instance: Instance,
    rng: np.random.Generator,
    max_seconds: float | None = 60.0,
    max_evals: int | None = None,
    sigma0: float = 0.1,
    scale: float = 0.1,
) -> Result:
    """CMA-ES me popullatë standarde 4 + 3 ln(6N), nga pika të rastësishme × `scale`."""
    tracker = Tracker(max_evals, max_seconds)
    seed = int(rng.integers(2**31))
    size = 4 + int(3 * np.log(instance.dimension))
    algo = pg.algorithm(pg.cmaes(gen=1, sigma0=sigma0, ftol=0, xtol=0, force_bounds=True, seed=seed))
    pop = pg.population(pg.problem(instance.udp), 0, seed=seed)
    lower, upper = instance.bounds()
    for _ in range(size):
        x = rng.uniform(lower, upper) * scale
        pop.push_back(x)
        tracker.record(x, -pop.get_f()[-1][0])
    while not tracker.done():
        pop = algo.evolve(pop)  # një gjeneratë: `size` vlerësime
        tracker.count(size - 1)
        tracker.record(pop.champion_x, -pop.champion_f[0])
    return tracker.result("cma_es", instance.name)
