"""Build results/report.html and results/report.pdf from every experiment.

Images, tables and captions only. Sections whose data is missing are skipped.

    ./venv/bin/python make_report.py
"""

import csv
import html
import subprocess
from collections.abc import Callable
from pathlib import Path
from statistics import median

import plot_experiments as pe

ROOT = Path(__file__).parent / "results"
CP, PP = ROOT / "experiments", ROOT / "experiments_pypy"


def read(path: Path) -> list[dict[str, str]]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def t(s: float) -> str:
    if s < 1e-3:
        return f"{s * 1e6:.0f} µs"
    if s < 1:
        return f"{s * 1e3:.2f} ms"
    return f"{s:.2f} s"


def wall(step: str, runtime: str) -> str:
    path = ROOT / "run_times.csv"
    if not path.exists():
        return ""
    for r in read(path):
        if r["step"] == step and r["runtime"] == runtime:
            sec = int(r["seconds"])
            return f"{sec // 60} min {sec % 60} s" if sec >= 60 else f"{sec} s"
    return ""


def trials(rows: list[dict[str, str]], keys: tuple[str, ...]) -> str:
    counts: dict[tuple[str, ...], int] = {}
    for r in rows:
        k = tuple(r[c] for c in keys)
        counts[k] = counts.get(k, 0) + 1
    lo, hi = min(counts.values()), max(counts.values())
    return f"{lo}" if lo == hi else f"{lo}–{hi}"


def table(head: list[str], body: list[list[str]]) -> str:
    th = "".join(f"<th>{html.escape(h)}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>" for row in body)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>"


def pivot(rows: list[dict[str, str]], row_key: str, col_key: str, fmt: Callable[[list[float]], str],
          col_label: Callable[[str], str] = str) -> str:
    cols = sorted({r[col_key] for r in rows}, key=lambda c: (len(c), c) if c.isdigit() else (0, c))
    if all(c.isdigit() for c in cols):
        cols = sorted(cols, key=int)
    else:
        cols = list(dict.fromkeys(r[col_key] for r in rows))
    cells: dict[tuple[str, str], list[float]] = {}
    for r in rows:
        cells.setdefault((r[row_key], r[col_key]), []).append(float(r["seconds"]))
    names = list(dict.fromkeys(r[row_key] for r in rows))
    body = [[pe.LABELS.get(n, n)] + [fmt(cells[(n, c)]) if (n, c) in cells else "" for c in cols] for n in names]
    return table([""] + [col_label(c) for c in cols], body)


def med_range(s: list[float]) -> str:
    return f"{t(median(s))} ({t(min(s))}–{t(max(s))})"


def med(s: list[float]) -> str:
    return t(median(s))


def fig(path: Path, caption: str) -> str:
    if not path.exists():
        return ""
    rel = path.relative_to(ROOT)
    return f'<figure><img src="{rel}"><figcaption>{html.escape(caption)}</figcaption></figure>'


def thousands(c: str) -> str:
    return f"{int(c):,}"


SECTIONS: list[str] = []


def section(title: str, *parts: str) -> None:
    body = "".join(p for p in parts if p)
    if body:
        SECTIONS.append(f"<section><h2>{html.escape(title)}</h2>{body}</section>")


def main_benchmark() -> None:
    for runtime, path, step_rt in (("CPython", ROOT / "trials.csv", "CPython"), ("PyPy", ROOT / "pypy" / "trials.csv", "PyPy")):
        if not path.exists():
            continue
        rows = [r for r in read(path) if r["input_type"] == "random data" and r["max_value"] == "1000000000"]
        n_trials = trials(read(path), ("algorithm", "input_type", "size", "max_value"))
        section(
            f"Main benchmark, {runtime}: random values up to 10^9",
            pivot(rows, "algorithm", "size", med_range, thousands),
            f"<p class='cap'>Median (fastest–slowest). Trials per cell: {n_trials}. "
            f"Whole run (random + sorted, values up to 10^2 / 10^5 / 10^9): {wall('main', step_rt)}.</p>",
        )
        sorted_rows = [r for r in read(path) if r["input_type"] == "sorted data" and r["max_value"] == "1000000000"]
        section(f"Main benchmark, {runtime}: sorted values up to 10^9",
                pivot(sorted_rows, "algorithm", "size", med_range, thousands))
    pypy_dir = ROOT / "pypy"
    section(
        "CPython vs PyPy",
        fig(pypy_dir / "cpython_vs_pypy.png", "Same code, two runtimes. Random values up to 10^9."),
        fig(pypy_dir / "speedup.png", "1,000,000 records, median."),
        fig(pypy_dir / "jit_warmup.png", "Every trial at 1,000 records in the order it ran. verify_all() runs each sort once before timing."),
    )


