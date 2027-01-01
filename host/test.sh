#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source src/env.sh
mkdir -p build
verilator --version
for n in 4 8; do
  verilator --cc --exe --build -j 2 --top control -GN=$n --Mdir build/host$n \
    -CFLAGS "-std=c++20 -DSIZE=$n" host/control.sv host/test.cpp >build/host$n.log
  build/host$n/Vcontrol
done
verilator --cc --exe --build -j 2 --top burst_plan --Mdir build/plan \
  -CFLAGS "-std=c++20 -UNDEBUG" host/burst_plan.sv host/plan.cpp >build/plan.log
build/plan/Vburst_plan
