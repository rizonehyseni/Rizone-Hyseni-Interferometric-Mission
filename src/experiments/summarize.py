"""Përmbledh rezultatet e results/runs në tabela dhe grafikë për raportin.

    python -m src.experiments.summarize

Shkruan results/summary.csv, results/summary.md dhe grafikët te analysis/figures/:
konvergjenca (mediana e seed-eve sipas kohës) dhe score-i përfundimtar i çdo seed-i.
"""

import argparse
import csv
import json
import statistics
import warnings
from pathlib import Path

import numpy as np

from src.experiments.leaderboard import LEADERBOARD, rank
from src.experiments.run import ALGORITHMS, RESULTS_DIR

ROOT = Path(__file__).resolve().parents[2]
FIGURES_DIR = ROOT / "analysis" / "figures"

INSTANCES = list(LEADERBOARD)
LABELS = {
    "random_search": "Random search",
    "greedy": "Greedy",
    "branch_and_bound": "Branch & Bound",
    "simulated_annealing": "Simulated Annealing",
    "hybrid": "Hibridi",
    "cma_es": "CMA-ES",
}
# Ngjyra fikse për çdo algoritëm (renditja e paletës së validuar, kurrë ciklike).
COLORS = {
    "random_search": "#2a78d6",
    "greedy": "#eb6834",
    "branch_and_bound": "#1baf7a",
    "simulated_annealing": "#eda100",
    "hybrid": "#e87ba4",
    "cma_es": "#008300",
}
TEXT, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def load_runs(runs_dir: Path) -> dict:
    """{(instanca, algoritmi): [rekorde]} nga skedarët seed_<k>.json."""
    runs = {}
    for path in sorted(runs_dir.glob("*/*/seed_*.json")):
        record = json.loads(path.read_text())
        runs.setdefault((record["instance"], record["algorithm"]), []).append(record)
    return runs


def summary_rows(runs: dict) -> list[dict]:
    rows = []
    for instance in INSTANCES:
        for algorithm in ALGORITHMS:
            records = runs.get((instance, algorithm))
            if not records:
                continue
            scores = [r["esa_score"] for r in records]
            best = max(scores)
            rows.append({
                "instance": instance,
                "algorithm": algorithm,
                "runs": len(scores),
                "best": best,
                "mean": statistics.fmean(scores),
                "std": statistics.stdev(scores) if len(scores) > 1 else 0.0,
                "evaluations": statistics.fmean(r["evaluations"] for r in records),
                "seconds": statistics.fmean(r["seconds"] for r in records),
                "rank_best": rank(instance, best),
                "teams": len(LEADERBOARD[instance]),
            })
    return rows


