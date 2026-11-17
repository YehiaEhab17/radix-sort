"""Draw the follow-up experiment charts from results/experiments/*.csv.

Points are medians; error bars span the fastest and slowest trial.

    ./venv/bin/python plot_experiments.py
"""

import csv
import os
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DIR = Path(os.environ.get("EXPERIMENTS_OUT", Path(__file__).parent / "results" / "experiments"))
COLORS = {
    "radix (base 10)": "#6baed6",
    "radix (base 256)": "#08519c",
    "merge": "#9467bd",
    "quick": "#ff7f0e",
    "heap": "#d62728",
    "python sort": "#7f7f7f",
    "naive quick (last pivot)": "#8c564b",
    "our quick (random pivot, 3 piles)": "#ff7f0e",
    "insertion": "#2ca02c",
    "selection": "#bcbd22",
    "bubble": "#e377c2",
}
LABELS = {"python sort": "sorted() (C reference)"}
EXP_TICKS = (2, 9, 18, 30, 40, 50, 60, 80)

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

# {algorithm: {parameter: [trial seconds]}}
Data = dict[str, dict[int, list[float]]]


def load(name: str, param: str) -> tuple[int, Data]:
    data: Data = {}
    records = 0
    with open(DIR / f"{name}.csv", newline="") as f:
        for row in csv.DictReader(f):
            records = int(row["records"])
            data.setdefault(row["algorithm"], {}).setdefault(int(row[param]), []).append(float(row["seconds"]))
    return records, data


def draw(ax: "plt.Axes", data: Data) -> None:
    for algo, by_param in data.items():
        xs = sorted(by_param)
        mid = [median(by_param[x]) for x in xs]
        err = [[m - min(by_param[x]) for x, m in zip(xs, mid)], [max(by_param[x]) - m for x, m in zip(xs, mid)]]
        ax.errorbar(
            xs, mid, yerr=err, capsize=3, marker="o", markersize=4, linewidth=1.8,
            linestyle="--" if algo == "python sort" else "-",
            color=COLORS[algo], label=LABELS.get(algo, algo),
        )
    ax.grid(True, alpha=0.3)
    ax.set_ylabel("time in seconds (median, bars = min to max)")


def passes_base256(exponent: int) -> int:
    value, passes = 10**exponent, 0
    while value > 0:
        value >>= 8
        passes += 1
    return passes


def crossover(data: Data, rival: str) -> int | None:
    """Smallest exponent where radix base 256's median is slower than rival's."""
    radix, other = data["radix (base 256)"], data[rival]
    for x in sorted(radix):
        if median(radix[x]) > median(other[x]):
            return x
    return None


def value_chart(name: str) -> None:
    records, data = load(name, "exponent")
    fig, ax = plt.subplots(figsize=(9, 5.6))
    draw(ax, data)
    ax.set_xlabel("largest value in the list (10^x)")
    ax.set_xticks(EXP_TICKS, [f"$10^{{{e}}}$" for e in EXP_TICKS])
    top = ax.secondary_xaxis("top")
    top.set_xticks(EXP_TICKS, [str(passes_base256(e)) for e in EXP_TICKS])
    top.set_xlabel("radix base 256: number of passes")
    ax.set_title(f"Sorting {records:,} random integers: effect of value size", pad=12)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(DIR / f"{name}.png", dpi=200)
    plt.close(fig)
    for rival in ("quick", "merge", "heap"):
        x = crossover(data, rival)
        print(f"{name}: radix base 256 slower than {rival} from 10^{x}" if x else f"{name}: radix base 256 always beats {rival}")


def duplicates_chart(name: str) -> None:
    records, data = load(name, "distinct")
    fig, ax = plt.subplots(figsize=(9, 5.6))
    draw(ax, data)
    ax.set_xscale("log")
    ax.set_xlabel("number of distinct values in the list (fewer = more duplicates)")
    ax.set_title(
        f"Sorting {records:,} integers that all have 10 digits: effect of duplicates",
        pad=12,
    )
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(DIR / f"{name}.png", dpi=200)
    plt.close(fig)


