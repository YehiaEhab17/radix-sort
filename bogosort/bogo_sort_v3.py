import random
from collections.abc import Iterable


# similiar to merge(?) sort
def bogo_sort(iterable: Iterable[int]) -> list[int]:
    sorted_vals: list[list[int]] = [[]]
    unsorted_vals: list[int] = []
    push_sorted = False

    def push(start: int, end: int):
        if push_sorted:
            sorted_vals.append(values[start:end])
        else:
            unsorted_vals.extend(values[start:end])

    values = list(iterable)

    while True:
        j = 0
        for i in range(len(values)-1):
            if i-j == 8:
                push(j, i+1)
                j = i
                continue

            if values[i] <= values[i + 1]:
                if not push_sorted:
                    push(j, i+1)
                    j = i
                    push_sorted = True

            else:
                if push_sorted:
                    push(j, i+1)
                    j = i
                    push_sorted = False


def shuffle_from(values: list[int], k: int):
    tail = values[k:]
    random.shuffle(tail)
    values[k:] = tail


def prevent_local(values: list[int], i: int) -> bool:
    if i == 0:
        return True
    return values[i - 1] <= min(values[i:])

def bogo_merge(pair: tuple[list[int],list[int]]):
    a, b = pair         
    result = a + b  

    