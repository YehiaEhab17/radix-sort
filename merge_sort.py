from collections.abc import Iterable


def _merge(left: list[int], right: list[int]):
    result: list[int] = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1

    result += left[i:]
    result += right[j:]

    return result


def merge_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)

    if len(values) <= 1:
        return values

    half_length = len(values) // 2
    left = merge_sort(values[:half_length])
    right = merge_sort(values[half_length:])

    return _merge(left, right)
