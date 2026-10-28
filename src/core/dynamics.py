"""Nga vektori i vendimit x te pozicionet dhe qelizat e satelitëve në rrjetë.

Llogaritjet ndjekin hap pas hapi `fitness_impl` të ESA-s (problems/golomb_*.py),
që qelizat të dalin identike me ato të vlerësuesit zyrtar.
"""

import numpy as np

from src.core.instances import Instance


def decode(x, n_sat: int) -> np.ndarray:
    """Kthen x (gjatësi 6N) në matricë (N, 6): [x, y, z, vx, vy, vz] për satelit."""
    return np.asarray(x, dtype=float).reshape(6, n_sat).T


def positions(instance: Instance, states: np.ndarray) -> np.ndarray:
    """Pozicionet relative në t = 0, 1, 2 periudha, forma (3, n, 3).

    Pozicionet për t > 0 pjesëtohen me inflation_factor, si te ESA.
    """
    sf = instance.udp.scaling_factor
    d_ic = states * sf
    result = []
    for k, stm in enumerate(instance.stms):
        p = (stm @ d_ic.T).T[:, :3] / sf
        if k != 0:
            p = p / instance.inflation_factor
        result.append(p)
    return np.array(result)


def to_cells(points: np.ndarray, grid_size: int) -> tuple[np.ndarray, np.ndarray]:
    """Kthen pozicionet në qeliza të rrjetës G x G x G.

    Kthen (cells, inside): cells ka indekset e plota (i, j, k) dhe inside tregon
    cilët satelitë janë brenda (-1, 1) në të tri boshtet. Qelizat e satelitëve
    jashtë rrjetës nuk kanë kuptim dhe duhen injoruar.
    """
    inside = (points.max(axis=-1) < 1) & (points.min(axis=-1) > -1)
    cells = (points * grid_size / 2 + int(grid_size / 2)).astype(int)
    return cells, inside


def cells(instance: Instance, x) -> tuple[np.ndarray, np.ndarray]:
    """Qelizat (3, N, 3) dhe maska inside (3, N) për të gjithë satelitët e x."""
    states = decode(x, instance.n_sat)
    return to_cells(positions(instance, states), instance.grid_size)


def satellite_cells(instance: Instance, state) -> tuple[np.ndarray, np.ndarray]:
    """Qelizat (3, 3) dhe inside (3,) për një satelit të vetëm (6 vlera).

    Përdoret nga vlerësuesi inkremental kur lëviz vetëm një satelit.
    """
    states = np.asarray(state, dtype=float).reshape(1, 6)
    c, inside = to_cells(positions(instance, states), instance.grid_size)
    return c[:, 0, :], inside[:, 0]
