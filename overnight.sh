#!/usr/bin/env bash
# Re-run every experiment with the high trial counts, under CPython and PyPy,
# then draw all charts and build the report.
#
#   ./overnight.sh            # run everything (a few hours)
#
# Each step's wall time goes to results/run_times.csv, the machine details to
# results/machine.txt. The laptop is kept awake with systemd-inhibit.
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${INHIBITED:-}" != 1 ]]; then
    exec env INHIBITED=1 systemd-inhibit --what=sleep:idle --who=radix-sort \
        --why="benchmarks running" "$0" "$@"
fi

PY=./venv/bin/python
PYPY=pypy3
mkdir -p results
TIMES=results/run_times.csv
echo "step,runtime,seconds" > "$TIMES"

{
    echo "date: $(date -Iseconds)"
    echo "cpu: $(lscpu | sed -n 's/^Model name: *//p')"
    echo "cores/threads: $(nproc --all) threads"
    echo "ram: $(free -h | awk '/^Mem:/ {print $2}')"
    echo "os: $(. /etc/os-release && echo "$PRETTY_NAME"), kernel $(uname -r)"
    echo "cpython: $($PY -c 'import sys; print(sys.version.split()[0])')"
    echo "pypy: $($PYPY -c 'import sys; print(sys.version.split()[0], sys.pypy_version_info[:3])')"
    echo "on ac power: $(cat /sys/class/power_supply/A*/online 2>/dev/null | head -1)"
} > results/machine.txt

step() {  # step <name> <runtime label> <command...>
    local name=$1 runtime=$2; shift 2
    echo ">>> $(date +%T) $name ($runtime)"
    local start=$SECONDS
    "$@"
    echo "$name,$runtime,$((SECONDS - start))" >> "$TIMES"
}

# CPython
step main          CPython "$PY" run_benchmark.py
step value_100k    CPython "$PY" experiments.py value100k
step duplicates    CPython "$PY" experiments.py duplicates
step patterns      CPython "$PY" experiments_more.py patterns
step sizes         CPython "$PY" experiments_more.py sizes
step bases         CPython "$PY" experiments_more.py bases
step ops           CPython "$PY" experiments_more.py ops
step memory        CPython "$PY" experiments_more.py memory
step stability     CPython "$PY" experiments_extra.py stability
step textbook      CPython "$PY" experiments_prof.py
step value_1m      CPython "$PY" experiments.py value1m
step big_10m       CPython "$PY" experiments_extra.py big

# PyPy (tracemalloc does not work on PyPy; operation counts are identical)
step main          PyPy "$PYPY" run_benchmark.py --out results/pypy
export EXPERIMENTS_OUT=results/experiments_pypy
step value_100k    PyPy "$PYPY" experiments.py value100k
step duplicates    PyPy "$PYPY" experiments.py duplicates
step patterns      PyPy "$PYPY" experiments_more.py patterns
step sizes         PyPy "$PYPY" experiments_more.py sizes
step bases         PyPy "$PYPY" experiments_more.py bases
step value_1m      PyPy "$PYPY" experiments.py value1m
export EXPERIMENTS_OUT=results/extra_pypy
step big_10m       PyPy "$PYPY" experiments_extra.py big
unset EXPERIMENTS_OUT

# Charts and report
"$PY" presentation/make_charts.py
"$PY" plot_experiments.py
EXPERIMENTS_OUT=results/experiments_pypy "$PY" plot_experiments.py
"$PY" plot_pypy.py
"$PY" plot_extra.py
"$PY" make_report.py
echo ">>> $(date +%T) done"