def value_size() -> None:
    parts: list[str] = []
    cross: list[list[str]] = []
    for d, rt in ((CP, "CPython"), (PP, "PyPy")):
        for name, step in (("value_100k", "value_100k"), ("value_1m", "value_1m")):
            p = d / f"{name}.csv"
            if not p.exists():
                continue
            rows = read(p)
            n = int(rows[0]["records"])
            parts.append(fig(d / f"{name}.png",
                             f"{rt}, {n:,} records, largest value 10^2 to 10^80. "
                             f"Trials per point: {trials(rows, ('algorithm', 'exponent'))}. Wall time: {wall(step, rt)}."))
            _, data = pe.load(name, "exponent") if d == CP else load_from(d, name)
            row = [rt, f"{n:,}"]
            for rival in ("quick", "merge", "heap"):
                x = pe.crossover(data, rival)
                row.append(f"10^{x} ({pe.passes_base256(x)} passes)" if x else "never")
            cross.append(row)
    if cross:
        parts.append(table(["runtime", "records", "radix 256 slower than quick from", "… than merge from", "… than heap from"], cross))
    section("Value size: where radix sort stops winning", *parts)


def load_from(d: Path, name: str) -> tuple[int, pe.Data]:
    old = pe.DIR
    pe.DIR = d
    try:
        return pe.load(name, "exponent")
    finally:
        pe.DIR = old


def simple(title: str, name: str, step: str, param: str, label: Callable[[str], str], note: str) -> None:
    parts: list[str] = []
    for d, rt in ((CP, "CPython"), (PP, "PyPy")):
        p = d / f"{name}.csv"
        if not p.exists():
            continue
        rows = read(p)
        n = rows[0]["records"]
        caption = (f"{rt}, {int(n):,} records. {note} Trials per point: {trials(rows, ('algorithm', param))}. "
                   f"Wall time: {wall(step, rt)}.")
        parts += [fig(d / f"{name}.png", caption), pivot(rows, "algorithm", param, med, label)]
    section(title, *parts)


def sizes() -> None:
    parts: list[str] = []
    for d, rt in ((CP, "CPython"), (PP, "PyPy")):
        p = d / "sizes.csv"
        if not p.exists():
            continue
        rows = read(p)
        parts += [
            fig(d / "sizes.png", f"{rt}, 10 to 1,000,000 records, values up to 10^9. "
                f"Trials per point: {trials(rows, ('algorithm', 'records'))}. Wall time: {wall('sizes', rt)}."),
            pivot(rows, "algorithm", "records", med, thousands),
        ]
    section("List size", *parts)


def bases() -> None:
    parts: list[str] = []
    for d, rt in ((CP, "CPython"), (PP, "PyPy")):
        p = d / "bases.csv"
        if not p.exists():
            continue
        rows = read(p)
        best: list[list[str]] = []
        for n in dict.fromkeys(r["records"] for r in rows):
            meds = {}
            for r in rows:
                if r["records"] == n and r["variant"] == "shift":
                    meds.setdefault(int(r["base"]), []).append(float(r["seconds"]))
            b = min(meds, key=lambda k: median(meds[k]))
            best.append([rt, f"{int(n):,}", f"{b:,}", t(median(meds[b])), t(median(meds[256]))])
        parts += [
            fig(d / "bases.png", f"{rt}, values up to 10^9, bases 2 to 65,536. "
                f"Trials per point: {trials(rows, ('variant', 'records', 'base'))}. Wall time: {wall('bases', rt)}."),
            table(["runtime", "records", "fastest base", "time at fastest base", "time at base 256"], best),
        ]
    section("Radix base", *parts)


