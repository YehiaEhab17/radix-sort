"""Compare the main benchmark under CPython and PyPy.

Reads results/trials.csv (CPython) and results/pypy/trials.csv (PyPy) and
writes three charts to results/pypy/.

    ./venv/bin/python plot_pypy.py
"""

import csv
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_experiments import COLORS, LABELS

ROOT = Path(__file__).parent / "results"
OUT = ROOT / "pypy"
SOURCE, MAX_VALUE = "random data", 10**9

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

# {algorithm: {size: [(trial, seconds)]}}
Runs = dict[str, dict[int, list[tuple[int, float]]]]


def load(path: Path) -> Runs:
    runs: Runs = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["input_type"] != SOURCE or int(r["max_value"]) != MAX_VALUE:
                continue
            runs.setdefault(r["algorithm"], {}).setdefault(int(r["size"]), []).append(
                (int(r["trial"]), float(r["seconds"]))
            )
    return runs


def med(runs: Runs, algo: str, size: int) -> float:
    return median(t for _, t in runs[algo][size])


def side_by_side(cpy: Runs, pypy: Runs) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4), sharey=True)
    for ax, runs, title in ((axes[0], cpy, "CPython 3.14 (interpreter)"), (axes[1], pypy, "PyPy 3.11 (JIT compiler)")):
        for algo, by_size in runs.items():
            xs = sorted(by_size)
            samples = [[t for _, t in by_size[x]] for x in xs]
            mid = [median(s) for s in samples]
            err = [[m - min(s) for s, m in zip(samples, mid)], [max(s) - m for s, m in zip(samples, mid)]]
            ax.errorbar(xs, mid, yerr=err, capsize=2, marker="o", markersize=4,
                        linestyle="--" if algo == "python sort" else "-",
                        color=COLORS[algo], label=LABELS.get(algo, algo))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(title)
        ax.set_xlabel("number of records")
        ax.grid(True, which="both", alpha=0.25)
    axes[0].set_ylabel("time in seconds (median, bars = min to max)")
    axes[1].legend(frameon=False, fontsize=9, loc="upper left")
    fig.suptitle("Same Python code, two runtimes: random values up to 10^9")
    fig.tight_layout()
    fig.savefig(OUT / "cpython_vs_pypy.png", dpi=200)
    plt.close(fig)


def speedup(cpy: Runs, pypy: Runs) -> None:
    size = 1_000_000
    algos = list(cpy)
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.2))
    for ax, runs, title in ((left, cpy, "CPython"), (right, pypy, "PyPy")):
        times = [med(runs, a, size) for a in algos]
        bars = ax.barh([LABELS.get(a, a) for a in algos], times, color=[COLORS[a] for a in algos])
        ax.bar_label(bars, [f"{t:.2f} s" for t in times], padding=3, fontsize=9)
        ax.invert_yaxis()
        ax.set_title(f"{title}: 1,000,000 records")
        ax.set_xlabel("time in seconds (median)")
        ax.set_xlim(0, max(times) * 1.2)
    for a in algos:
        print(f"{a}: {med(cpy, a, size) / med(pypy, a, size):.1f}x faster under PyPy")
    fig.tight_layout()
    fig.savefig(OUT / "speedup.png", dpi=200)
    plt.close(fig)


def warmup(cpy: Runs, pypy: Runs) -> None:
    size = 1_000
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for ax, runs, title in ((axes[0], cpy, "CPython: no JIT, no warm-up"), (axes[1], pypy, "PyPy: the JIT compiles the hot code")):
        for algo, by_size in runs.items():
            pts = sorted(by_size[size])
            ax.plot([i + 1 for i, _ in pts], [t for _, t in pts], marker=".", markersize=3, linewidth=1.2,
                    color=COLORS[algo], label=LABELS.get(algo, algo))
        ax.set_yscale("log")
        ax.set_xscale("log")
        ax.set_title(title)
        ax.set_xlabel(f"trial number ({size:,} records each)")
        ax.grid(True, which="both", alpha=0.25)
    axes[0].set_ylabel("time in seconds")
    axes[1].legend(frameon=False, fontsize=9)
    fig.suptitle("Every individual trial, in the order it ran")
    fig.tight_layout()
    fig.savefig(OUT / "jit_warmup.png", dpi=200)
    plt.close(fig)


def main() -> None:
    cpy, pypy = load(ROOT / "trials.csv"), load(OUT / "trials.csv")
    side_by_side(cpy, pypy)
    speedup(cpy, pypy)
    warmup(cpy, pypy)
    print("charts in", OUT)


if __name__ == "__main__":
    main()
