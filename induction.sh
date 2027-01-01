#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
source src/env.sh
mkdir -p proof
{ sed '$d' src/tile.sv; cat rank.svh; echo endmodule; } >proof/rank.sv
for n in 4 8; do
 yowasp-yosys -p "read_verilog -formal -sv proof/rank.sv; chparam -set N $n tile; hierarchy -top tile; proc; flatten; chformal -lower; delete -output tile/data; opt_clean -purge; memory_map; opt; sat -seq 2 -prove-skip 1 -prove-asserts -verify" >proof/rank$n.log 2>&1
 grep -q 'SAT proof finished - no model found: SUCCESS' proof/rank$n.log
 echo PASS rank$n
done
