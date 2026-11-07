"""Vlerësuesi inkremental: rezultati përditësohet në O(N) kur lëviz një satelit.

Për çdo kohë k (3) dhe plan p (XY, XZ, YZ) mbajmë një numërues `diff` me
madhësi (2G-1)^2: diff[d] = numri i çifteve të renditura (i, j) të satelitëve
brenda rrjetës me pika_i - pika_j = d. Fill factor-i i planit është numri i
vlerave jo zero në diff, i ndarë me (2G-1)^2. Satelitët që bien në të njëjtën
pikë nuk krijojnë baseline të reja, sepse japin të njëjtat diferenca.

Kur lëviz satelit s, ndryshojnë vetëm çiftet që e përmbajnë s: hiqen 2(N-1)+1
diferencat e vjetra dhe shtohen të rejat, pra O(N) në vend të O(N^2).
"""

import numpy as np

from src.core.dynamics import cells, decode, satellite_cells
from src.core.instances import Instance

# Boshtet e dy koordinatave të çdo plani: XY, XZ, YZ.
PLANE_A = np.array([0, 0, 1])
PLANE_B = np.array([1, 2, 2])


class IncrementalEvaluator:
    """Mban gjendjen e një zgjidhjeje dhe numëruesit e baseline-ve."""

    def __init__(self, instance: Instance, x):
        self.instance = instance
        self.n_sat = instance.n_sat
        g = instance.grid_size
        self.width = 2 * g - 1
        self.area = self.width ** 2
        self.offset = g - 1
        # Fillimi i bllokut të diff për çdo (kohë k, plan p): (3k + p) * area.
        self._base = np.arange(9).reshape(3, 1, 3) * self.area
        self.set_solution(x)

    def set_solution(self, x) -> float:
        """Ndërton numëruesit nga e para për zgjidhjen x, në O(N^2)."""
        self.states = decode(x, self.n_sat).copy()
        self.cells, self.inside = cells(self.instance, x)
        self.diff = np.zeros(9 * self.area, dtype=np.int32)  # 3 kohë x 3 plane
        self.nonzero = np.zeros(9, dtype=np.int64)
        placed = np.zeros_like(self.inside)
        for s in range(self.n_sat):
            self._update(self.cells[:, s], self.inside[:, s], placed, +1)
            placed[:, s] = self.inside[:, s]
        return self.score

    @property
    def score(self) -> float:
        """Rezultati sipas ESA-s: më i keqi nga tri kohët (shuma e 3 planeve)."""
        return self.nonzero.reshape(3, 3).sum(axis=1).min() / self.area


    @property
    def total(self) -> float:
        """Shuma e fill factor-ëve në të tri kohët; përdoret për të ndarë barazimet."""
        return self.nonzero.sum() / self.area

    @property
    def time_values(self) -> np.ndarray:
        """Shuma e fill factor-ëve të tri planeve për secilën kohë t = 0, 1, 2."""
        return self.nonzero.reshape(3, 3).sum(axis=1) / self.area

    def move(self, s: int, state) -> float:
        """Lëviz satelitin s në gjendjen e re (6 vlera) dhe kthen rezultatin e ri."""
        others = self.inside.copy()
        others[:, s] = False
        self._update(self.cells[:, s], self.inside[:, s], others, -1)
        new_cells, new_inside = satellite_cells(self.instance, state)
        self._update(new_cells, new_inside, others, +1)
        self.states[s] = state
        self.cells[:, s] = new_cells
        self.inside[:, s] = new_inside
        return self.score

    def solution(self) -> np.ndarray:
        """Vektori x i zgjidhjes aktuale, në formatin e ESA-s."""
        return self.states.T.reshape(-1).copy()

    def _update(self, cell_s, inside_s, others, sign):
        """Shton (sign=+1) ose heq (sign=-1) diferencat e satelitit s me `others`."""
        idx = self._pair_indices(cell_s, inside_s, others)
        keys, counts = np.unique(idx, return_counts=True)
        before = self.diff[keys]
        self.diff[keys] = before + sign * counts
        if sign > 0:
            changed = keys[before == 0]
            self.nonzero += np.bincount(changed // self.area, minlength=9)
        else:
            changed = keys[self.diff[keys] == 0]
            self.nonzero -= np.bincount(changed // self.area, minlength=9)

    def _pair_indices(self, cell_s, inside_s, others):
        """Indekset (në diff) të diferencave mes satelitit s dhe satelitëve `others`.

        Llogaritet njëherësh për të tri kohët dhe të tri planet, pa cikle Python.
        """
        w, off = self.width, self.offset
        da = cell_s[:, None, PLANE_A] - self.cells[:, :, PLANE_A]  # (3, N, 3 plane)
        db = cell_s[:, None, PLANE_B] - self.cells[:, :, PLANE_B]
        mask = others & inside_s[:, None]  # çiftet që ekzistojnë në kohën k
        forward = (self._base + (da + off) * w + (db + off))[mask]
        backward = (self._base + (off - da) * w + (off - db))[mask]
        zero = (self._base[:, 0, :] + off * w + off)[inside_s]  # çifti (s, s)
        return np.concatenate([forward.ravel(), backward.ravel(), zero.ravel()])
