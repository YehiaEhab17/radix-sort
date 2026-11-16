from collections.abc import Callable, Iterable
from random import Random
from statistics import median
from time import perf_counter
from typing import Any

from heap_sort import heap_sort
from merge_sort import merge_sort
from quick_sort import quick_sort
from radix_sort import radix_sort, radix_sort_pow2


def make_random(size: int, max_value: int, seed: int = 123) -> list[int]:
    rng = Random(seed)
    return [rng.randint(0, max_value) for _ in range(size)]


def make_sorted(size: int, max_value: int, seed: int = 123) -> list[int]:
    rng = Random(seed)
    return sorted([rng.randint(0, max_value) for _ in range(size)])


ALGORITHMS = {
    "radix (base 10)": radix_sort,
    "radix (base 256)": radix_sort_pow2,
    "merge": merge_sort,
    "quick": quick_sort,
    "heap": heap_sort,
    "python sort": sorted,
}


def verify_all() -> None:
    data = make_random(1234, 1234, 1234)  # a list of a few thousand numbers
    expected = sorted(data)
    for name, func in ALGORITHMS.items():
        assert func(data) == expected, f"{name} produced a wrong result"
        print(name + ": ok")


def time_once(func: Callable[[Iterable[int]], list[int]], data: list[int]) -> float:
    data = data.copy()
    start = perf_counter()
    func(data)
    elapsed = perf_counter() - start

    return elapsed


def time_trials(
    func: Callable[[Iterable[int]], list[int]], data: list[int], trials: int
) -> float:
    return median([time_once(func, data) for _ in range(trials)])


TRIALS = {
    1000: 15,
    10000: 7,
    100000: 3,
    1000000: 1,
}


def run_benchmarks(
    sizes: Iterable[int] = (10**3, 10**4, 10**5, 10**6),
    max_vals: Iterable[int] = (10**2, 10**5, 10**9),
):
    results: list[list[Any]] = []
    verify_all()
    for source_name, source in (
        ("random data", make_random),
        ("sorted data", make_sorted),
    ):
        for size in sizes:
            for max_val in max_vals:
                data = source(size, max_val)
                for name, func in ALGORITHMS.items():
                    secs = time_trials(func, data, TRIALS[size])
                    print(f"{name} {size} {max_val} {source_name}: {secs:.3e}s")
                    results.append([name, source_name, size, max_val, secs])

    return results
