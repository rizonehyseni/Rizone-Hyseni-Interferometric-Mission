"""Rinxehja e përsëritur (iterated reheating) e hibridit nga një zgjidhje e mirë.

Kur hibridi ftohet, ngec në një optimum lokal. Në çdo raund, `workers` procese e
nisin hibridin nga zgjidhja më e mirë me temperaturë të ulët (3 -> 0.1 baseline) dhe
konfigurime të ndryshme; zgjidhja më e mirë e raundit bëhet pikënisja e raundit
tjetër. Shembull (4 raunde x 5 min, 4 procese):

    python -m src.experiments.reheat --instance large-observatory-in-dro \\
        --start results/long/large-observatory-in-dro/hybrid --rounds 4 --seconds 300

Fituesi i çdo raundi ruhet te results/reheat/<instanca>/round_<k>.json.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "reheat"

# Konfigurimet e proceseve të një raundi, me radhë (përsëriten nëse ka më shumë procese).
CONFIGS = [
    {"energy": "soft_min", "t_start": 3.0, "t_end": 0.1},
    {"energy": "soft_min", "t_start": 3.0, "t_end": 0.1},
    {"energy": "total", "t_start": 3.0, "t_end": 0.1},
    {"energy": "soft_min", "t_start": 1.0, "t_end": 0.05},
]


def load_start(path: Path) -> dict:
    """Rezultati më i mirë nga një skedar JSON ose nga të gjithë JSON-at e një dosjeje."""
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    if not files:
        raise SystemExit(f"Nuk u gjet asnjë rezultat te {path}.")
    return max((json.loads(f.read_text()) for f in files), key=lambda r: r["esa_score"])


def reheat_one(instance_name: str, x0: list, seed: int, config: dict, seconds: float) -> dict:
    """Një rinxehje e hibridit nga x0; rezultati verifikohet me ESA-n."""
    from src.algorithms.hybrid import hybrid
    from src.core.instances import load_instance

    instance = load_instance(instance_name)
    result = hybrid(instance, np.random.default_rng(seed), max_seconds=seconds, x0=np.array(x0), **config)
    record = asdict(result)
    record["algorithm"] = "hybrid_reheat"
    record["x"] = np.asarray(result.x).tolist()
    record["seed"] = seed
    record["config"] = config
    record["budget_seconds"] = seconds
    record["esa_score"] = instance.score(result.x)
    return record


def main(argv=None):
    from src.core.instances import INSTANCE_FILES

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--instance", required=True, choices=list(INSTANCE_FILES))
    parser.add_argument("--start", type=Path, required=True, help="skedar JSON ose dosje me rezultate")
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--seconds", type=float, default=300.0, help="buxheti i çdo procesi në një raund")
    parser.add_argument("--workers", type=int, default=max(1, os.cpu_count() // 2))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    args = parser.parse_args(argv)

    best = load_start(args.start)
    print(f"Fillimi: {best['esa_score']:.4f}")
    out = args.out / args.instance
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        for k in range(1, args.rounds + 1):
            seeds = [args.seed + (k - 1) * args.workers + i for i in range(args.workers)]
            configs = [CONFIGS[i % len(CONFIGS)] for i in range(args.workers)]
            futures = [pool.submit(reheat_one, args.instance, best["x"], s, c, args.seconds) for s, c in zip(seeds, configs)]
            winner = max((f.result() for f in futures), key=lambda r: r["esa_score"])
            if winner["esa_score"] > best["esa_score"]:
                best = winner
            best["round"] = k
            (out / f"round_{k}.json").write_text(json.dumps(best))
            print(f"Raundi {k}: {best['esa_score']:.4f}")


if __name__ == "__main__":
    main()
