#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c SHA256SUMS >/dev/null
source src/env.sh
mkdir -p proof
python3 dv/assemble.py witness >proof/witness.sv
for n in 4 8; do
  # Reset, first issue to stalled first word, abort, second issue
  # through last with a compute stall, observe idle.
  depth=$((1+(2+2*n+1)+1+(2+2*n+n*n+1)+1))
  log=proof/witness$n.log
  yowasp-yosys -p "read_verilog -formal -sv proof/witness.sv; chparam -set N $n tile; hierarchy -top tile; proc; flatten; delete -output tile/data; opt_clean; opt; sat -seq $depth -set-init-zero -set-at 1 rst 1 -set k1 0 -set-at $depth milestone 5 -set-at $depth state 0 -show-ports -show milestone -show state -show idx" >"$log" 2>&1 || { tail "$log"; exit 1; }
  grep -q 'SAT solving finished - model found:' "$log"
  echo "COVER N=$n frames=$depth"
done
