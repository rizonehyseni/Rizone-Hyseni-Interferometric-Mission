"""Matja empirike e kompleksitetit kohor të algoritmeve sipas numrit të satelitëve N.

    python -m src.experiments.complexity              # mat dhe vizaton (~5 min)
    python -m src.experiments.complexity --plot-only  # vetëm grafiku nga JSON-i

Instancat me N të ndryshëm ndërtohen nga large-observatory-in-dro (G = 21, të njëjtat
STM), duke ndryshuar vetëm numrin e satelitëve. Për çdo N matet:
  (a) kostoja e një hapi: një vlerësim i plotë i ESA-s, O(N + G^3), kundrejt një
      lëvizjeje të vlerësuesit inkremental, O(N);
  (b) koha e çdo algoritmi për një sasi pune fikse (WORKLOAD).
Branch & Bound është eksponencial dhe nuk matet në N të mëdha: grafiku tregon numrin
teorik të nëngrupeve C(C, N) dhe vlerësimet e matura te instanca tiny (N = 5).

Shkruan results/complexity.json dhe analysis/figures/complexity.png.
"""

import argparse
import copy
import json
import math
import statistics
import time
from pathlib import Path

import numpy as np

from src.core.evaluator import IncrementalEvaluator
from src.core.instances import Instance, load_instance
from src.experiments.run import RESULTS_DIR
from src.experiments.summarize import COLORS, FIGURES_DIR, GRID, LABELS, MUTED, ROOT, SURFACE, TEXT, _style

DATA_PATH = ROOT / "results" / "complexity.json"
SIZES = [5, 10, 20, 40, 80, 160]
REPEATS = 3
# Sasia fikse e punës për çdo algoritëm (e njëjtë për çdo N).
WORKLOAD = {
    "random_search": {"max_evals": 50},
    "greedy": {"candidates": 20},
    "simulated_annealing": {"max_evals": 1000},
    "hybrid": {"max_evals": 1000},
    "cma_es": {"max_evals": 200},
}
BIG_O = {
    "random_search": "O(S·(N + G³))",
    "greedy": "O(N²·K)",
    "simulated_annealing": "O(N) për hap",
    "hybrid": "O(N) për hap",
    "cma_es": "O(λ·(N + G³) + n²)",
}
BNB_CANDIDATES = 3000  # rreth 3000 kandidatë mbeten pas filtrimit te tiny


def scaled_instance(n_sat: int, base: str = "large-observatory-in-dro") -> Instance:
    """Instanca `base` me `n_sat` satelitë; STM-të dhe rrjeta mbeten të njëjta."""
    inst = load_instance(base)
    udp = copy.copy(inst.udp)
    udp.n_sat = n_sat
    return Instance(f"{base}-N{n_sat}", n_sat, inst.grid_size, inst.inflation_factor, inst.stms, udp)


def start_point(instance: Instance, rng: np.random.Generator) -> np.ndarray:
    """Zgjidhje e vogël e rastësishme, me satelitët pranë anijes (brenda rrjetës)."""
    lower, upper = instance.bounds()
    return rng.uniform(lower, upper) * 0.02


def _median_time(fn, repeats: int) -> float:
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def step_costs(instance: Instance, rng: np.random.Generator, steps: int = 200) -> dict:
    """Koha mesatare (s) e një vlerësimi të ESA-s dhe e një lëvizjeje inkrementale."""
    x = start_point(instance, rng)
    esa = _median_time(lambda: [instance.score(x) for _ in range(steps)], REPEATS) / steps
    ev = IncrementalEvaluator(instance, x)
    states = ev.states.copy()
    moves = rng.integers(instance.n_sat, size=steps)

    def run_moves():
        for s in moves:
            ev.move(s, states[s] * 1.01)

    move = _median_time(run_moves, REPEATS) / steps
    return {"esa_eval": esa, "incremental_move": move}


def algorithm_time(name: str, instance: Instance, rng: np.random.Generator, workload: dict) -> float:
    """Koha (s) e algoritmit `name` për sasinë e punës `workload`."""
    from src.algorithms import cma_es, greedy, hybrid, random_search, simulated_annealing

    x0 = start_point(instance, rng)
    calls = {
        "random_search": lambda: random_search.random_search(instance, rng, scale=0.1, **workload),
        "greedy": lambda: greedy.greedy(instance, rng, **workload),
        "simulated_annealing": lambda: simulated_annealing.simulated_annealing(
            instance, rng, max_seconds=None, x0=x0, **workload),
        "hybrid": lambda: hybrid.hybrid(instance, rng, max_seconds=None, x0=x0, **workload),
        "cma_es": lambda: cma_es.cma_es(instance, rng, max_seconds=None, **workload),
    }
    return _median_time(calls[name], REPEATS)


def log10_comb(n: int, k: int) -> float:
    """log10 i C(n, k), pa e llogaritur numrin e madh."""
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(10)


def bnb_measured(runs_dir: Path = RESULTS_DIR) -> float | None:
    """Mesatarja e vlerësimeve të B&B te tiny, nga results/runs (nëse ekzistojnë)."""
    files = sorted((runs_dir / "tiny-observatory-in-dro" / "branch_and_bound").glob("seed_*.json"))
    if not files:
        return None
    return statistics.fmean(json.loads(f.read_text())["evaluations"] for f in files)


