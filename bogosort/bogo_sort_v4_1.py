import random
from collections.abc import Callable, Iterable
from itertools import pairwise
from math import inf


# Lock any final element, shuffle all unlocked elements together
def bogo_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)

    while True:
        # init
        pivot_indices: list[int] = []

        # get running vals
        maxes = get_running(True, values)
        mins = get_running(False, values)

        # get the pivots
        for i, n in enumerate(values):
            if n >= maxes[i] and n <= mins[i]:
                pivot_indices.append(i)

        if len(pivot_indices) == len(values):
            break

        # get the boundaries
        boundaries = [-1, *pivot_indices, len(values)]

        # shuffle the segments
        unsorted: list[int] = []
        for a, b in pairwise(boundaries):
            if b - a > 1:
                unsorted.extend(values[a + 1 : b])
        random.shuffle(unsorted)

        offset = 0
        for a, b in pairwise(boundaries):
            if b - a > 1:
                values[a + 1 : b] = unsorted[offset : offset + b - a - 1]
                offset += b - a - 1

    return values


def get_running(get_max: bool, values: list[int]) -> list[float]:
    fn: Callable[..., float]
    fn, sentinel, direction = (max, -inf, 1) if get_max else (min, inf, -1)

    result: list[float] = [sentinel] * len(values)

    acc = sentinel
    for i in range(len(values))[::direction]:
        result[i] = acc
        acc = fn(values[i], acc)

    return result
