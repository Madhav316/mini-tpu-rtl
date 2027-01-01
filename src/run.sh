#!/bin/bash
set -eu
cd "$(dirname "$0")"
source env.sh
verilator --version
for n in 8 4; do
 verilator -cc --exe --build -j 3 -Wno-UNSIGNED --top tile -GN=$n --Mdir obj$n -CFLAGS "-std=c++20 -DSIZE=$n" tile.sv check.cpp >build$n.log
 obj$n/Vtile
done
verilator -cc --exe --build -j 3 --top mac --Mdir objmac -CFLAGS -std=c++20 tile.sv pairs.cpp > buildmac.log
objmac/Vmac
