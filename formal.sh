#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
source src/env.sh
mkdir -p proof
sed -n '/wire signed .* act=/,/assign data=/p' src/tile.sv >proof/post
sed '/INSERT/r proof/post' arithmetic.sv >proof/miter.sv
prove(){
 yowasp-yosys -p "read_verilog -formal -sv $2; $3 hierarchy -top $1; proc; flatten; async2sync; chformal -lower; $4 opt_clean -purge; memory_map; opt; sat $5 -prove-asserts -verify" >proof/$6.log 2>&1
 grep -q 'SAT proof finished - no model found: SUCCESS' proof/$6.log
 echo PASS "$6"
}
for top in mac_check post_check; do prove "$top" "src/tile.sv proof/miter.sv" "" "" "" "$top"; done
if [[ ${1:-} == arithmetic ]]; then exit 0; fi
for part in local bank; do
 { sed '$d' src/tile.sv; if [[ $part == local ]]; then cat src/control.svh; fi; cat "$part.svh"; echo endmodule; } >proof/$part.sv
 for n in 4 8; do
 prove tile proof/$part.sv "chparam -set N $n tile;" 'delete -output tile/data;' '-seq 3 -prove-skip 2' "$part$n"
 done
done
