"""Run the full benchmark, print a table, and save charts to results/."""

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # no display needed; we only save PNGs
import matplotlib.pyplot as plt

import harness

OUT = Path(__file__).parent / "results"
MAIN_MAX = 10**9

# 1,000 items take ~1 ms per run, so timer noise is large relative to the
# result. More trials (cheap at this size) make the median stable.
harness.TRIALS[1000] = 101
harness.TRIALS[10000] = 21


def table(results: list[list[Any]]) -> str:
    lines: list[str] = []
    for source in ("random data", "sorted data"):
        for max_val in sorted({r[3] for r in results}):
            rows = [r for r in results if r[1] == source and r[3] == max_val]
            sizes = sorted({r[2] for r in rows})
            names = list(dict.fromkeys(r[0] for r in rows))
            lines.append(f"\n{source}, keys 0..{max_val:,}  (median seconds)")
            lines.append(f"{'algorithm':<18}" + "".join(f"{s:>12,}" for s in sizes))
            for n in names:
                by_size = {r[2]: r[4] for r in rows if r[0] == n}
                lines.append(f"{n:<18}" + "".join(f"{by_size[s]:>12.3e}" for s in sizes))
    return "\n".join(lines)


def plot_main(results: list[list[Any]], source: str, max_val: int) -> None:
    rows = [r for r in results if r[1] == source and r[3] == max_val]
    plt.figure(figsize=(8, 5.5))
    for name in dict.fromkeys(r[0] for r in rows):
        pts = sorted((r[2], r[4]) for r in rows if r[0] == name)
        style = "--" if name == "python sort" else "-"
        plt.plot(
            [p[0] for p in pts],
            [p[1] for p in pts],
            style,
            marker="o",
            label=name + (" (C reference)" if name == "python sort" else ""),
        )
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("number of records")
    plt.ylabel("time (seconds, median)")
    plt.title(f"{source}, keys 0..{max_val:,}")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUT / f"{source.split()[0]}_{max_val}.png", dpi=150)
    plt.close()


def plot_radix_ranges(results: list[list[Any]]) -> None:
    plt.figure(figsize=(8, 5.5))
    for name in ("radix (base 10)", "radix (base 256)"):
        for max_val in sorted({r[3] for r in results}):
            pts = sorted(
                (r[2], r[4])
                for r in results
                if r[0] == name and r[1] == "random data" and r[3] == max_val
            )
            plt.plot(
                [p[0] for p in pts],
                [p[1] for p in pts],
                marker="o",
                linestyle="-" if "256" in name else ":",
                label=f"{name}, keys up to {max_val:,}",
            )
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("number of records")
    plt.ylabel("time (seconds, median)")
    plt.title("Radix sort: effect of key size (random data)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(OUT / "radix_key_ranges.png", dpi=150)
    plt.close()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    results = harness.run_benchmarks()
    text = table(results)
    print(text)
    (OUT / "table.txt").write_text(text + "\n")
    for source in ("random data", "sorted data"):
        plot_main(results, source, MAIN_MAX)
    plot_radix_ranges(results)
    print("\ncharts saved to", OUT)


if __name__ == "__main__":
    main()