def ops() -> None:
    p = CP / "ops.csv"
    if not p.exists():
        return
    rows = read(p)
    ns = sorted({int(r["records"]) for r in rows})
    by = {(r["algorithm"], int(r["records"])): r for r in rows}
    body = []
    for a in dict.fromkeys(r["algorithm"] for r in rows):
        radix = a.startswith("radix")
        body.append([pe.LABELS.get(a, a) + (" (digit extractions)" if radix else " (comparisons)")] +
                    [f"{int(by[(a, n)]['digit_extractions' if radix else 'comparisons']) / n:.1f}" for n in ns])
    algos = dict.fromkeys(r["algorithm"] for r in rows)
    radix_cmp = [[pe.LABELS.get(a, a), f"{int(by[(a, ns[-1])]['comparisons']):,}"] for a in algos if a.startswith("radix")]
    section("Operation counts (per number)",
            fig(CP / "ops.png", f"Counted with an int subclass; algorithms unchanged. One run per size. Wall time: {wall('ops', 'CPython')}."),
            table(["operations per number"] + [f"{n:,}" for n in ns], body),
            table(["radix: comparisons made by max() at " + f"{ns[-1]:,}", "count"], radix_cmp))


def memory() -> None:
    p = CP / "memory.csv"
    if not p.exists():
        return
    rows = read(p)
    ns = sorted({int(r["records"]) for r in rows})
    by = {(r["algorithm"], int(r["records"])): int(r["peak_bytes"]) for r in rows}
    body = [[pe.LABELS.get(a, a)] + [f"{by[(a, n)] / 1e6:.1f} MB ({by[(a, n)] / n:.0f} B/number)" for n in ns]
            for a in dict.fromkeys(r["algorithm"] for r in rows)]
    section("Peak extra memory (tracemalloc, CPython)",
            fig(CP / "memory.png", f"One run per size. Values up to 10^9. Wall time: {wall('memory', 'CPython')}."),
            table([""] + [f"{n:,} records" for n in ns], body))


def stability() -> None:
    p = ROOT / "extra" / "stability.csv"
    if not p.exists():
        return
    rows = read(p)
    body = [[pe.LABELS.get(r["algorithm"], r["algorithm"]), f"{int(r['tied_neighbours']):,}", f"{int(r['out_of_order']):,}",
             f"{100 * int(r['out_of_order']) / int(r['tied_neighbours']):.1f}%"] for r in rows]
    section("Stability",
            fig(ROOT / "extra" / "stability.png", f"{int(rows[0]['records']):,} values from 0 to 100, each tagged with its original position. "
                f"Wall time: {wall('stability', 'CPython')}."),
            table(["", "tied neighbours", "out of original order", "share"], body))


def textbook() -> None:
    p = CP / "prof.csv"
    if not p.exists():
        return
    rows = read(p)
    big = max(int(r["records"]) for r in rows)
    sel = [r for r in rows if int(r["records"]) == big]
    section("Textbook quick sort (last element as pivot)",
            fig(CP / "prof.png", f"CPython, 1,000 / 2,000 / 5,000 records. Trials per point: "
                f"{trials(rows, ('algorithm', 'pattern', 'records'))}. Wall time: {wall('textbook', 'CPython')}."),
            f"<p class='cap'>Median at {big:,} records:</p>",
            pivot(sel, "algorithm", "pattern", med))


def big_run() -> None:
    rows: list[dict[str, str]] = []
    for p in (ROOT / "extra" / "big.csv", ROOT / "extra_pypy" / "big.csv"):
        if p.exists():
            rows += [dict(r, runtime=r["runtime"].split()[0]) for r in read(p)]
    if not rows:
        return
    section("10,000,000 records",
            fig(ROOT / "extra" / "big.png", f"Random values up to 10^9. Trials per bar: {trials(rows, ('runtime', 'algorithm'))}. "
                f"Wall time: CPython {wall('big_10m', 'CPython')}, PyPy {wall('big_10m', 'PyPy')}."),
            pivot(rows, "algorithm", "runtime", med_range))


def setup() -> None:
    parts: list[str] = []
    m = ROOT / "machine.txt"
    if m.exists():
        lines = [ln.split(": ", 1) for ln in m.read_text().splitlines() if ": " in ln]
        parts.append(table(["machine", ""], [[k, v] for k, v in lines]))
    rt = ROOT / "run_times.csv"
    if rt.exists():
        rows = read(rt)
        total = sum(int(r["seconds"]) for r in rows)
        body = [[r["step"], r["runtime"], f"{int(r['seconds']) // 60} min {int(r['seconds']) % 60} s"] for r in rows]
        body.append(["total", "", f"{total // 3600} h {total % 3600 // 60} min"])
        parts.append(table(["step", "runtime", "wall time"], body))
    parts.append("<p class='cap'>Every trial sorts a fresh copy of the same seeded data (seed 123). "
                 "Every algorithm's output is checked against sorted() before timing. "
                 "Points are medians; error bars span the fastest and slowest trial.</p>")
    section("Setup", *parts)


