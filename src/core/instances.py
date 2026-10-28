"""Ngarkimi i tri instancave të problemit nga kodi zyrtar i ESA-s."""

import importlib.util
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

PROBLEMS_DIR = Path(__file__).resolve().parents[2] / "problems"

INSTANCE_FILES = {
    "tiny-observatory-in-dro": "golomb_simple.py",
    "large-observatory-in-dro": "golomb_medium.py",
    "large-observatory-in-halo": "golomb_hard.py",
}


@dataclass(frozen=True)
class Instance:
    """Parametrat e një instance dhe vlerësuesi zyrtar i ESA-s (udp)."""

    name: str
    n_sat: int
    grid_size: int
    inflation_factor: float
    stms: np.ndarray  # forma (3, 6, 6): STM për t = 0, 1, 2 periudha
    udp: object

    @property
    def dimension(self) -> int:
        """Gjatësia e vektorit të vendimit x (6 vlera për satelit)."""
        return 6 * self.n_sat

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        """Kufijtë e poshtëm dhe të sipërm për çdo komponent të x."""
        lower, upper = self.udp.get_bounds()
        return np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)

    def score(self, x) -> float:
        """Rezultati sipas ESA-s (më i madh = më mirë)."""
        return -self.udp.fitness(x)[0]


def _import_esa_module(filename: str):
    path = PROBLEMS_DIR / filename
    spec = importlib.util.spec_from_file_location(f"esa_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=None)
def load_instance(name: str) -> Instance:
    """Kthen instancën me emrin e dhënë; ngarkohet vetëm një herë."""
    if name not in INSTANCE_FILES:
        raise ValueError(
            f"Instancë e panjohur '{name}'. Opsionet: {list(INSTANCE_FILES)}"
        )
    udp = _import_esa_module(INSTANCE_FILES[name]).udp
    stms = np.array(udp.stms, dtype=float)
    stms.setflags(write=False)
    return Instance(
        name=name,
        n_sat=udp.n_sat,
        grid_size=udp.grid_size,
        inflation_factor=udp.inflation_factor,
        stms=stms,
        udp=udp,
    )
