"""Compare victus with moon (results/moon/, copied back from the moon run).

    ./venv/bin/python plot_machines.py
"""

import csv
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from plot_experiments import COLORS, LABELS

ROOT = Path(__file__).parent / "results"
MACHINES = {"victus": ROOT, "moon": ROOT / "moon"}
OUT = ROOT / "moon"
STYLE = {"victus": "-", "moon": "--"}
MAIN_ALGOS = ("radix (base 256)", "radix (base 10)", "merge", "quick", "heap")

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def read(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def grouped(path: Path, *keys: str) -> dict[tuple[str, ...], list[float]]:
    out: dict[tuple[str, ...], list[float]] = {}
    for r in read(path):
        out.setdefault(tuple(r[k] for k in keys), []).append(float(r["seconds"]))
    return out


def cpu(machine: str) -> str:
    p = MACHINES[machine] / "machine.txt"
    if p.exists():
        for line in p.read_text().splitlines():
            if line.startswith("cpu:"):
                return line.split(": ", 1)[1].replace("(R)", "").replace("(TM)", "").replace(" CPU", "")
    return machine


def sizes_charts() -> None:
    data = {m: grouped(d / "experiments" / "sizes.csv", "algorithm", "size") for m, d in MACHINES.items()}
    fig, ax = plt.subplots(figsize=(10, 5.8))
    for m, g in data.items():
        for a in MAIN_ALGOS:
            ns = sorted({int(k[1]) for k in g if k[0] == a})
            ax.plot(ns, [median(g[(a, str(n))]) / n * 1e9 for n in ns], STYLE[m], marker="o", markersize=3,
                    color=COLORS[a], label=f"{LABELS.get(a, a)}, {m}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("number of records (values up to 10^9)")
    ax.set_ylabel("nanoseconds per number (median)")
    ax.set_title(f"Time per number: victus ({cpu('victus')}, solid) vs moon ({cpu('moon')}, dashed)", fontsize=10, pad=12)
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "machines_sizes.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5.4))
    v, mo = data["victus"], data["moon"]
    for a in MAIN_ALGOS:
        ns = sorted({int(k[1]) for k in v if k[0] == a} & {int(k[1]) for k in mo if k[0] == a})
        ax.plot(ns, [median(mo[(a, str(n))]) / median(v[(a, str(n))]) for n in ns], marker="o", markersize=4,
                color=COLORS[a], label=LABELS.get(a, a))
    ax.set_xscale("log")
    ax.set_xlabel("number of records (values up to 10^9)")
    ax.set_ylabel("moon time / victus time")
    ax.set_title("How much slower moon is, per algorithm and list size", pad=12)
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "machines_ratio.png", dpi=200)
    plt.close(fig)


def main_chart() -> None:
    n, src, mv = "1000000", "random data", "1000000000"
    data = {}
    for m, d in MACHINES.items():
        g: dict[str, list[float]] = {}
        for r in read(d / "trials.csv"):
            if r["size"] == n and r["input_type"] == src and r["max_value"] == mv:
                g.setdefault(r["algorithm"], []).append(float(r["seconds"]))
        data[m] = g
    algos = list(data["victus"])
    fig, ax = plt.subplots(figsize=(10, 5.2))
    width = 0.4
    for j, m in enumerate(data):
        xs = [i + (j - 0.5) * width for i in range(len(algos))]
        s = [data[m][a] for a in algos]
        mid = [median(x) for x in s]
        err = [[q - min(x) for x, q in zip(s, mid)], [max(x) - q for x, q in zip(s, mid)]]
        bars = ax.bar(xs, mid, width, yerr=err, capsize=3, label=f"{m} ({cpu(m)})", color=["#4c72b0", "#55a868"][j])
        ax.bar_label(bars, [f"{q:.2f}" for q in mid], padding=2, fontsize=8)
    ax.set_xticks(range(len(algos)), [LABELS.get(a, a) for a in algos], fontsize=9)
    ax.set_ylabel("time in seconds (median, bars = min to max)")
    ax.set_title("1,000,000 random integers up to 10^9, CPython", pad=12)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "machines_main.png", dpi=200)
    plt.close(fig)


def bases_chart() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for ax, (m, d) in zip(axes, MACHINES.items()):
        g = grouped(d / "experiments" / "bases.csv", "variant", "records", "base")
        for n, color in (("1000", "#9ecae1"), ("100000", "#4292c6"), ("1000000", "#08306b")):
            bases = sorted({int(k[2]) for k in g if k[0] == "shift" and k[1] == n})
            if not bases:
                continue
            per = [median(g[("shift", n, str(b))]) / int(n) * 1e9 for b in bases]
            ax.plot(bases, per, marker="o", markersize=4, color=color, label=f"{int(n):,} records")
            best = min(range(len(bases)), key=lambda i: per[i])
            ax.annotate(f"best: {bases[best]:,}", (bases[best], per[best]), textcoords="offset points",
                        xytext=(0, -15), ha="center", fontsize=8, color=color)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks([2, 16, 256, 4096, 65536], ["2", "16", "256", "4,096", "65,536"])
        ax.set_xlabel("radix base")
        ax.set_title(f"{m}: {cpu(m)}", fontsize=10)
        ax.grid(True, alpha=0.3)
        ax.legend(frameon=False, fontsize=9)
    axes[0].set_ylabel("nanoseconds per number (median)")
    fig.tight_layout()
    fig.savefig(OUT / "machines_bases.png", dpi=200)
    plt.close(fig)


def main() -> None:
    sizes_charts()
    main_chart()
    bases_chart()
    print("charts in", OUT)


if __name__ == "__main__":
    main()
