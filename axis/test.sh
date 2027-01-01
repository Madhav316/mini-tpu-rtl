#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source src/env.sh
mkdir -p build
yowasp-yosys -p 'read_verilog -sv -formal axis/axis_tile.sv; prep -top axis_pack; chformal -lower; sat -seq 2 -prove-skip 1 -prove-asserts -verify' >build/axis_sat.log 2>&1
grep 'SAT proof finished - no model found: SUCCESS' build/axis_sat.log
for n in 4 8; do
  verilator --cc --exe --build --assert -j 2 -Wno-UNSIGNED --top axis_tile -GN=$n \
    --Mdir build/axis$n -CFLAGS "-std=c++20 -DSIZE=$n" \
    src/tile.sv axis/axis_tile.sv axis/score.cpp >build/axis$n.log
  python3 axis/reference.py "$n" | build/axis$n/Vaxis_tile
done
