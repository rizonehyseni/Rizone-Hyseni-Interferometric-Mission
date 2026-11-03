"""Branch & Bound për instancën e vogël.

1. Kandidatët: mostra gjendjesh të rastësishme; mbahen vetëm ato që mbeten në
   rrjetë në të tri kohët, një për çdo "nënshkrim" (qelizat në t = 0, 1, 2).
2. Kërkimi: pemë DFS ku çdo nivel shton një satelit nga kandidatët. Nëngrupet
   numërohen vetëm një herë (fëmijët zgjedhin vetëm nga kandidatët pas prindit).
3. Kufiri: me m satelitë të zgjedhur dhe r = N - m të mbetur, një plan me D
   baseline mund të fitojë maksimumi 2rm + r(r-1) të reja (çdo çift i ri jep dy
   diferenca). Dega pritet nëse kufiri i rezultatit s'e kalon më të mirin e deritanishëm.
4. Forward checking: para se të zbresë, çdo nyje vlerëson njëherësh (numpy) të
   gjithë kandidatët e mbetur, heq ata që s'e kalojnë kufirin dhe i rendit sipas
   rezultatit, që zgjidhjet e mira të gjenden herët.

Kërkimi është ekzakt mbi bashkësinë e kandidatëve. Kur rezultati arrin kufirin
teorik 3(N(N-1)+1)/(2G-1)^2, zgjidhja është optimale globalisht dhe kërkimi ndalon.
"""

import numpy as np

from src.algorithms.common import Result, Tracker
from src.algorithms.greedy import STATE_BOUND
from src.core.dynamics import positions, to_cells
from src.core.instances import Instance

PLANE_A = [0, 0, 1]
PLANE_B = [1, 2, 2]


def candidate_states(instance: Instance, rng: np.random.Generator, samples: int):
    """Gjendje që mbeten në rrjetë në t = 0, 1, 2, një për çdo nënshkrim qelizash.

    Kthen (states (S, 6), points (S, 9, 2)): points janë koordinatat e satelitit
    në 9 planet (3 kohë x XY, XZ, YZ), me indeks 3k + p.
    """
    scale = 10.0 ** rng.uniform(-3, 0, size=(samples, 1))
    states = rng.uniform(-STATE_BOUND, STATE_BOUND, size=(samples, 6)) * scale
    cells, inside = to_cells(positions(instance, states), instance.grid_size)
    keep = inside.all(axis=0)
    states, cells = states[keep], cells[:, keep].transpose(1, 0, 2)  # (S, 3, 3)
    _, first = np.unique(cells.reshape(len(cells), -1), axis=0, return_index=True)
    first.sort()
    states, cells = states[first], cells[first]
    points = np.stack([cells[:, :, PLANE_A], cells[:, :, PLANE_B]], axis=-1)
    return states, points.reshape(len(states), 9, 2)


class _Search:
    def __init__(self, instance: Instance, states, points, tracker: Tracker):
        g = instance.grid_size
        self.instance = instance
        self.n = instance.n_sat
        self.states, self.points = states, points
        self.width, self.offset = 2 * g - 1, g - 1
        self.area = self.width ** 2
        self.max_score = 3 * min(self.area, self.n * (self.n - 1) + 1) / self.area
        self.tracker = tracker
        self.count = np.zeros((9, self.area), dtype=np.int32)
        self.distinct = np.zeros(9, dtype=np.int64)
        self.chosen = []

    def _codes(self, cand):
        """Kodet e diferencave të reja (n, 9, 2m+1) që sjell secili kandidat."""
        w, off = self.width, self.offset
        zero = np.full((len(cand), 9, 1), off * w + off)
        if not self.chosen:
            return zero
        d = self.points[cand][:, None] - self.points[self.chosen][None]  # (n, m, 9, 2)
        fwd = (d[..., 0] + off) * w + (d[..., 1] + off)
        bwd = (off - d[..., 0]) * w + (off - d[..., 1])
        return np.concatenate([fwd.transpose(0, 2, 1), bwd.transpose(0, 2, 1), zero], axis=2)

    def _new_distinct(self, codes):
        """Sa baseline të reja (që s'ekzistojnë ende) shton secili kandidat në çdo plan."""
        s = np.sort(codes, axis=2)
        first = np.ones(s.shape, dtype=bool)
        first[:, :, 1:] = s[:, :, 1:] != s[:, :, :-1]
        unused = self.count[np.arange(9)[None, :, None], s] == 0
        return (first & unused).sum(axis=2)

    def _scores(self, distinct, m):
        """Rezultati dhe kufiri i sipërm, për m satelitë me `distinct` baseline (.., 9)."""
        r = self.n - m
        upper = np.minimum(self.area, distinct + 2 * r * m + r * (r - 1))
        score = distinct.reshape(-1, 3, 3).sum(axis=2).min(axis=1) / self.area
        bound = upper.reshape(-1, 3, 3).sum(axis=2).min(axis=1) / self.area
        return score, bound

    def _apply(self, codes, sign):
        np.add.at(self.count, (np.arange(9)[:, None], codes), sign)

    def _solution(self):
        # Satelitët e pavendosur vendosen mbi të parin: nuk shtojnë baseline.
        states = np.repeat(self.states[self.chosen[:1]], self.n, axis=0)
        states[: len(self.chosen)] = self.states[self.chosen]
        return states.T.reshape(-1)

    def run(self, domain):
        if self.tracker.done() or self.tracker.best_score >= self.max_score:
            return
        m = len(self.chosen) + 1
        codes = self._codes(domain)
        new = self._new_distinct(codes)
        score, bound = self._scores(self.distinct + new, m)
        self.tracker.count(len(domain))
        keep = bound > self.tracker.best_score
        order = np.argsort(-score[keep], kind="stable")
        domain, codes, new, score = (a[keep][order] for a in (domain, codes, new, score))
        for i, c in enumerate(domain):
            if score[i] <= self.tracker.best_score and m == self.n:
                break  # nyjet e mëtejshme të këtij niveli s'japin përmirësim
            self.chosen.append(c)
            self._apply(codes[i], +1)
            self.distinct += new[i]
            if score[i] > self.tracker.best_score:
                self.tracker.record(self._solution(), float(score[i]))
            if m < self.n:
                self.run(domain[i + 1:])
            self.distinct -= new[i]
            self._apply(codes[i], -1)
            self.chosen.pop()
            if self.tracker.done() or self.tracker.best_score >= self.max_score:
                return


def branch_and_bound(
    instance: Instance,
    rng: np.random.Generator,
    samples: int = 200_000,
    max_seconds: float = 60.0,
) -> Result:
    """Kërkim Branch & Bound mbi kandidatët; ndalon te kufiri teorik ose te buxheti."""
    tracker = Tracker(max_seconds=max_seconds)
    states, points = candidate_states(instance, rng, samples)
    search = _Search(instance, states, points, tracker)
    search.run(np.arange(len(states)))
    return tracker.result("branch_and_bound", instance.name)
