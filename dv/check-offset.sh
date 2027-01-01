#!/bin/bash
# Negative control after make compose. Perturb the reference, never the RTL.
set -euo pipefail
cd "$(dirname "$0")/.."
source src/env.sh
test -s proof/tile4.smt2
sed 's/p = t-i-j$/p = t-i-j-1/' dv/compose.py >proof/offset.py
if python3 proof/offset.py 4 >proof/offset.log 2>&1; then
  echo 'ERROR: wrong alignment survived'
  exit 1
fi
grep -Fq "AssertionError: (4, 'arrival 0,0 t=0', sat," proof/offset.log
echo 'Detected late operand reference N=4 cell=(0,0) t=0'