def measure(sizes=SIZES, workload=WORKLOAD, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    data = {"sizes": list(sizes), "grid_size": load_instance("large-observatory-in-dro").grid_size,
            "workload": workload, "steps": [], "algorithms": {a: [] for a in workload}}
    for n in sizes:
        inst = scaled_instance(n)
        data["steps"].append(step_costs(inst, rng))
        for name, work in workload.items():
            data["algorithms"][name].append(algorithm_time(name, inst, rng, work))
        print(f"N = {n:>3}: " + ", ".join(f"{a} {data['algorithms'][a][-1]:.3f} s" for a in workload))
    data["bnb_measured_evaluations"] = bnb_measured()
    return data


def plot(data: dict, out_dir: Path = FIGURES_DIR) -> Path:
    import matplotlib.pyplot as plt

    sizes = np.array(data["sizes"])
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), facecolor=SURFACE)

    # (a) Kostoja e një hapi.
    ax = axes[0]
    _style(ax)
    esa = np.array([s["esa_eval"] for s in data["steps"]]) * 1e3
    inc = np.array([s["incremental_move"] for s in data["steps"]]) * 1e3
    ax.plot(sizes, esa, color=MUTED, linewidth=2, linestyle="--", marker="o", markersize=7,
            markeredgecolor=SURFACE, markeredgewidth=2, label="Vlerësimi i plotë i ESA-s, O(N + G³)")
    ax.plot(sizes, inc, color=TEXT, linewidth=2, marker="o", markersize=7,
            markeredgecolor=SURFACE, markeredgewidth=2, label="Lëvizja inkrementale, O(N)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_yticks([0.1, 0.2, 0.5, 1, 2, 5], ["0.1", "0.2", "0.5", "1", "2", "5"])
    ax.set_ylim(0.1, 5)
    k = len(sizes) // 2
    ax.annotate(f"≈ {esa[k] / inc[k]:.0f}× më shpejt", (sizes[k], np.sqrt(esa[k] * inc[k])), ha="center",
                va="center", color=TEXT, fontsize=9, backgroundcolor=SURFACE)
    ax.set_title("(a) Kostoja e një hapi", color=TEXT, fontsize=11, loc="left")
    ax.set_ylabel("Koha për hap (ms)", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=8, labelcolor=TEXT, loc="upper left")

    # (b) Koha e algoritmeve për punë fikse.
    ax = axes[1]
    _style(ax)
    for name, times in data["algorithms"].items():
        ax.plot(sizes, times, color=COLORS[name], linewidth=2, marker="o", markersize=7,
                markeredgecolor=SURFACE, markeredgewidth=2, label=f"{LABELS[name]}  {BIG_O[name]}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("(b) Koha e algoritmeve për punë fikse", color=TEXT, fontsize=11, loc="left")
    ax.set_ylabel("Koha (s)", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=8, labelcolor=TEXT, loc="upper left")

    for ax in axes[:2]:
        ax.set_xticks(sizes, [str(n) for n in sizes])
        ax.minorticks_off()
        ax.set_xlabel(f"Numri i satelitëve N (rrjeta G = {data['grid_size']})", color=MUTED, fontsize=9)
        ax.grid(axis="x", color=GRID, linewidth=1)

    # (c) Branch & Bound: rasti më i keq teorik dhe matja te tiny.
    ax = axes[2]
    _style(ax)
    ns = np.arange(1, 41)
    worst = np.array([log10_comb(BNB_CANDIDATES, int(n)) for n in ns])
    color = COLORS["branch_and_bound"]
    ax.plot(ns, worst, color=color, linewidth=2, label=f"Rasti më i keq: C({BNB_CANDIDATES}, N) nëngrupe (C = kandidatët te tiny)")
    ax.annotate(f"N = 40: ≈ $10^{{{worst[-1]:.0f}}}$", (ns[-1], worst[-1]), xytext=(-6, -16),
                textcoords="offset points", ha="right", color=TEXT, fontsize=9)
    measured = data.get("bnb_measured_evaluations")
    if measured:
        ax.scatter([5], [math.log10(measured)], s=64, color=color, edgecolors=SURFACE, linewidths=2,
                   zorder=3, marker="D", label="E matur te tiny (N = 5), me prerje")
        ax.annotate(f"{measured:,.0f} vlerësime në vend të ≈ $10^{{{log10_comb(BNB_CANDIDATES, 5):.0f}}}$",
                    (5, math.log10(measured)), xytext=(10, 0), textcoords="offset points",
                    color=TEXT, fontsize=9, va="center")
    ax.set_title("(c) Branch & Bound: rritje eksponenciale", color=TEXT, fontsize=11, loc="left")
    ax.set_xlabel("Numri i satelitëve N", color=MUTED, fontsize=9)
    ax.set_ylabel("log₁₀(numri i nyjeve)", color=MUTED, fontsize=9)
    ax.set_xlim(0, 41)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8, labelcolor=TEXT, loc="upper left")

    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "complexity.png"
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plot-only", action="store_true", help="vizato nga JSON-i ekzistues")
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--figures", type=Path, default=FIGURES_DIR)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    if args.plot_only:
        data = json.loads(args.data.read_text())
    else:
        data = measure(seed=args.seed)
        args.data.parent.mkdir(parents=True, exist_ok=True)
        args.data.write_text(json.dumps(data, indent=2))
        print(f"Të dhënat: {args.data}")
    print(f"Grafiku: {plot(data, args.figures)}")


if __name__ == "__main__":
    main()
