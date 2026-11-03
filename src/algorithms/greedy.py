"""Greedy: vendos satelitët një nga një aty ku shtojnë më shumë baseline.

Fillon me të gjithë satelitët te anija nënë (gjendja zero). Satelitët në të
njëjtën pikë nuk shtojnë baseline, ndaj satelitët ende të pavendosur nuk ndikojnë
në rezultat. Për çdo satelit s = 1, ..., N-1 provohen K gjendje të rastësishme me
vlerësuesin inkremental dhe mbahet më e mira; satelit 0 mbetet te qendra, e cila
nuk largohet kurrë nga rrjeta. Kompleksiteti: (N-1) * K lëvizje me kosto O(N),
pra O(N^2 K).

Rezultati merr minimumin e tri kohëve, ndaj shumë lëvizje e lënë atë të
pandryshuar. Barazimet ndahen me shumën e fill factor-ëve në të tri kohët, që
greedy të preferojë satelitët që shtojnë baseline edhe kur minimumi s'lëviz.
"""

import numpy as np

from src.algorithms.common import Result, Tracker
from src.core.evaluator import IncrementalEvaluator
from src.core.instances import Instance

STATE_BOUND = np.array([1.0] * 3 + [10.0] * 3)  # kufijtë e (x, y, z, vx, vy, vz)


def random_state(rng: np.random.Generator) -> np.ndarray:
    """Gjendje e rastësishme e një sateliti, me shkallë log-uniforme në [1e-3, 1].

    Shkalla e ndryshme jep edhe satelitë afër qendrës, që mbeten në rrjetë, edhe
    satelitë larg saj, që shtojnë baseline të gjata.
    """
    scale = 10.0 ** rng.uniform(-3, 0)
    return rng.uniform(-STATE_BOUND, STATE_BOUND) * scale


def greedy(
    instance: Instance,
    rng: np.random.Generator,
    candidates: int = 200,
    max_seconds: float | None = None,
) -> Result:
    """Greedy me `candidates` gjendje të provuara për çdo satelit."""
    n = instance.n_sat
    tracker = Tracker(max_evals=1 + (n - 1) * candidates, max_seconds=max_seconds)
    ev = IncrementalEvaluator(instance, np.zeros(instance.dimension))
    tracker.record(ev.solution(), ev.score)
    for s in range(1, n):
        best_key, best_state = (ev.score, ev.total), np.zeros(6)  # ose mbetet te qendra
        for _ in range(candidates):
            if tracker.done():
                break
            state = random_state(rng)
            score = ev.move(s, state)
            tracker.record(ev.solution(), score)
            if (score, ev.total) > best_key:
                best_key, best_state = (score, ev.total), state
        ev.move(s, best_state)
    return tracker.result("greedy", instance.name)
