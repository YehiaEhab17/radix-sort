"""Memory charts for every test (CPython, tracemalloc peak of one untimed run).

    ./venv/bin/python plot_memory.py
"""

import csv
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_experiments import COLORS, LABELS

ROOT = Path(__file__).parent / "results"
EXP = Path(os.environ.get("EXPERIMENTS_OUT", ROOT / "experiments"))

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def read(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def lines(path: Path, x: str, xlabel: str, title: str, out: Path, *, per_number: bool = False,
          logx: bool = False, keep: dict[str, str] | None = None, series: str = "algorithm") -> None:
    if not path.exists():
        return
    rows = [r for r in read(path) if all(r[k] == v for k, v in (keep or {}).items())]
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for name in dict.fromkeys(r[series] for r in rows):
        pts = sorted((float(r[x]), int(r["peak_bytes"]), int(r["records"]) if "records" in r else int(r[x]))
                     for r in rows if r[series] == name)
        ys = [b / n if per_number else b / 1e6 for _, b, n in pts]
        color = COLORS.get(name, None)
        ax.plot([p[0] for p in pts], ys, marker="o", markersize=4, color=color,
                linestyle="--" if name == "python sort" else "-", label=LABELS.get(name, name))
    if logx:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("peak extra memory, bytes per number" if per_number else "peak extra memory (MB)")
    ax.set_title(title, pad=12)
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print("wrote", out.name)


def bars(path: Path, x: str, title: str, out: Path) -> None:
    if not path.exists():
        return
    rows = read(path)
    biggest = max(int(r["records"]) for r in rows)
    rows = [r for r in rows if int(r["records"]) == biggest]
    algos = list(dict.fromkeys(r["algorithm"] for r in rows))
    cats = list(dict.fromkeys(r[x] for r in rows))
    peak = {(r["algorithm"], r[x]): int(r["peak_bytes"]) / 1e6 for r in rows}
    fig, ax = plt.subplots(figsize=(12, 5.2))
    width = 0.8 / len(algos)
    for i, a in enumerate(algos):
        xs = [c + (i - (len(algos) - 1) / 2) * width for c in range(len(cats))]
        ax.bar(xs, [peak[(a, c)] for c in cats], width, color=COLORS.get(a), label=LABELS.get(a, a))
    ax.set_xticks(range(len(cats)), cats)
    ax.set_ylabel("peak extra memory (MB)")
    ax.set_title(f"{title}, {biggest:,} records", pad=12)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(frameon=False, ncol=3, fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print("wrote", out.name)


def main() -> None:
    lines(ROOT / "memory.csv", "size", "number of records", "Main benchmark: memory per number (random, values up to 10^9)",
          ROOT / "memory_main.png", per_number=True, logx=True,
          keep={"input_type": "random data", "max_value": "1000000000"})
    for name in ("value_100k", "value_1m"):
        lines(EXP / f"{name}_memory.csv", "exponent", "largest value in the list (10^x)",
              f"Value size: peak memory ({name.split('_')[1]} records)", EXP / f"{name}_memory.png")
    lines(EXP / "duplicates_100k_memory.csv", "distinct", "number of distinct values",
          "Duplicates: peak memory (100k records)", EXP / "duplicates_100k_memory.png", logx=True)
    lines(EXP / "sizes_memory.csv", "size", "number of records", "List size: memory per number",
          EXP / "sizes_memory.png", per_number=True, logx=True)
    lines(EXP / "bases_memory.csv", "base", "radix base", "Radix base: peak memory (shift variant)",
          EXP / "bases_memory.png", logx=True, keep={"variant": "shift"}, series="records")
    bars(EXP / "patterns_memory.csv", "pattern", "Input order: peak memory", EXP / "patterns_memory.png")
    bars(EXP / "prof_memory.csv", "pattern", "Textbook quick sort test: peak memory", EXP / "prof_memory.png")


if __name__ == "__main__":
    main()
