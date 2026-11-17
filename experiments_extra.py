"""Extra experiments. Results go to results/extra/ (or $EXPERIMENTS_OUT).

    stability  how many tied values each sort reorders
    big        the main benchmark at 10,000,000 records (values up to 10^9)
    quick      tiny smoke test of all of the above, nothing saved

    ./venv/bin/python experiments_extra.py stability big
    EXPERIMENTS_OUT=results/extra_pypy pypy3 experiments_extra.py big
"""

import csv
import os
import platform
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from random import Random
from typing import Any

import harness
import memprobe
from experiments_prof import naive_quick_sort

OUT = Path(os.environ.get("EXPERIMENTS_OUT", Path(__file__).parent / "results" / "extra"))
SEED = 123
QUICK = False
RUNTIME = f"{platform.python_implementation()} {platform.python_version()}"


def save(name: str, header: list[str], rows: list[list[Any]]) -> None:
    if QUICK:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print("saved", OUT / f"{name}.csv", flush=True)


def timed(label: str, n: int, func: Callable[[], Any], trials: int) -> list[list[Any]]:
    from time import perf_counter

    times: list[float] = []
    for _ in range(trials):
        start = perf_counter()
        func()
        times.append(perf_counter() - start)
    print(f"{label} n={n:,}: median {sorted(times)[len(times) // 2]:.3e}s ({trials} trials)", flush=True)
    return [[label, n, i, repr(t)] for i, t in enumerate(times)]


# stability --------------------------------------------------------------------

class Tagged(int):
    """An int that remembers where it started. Compares like a plain int."""

    tag: int


def tagged(value: int, position: int) -> Tagged:
    t = Tagged(value)
    t.tag = position
    return t


def stability() -> None:
    algorithms: dict[str, Callable[[Iterable[int]], list[int]]] = {
        **{k: v for k, v in harness.ALGORITHMS.items()},
        "textbook quick (in place)": naive_quick_sort,
    }
    n = 10_000 if not QUICK else 500
    rng = Random(SEED)
    data = [tagged(rng.randint(0, 100), i) for i in range(n)]  # grades 0..100, lots of ties
    rows: list[list[Any]] = []
    for name, func in algorithms.items():
        out = func(data)
        assert [int(x) for x in out] == sorted(int(x) for x in data), name
        ties = [(a, b) for a, b in zip(out, out[1:]) if int(a) == int(b)]
        swapped = sum(1 for a, b in ties if a.tag > b.tag)
        print(f"stability {name}: {swapped:,} of {len(ties):,} tied neighbours out of original order", flush=True)
        rows.append([name, n, len(ties), swapped])
    save("stability", ["algorithm", "records", "tied_neighbours", "out_of_order"], rows)


# 10 million -------------------------------------------------------------------

def big() -> None:
    n = 10_000_000 if not QUICK else 2_000
    trials = 5 if not QUICK else 1
    data = harness.make_random(n, 10**9, SEED)
    expected = sorted(data)
    rows: list[list[Any]] = []
    memory: list[list[Any]] = []
    for name, func in harness.ALGORITHMS.items():
        assert func(data) == expected, name
        rows += [[RUNTIME] + r for r in timed(name, n, lambda f=func: f(data.copy()), trials)]
        memory.append([RUNTIME, name, n, memprobe.peak_bytes(func, data)])
    save("big", ["runtime", "algorithm", "records", "trial", "seconds"], rows)
    if memprobe.AVAILABLE:
        save("big_memory", ["runtime", "algorithm", "records", "peak_bytes"], memory)


COMMANDS: dict[str, Callable[[], None]] = {"stability": stability, "big": big}


def main() -> None:
    global QUICK
    args = sys.argv[1:]
    if args == ["quick"]:
        QUICK = True
        args = list(COMMANDS)
    if not args or any(a not in COMMANDS for a in args):
        sys.exit(__doc__)
    for a in args:
        COMMANDS[a]()


if __name__ == "__main__":
    main()
