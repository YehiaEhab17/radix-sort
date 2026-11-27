import random
from collections.abc import Iterable


def bogo_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)

    while True:
        for i in range(len(values) - 1):
            if values[i] > values[i + 1]:
                break
        else:
            return values

        random.shuffle(values)