def read(name: str) -> list[dict[str, str]]:
    with open(DIR / f"{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def group(rows: list[dict[str, str]], *keys: str) -> dict[tuple[str, ...], list[float]]:
    out: dict[tuple[str, ...], list[float]] = {}
    for r in rows:
        out.setdefault(tuple(r[k] for k in keys), []).append(float(r["seconds"]))
    return out


def errbars(samples: list[list[float]]) -> tuple[list[float], list[list[float]]]:
    mid = [median(s) for s in samples]
    return mid, [[m - min(s) for s, m in zip(samples, mid)], [max(s) - m for s, m in zip(samples, mid)]]


def save(fig: "plt.Figure", name: str) -> None:
    fig.tight_layout()
    fig.savefig(DIR / f"{name}.png", dpi=200)
    plt.close(fig)
    print("wrote", f"{name}.png")


def bases_chart() -> None:
    g = group(read("bases"), "variant", "records", "base")
    bases = sorted({int(k[2]) for k in g})
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.4))
    for n, color in (("1000", "#9ecae1"), ("100000", "#4292c6"), ("1000000", "#08306b")):
        per = [median(g[("shift", n, str(b))]) / int(n) * 1e9 for b in bases]
        left.plot(bases, per, marker="o", color=color, label=f"{int(n):,} records")
        best = min(range(len(bases)), key=lambda i: per[i])
        left.annotate(f"best: {bases[best]:,}", (bases[best], per[best]), textcoords="offset points",
                      xytext=(0, -16), ha="center", fontsize=9, color=color)
    left.set_yscale("log")
    left.set_ylabel("nanoseconds per number (median)")
    left.set_title("Bigger base = fewer passes but more buckets")
    for variant, style in (("shift", "-"), ("divide", "--")):
        mid, err = errbars([g[(variant, "1000000", str(b))] for b in bases])
        right.errorbar(bases, mid, yerr=err, capsize=3, marker="o", linestyle=style, color="#08519c",
                       label="v >> shift & mask" if variant == "shift" else "v // exp % base")
    right.set_ylabel("time in seconds (median, bars = min to max)")
    right.set_title("Shift vs division, 1,000,000 records")
    for ax in (left, right):
        ax.set_xscale("log", base=2)
        ax.set_xticks([2, 16, 256, 4096, 65536], ["2", "16", "256", "4,096", "65,536"])
        ax.set_xlabel("radix base (values up to 10^9)")
        ax.grid(True, alpha=0.3)
        ax.legend(frameon=False)
    save(fig, "bases")


def sizes_chart() -> None:
    g = group(read("sizes"), "algorithm", "records")
    algos = list(dict.fromkeys(k[0] for k in g))
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.4))
    for a in algos:
        ns = sorted({int(k[1]) for k in g if k[0] == a})
        mid, err = errbars([g[(a, str(n))] for n in ns])
        style = "--" if a == "python sort" else "-"
        kw = dict(marker="o", markersize=4, linestyle=style, color=COLORS[a], label=LABELS.get(a, a))
        left.errorbar(ns, mid, yerr=err, capsize=2, **kw)
        right.plot(ns, [m / n * 1e9 for m, n in zip(mid, ns)], **kw)
    left.set_yscale("log")
    left.set_ylabel("time in seconds (median, bars = min to max)")
    left.set_title("Total time")
    right.set_yscale("log")
    right.set_ylabel("nanoseconds per number (median)")
    right.set_title("Time per number: flat = linear, rising = n log n")
    for ax in (left, right):
        ax.set_xscale("log")
        ax.set_xlabel("number of records (values up to 10^9)")
        ax.grid(True, which="both", alpha=0.25)
    right.legend(frameon=False, fontsize=9)
    save(fig, "sizes")


def patterns_chart() -> None:
    rows = read("patterns")
    g = group(rows, "algorithm", "pattern")
    algos = list(dict.fromkeys(r["algorithm"] for r in rows))
    patterns = list(dict.fromkeys(r["pattern"] for r in rows))
    fig, ax = plt.subplots(figsize=(12, 5.4))
    width = 0.8 / len(algos)
    for i, a in enumerate(algos):
        xs = [p + (i - (len(algos) - 1) / 2) * width for p in range(len(patterns))]
        mid, err = errbars([g[(a, p)] for p in patterns])
        ax.bar(xs, mid, width, yerr=err, capsize=2, color=COLORS[a], label=LABELS.get(a, a))
    ax.set_xticks(range(len(patterns)), patterns)
    ax.set_ylabel("time in seconds (median, bars = min to max)")
    ax.set_title(f"Sorting {int(rows[0]['records']):,} integers: does the input order matter?", pad=12)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(frameon=False, ncol=3, fontsize=9)
    save(fig, "patterns")


