#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
source src/env.sh
{ sed '$d' src/tile.sv; cat monitor.svh; echo endmodule; } > checked.sv
for n in 4 8; do
 verilator -cc --assert --exe --build -j 3 -Wno-UNSIGNED -Wno-WIDTHEXPAND --top tile -GN=$n --Mdir sim$n -CFLAGS "-std=c++20 -DSIZE=$n" checked.sv driver.cpp >compile$n.log
 python3 oracle.py "$n" | sim$n/Vtile
done
