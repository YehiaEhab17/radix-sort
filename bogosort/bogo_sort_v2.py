import random
from collections.abc import Iterable


# similiar to selection sort
def bogo_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)

    i = 0
    while i < len(values):
        if prevent_local(values, i):
            i += 1

        else:
            shuffle_from(values, i - 1)
            i = max(i - 1, 0)

    return values


def shuffle_from(values: list[int], k: int):
    tail = values[k:]
    random.shuffle(tail)
    values[k:] = tail


def prevent_local(values: list[int], i: int) -> bool:
    if i == 0:
        return True
    return values[i - 1] <= min(values[i:])
