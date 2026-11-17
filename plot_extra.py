"""Charts for the stability test and the 10,000,000-record run.

    ./venv/bin/python plot_extra.py
"""

import csv
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_experiments import COLORS, LABELS

ROOT = Path(__file__).parent / "results"
OUT = ROOT / "extra"

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def read(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def stability_chart() -> None:
    rows = read(OUT / "stability.csv")
    names = [r["algorithm"] for r in rows]
    pct = [100 * int(r["out_of_order"]) / int(r["tied_neighbours"]) for r in rows]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    colors = [COLORS.get(n, "#8c564b") for n in names]
    bars = ax.barh([LABELS.get(n, n) for n in names], pct, color=colors)
    ax.bar_label(bars, [f"{int(r['out_of_order']):,} of {int(r['tied_neighbours']):,}" for r in rows],
                 padding=4, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, max(max(pct) * 1.35, 10))
    ax.set_xlabel("tied neighbours that came out in a different order (%)")
    ax.set_title(f"Stability: {int(rows[0]['records']):,} grades from 0 to 100", pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "stability.png", dpi=200)
    plt.close(fig)


def big_chart() -> None:
    data: dict[str, dict[str, list[float]]] = {}
    for path in (OUT / "big.csv", ROOT / "extra_pypy" / "big.csv"):
        if path.exists():
            for r in read(path):
                runtime = r["runtime"].split()[0]
                data.setdefault(runtime, {}).setdefault(r["algorithm"], []).append(float(r["seconds"]))
    runtimes = list(data)
    algos = list(data[runtimes[0]])
    fig, ax = plt.subplots(figsize=(10, 5.2))
    width = 0.8 / len(runtimes)
    for j, rt in enumerate(runtimes):
        xs = [i + (j - (len(runtimes) - 1) / 2) * width for i in range(len(algos))]
        samples = [data[rt][a] for a in algos]
        mid = [median(s) for s in samples]
        err = [[m - min(s) for s, m in zip(samples, mid)], [max(s) - m for s, m in zip(samples, mid)]]
        bars = ax.bar(xs, mid, width, yerr=err, capsize=3, label=rt,
                      color=["#4c72b0", "#dd8452"][j % 2])
        ax.bar_label(bars, [f"{m:.1f}" for m in mid], padding=2, fontsize=8)
    ax.set_xticks(range(len(algos)), [LABELS.get(a, a) for a in algos], fontsize=9)
    ax.set_ylabel("time in seconds (median, bars = min to max)")
    ax.set_title("10,000,000 random integers up to 10^9", pad=12)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "big.png", dpi=200)
    plt.close(fig)


def rss_chart() -> None:
    rows = read(OUT / "rss.csv")
    ns = sorted({int(r["records"]) for r in rows})
    runtimes = list(dict.fromkeys(r["runtime"] for r in rows))
    algos = list(dict.fromkeys(r["algorithm"] for r in rows))
    extra: dict[tuple[str, str, int], list[float]] = {}
    for r in rows:
        mb = (int(r["after_kib"]) - int(r["before_kib"])) / 1024
        extra.setdefault((r["runtime"], r["algorithm"], int(r["records"])), []).append(mb)
    fig, axes = plt.subplots(1, len(ns), figsize=(13, 5.2))
    width = 0.8 / len(runtimes)
    for ax, n in zip(axes, ns):
        for j, rt in enumerate(runtimes):
            xs = [i + (j - (len(runtimes) - 1) / 2) * width for i in range(len(algos))]
            mid = [median(extra[(rt, a, n)]) for a in algos]
            bars = ax.bar(xs, mid, width, label=rt, color=["#4c72b0", "#dd8452"][j % 2])
            ax.bar_label(bars, [f"{m:.0f}" for m in mid], padding=2, fontsize=8)
        ax.set_xticks(range(len(algos)), [LABELS.get(a, a) for a in algos], fontsize=8, rotation=20)
        ax.set_title(f"{n:,} records")
        ax.set_ylabel("extra peak memory (MB, median of runs)")
    axes[0].legend(frameon=False)
    fig.suptitle("Peak memory used by the sort, measured by the OS (ru_maxrss), fresh process per run")
    fig.tight_layout()
    fig.savefig(OUT / "rss.png", dpi=200)
    plt.close(fig)


def main() -> None:
    if (OUT / "stability.csv").exists():
        stability_chart()
    if (OUT / "big.csv").exists():
        big_chart()
    if (OUT / "rss.csv").exists():
        rss_chart()
    print("charts in", OUT)


if __name__ == "__main__":
    main()
