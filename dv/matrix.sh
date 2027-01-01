#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c SHA256SUMS >/dev/null
source src/env.sh
mkdir -p proof
for part in "$@"; do
  frames="-seq 2 -prove-skip 1"
  cut=""
  if [[ $part == mesh ]]; then cut="cutpoint tile/qa tile/qb;"; fi
  if [[ $part == select ]]; then frames="-seq 1"; fi
  python3 dv/assemble.py "$part" > "proof/$part.sv"
  for n in 4 8; do
    log=proof/$part$n.log
    yowasp-yosys -p "read_verilog -formal -sv proof/$part.sv; chparam -set N $n tile; hierarchy -top tile; proc; flatten; chformal -lower; delete -output tile/data; $cut opt_clean -purge; memory_map; opt; sat $frames -prove-asserts -verify -show-ports" > "$log" 2>&1 || { tail -30 "$log"; exit 1; }
    grep -q 'Import proof for assert' "$log"
    grep -q 'SAT proof finished - no model found: SUCCESS' "$log"
    echo PASS "$part$n"
  done
done
