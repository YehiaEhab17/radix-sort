"""Follow-up experiments: where does radix sort stop winning?

1. value size: fix the number of records, grow the largest value from 10^2
   to 10^80. Radix sort needs one pass per digit, comparison sorts don't care
   how many digits a number has.
2. duplicates: fix the number of digits (every value is in
   [1_000_000_000, 2^30), i.e. 10 decimal digits and 4 base-256 digits) and
   vary only how many distinct values there are.

Every trial is saved to results/experiments/<name>.csv.

    ./venv/bin/python experiments.py value100k
    ./venv/bin/python experiments.py value1m
    ./venv/bin/python experiments.py duplicates
    ./venv/bin/python experiments.py quick      # tiny smoke test, nothing saved
"""

import csv
import os
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from random import Random
from statistics import median

import harness
import memprobe

# EXPERIMENTS_OUT lets a second runtime (e.g. PyPy) save to its own folder.
OUT = Path(os.environ.get("EXPERIMENTS_OUT", Path(__file__).parent / "results" / "experiments"))
SEED = 123
EXPONENTS = (2, 3, 4, 6, 9, 12, 15, 18, 24, 30, 40, 50, 60, 80)
DISTINCT = (10, 100, 1_000, 10_000, 100_000)
LOW, HIGH = 1_000_000_000, 2**30 - 1  # same digit count for every value

Sort = Callable[[Iterable[int]], list[int]]
Row = tuple[str, int, int, list[float]]  # algorithm, records, parameter, trial seconds
MEMORY: list[list[object]] = []  # one untimed tracemalloc run per point


def make_duplicates(size: int, distinct: int, seed: int = SEED) -> list[int]:
    rng = Random(seed)
    pool = rng.sample(range(LOW, HIGH + 1), distinct)
    return [rng.choice(pool) for _ in range(size)]


def run(
    make: Callable[[int, int], list[int]],
    size: int,
    params: Iterable[int],
    algorithms: dict[str, Sort],
    trials: int,
) -> list[Row]:
    rows: list[Row] = []
    for param in params:
        data = make(size, param)
        expected = sorted(data)
        for name, func in algorithms.items():
            assert func(data) == expected, f"{name} wrong for param {param}"
            times = [harness.time_once(func, data) for _ in range(trials)]
            rows.append((name, size, param, times))
            MEMORY.append([name, size, param, memprobe.peak_bytes(func, data)])
            print(
                f"n={size:,} param={param} {name}: median {median(times):.3e}s "
                f"(min {min(times):.3e}, max {max(times):.3e})",
                flush=True,
            )
    return rows


def save(rows: list[Row], name: str, param_name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["algorithm", "records", param_name, "trial", "seconds"])
        for algo, size, param, times in rows:
            for i, t in enumerate(times):
                writer.writerow([algo, size, param, i, repr(t)])
    print("saved", OUT / f"{name}.csv")
    if memprobe.AVAILABLE and MEMORY:
        with open(OUT / f"{name}_memory.csv", "w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["algorithm", "records", param_name, "peak_bytes"])
            writer.writerows(MEMORY)
        print("saved", OUT / f"{name}_memory.csv")
    MEMORY.clear()


def by_exponent(size: int, exponent: int) -> list[int]:
    return harness.make_random(size, 10**exponent, SEED)


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    all_algos: dict[str, Sort] = dict(harness.ALGORITHMS)
    if which == "value100k":
        save(run(by_exponent, 100_000, EXPONENTS, all_algos, 31), "value_100k", "exponent")
    elif which == "value1m":
        algos = {k: v for k, v in all_algos.items() if k != "radix (base 10)"}
        save(run(by_exponent, 1_000_000, EXPONENTS, algos, 11), "value_1m", "exponent")
    elif which == "duplicates":
        save(run(make_duplicates, 100_000, DISTINCT, all_algos, 31), "duplicates_100k", "distinct")
    elif which == "quick":
        run(by_exponent, 2_000, (2, 30), all_algos, 2)
        run(make_duplicates, 2_000, (10, 2_000), all_algos, 2)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
