"""More follow-up experiments. Every result is saved to results/experiments/.

    bases     radix sort with bases 2..65536, shift (radix_sort_pow2) vs divide
              (radix_sort), at 1,000 / 100,000 / 1,000,000 records
    sizes     every algorithm from 10 to 1,000,000 records
    patterns  random, sorted, reversed, nearly sorted, many duplicates
    ops       counts comparisons and digit extractions (machine-independent)
    memory    peak extra memory per algorithm (tracemalloc)
    quick     tiny smoke test of all of the above, nothing saved

    ./venv/bin/python experiments_more.py bases sizes patterns ops memory
"""

import csv
import gc
import random
import sys
from collections.abc import Callable, Iterable
from random import Random
from typing import Any

import harness
import memprobe
from experiments import OUT, SEED, make_duplicates
from radix_sort import radix_sort, radix_sort_pow2

Sort = Callable[[Iterable[int]], list[int]]
BIG = 10**9
QUICK = False  # set by the "quick" command: tiny sizes, nothing saved
MEMORY: list[list[Any]] = []  # one untimed tracemalloc run per timed point


def save(name: str, header: list[str], rows: list[list[Any]]) -> None:
    mem = MEMORY.copy()
    MEMORY.clear()
    if QUICK:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print("saved", OUT / f"{name}.csv", flush=True)
    if memprobe.AVAILABLE and mem:
        with open(OUT / f"{name}_memory.csv", "w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header[:3] + ["peak_bytes"])
            writer.writerows(mem)
        print("saved", OUT / f"{name}_memory.csv", flush=True)


def timed_rows(label: str, n: int, param: Any, func: Sort, data: list[int], trials: int) -> list[list[Any]]:
    times = [harness.time_once(func, data) for _ in range(trials)]
    MEMORY.append([label, n, param, memprobe.peak_bytes(func, data)])
    print(f"{label} n={n:,} {param}: median {sorted(times)[len(times) // 2]:.3e}s ({trials} trials)", flush=True)
    return [[label, n, param, i, repr(t)] for i, t in enumerate(times)]


# 1. bases ---------------------------------------------------------------------

def bases() -> None:
    rows: list[list[Any]] = []
    plan = ((1_000, 201), (100_000, 31), (1_000_000, 11)) if not QUICK else ((500, 2),)
    for n, trials in plan:
        data = harness.make_random(n, BIG, SEED)
        expected = sorted(data)
        for k in range(1, 17):
            base = 2**k
            for label, impl in (("shift", radix_sort_pow2), ("divide", radix_sort)):
                func: Sort = lambda d, f=impl, b=base: f(d, b)
                assert func(data) == expected, (label, base)
                rows += timed_rows(label, n, base, func, data, trials)
    save("bases", ["variant", "records", "base", "trial", "seconds"], rows)


# 2. sizes ---------------------------------------------------------------------

SIZES = (10, 30, 100, 300, 1_000, 3_000, 10_000, 30_000, 100_000, 300_000, 1_000_000)


def sizes() -> None:
    rows: list[list[Any]] = []
    for n in SIZES if not QUICK else (10, 300):
        trials = max(15, min(1001, round(3_000_000 / n))) if not QUICK else 2
        data = harness.make_random(n, BIG, SEED)
        expected = sorted(data)
        for name, func in harness.ALGORITHMS.items():
            assert func(data) == expected, (name, n)
            rows += timed_rows(name, n, n, func, data, trials)
    save("sizes", ["algorithm", "records", "size", "trial", "seconds"], rows)


# 3. patterns ------------------------------------------------------------------

def make_pattern(pattern: str, n: int) -> list[int]:
    data = harness.make_random(n, BIG, SEED)
    if pattern == "random":
        return data
    if pattern == "sorted":
        return sorted(data)
    if pattern == "reversed":
        return sorted(data, reverse=True)
    if pattern == "nearly sorted":  # sorted, then 1% of positions swapped at random
        data.sort()
        rng = Random(SEED)
        for _ in range(n // 100):
            i, j = rng.randrange(n), rng.randrange(n)
            data[i], data[j] = data[j], data[i]
        return data
    if pattern == "many duplicates":  # 100 distinct 10-digit values
        return make_duplicates(n, 100)
    raise ValueError(pattern)


PATTERNS = ("random", "sorted", "reversed", "nearly sorted", "many duplicates")


def patterns() -> None:
    rows: list[list[Any]] = []
    n, trials = (100_000, 31) if not QUICK else (500, 2)
    for pattern in PATTERNS:
        data = make_pattern(pattern, n)
        expected = sorted(data)
        for name, func in harness.ALGORITHMS.items():
            assert func(data) == expected, (name, pattern)
            rows += timed_rows(name, n, pattern, func, data, trials)
    save("patterns", ["algorithm", "records", "pattern", "trial", "seconds"], rows)


# 4. operation counts ----------------------------------------------------------

COUNT = {"comparisons": 0, "digit": 0}


class Counted(int):
    """An int that counts how often it is compared or has a digit extracted.

    Comparison sorts only use <, <=, >, >= on the values. Radix sort extracts
    a digit with v // exp (radix_sort) or v >> shift (radix_sort_pow2); each of
    those returns a plain int, so the following % or & is not counted twice.
    """

    __slots__ = ()

    def __lt__(self, other: object) -> bool:
        COUNT["comparisons"] += 1
        return int.__lt__(self, other)  # type: ignore[operator]

    def __le__(self, other: object) -> bool:
        COUNT["comparisons"] += 1
        return int.__le__(self, other)  # type: ignore[operator]

    def __gt__(self, other: object) -> bool:
        COUNT["comparisons"] += 1
        return int.__gt__(self, other)  # type: ignore[operator]

    def __ge__(self, other: object) -> bool:
        COUNT["comparisons"] += 1
        return int.__ge__(self, other)  # type: ignore[operator]

    def __floordiv__(self, other: int) -> int:
        COUNT["digit"] += 1
        return int(self) // other

    def __rshift__(self, other: int) -> int:
        COUNT["digit"] += 1
        return int(self) >> other


def ops() -> None:
    rows: list[list[Any]] = []
    for n in (1_000, 10_000, 100_000, 1_000_000) if not QUICK else (300,):
        plain = harness.make_random(n, BIG, SEED)
        expected = sorted(plain)
        data = [Counted(x) for x in plain]
        for name, func in harness.ALGORITHMS.items():
            COUNT.update(comparisons=0, digit=0)
            random.seed(SEED)  # quick sort's pivots
            result = func(data)
            comparisons, digit = COUNT["comparisons"], COUNT["digit"]
            assert [int(x) for x in result] == expected, name
            print(f"ops {name} n={n:,}: {comparisons:,} comparisons, {digit:,} digit extractions", flush=True)
            rows.append([name, n, comparisons, digit])
    save("ops", ["algorithm", "records", "comparisons", "digit_extractions"], rows)


# 5. memory --------------------------------------------------------------------

def memory() -> None:
    import tracemalloc  # CPython only, so imported here rather than at the top

    rows: list[list[Any]] = []
    for n in (100_000, 1_000_000) if not QUICK else (300,):
        data = harness.make_random(n, BIG, SEED)
        for name, func in harness.ALGORITHMS.items():
            gc.collect()
            tracemalloc.start()
            result = func(data)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            del result
            print(f"memory {name} n={n:,}: peak {peak / 1e6:.2f} MB", flush=True)
            rows.append([name, n, peak])
    save("memory", ["algorithm", "records", "peak_bytes"], rows)


COMMANDS: dict[str, Callable[[], None]] = {
    "bases": bases, "sizes": sizes, "patterns": patterns, "ops": ops, "memory": memory,
}


def main() -> None:
    global QUICK
    args = sys.argv[1:]
    if args == ["quick"]:
        QUICK = True
        args = [c for c in COMMANDS if c != "memory" or memprobe.AVAILABLE]
    if not args or any(a not in COMMANDS for a in args):
        sys.exit(__doc__)
    for a in args:
        COMMANDS[a]()


if __name__ == "__main__":
    main()
