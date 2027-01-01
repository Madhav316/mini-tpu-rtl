#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source src/env.sh
mkdir -p proof
yowasp-yosys -V
for n in 4 8; do
  yowasp-yosys -q -p "read_verilog -sv src/tile.sv; chparam -set N $n tile; hierarchy -top tile; proc; flatten; setattr -set keep 1 w:*.h w:*.v; memory -nomap -nordff; opt; dffunmap; write_smt2 -wires proof/tile$n.smt2"
  python3 dv/compose.py "$n"
done
