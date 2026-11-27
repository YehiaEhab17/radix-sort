# radix-sort

Pure-Python implementations of radix sort, compared against merge sort, quick sort, heap sort and Python's built-in `sorted`, and an experiment to try and improve bogo sort while keeping its spirit.

Everything sorts lists of non-negative integers and has no dependencies beyond the standard library.

## Requirements

Python 3.10 or newer (`itertools.pairwise` is used in the bogosort variants).

## Layout

| Path | What it is |
| --- | --- |
| `radix_sort.py` | `naive_radix_sort` (base 10 via `log10`), `radix_sort(values, base=10)` (LSD, any base), `radix_sort_pow2(values, base=256)` (bit shifts and masks, base must be a power of 2) |
| `merge_sort.py` | `merge_sort` (top-down, returns a new list) |
| `quick_sort.py` | `quick_sort` (random pivot, three-way partition, not in place) |
| `heap_sort.py` | `heap_sort` (in-place sift-down on a copy) |
| `harness.py` | Benchmark harness: input generators, correctness check, timing (median of several trials) |
| `bogosort/` | Bogosort variants, see below |

Every sort takes any iterable of ints and returns a new sorted list; the input is not modified.

## Usage

```python
from radix_sort import radix_sort, radix_sort_pow2

radix_sort([170, 45, 75, 90, 802, 24, 2, 66])           # base 10
radix_sort([170, 45, 75, 90, 802, 24, 2, 66], base=16)  # any base >= 2
radix_sort_pow2([170, 45, 75, 90, 802, 24, 2, 66])      # base 256
```

### Benchmark harness

```python
from harness import verify_all, run_benchmarks

verify_all()                  # every algorithm vs. sorted() on a few thousand numbers
rows = run_benchmarks()       # [name, input kind, size, max value, seconds] per run
```

`run_benchmarks` sweeps sizes 10^3 to 10^6 and maximum values 10^2, 10^5 and 10^9, on random and already-sorted input. Trial counts shrink as sizes grow (15 at 10^3, 5 at 10^6) and the reported time is the median. The default sweep up to 10^6 elements takes a while in pure Python; pass smaller `sizes` / `max_vals` for a quick run (sizes must be keys of `TRIALS` in `harness.py`: 10^3, 10^4, 10^5 or 10^6).

## Findings

Setup: uniform random integers in [0, 10^9] (fixed seed, identical for every algorithm), CPython 3.14 on a Ryzen 5 5600H pinned to one core, with follow-up experiments under PyPy 3.11 and on a second machine (i3-7020U). Each trial sorts a fresh copy; the statistic is the median over 15 to 301 trials (more than the defaults in `harness.py`; the runner scripts used for these runs are not included). Every output was checked against `sorted()`. The raw data and charts are not part of this repository. Absolute times at n = 10^6 varied by 33-54% across three full runs while ratios between algorithms varied much less, so the ratios are the more reliable quantity.

Median time:

| n | radix (b = 256) | radix (b = 10) | quick | merge | heap | `sorted()` (C) |
| --- | --- | --- | --- | --- | --- | --- |
| 10^3 | **0.41 ms** | 0.71 ms | 1.07 ms | 1.61 ms | 1.68 ms | 0.04 ms |
| 10^6 | **1.00 s** | 2.13 s | 2.50 s | 3.63 s | 5.72 s | 0.28 s |

