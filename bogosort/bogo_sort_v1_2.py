import random
from collections.abc import Iterable


# TODO: will instead of unwinding immediately, wait
def bogo_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)

    i = 0
    while i < len(values) - 1:
        if values[i] > values[i + 1]:
            tail = values[i:]
            random.shuffle(tail)
            values[i:] = tail
            i = max(i - 1, 0)
        else:
            i += 1

    return values