def ops_chart() -> None:
    rows = read("ops")
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ns = sorted({int(r["records"]) for r in rows})
    for a in dict.fromkeys(r["algorithm"] for r in rows):
        sel = sorted((int(r["records"]), r) for r in rows if r["algorithm"] == a)
        radix = a.startswith("radix")
        per = [int(r["digit_extractions" if radix else "comparisons"]) / n for n, r in sel]
        what = "digit extractions" if radix else "comparisons"
        ax.plot([n for n, _ in sel], per, marker="o", linestyle="--" if a == "python sort" else "-",
                color=COLORS[a], label=f"{LABELS.get(a, a)}: {what}")
    import math
    ax.plot(ns, [math.log2(n) for n in ns], ":", color="black", label="log2(n) for reference")
    ax.set_xscale("log")
    ax.set_xlabel("number of records (values up to 10^9)")
    ax.set_ylabel("operations per number")
    ax.set_title("Work per number, counted (independent of the machine)", pad=12)
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(frameon=False, fontsize=9)
    save(fig, "ops")


def memory_chart() -> None:
    rows = read("memory")
    ns = sorted({int(r["records"]) for r in rows})
    algos = list(dict.fromkeys(r["algorithm"] for r in rows))
    peak = {(r["algorithm"], int(r["records"])): int(r["peak_bytes"]) for r in rows}
    fig, ax = plt.subplots(figsize=(10, 5.4))
    width = 0.8 / len(ns)
    for j, n in enumerate(ns):
        xs = [i + (j - (len(ns) - 1) / 2) * width for i in range(len(algos))]
        ax.bar(xs, [peak[(a, n)] / n for a in algos], width, label=f"{n:,} records",
               color=["#9ecae1", "#08519c"][j % 2])
    ax.axhline(8, color="black", linestyle=":", label="8 bytes = one list of n pointers")
    ax.set_xticks(range(len(algos)), [LABELS.get(a, a) for a in algos], fontsize=9)
    ax.set_ylabel("peak extra memory, bytes per number")
    ax.set_title("Extra memory while sorting (tracemalloc peak)", pad=12)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(frameon=False)
    save(fig, "memory")


def prof_chart() -> None:
    rows = read("prof")
    g = group(rows, "algorithm", "pattern", "records")
    algos = list(dict.fromkeys(r["algorithm"] for r in rows))
    patterns = list(dict.fromkeys(r["pattern"] for r in rows))
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharey=True)
    for ax, p in zip(axes.flat, patterns):
        for a in algos:
            ns = sorted({int(k[2]) for k in g if k[0] == a and k[1] == p})
            mid, err = errbars([g[(a, p, str(n))] for n in ns])
            ax.errorbar(ns, mid, yerr=err, capsize=2, marker="o", markersize=4, color=COLORS[a],
                        linewidth=2.6 if "quick" in a else 1.6, label=a)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(p)
        ax.set_xlabel("number of records")
        ax.grid(True, which="both", alpha=0.25)
    for ax in axes[:, 0]:
        ax.set_ylabel("time in seconds (median)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=10)
    fig.suptitle("Textbook quick sort (last element as pivot) vs ours, heap sort and the O(n^2) sorts")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(DIR / "prof.png", dpi=200)
    plt.close(fig)
    print("wrote prof.png")


def main() -> None:
    for name in ("value_100k", "value_1m"):
        if (DIR / f"{name}.csv").exists():
            value_chart(name)
    if (DIR / "duplicates_100k.csv").exists():
        duplicates_chart("duplicates_100k")
    for name, chart in (("bases", bases_chart), ("sizes", sizes_chart), ("patterns", patterns_chart),
                        ("ops", ops_chart), ("memory", memory_chart), ("prof", prof_chart)):
        if (DIR / f"{name}.csv").exists():
            chart()
    print("charts in", DIR)


if __name__ == "__main__":
    main()
