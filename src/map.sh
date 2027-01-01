#!/bin/bash
set -eu
source env.sh
for n in 8 4; do
 yowasp-yosys -p "read_verilog -sv tile.sv; chparam -set N $n tile; synth_xilinx -family xc7 -top tile -flatten -noiopad -noclkbuf -run :map_luts; check; stat" > map$n.log 2>&1
 grep -q "End of script" map$n.log
 tail -45 map$n.log > resources$n.txt
done
