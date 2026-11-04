"""Ekzekuton algoritmet në instancat me disa seed dhe ruan çdo rezultat si JSON.

Shembull (të gjitha algoritmet, 10 seed, 60 s për ekzekutim, 4 procese paralele):

    python -m src.experiments.run --seeds 10 --seconds 60 --workers 4

Çdo ekzekutim ruhet te results/runs/<instanca>/<algoritmi>/seed_<k>.json. Skedarët
që ekzistojnë anashkalohen, ndaj një ekzekutim i ndërprerë vazhdon aty ku mbeti.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import numpy as np

RESULTS_DIR = Path(__file__).resolve().parents[2] / "results" / "runs"

# Algoritmet dhe instancat ku ekzekutohen; B&B vetëm te tiny.
ALGORITHMS = {
    "random_search": None,
    "greedy": None,
    "branch_and_bound": ["tiny-observatory-in-dro"],
    "simulated_annealing": None,
    "hybrid": None,
    "cma_es": None,
}


def solve(algorithm: str, instance, rng: np.random.Generator, seconds: float):
    """Thërret algoritmin me buxhetin `seconds` dhe parametrat e tij standardë.

    SA dhe hibridi fillojnë nga Greedy brenda të njëjtit buxhet (~5 s te instancat
    e mëdha), ndaj buxhetet shumë të shkurtra u lënë pak kohë për vetë kërkimin.
    """
    from src.algorithms import (
        branch_and_bound,
        cma_es,
        greedy,
        hybrid,
        random_search,
        simulated_annealing,
    )

    if algorithm == "random_search":
        return random_search.random_search(instance, rng, max_seconds=seconds, scale=0.1)
    if algorithm == "greedy":
        return greedy.greedy(instance, rng, candidates=1000, max_seconds=seconds)
    if algorithm == "branch_and_bound":
        return branch_and_bound.branch_and_bound(instance, rng, max_seconds=seconds)
    if algorithm == "simulated_annealing":
        return simulated_annealing.simulated_annealing(instance, rng, max_seconds=seconds)
    if algorithm == "hybrid":
        return hybrid.hybrid(instance, rng, max_seconds=seconds)
    if algorithm == "cma_es":
        return cma_es.cma_es(instance, rng, max_seconds=seconds)
    raise ValueError(f"Algoritëm i panjohur '{algorithm}'.")


def run_path(out_dir: Path, instance: str, algorithm: str, seed: int) -> Path:
    return out_dir / instance / algorithm / f"seed_{seed}.json"


def run_one(algorithm: str, instance_name: str, seed: int, seconds: float, out_dir: Path) -> Path:
    """Një ekzekutim; rezultati verifikohet me ESA-n para se të ruhet."""
    from src.core.instances import load_instance

    instance = load_instance(instance_name)
    result = solve(algorithm, instance, np.random.default_rng(seed), seconds)
    record = asdict(result)
    record["x"] = np.asarray(result.x).tolist()
    record["seed"] = seed
    record["budget_seconds"] = seconds
    record["esa_score"] = instance.score(result.x)
    path = run_path(out_dir, instance_name, algorithm, seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record))
    return path


def planned_runs(algorithms, instances, seeds):
    for algorithm in algorithms:
        for instance in instances:
            if ALGORITHMS[algorithm] is None or instance in ALGORITHMS[algorithm]:
                for seed in seeds:
                    yield algorithm, instance, seed


def main(argv=None):
    from src.core.instances import INSTANCE_FILES

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--algorithms", nargs="+", default=list(ALGORITHMS), choices=list(ALGORITHMS))
    parser.add_argument("--instances", nargs="+", default=list(INSTANCE_FILES), choices=list(INSTANCE_FILES))
    parser.add_argument("--seeds", type=int, default=10, help="seed 0, 1, ..., seeds-1")
    parser.add_argument("--seconds", type=float, default=60.0, help="buxheti për ekzekutim")
    # Një proces për bërthamë fizike, që buxheti në sekonda të jetë i krahasueshëm.
    parser.add_argument("--workers", type=int, default=max(1, os.cpu_count() // 2))
    parser.add_argument("--out", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    todo = [
        run for run in planned_runs(args.algorithms, args.instances, range(args.seeds))
        if not run_path(args.out, run[1], run[0], run[2]).exists()
    ]
    print(f"{len(todo)} ekzekutime, {args.seconds:g} s secili, {args.workers} procese")
    with ProcessPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_one, a, i, s, args.seconds, args.out) for a, i, s in todo]
        for k, future in enumerate(futures, 1):
            print(f"[{k}/{len(todo)}] {future.result()}")


if __name__ == "__main__":
    main()
