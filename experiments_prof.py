"""Reproduce "heap sort beat quick sort by ~40x" from a textbook quick sort.

Compares a naive quick sort (last element as pivot, two-way Lomuto partition,
the usual textbook version) with our quick sort (random pivot, three piles),
heap, merge and radix sort, and the O(n^2) sorts insertion, selection and
bubble sort, on four kinds of input.

The naive quick sort uses an explicit stack instead of recursion: it does the
same comparisons and swaps, but cannot hit Python's 1,000-frame recursion
limit when it degrades (Java's default stack allows far deeper recursion).

    ./venv/bin/python experiments_prof.py          # full run, saved
    ./venv/bin/python experiments_prof.py quick    # smoke test, nothing saved
"""

import csv
import sys
from collections.abc import Callable, Iterable
from random import Random

import harness
import memprobe
from experiments import OUT, SEED

Sort = Callable[[Iterable[int]], list[int]]


def naive_quick_sort(iterable: Iterable[int]) -> list[int]:
    a = list(iterable)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        pivot = a[hi]
        i = lo
        for j in range(lo, hi):
            if a[j] < pivot:
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[hi] = a[hi], a[i]
        stack.append((lo, i - 1))
        stack.append((i + 1, hi))
    return a


def insertion_sort(iterable: Iterable[int]) -> list[int]:
    a = list(iterable)
    for i in range(1, len(a)):
        v = a[i]
        j = i - 1
        while j >= 0 and a[j] > v:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = v
    return a


def selection_sort(iterable: Iterable[int]) -> list[int]:
    a = list(iterable)
    n = len(a)
    for i in range(n - 1):
        m = i
        for j in range(i + 1, n):
            if a[j] < a[m]:
                m = j
        a[i], a[m] = a[m], a[i]
    return a


def bubble_sort(iterable: Iterable[int]) -> list[int]:
    a = list(iterable)
    n = len(a)
    for end in range(n - 1, 0, -1):
        swapped = False
        for j in range(end):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
        if not swapped:
            break
    return a


ALGORITHMS: dict[str, Sort] = {
    "naive quick (last pivot)": naive_quick_sort,
    "our quick (random pivot, 3 piles)": harness.quick_sort,
    "heap": harness.heap_sort,
    "merge": harness.merge_sort,
    "radix (base 256)": harness.radix_sort_pow2,
    "insertion": insertion_sort,
    "selection": selection_sort,
    "bubble": bubble_sort,
}


def make(pattern: str, n: int) -> list[int]:
    if pattern == "many duplicates":  # values 0..99
        rng = Random(SEED)
        return [rng.randint(0, 99) for _ in range(n)]
    data = harness.make_random(n, 10**9, SEED)
    if pattern == "sorted":
        data.sort()
    elif pattern == "reversed":
        data.sort(reverse=True)
    return data


PATTERNS = ("random", "many duplicates", "sorted", "reversed")


def main() -> None:
    quick = sys.argv[1:] == ["quick"]
    sizes, trials = ((200, 400), 2) if quick else ((1_000, 2_000, 5_000), 15)
    rows: list[list[object]] = []
    memory: list[list[object]] = []
    for pattern in PATTERNS:
        for n in sizes:
            data = make(pattern, n)
            expected = sorted(data)
            for name, func in ALGORITHMS.items():
                assert func(data) == expected, (name, pattern, n)
                times = [harness.time_once(func, data) for _ in range(trials)]
                med = sorted(times)[len(times) // 2]
                print(f"{pattern} n={n:,} {name}: median {med:.3e}s", flush=True)
                rows += [[name, n, pattern, i, repr(t)] for i, t in enumerate(times)]
                memory.append([name, n, pattern, memprobe.peak_bytes(func, data)])
    if quick:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "prof.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["algorithm", "records", "pattern", "trial", "seconds"])
        writer.writerows(rows)
    print("saved", OUT / "prof.csv")
    if memprobe.AVAILABLE:
        with open(OUT / "prof_memory.csv", "w", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["algorithm", "records", "pattern", "peak_bytes"])
            writer.writerows(memory)
        print("saved", OUT / "prof_memory.csv")


if __name__ == "__main__":
    main()
