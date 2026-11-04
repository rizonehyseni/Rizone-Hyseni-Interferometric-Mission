"""Algoritmi hibrid: Simulated Annealing me lëvizje në hapësirën e pozicioneve.

Pozicionet e një sateliti në t = 0, 1, 2 varen linearisht nga gjendja e tij s:
q = M s, ku M (9 x 6) përmbledh rreshtat e pozicionit të tri STM-ve (të ndarë me
inflation_factor për t > 0). Vlerat singulare të M shkojnë nga ~50 deri në ~0.2:
një hap i vogël në s lëviz satelitin shumë në disa drejtime dhe fare pak në të
tjera, ndaj SA-ja bazë e nxjerr shpesh satelitin nga rrjeta.

Hibridi propozon ndryshimin direkt te pozicionet: zgjedh një zhvendosje e në
hapësirën 9D (p.sh. një qelizë në një bosht, në një kohë) dhe gjen me least squares
gjendjen që e realizon sa më mirë: s' = s + M^+ e, ku M^+ është pseudo-inversi
(llogaritet një herë, O(1) për propozim). Kështu çdo lëvizje e zhvendos satelitin
me afërsisht aq qeliza sa synohet, në të tri kohët. Pjesa tjetër (pranimi,
temperatura, vlerësimi O(N)) është e njëjta me Simulated Annealing.
"""

import numpy as np

from src.algorithms.common import Result
from src.algorithms.greedy import STATE_BOUND
from src.algorithms.simulated_annealing import simulated_annealing
from src.core.instances import Instance


def position_map(instance: Instance) -> np.ndarray:
    """Matrica M (9 x 6): pozicionet [t0; t1; t2] = M @ gjendja, si te ESA."""
    f = instance.inflation_factor
    stms = instance.stms
    return np.vstack([stms[0][:3], stms[1][:3] / f, stms[2][:3] / f])


class PositionProposer:
    """Propozon gjendje të reja përmes zhvendosjeve në hapësirën e pozicioneve.

    - shift_prob: zhvendos një koordinatë (kohë, bosht) me 1-3 qeliza;
    - jump_prob: pozicione krejt të reja në [-1, 1]^9 (projektuar me least squares);
    - përndryshe: zhvendosje gausiane në të 9 koordinatat, 0.1-3 qeliza.
    """

    def __init__(self, instance: Instance, shift_prob: float = 0.6, jump_prob: float = 0.1):
        self.pinv = np.linalg.pinv(position_map(instance))  # (6, 9)
        self.cell = 2.0 / instance.grid_size
        self.shift_prob = shift_prob
        self.jump_prob = jump_prob

    def __call__(self, state: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        u = rng.random()
        if u < self.jump_prob:
            new = self.pinv @ rng.uniform(-1, 1, size=9)
        else:
            if u < self.jump_prob + self.shift_prob:
                e = np.zeros(9)
                e[rng.integers(9)] = self.cell * rng.choice([-1, 1]) * rng.integers(1, 4)
            else:
                e = rng.normal(size=9) * self.cell * 10.0 ** rng.uniform(-1, 0.5)
            new = state + self.pinv @ e
        return np.clip(new, -STATE_BOUND, STATE_BOUND)


def hybrid(
    instance: Instance,
    rng: np.random.Generator,
    max_seconds: float | None = 60.0,
    max_evals: int | None = None,
    x0=None,
    **sa_options,
) -> Result:
    """SA me PositionProposer; parametrat e tjerë (t_start, t_end, ...) shkojnë te SA."""
    return simulated_annealing(
        instance,
        rng,
        max_seconds=max_seconds,
        max_evals=max_evals,
        x0=x0,
        proposer=PositionProposer(instance),
        name="hybrid",
        **sa_options,
    )