- **Ranking.** Radix sort (b = 256) is the fastest of the four hand-written sorts at both n = 10^3 and n = 10^6, 2.5x faster than the next best (quick) at 10^6. At 10^6 its min-max range does not overlap with any comparison sort. The ranking is the same on sorted input, on the second machine and under PyPy.
- **Operation counts.** Per element at n = 10^6: 4 digit extractions for radix (one per pass), against 18.7 comparisons for merge, 36.8 for heap and 37-40 for quick (the last varies with the random pivots). The CPython speedup tracks this ratio, since each interpreted operation has a high fixed cost.
- **Base.** The speedup of b = 256 over b = 10 comes entirely from the pass count (4 vs. 10): `radix_sort` (`//`, `%`) and `radix_sort_pow2` (`>>`, `&`) run at the same speed at equal b. Time per element is U-shaped in b (fewer passes against more buckets). The optimum rises with n (about 64 at 10^3, 4,096 at 10^5, a plateau over 1,024-32,768 at 10^6), and b = 256 is near-optimal throughout.
- **Small n.** Radix is slower than the comparison sorts below roughly 30-100 elements (at n = 10, 74 us against 6 us for quick) because each pass allocates b buckets.
- **Key width.** Cost is proportional to the number of passes, so it grows with the maximum value, while the comparison sorts are insensitive to it. At n = 10^6, radix (b = 256) falls behind quick sort at a maximum of about 10^30 (13 passes), behind merge at 10^40 and behind heap at 10^60. Under PyPy the crossover is at 10^24 for every base tested, just past the 64-bit limit (2^63 is about 9.2 x 10^18). This is consistent with a switch to arbitrary-precision integers but was not tested directly.
- **Input order and duplicates.** Radix time is flat across random, sorted, reversed and nearly sorted input (40-44 ms at n = 10^5), and across 10 to 100,000 distinct values (31-53 ms at fixed key width). Quick sort benefits from duplicates through its equal-element pile (about 10x faster at 10 distinct values).
- **Quick sort pivot choice.** A textbook quick sort (last-element pivot, two-way partition) degrades to O(n^2) on ordered input: 1,070 ms on sorted input at n = 5,000, against 5.8 ms for the random-pivot, three-pile version here and 2.7 ms for radix.
- **Stability.** Radix, merge and this quick sort left no tied neighbours out of order; heap sort left 59%. The quick sort's stability is a side effect of appending to its piles in order, not a design guarantee. LSD radix sort is correct only if each pass is stable.
- **Memory.** Peak extra memory per element at n = 10^6 (`tracemalloc`): heap 8 bytes (in place), radix 25 and merge 32 (identical across runs), quick 82 (range 67-100, since it depends on the pivots).
- **Runtime.** PyPy ran the same code 5-18x faster than CPython at n = 10^6. Heap sort gained most and went from the slowest comparison sort to the fastest, consistent with it working in place on one list while quick and merge sort allocate new lists. The ratio of heap time to radix time fell from 5.7 to 2.0.
- **Radix vs. `sorted()` under PyPy.** Unexpectedly, the pure-Python radix sort (b = 256) matches or beats the built-in `sorted()` (Timsort, precompiled rather than JIT-compiled from user code) under PyPy: 147 ms vs. 164 ms at n = 10^6 (about 11% faster) and 1.6 s vs. 1.9 s at n = 10^7. Under CPython `sorted()` is 3.6x faster. The likely cause is that PyPy's JIT compiles the radix loops (fixed pass count, simple shift and mask) to near machine code, whereas `sorted()` gained only 1.6x from PyPy and is bounded by its comparison count (about 18.6 per element, the same as merge sort). This explanation is untested, and the 11% margin at n = 10^6 is comparable to the run-to-run variation in ratios (about 15%), so "about level" is the safer reading at that size.
- **Cost per element at large n.** Radix (b = 256) costs about 370 ns per element at 3,000-10,000 elements and about 1,000 ns at 10^6 (2.7x), with a constant pass count. Disabling the garbage collector changed nothing (ratio 0.97-1.01), and page faults per element were constant (about 0.012), so both are ruled out. Reading existing int objects in shuffled memory order, with no sorting, costs 21 ns per element at 10^5 and 71 ns at 10^6, against a flat 17-19 ns in allocation order, and the cost starts rising at a smaller n on the machine with the smaller L3 cache (100,000 on the 3 MB i3, 300,000 on the 16 MB Ryzen). The working hypothesis is cache misses on the scattered int objects. It is consistent with these measurements but unproven, since hardware cache counters were not available.

These results hold for pure-Python implementations on non-negative integers and two x86 machines. Compiled implementations, other key types or other hardware can change the ranking.

## Bogosort variants

An exercise in making the worst sorting algorithm slightly less bad. Each file in `bogosort/` defines `bogo_sort`:

| File | Idea |
| --- | --- |
| `bogo_sort_v0.py` | Classic: check if sorted, otherwise shuffle everything |
| `bogo_sort_v1_1.py` | Scan left to right; on the first out-of-order pair, shuffle the tail and step back one position |
| `bogo_sort_v1_2.py` | Same code as v1_1 with a TODO for a "wait instead of unwinding immediately" variant |
| `bogo_sort_v2.py` | Selection-sort-like: only advance when the element before `i` is no larger than everything after it |
| `bogo_sort_v3.py` | **Unfinished** sketch of a merge-sort-like version; it does not terminate or return a result |
| `bogo_sort_v4_1.py` | Lock every element that is already in its final position; shuffle all unlocked elements together |
| `bogo_sort_v4_2.py` | Same locking, but shuffle each segment between locked elements separately |

```python
from bogosort.bogo_sort_v4_2 import bogo_sort

bogo_sort([5, 2, 9, 1, 7, 3])
```

Keep inputs small. v0 is factorial in the list length, and the others only help up to a point.

## Notes and caveats

- These are teaching/benchmark implementations. For real work use `sorted()`, which is far faster than any of these in CPython.
- Radix sort only handles non-negative integers. Negative values are not supported and are not rejected: they produce an incorrectly ordered result without raising an error.
- `harness.py` has no command-line entry point; import and call it as shown above.
- `bogo_sort_v3.py` is incomplete and is kept only as a record of the idea.
