"""Random search: niveli bazë me të cilin krahasohen të gjitha algoritmet e tjera.

Gjeneron zgjidhje të rastësishme brenda kufijve dhe mban më të mirën. Çdo
zgjidhje vlerësohet me vlerësuesin zyrtar të ESA-s, pa asnjë njohuri për
problemin. Kompleksiteti: O(S * T_eval) për S zgjidhje, ku T_eval = O(N + G^3)
është kostoja e një vlerësimi të plotë të ESA-s (rrjeta 3D dhe korrelacioni me FFT).
"""

import numpy as np

from src.algorithms.common import Result, Tracker
from src.core.instances import Instance


def random_search(
    instance: Instance,
    rng: np.random.Generator,
    max_evals: int | None = None,
    max_seconds: float | None = None,
    scale: float = 1.0,
) -> Result:
    """Kërkim i rastësishëm brenda kufijve të shumëzuar me `scale` (0 < scale <= 1).

    Me scale < 1 zgjidhjet mbeten më afër anijes nënë, ku satelitët ikin më rrallë
    nga rrjeta; scale = 1 është kërkimi plotësisht i rastësishëm.
    """
    lower, upper = instance.bounds()
    tracker = Tracker(max_evals, max_seconds)
    while not tracker.done():
        x = rng.uniform(lower, upper) * scale
        tracker.record(x, instance.score(x))
    return tracker.result("random_search", instance.name)