def write_tables(rows: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = []
    for instance in INSTANCES:
        group = [r for r in rows if r["instance"] == instance]
        if not group:
            continue
        top = max(LEADERBOARD[instance].values())
        lines += [
            f"### {instance} (vendi 1 në leaderboard: {top:.3f})",
            "",
            "| Algoritmi | Seed | Më i miri | Mesatarja ± std | Vlerësime | Vendi |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for r in group:
            lines.append(
                f"| {LABELS[r['algorithm']]} | {r['runs']} | {r['best']:.4f} | "
                f"{r['mean']:.4f} ± {r['std']:.4f} | {r['evaluations']:,.0f} | "
                f"{r['rank_best']} / {r['teams'] + 1} |"
            )
        lines.append("")
    (out_dir / "summary.md").write_text("\n".join(lines))


def best_so_far(record: dict, grid: np.ndarray) -> np.ndarray:
    """Score-i më i mirë deri në çdo moment të `grid`; NaN para vlerësimit të parë."""
    times = np.array([h[1] for h in record["history"]])
    scores = np.array([h[2] for h in record["history"]])
    idx = np.searchsorted(times, grid, side="right") - 1
    return np.where(idx >= 0, scores[np.maximum(idx, 0)], np.nan)


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def plot_convergence(runs: dict, out_dir: Path) -> Path:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=SURFACE)
    for ax, instance in zip(axes, INSTANCES):
        _style(ax)
        budget = max((r["budget_seconds"] for (i, _), rs in runs.items() if i == instance for r in rs), default=1)
        grid = np.linspace(0, budget, 300)
        for algorithm in ALGORITHMS:
            records = runs.get((instance, algorithm))
            if not records:
                continue
            curves = np.array([best_so_far(r, grid) for r in records])
            with warnings.catch_warnings():  # kolonat para vlerësimit të parë janë NaN
                warnings.simplefilter("ignore", RuntimeWarning)
                median = np.nanmedian(curves, axis=0)
                low, high = np.nanmin(curves, axis=0), np.nanmax(curves, axis=0)
            color = COLORS[algorithm]
            ax.fill_between(grid, low, high, color=color, alpha=0.10, linewidth=0)
            ax.plot(grid, median, color=color, linewidth=2, solid_capstyle="round", label=LABELS[algorithm])
        target = sorted(LEADERBOARD[instance].values(), reverse=True)[min(4, len(LEADERBOARD[instance]) - 1)]
        ax.axhline(target, color=MUTED, linewidth=1)
        ax.annotate("top 5 në leaderboard", (budget, target), xytext=(0, 4), textcoords="offset points",
                    ha="right", va="bottom", color=MUTED, fontsize=8)
        ax.set_title(instance, color=TEXT, fontsize=11, loc="left")
        ax.set_xlabel("Koha (s)", color=MUTED, fontsize=9)
        ax.set_xlim(0, budget)
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Score-i më i mirë (mediana e seed-eve)", color=MUTED, fontsize=9)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), frameon=False,
               fontsize=9, labelcolor=TEXT, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    path = out_dir / "convergence.png"
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return path


def plot_final_scores(runs: dict, out_dir: Path) -> Path:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=SURFACE)
    rng = np.random.default_rng(0)  # vetëm për shpërndarjen horizontale të pikave
    for ax, instance in zip(axes, INSTANCES):
        _style(ax)
        names = [a for a in ALGORITHMS if (instance, a) in runs]
        for k, algorithm in enumerate(names):
            scores = np.array([r["esa_score"] for r in runs[(instance, algorithm)]])
            jitter = rng.uniform(-0.15, 0.15, size=len(scores))
            ax.scatter(k + jitter, scores, s=36, color=COLORS[algorithm], edgecolors=SURFACE, linewidths=1.5, zorder=3)
            ax.hlines(np.median(scores), k - 0.28, k + 0.28, color=TEXT, linewidth=2, zorder=4)
        ax.axhline(max(LEADERBOARD[instance].values()), color=MUTED, linewidth=1)
        ax.annotate("vendi 1", (len(names) - 0.5, max(LEADERBOARD[instance].values())), xytext=(0, 4),
                    textcoords="offset points", ha="right", va="bottom", color=MUTED, fontsize=8)
        ax.set_xticks(range(len(names)), [LABELS[a] for a in names], rotation=25, ha="right", color=TEXT)
        ax.set_xlim(-0.6, len(names) - 0.4)
        ax.set_ylim(bottom=0)
        ax.set_title(instance, color=TEXT, fontsize=11, loc="left")
    axes[0].set_ylabel("Score-i përfundimtar (një pikë = një seed)", color=MUTED, fontsize=9)
    fig.tight_layout()
    path = out_dir / "final_scores.png"
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=Path, default=RESULTS_DIR)
    parser.add_argument("--tables", type=Path, default=ROOT / "results")
    parser.add_argument("--figures", type=Path, default=FIGURES_DIR)
    args = parser.parse_args(argv)

    runs = load_runs(args.runs)
    if not runs:
        raise SystemExit(f"Nuk u gjet asnjë rezultat te {args.runs}.")
    rows = summary_rows(runs)
    write_tables(rows, args.tables)
    args.figures.mkdir(parents=True, exist_ok=True)
    plot_convergence(runs, args.figures)
    plot_final_scores(runs, args.figures)
    print((args.tables / "summary.md").read_text())


if __name__ == "__main__":
    main()
