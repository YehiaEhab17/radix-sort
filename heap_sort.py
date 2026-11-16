from collections.abc import Iterable


def _sift_down(values: list[int], i: int, end: int) -> None:
    while True:
        left = 2 * i + 1
        right = 2 * i + 2

        biggest = i

        if left < end and values[left] > values[biggest]:
            biggest = left

        if right < end and values[right] > values[biggest]:
            biggest = right

        if biggest == i:
            return

        temp = values[i]
        values[i] = values[biggest]
        values[biggest] = temp

        i = biggest


def heap_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)
    n = len(values)
    for i in range(n // 2 - 1, -1, -1):
        _sift_down(values, i, n)

    for end in range(n - 1, 0, -1):
        temp = values[0]
        values[0] = values[end]
        values[end] = temp
        _sift_down(values, 0, end)

    return values
