#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c dv_axis/inputs.sha256
bash dv_axis/formal.sh
for n in 4 8; do
  exe=build/axis$n/Vaxis_tile
  python3 dv_axis/packets.py "$n" | "$exe" | tee "build/axis-dv$n.log"
  # 64 headers plus sum(K*N/4) payload positions, one retry per fault.
  faults=$((64 + 2080*n/4))
  packets=$((1 + faults + 512 + 256 + n*n/2 + 2 + (n==8)))
  grep -q " packets=$packets .* errors=$((faults+257)) " "build/axis-dv$n.log"
  # Require the specific wrong-word diagnostic, not just any failure.
  python3 dv_axis/packets.py "$n" --swap >build/swapped$n.txt
  if "$exe" <build/swapped$n.txt >build/swapped$n.log 2>&1; then
    echo "Swapped reference survived" >&2
    exit 1
  fi
  grep -Fq 'response data expected=18446674254721187840 got=4294951040' build/swapped$n.log
  echo "N=$n negative control detected"
done
