#!/usr/bin/env bash
# Gentle second-machine run for moon (always-on server): CPython only, lowest
# CPU and IO priority, no 10M run. Started from victus with:
#
#   rsync -a --include='*.py' --include='moon.sh' --exclude='*' ./ moon:~/radix-bench/
#   ssh moon 'systemd-run --user --unit=radix-bench --collect bash ~/radix-bench/moon.sh'
#
# Results land in ~/radix-bench/results/ and are copied back to victus
# results/moon/. Delete ~/radix-bench on moon afterwards.
set -euo pipefail
cd "$(dirname "$0")"

PY=(nice -n 19 ionice -c 3 python3)
mkdir -p results
TIMES=results/run_times.csv
echo "step,runtime,seconds" > "$TIMES"
{
    echo "date: $(date -Iseconds)"
    echo "cpu: $(lscpu | sed -n 's/^Model name: *//p')"
    echo "l3 cache: $(lscpu | sed -n 's/^L3 cache: *//p')"
    echo "cores/threads: $(nproc --all) threads"
    echo "ram: $(free -h | awk '/^Mem:/ {print $2}')"
    echo "os: $(. /etc/os-release && echo "$PRETTY_NAME"), kernel $(uname -r)"
    echo "cpython: $(python3 -c 'import sys; print(sys.version.split()[0])')"
    echo "priority: nice 19, ionice idle (shares the machine with moon's services)"
} > results/machine.txt

step() {
    local name=$1; shift
    echo ">>> $(date +%T) $name"
    local start=$SECONDS
    "$@"
    echo "$name,CPython,$((SECONDS - start))" >> "$TIMES"
}

step main       "${PY[@]}" run_benchmark.py
step sizes      "${PY[@]}" experiments_more.py sizes
step value_100k "${PY[@]}" experiments.py value100k
step bases      "${PY[@]}" experiments_more.py bases
step patterns   "${PY[@]}" experiments_more.py patterns
echo ">>> $(date +%T) done"
