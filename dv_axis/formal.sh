#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source src/env.sh
mkdir -p build
for n in 4 8; do
  yowasp-yosys -q -p "read_verilog -sv src/tile.sv axis/axis_tile.sv; chparam -set N $n axis_tile; hierarchy -top axis_tile; proc; flatten; memory -nomap -nordff; opt; dffunmap; write_smt2 -wires build/adapter$n.smt2"
  python3 dv_axis/prove.py "$n"
done