def rss() -> None:
    p = ROOT / "extra" / "rss.csv"
    if not p.exists():
        return
    rows = read(p)
    ns = sorted({int(r["records"]) for r in rows})
    runtimes = list(dict.fromkeys(r["runtime"] for r in rows))
    extra: dict[tuple[str, str, int], list[float]] = {}
    for r in rows:
        extra.setdefault((r["algorithm"], r["runtime"], int(r["records"])), []).append(
            (int(r["after_kib"]) - int(r["before_kib"])) / 1024)
    head = [""] + [f"{rt}, {n:,}" for n in ns for rt in runtimes]
    body = [[pe.LABELS.get(a, a)] + [f"{median(extra[(a, rt, n)]):.1f} MB" for n in ns for rt in runtimes]
            for a in dict.fromkeys(r["algorithm"] for r in rows)]
    reps = trials(rows, ("runtime", "algorithm", "records"))
    section("Peak memory, measured by the OS (CPython and PyPy)",
            fig(ROOT / "extra" / "rss.png", f"Fresh process per run; extra peak resident memory during the sort, "
                f"garbage collector included. Values up to 10^9. Runs per bar: {reps}. Wall time: {wall('rss', 'both')}."),
            table(head, body))


def mem_table(rows: list[dict[str, str]], row_key: str, col_key: str, per_number: bool = False) -> str:
    cols = list(dict.fromkeys(r[col_key] for r in rows))
    if all(c.isdigit() for c in cols):
        cols = sorted(cols, key=int)
    cell = {}
    for r in rows:
        b = int(r["peak_bytes"])
        n = int(r["records"] if "records" in r else r["size"])
        cell[(r[row_key], r[col_key])] = f"{b / n:.0f} B/num" if per_number else f"{b / 1e6:.2f} MB"
    names = list(dict.fromkeys(r[row_key] for r in rows))
    label = thousands if all(c.isdigit() for c in cols) else str
    return table([""] + [label(c) for c in cols], [[pe.LABELS.get(n, n)] + [cell.get((n, c), "") for c in cols] for n in names])


def memory_all() -> None:
    note = "CPython only (tracemalloc does not exist on PyPy). One untimed run per point, separate from the timed trials."
    specs = [
        ("Memory: main benchmark", ROOT / "memory.csv", ROOT / "memory_main.png", "algorithm", "size",
         {"input_type": "random data", "max_value": "1000000000"}, True),
        ("Memory: value size, 100,000 records", CP / "value_100k_memory.csv", CP / "value_100k_memory.png", "algorithm", "exponent", {}, False),
        ("Memory: value size, 1,000,000 records", CP / "value_1m_memory.csv", CP / "value_1m_memory.png", "algorithm", "exponent", {}, False),
        ("Memory: duplicates", CP / "duplicates_100k_memory.csv", CP / "duplicates_100k_memory.png", "algorithm", "distinct", {}, False),
        ("Memory: list size", CP / "sizes_memory.csv", CP / "sizes_memory.png", "algorithm", "size", {}, True),
        ("Memory: radix base (shift variant)", CP / "bases_memory.csv", CP / "bases_memory.png", "records", "base", {"variant": "shift"}, False),
        ("Memory: input order", CP / "patterns_memory.csv", CP / "patterns_memory.png", "algorithm", "pattern", {}, False),
    ]
    for title, csv_path, img, row_key, col_key, keep, per_number in specs:
        if not csv_path.exists():
            continue
        rows = [r for r in read(csv_path) if all(r[k] == v for k, v in keep.items())]
        section(title, fig(img, note), mem_table(rows, row_key, col_key, per_number))
    p = CP / "prof_memory.csv"
    if p.exists():
        rows = read(p)
        big = max(int(r["records"]) for r in rows)
        section("Memory: textbook quick sort test", fig(CP / "prof_memory.png", note),
                mem_table([r for r in rows if int(r["records"]) == big], "algorithm", "pattern"))
    p = ROOT / "extra" / "big_memory.csv"
    if p.exists():
        rows = read(p)
        section("Memory: 10,000,000 records", f"<p class='cap'>{note}</p>",
                table(["", "peak extra memory"], [[pe.LABELS.get(r["algorithm"], r["algorithm"]),
                       f"{int(r['peak_bytes']) / 1e6:.0f} MB"] for r in rows]))


