#!/bin/bash
set -eu
source env.sh
# Insert properties only into the formal copy of tile.
sed '$d' tile.sv > formal.sv
cat control.svh >> formal.sv
echo endmodule >> formal.sv
for n in 4 8; do
 yowasp-yosys -p "read_verilog -formal -sv formal.sv; chparam -set N $n tile; hierarchy -top tile; proc; flatten; async2sync; chformal -lower; delete -output tile/data; opt_clean -purge; memory_map; opt; sat -seq 3 -prove-skip 2 -show-ports -show-regs -prove-asserts -verify" > proof$n.log 2>&1
 grep 'SAT proof finished' proof$n.log
done
