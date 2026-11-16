from collections.abc import Iterable
from random import randint


def quick_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)
    if len(values) <= 1:
        return values
    pivot = values[randint(0, len(values) - 1)]

    smaller: list[int] = []
    larger: list[int] = []
    equal: list[int] = []

    for n in values:
        if n < pivot:
            smaller.append(n)
        elif n > pivot:
            larger.append(n)
        else:
            equal.append(n)

    return quick_sort(smaller) + equal + quick_sort(larger)
