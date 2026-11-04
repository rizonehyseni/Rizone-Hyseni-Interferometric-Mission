"""Pjesë të përbashkëta për të gjitha algoritmet: buxheti dhe ruajtja e rezultatit."""

import math
import time
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Result:
    """Rezultati i një ekzekutimi të një algoritmi në një instancë."""

    algorithm: str
    instance: str
    x: np.ndarray
    score: float
    evaluations: int
    seconds: float
    # (vlerësime, sekonda, rezultati më i mirë) sa herë gjendet përmirësim
    history: list[tuple[int, float, float]] = field(default_factory=list)


class Tracker:
    """Numëron vlerësimet, mban zgjidhjen më të mirë dhe kontrollon buxhetin."""

    def __init__(self, max_evals: int | None = None, max_seconds: float | None = None):
        if max_evals is None and max_seconds is None:
            raise ValueError("Duhet dhënë max_evals ose max_seconds.")
        self.max_evals = max_evals if max_evals is not None else math.inf
        self.max_seconds = max_seconds if max_seconds is not None else math.inf
        self.start = time.perf_counter()
        self.evaluations = 0
        self.best_score = -math.inf
        self.best_x = None
        self.history = []

    def elapsed(self) -> float:
        return time.perf_counter() - self.start

    def record(self, x, score: float) -> bool:
        """Regjistron një vlerësim; kthen True nëse është përmirësim."""
        self.evaluations += 1
        if score <= self.best_score:
            return False
        self.best_score = score
        self.best_x = np.array(x, dtype=float)
        self.history.append((self.evaluations, self.elapsed(), score))
        return True

    def count(self, n: int = 1) -> None:
        """Numëron vlerësime që s'japin zgjidhje të plotë (p.sh. kandidatët e B&B)."""
        self.evaluations += n



    def progress(self) -> float:
        """Sa është shpenzuar nga buxheti, në [0, 1] (vlerësime ose kohë, cilado më shumë)."""
        return min(1.0, max(self.evaluations / self.max_evals, self.elapsed() / self.max_seconds))

    def done(self) -> bool:
        return self.evaluations >= self.max_evals or self.elapsed() >= self.max_seconds

    def result(self, algorithm: str, instance: str) -> Result:
        return Result(
            algorithm=algorithm,
            instance=instance,
            x=self.best_x,
            score=self.best_score,
            evaluations=self.evaluations,
            seconds=self.elapsed(),
            history=self.history,
        )