def machines() -> None:
    moon = ROOT / "moon"
    if not (moon / "trials.csv").exists():
        return
    specs = {}
    for m, d in (("victus", ROOT), ("moon", moon)):
        if (d / "machine.txt").exists():
            specs[m] = dict(ln.split(": ", 1) for ln in (d / "machine.txt").read_text().splitlines() if ": " in ln)
    keys = ["cpu", "l3 cache", "cores/threads", "ram", "cpython", "priority", "pinned to core"]
    spec_table = table(["", *specs], [[k] + [specs[m].get(k, "") for m in specs] for k in keys
                                      if any(k in specs[m] for m in specs)])
    walls = []
    if (moon / "run_times.csv").exists():
        mt = {r["step"]: int(r["seconds"]) for r in read(moon / "run_times.csv")}
        vt = {r["step"]: int(r["seconds"]) for r in read(ROOT / "run_times.csv") if r["runtime"] == "CPython"} \
            if (ROOT / "run_times.csv").exists() else {}
        for step_name, sec in mt.items():
            walls.append([step_name, f"{vt[step_name] // 60} min" if step_name in vt else "", f"{sec // 60} min"])
    med: dict[tuple[str, str], list[float]] = {}
    for m, d in (("victus", ROOT), ("moon", moon)):
        for r in read(d / "trials.csv"):
            if r["size"] == "1000000" and r["input_type"] == "random data" and r["max_value"] == "1000000000":
                med.setdefault((m, r["algorithm"]), []).append(float(r["seconds"]))
    algos = list(dict.fromkeys(a for _, a in med))
    body = [[pe.LABELS.get(a, a), t(median(med[("victus", a)])), t(median(med[("moon", a)])),
             f"{median(med[('moon', a)]) / median(med[('victus', a)]):.2f}x"] for a in algos]
    section("Two machines: victus vs moon (CPython)",
            spec_table,
            table(["step", "victus wall time", "moon wall time"], walls) if walls else "",
            fig(moon / "machines_main.png", "1,000,000 random integers up to 10^9."),
            table(["1,000,000 records", "victus", "moon", "moon / victus"], body),
            fig(moon / "machines_sizes.png", "List-size test on both machines; values up to 10^9."),
            fig(moon / "machines_ratio.png", "Median time on moon divided by median time on victus."),
            fig(moon / "machines_bases.png", "Radix base test on both machines (shift variant)."))


CSS = """
@page { size: A4; margin: 12mm; }
body { font-family: 'Noto Sans', sans-serif; color: #111; max-width: 1000px; margin: 0 auto; font-size: 12px; }
h1 { font-size: 22px; margin: 0 0 4px; }
h2 { font-size: 16px; margin: 22px 0 8px; border-bottom: 1px solid #ccc; padding-bottom: 3px; break-after: avoid; }
figure { margin: 10px 0; break-inside: avoid; }
img { width: 100%; }
figcaption, .cap { color: #555; font-size: 11px; margin-top: 2px; }
table { border-collapse: collapse; margin: 8px 0 14px; font-size: 11px; break-inside: avoid; }
th, td { border-bottom: 1px solid #ddd; padding: 3px 8px; text-align: right; white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
th { background: #f3f3f3; }
"""


def main() -> None:
    setup()
    main_benchmark()
    value_size()
    simple("Duplicates (every value has 10 digits)", "duplicates_100k", "duplicates", "distinct", thousands,
           "Values in [1,000,000,000, 2^30); x = number of distinct values.")
    sizes()
    bases()
    simple("Input order", "patterns", "patterns", "pattern", str, "Values up to 10^9; many duplicates = 100 distinct 10-digit values.")
    ops()
    memory()
    rss()
    stability()
    textbook()
    big_run()
    machines()
    memory_all()
    out = ROOT / "report.html"
    out.write_text(f"<!doctype html><meta charset='utf-8'><title>Radix sort experiments</title><style>{CSS}</style>"
                   f"<h1>Radix sort experiments</h1>{''.join(SECTIONS)}")
    print("wrote", out)
    pdf = ROOT / "report.pdf"
    subprocess.run(["chromium-browser", "--headless=new", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", out.resolve().as_uri()], check=True, capture_output=True)
    print("wrote", pdf)


if __name__ == "__main__":
    main()
