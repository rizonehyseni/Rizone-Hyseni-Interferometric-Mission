"""Simulated Annealing: lëvizje të një sateliti me vlerësuesin inkremental O(N).

Në çdo hap zgjidhet një satelit dhe i propozohet një gjendje e re: zakonisht një
zhvendosje e vogël e gjendjes aktuale (me madhësi log-uniforme, nga shumë e vogël
deri në 10% të kufijve), ndonjëherë një gjendje krejt e re. Lëvizja pranohet nëse
energjia s'ulet, ose me probabilitet exp(dE / T) nëse ulet; përndryshe sateliti
kthehet aty ku ishte. Temperatura ulet gjeometrikisht nga t_start në t_end gjatë
buxhetit. Çdo hap kushton një ose dy lëvizje O(N).

Energjia "total" është score + tie_weight * total: score merr minimumin e tri kohëve
dhe shpesh s'ndryshon nga një lëvizje, ndërsa total (të tri kohët bashkë) i jep
SA-së drejtim edhe në këto pllaja. Energjia "soft_min" rendit vlerat e tri kohëve
dhe u jep pesha 1, 0.5, 0.25 nga më e dobëta te më e forta: shtyn para së gjithash
momentin që përcakton score-in, pastaj të dytin. Temperaturat janë në njësi
baseline-sh (1/(2G-1)^2).
"""

import math

import numpy as np

from src.algorithms.common import Result, Tracker
from src.algorithms.greedy import STATE_BOUND, greedy, random_state
from src.core.evaluator import IncrementalEvaluator
from src.core.instances import Instance

ENERGIES = ("total", "soft_min")
SOFT_MIN_WEIGHTS = np.array([1.0, 0.5, 0.25])  # nga koha më e dobët te më e forta


def energy_of(ev: IncrementalEvaluator, kind: str, tie_weight: float) -> float:
    """Energjia që maksimizon SA për gjendjen aktuale të vlerësuesit."""
    if kind == "soft_min":
        return float(np.sort(ev.time_values) @ SOFT_MIN_WEIGHTS)
    return ev.score + tie_weight * ev.total


def propose(state: np.ndarray, rng: np.random.Generator, restart_prob: float) -> np.ndarray:
    """Gjendja e propozuar për një satelit: zhvendosje e vogël ose gjendje e re."""
    if rng.random() < restart_prob:
        return random_state(rng)
    step = STATE_BOUND * 10.0 ** rng.uniform(-4, -1)
    return np.clip(state + rng.normal(size=6) * step, -STATE_BOUND, STATE_BOUND)


def simulated_annealing(
    instance: Instance,
    rng: np.random.Generator,
    max_seconds: float | None = 60.0,
    max_evals: int | None = None,
    x0=None,
    t_start: float = 30.0,
    t_end: float = 0.3,
    tie_weight: float = 0.3,
    restart_prob: float = 0.1,
    proposer=None,
    name: str = "simulated_annealing",
    energy: str = "total",
) -> Result:
    """SA nga x0; pa x0 fillon nga Greedy (200 kandidatë), brenda të njëjtit buxhet.

    `proposer(state, rng)` zëvendëson propozimin bazë; e përdor algoritmi hibrid.
    `energy` është "total" ose "soft_min" (shih përshkrimin e modulit).
    """
    if energy not in ENERGIES:
        raise ValueError(f"Energji e panjohur '{energy}'. Opsionet: {ENERGIES}")
    tracker = Tracker(max_evals, max_seconds)
    if x0 is None:
        start = greedy(instance, rng, candidates=200, max_seconds=max_seconds)
        tracker.count(start.evaluations)
        x0 = start.x
    ev = IncrementalEvaluator(instance, x0)
    tracker.record(ev.solution(), ev.score)
    current = energy_of(ev, energy, tie_weight)
    while not tracker.done():
        temperature = t_start * (t_end / t_start) ** tracker.progress() / ev.area
        s = rng.integers(instance.n_sat)
        old = ev.states[s].copy()
        new = proposer(old, rng) if proposer else propose(old, rng, restart_prob)
        score = ev.move(s, new)
        new_energy = energy_of(ev, energy, tie_weight)
        delta = new_energy - current
        if delta >= 0 or rng.random() < math.exp(delta / temperature):
            current = new_energy
            tracker.record(ev.solution(), score)
        else:
            tracker.count()
            ev.move(s, old)
    return tracker.result(name, instance.name)
