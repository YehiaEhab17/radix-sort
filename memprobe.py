"""Peak memory of one sort call, measured with tracemalloc.

Used for a separate, untimed run of every benchmark point: tracemalloc slows
the code down 2-3x, so it must never run during the timed trials.
tracemalloc does not exist on PyPy; there `peak_bytes` returns None.
"""

import gc
from collections.abc import Callable, Iterable

try:
    import tracemalloc

    AVAILABLE = True
except ImportError:  # PyPy
    AVAILABLE = False


def peak_bytes(func: Callable[[Iterable[int]], list[int]], data: list[int]) -> int | None:
    """Peak extra bytes allocated while func sorts a fresh copy of data."""
    if not AVAILABLE:
        return None
    copy = data.copy()  # made before tracing starts, so it is not counted
    gc.collect()
    tracemalloc.start()
    result = func(copy)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del result
    return peak
