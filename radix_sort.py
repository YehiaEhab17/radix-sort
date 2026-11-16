from collections.abc import Iterable
from math import floor, log10


# attempt 1
def naive_radix_sort(iterable: Iterable[int]) -> list[int]:
    values = list(iterable)
    if not values:
        return []

    longest_number = max(values)
    digits = floor(log10(longest_number)) + 1

    for d in range(digits):
        buckets: list[list[int]] = [[] for _ in range(10)]

        for v in values:
            buckets[get_digit_at(v, d)].append(v)

        values = [value for array in buckets for value in array]

    return values


def get_digit_at(n: int, position: int) -> int:
    return (n // 10**position) % 10


# attempt 2
def radix_sort(iterable: Iterable[int], base: int = 10) -> list[int]:
    if base < 2:
        raise ValueError("base must be at least 2")

    values = list(iterable)
    if not values:
        return []

    max_val = max(values)

    exp = 1
    while max_val // exp > 0:
        buckets: list[list[int]] = [[] for _ in range(base)]

        for v in values:
            buckets[(v // exp) % base].append(v)

        values = [value for array in buckets for value in array]
        exp *= base

    return values


def radix_sort_pow2(iterable: Iterable[int], base: int = 256) -> list[int]:
    if base < 2 or base & (base - 1) != 0:
        raise ValueError("base must be at least 2 and a power of 2")

    bits = base.bit_length() - 1
    mask = base - 1
    shift = 0

    values = list(iterable)
    if not values:
        return []

    max_val = max(values)

    while (max_val >> shift) > 0:
        buckets: list[list[int]] = [[] for _ in range(base)]

        for v in values:
            buckets[(v >> shift) & mask].append(v)

        values = [value for array in buckets for value in array]
        shift += bits

    return values
