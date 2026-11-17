"""Run the full benchmark and save every trial time.

Writes results/trials.csv (one row per trial) and results/table.txt
(median seconds per configuration). Draw the charts afterwards with
presentation/make_charts.py.

    ./venv/bin/python run_benchmark.py           # full run
    ./venv/bin/python run_benchmark.py --quick   # tiny smoke test, nothing saved
    pypy3 run_benchmark.py --out results/pypy    # same benchmark under PyPy
"""

import csv
import sys
from pathlib import Path
from statistics import median

import harness
import memprobe

OUT = Path(__file__).parent / "results"
SIZES = (10**3, 10**4, 10**5, 10**6)
MAX_VALS = (10**2, 10**5, 10**9)
SOURCES = (("random data", harness.make_random), ("sorted data", harness.make_sorted))

# Trial counts for this runner (harness.TRIALS keeps the original defaults).
# Small sizes are cheap and noisy, so they get many more trials.
harness.TRIALS.update({1_000: 301, 10_000: 101, 100_000: 31, 1_000_000: 15})

Row = tuple[str, str, int, int, list[float]]
MEMORY: list[list[object]] = []  # one untimed tracemalloc run per point


def save_memory(path: Path, header: list[str], rows: list[list[object]]) -> None:
    """Write the untimed tracemalloc runs; skipped on PyPy (no tracemalloc)."""
    if not memprobe.AVAILABLE or not rows:
        return
    with open(path, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print("saved", path, flush=True)


def run(sizes: tuple[int, ...], max_vals: tuple[int, ...]) -> list[Row]:
    harness.verify_all()
    rows: list[Row] = []
    for source_name, source in SOURCES:
        for size in sizes:
            for max_val in max_vals:
                data = source(size, max_val)
                for name, func in harness.ALGORITHMS.items():
                    times = [harness.time_once(func, data) for _ in range(harness.TRIALS[size])]
                    rows.append((name, source_name, size, max_val, times))
                    MEMORY.append([name, source_name, size, max_val, memprobe.peak_bytes(func, data)])
                    print(
                        f"{source_name} {size} {max_val} {name}: median {median(times):.3e}s"
                        f"  min {min(times):.3e}  max {max(times):.3e}  ({len(times)} trials)",
                        flush=True,
                    )
    return rows


def table(rows: list[Row]) -> str:
    lines: list[str] = []
    for source, _ in SOURCES:
        for max_val in sorted({r[3] for r in rows}):
            sel = [r for r in rows if r[1] == source and r[3] == max_val]
            sizes = sorted({r[2] for r in sel})
            lines.append(f"\n{source}, keys 0..{max_val:,}  (median seconds)")
            lines.append(f"{'algorithm':<18}" + "".join(f"{s:>12,}" for s in sizes))
            for name in dict.fromkeys(r[0] for r in sel):
                by_size = {r[2]: median(r[4]) for r in sel if r[0] == name}
                lines.append(f"{name:<18}" + "".join(f"{by_size[s]:>12.3e}" for s in sizes))
    return "\n".join(lines)


def main() -> None:
    if "--quick" in sys.argv:
        harness.TRIALS.update({100: 3, 1000: 3})
        print(table(run((100, 1000), (10**9,))))
        return
    out = OUT
    if "--out" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    rows = run(SIZES, MAX_VALS)
    with open(out / "trials.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["algorithm", "input_type", "size", "max_value", "trial", "seconds"])
        for name, source, size, max_val, times in rows:
            for i, t in enumerate(times):
                writer.writerow([name, source, size, max_val, i, repr(t)])
    save_memory(out / "memory.csv", ["algorithm", "input_type", "size", "max_value", "peak_bytes"], MEMORY)
    text = table(rows)
    (out / "table.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
