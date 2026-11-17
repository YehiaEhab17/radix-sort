"""Peak memory per sort, measured by the operating system (works on PyPy too).

Each (runtime, algorithm, size) runs in a fresh process: build the data, read
the process's peak resident memory (ru_maxrss), sort, read it again. The
difference is the extra peak memory the sort needed, garbage collector
included. Results go to results/extra/rss.csv.

    ./venv/bin/python experiments_rss.py           # CPython and PyPy
    ./venv/bin/python experiments_rss.py quick     # smoke test, nothing saved
"""

import csv
import gc
import json
import resource
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "extra"
RUNTIMES = {"CPython": str(HERE / "venv" / "bin" / "python"), "PyPy": "pypy3"}


def worker(index: int, n: int) -> None:
    sys.path.insert(0, str(HERE))
    import harness

    name, func = list(harness.ALGORITHMS.items())[index]
    data = harness.make_random(n, 10**9, 123)
    gc.collect()
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # KiB on Linux
    result = func(data)
    after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert len(result) == n
    print(json.dumps({"algorithm": name, "before_kib": before, "after_kib": after}))


def main() -> None:
    quick = sys.argv[1:] == ["quick"]
    sizes, reps = ((10_000,), 1) if quick else ((100_000, 1_000_000), 3)
    sys.path.insert(0, str(HERE))
    import harness

    rows: list[list[object]] = []
    for runtime, exe in RUNTIMES.items():
        for n in sizes:
            for index in range(len(harness.ALGORITHMS)):
                for rep in range(reps):
                    out = subprocess.run([exe, __file__, "worker", str(index), str(n)],
                                         capture_output=True, text=True, check=True)
                    r = json.loads(out.stdout.strip().splitlines()[-1])
                    extra_mb = (r["after_kib"] - r["before_kib"]) / 1024
                    print(f"{runtime} n={n:,} {r['algorithm']}: +{extra_mb:.1f} MB", flush=True)
                    rows.append([runtime, r["algorithm"], n, rep, r["before_kib"], r["after_kib"]])
    if quick:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "rss.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["runtime", "algorithm", "records", "rep", "before_kib", "after_kib"])
        writer.writerows(rows)
    print("saved", OUT / "rss.csv")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "worker":
        worker(int(sys.argv[2]), int(sys.argv[3]))
    else:
        main()
