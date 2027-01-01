# Mini TPU 02 — from mesh to programmable FPGA tile

The archived Lab 01 ZIP is byte-identical to the retrieved saved copy. This independent implementation extends its output-stationary dataflow. Madhav’s original RTL and constraints remain unavailable. The new command interface supersedes the Lab 01 proposal.

## Reproduce
Linux, Python 3.12, make, C++20 compiler. In the extracted directory run
```
python3 -m pip install --target deps verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310
bash run.sh
bash conv.sh
bash prove.sh
bash map.sh
```
The full sweep can take minutes. See results.txt, conv.txt, formal.txt and resources*.txt for recorded runs. The SAT flow makes a temporary formal.sv with control.svh inserted. It removes the data output to isolate control. The mapping flow stops before LUT mapping because the initial ABC9 run stopped without a final report. Verify successful completion by the End of script marker.

## Interface and timing
Choose N=4 or 8. At rising edge with cmd_valid and cmd_ready, clear mesh and snapshot m1=m−1, n1=n−1, k1=K−1, mode and shift. The encoding uses every bit pattern. Only one command can be outstanding. Mode bit 0 enables ReLU, bit 1 enables quantization, in that order. The multiplier is fixed at 1 in this version. Divide magnitude by 2^shift, round half away from zero, restore sign, clamp to signed INT8 and sign-extend to 32 bits. Shift 0 is exact before clamping.

Send K paired words with in_valid and in_ready. Low byte is lane 0. Word p holds signed A[:,p] and B[p,:]. Invalid lanes are ignored even with garbage. Two banks allow one synchronous read each per cycle. PRIME prefetches word zero. At RUN edge t, lane i has i skew delays before moving across row i. Both operands for p coincide at (i,j) when t=p+i+j. Induction on each hop follows from every delay and PE advancing on the same enable. After edge t the sum contains exactly terms 0 through min(K−1,t−i−j), empty for a negative limit. Last product at K−1+2(N−1) explains the fixed drain. This is a mathematical argument, separate from the SAT checks.

SEND returns N² scalar words in row-major order, padded with zeros. Consume when out_valid and out_ready, with last on the final word. Pause stalls issue, load, prime and compute. During SEND use out_ready for backpressure. Keep inputs stable while waiting for acceptance. Synchronous active-high reset cancels all transfers. Old bank data cannot contribute because all K words must be rewritten. Interface uses custom handshakes. AXI integration remains open.

## Case matrix
|Requirement and reason|Expected domain or result|Observed|
|---|---|---|
|Signed MAC and wrap at both limits|256² ordered pairs × seeds 0, INT_MAX, INT_MIN, −1, modulo 2³²|262,144 passed against unsigned C++ addition|
|Reachable extreme sums, no accidental narrowing|64×(−128)²=1,048,576 and 64×(−128×127)=−1,040,384|Both full tiles passed for each N|
|Padding, K endpoints, mode order and rounding|N²×64×4×32 encoded commands, one seeded random dataset per bin|524,288/524,288 at 8, 131,072/131,072 at 4|
|Result order, padded lanes and last|All N² words including both extra extrema tiles|33,554,560 and 2,097,184 checked|
|Reset cancellation at all phases|Every pre-edge index of one full K=64 transaction per size|208/208 and 152/152 returned idle|
|Random wait states and unrelated input changes|Scoreboard tolerates arbitrary extra wait cycles|23,954,743 and 3,736,458 nonadvancing cycles, seed 817|
|Local state transitions independent of input timing|Symbolic control inputs and prior state, 15 lowered assertions per build|Yosys SAT passed both sizes, depth 3 skipping first 2 samples for history and registered checks|
|Convolution lowering, output tails and K splitting|Three shapes × four modes, compared to direct Python cross-correlation|12/12 passed, 64 RTL commands and 1,248 scalar outputs|

The proof checks reset, command capture, load progression, prime, run termination and output index transitions. It does not prove datapath equivalence, memory contents or eventual readiness. Five external binary controls (reset, pause, command valid, input valid, output ready) give 32 valuations each edge, unconstrained in SAT. Wait lengths are unbounded, so no finite test suite covers every trace. At fixed m,n,K there are 256^((m+n)K) active input arrays, reaching 2^8192 for the largest configuration. Configuration coverage does not imply exhaustive data coverage. The C++ bench varies inactive inputs and probes busy commands. It is a pin-level stress test, not an AXI compliance test. No UVM or four-state run.

conv.py lowers batch-one valid NHWC stride-one cross-correlation. For K=72 the host sums raw partials and applies activation once, since ReLU(+5)+ReLU(−4) differs from ReLU(+1). Example sizes keep sums inside INT32.

## FPGA tradeoff
[Board schematic](https://www.realdigital.org/downloads/bfea4bfc8ec2d05539fc8e2fa9cd66aa.pdf) identifies XC7Z007S-1CLG400C. [AMD DS190 table on page 3](https://docs.amd.com/api/khub/documents/juMnxca71Tf2gfjmNyjM8A/content) lists 66 DSPs, 50 RAMB36 equivalents, 14,400 LUTs and 28,800 FFs. The 80-DSP column belongs to XC7Z010. Confirm board revision before pin assignments.

|N|Yosys xc7 DSP48E1|Bank mapping|FDRE before LUT mapping|K=64 full command cycles|
|---|---|---|---|---|
|8|64/66|2 RAMB36E1|1,131|208|
|4|16/66|2 RAMB18E1|199|152|

Two banks hold 2×64×N bytes. A full command takes 1+K+1+(K+2N−2)+N² = 2K+2N+N² cycles without waits. Useful MACs = mnK. At an illustrative 100 MHz, N=8 peaks at 6.4 GMAC/s and delivers 4096/208×100 MHz = 1.969 GMAC/s without waits (30.77% of peak). A logical 8×8 tile on N=4 requires four commands, 608 cycles, 0.674 GMAC/s. The smaller build frees 48 DSPs but doubles input traffic unless data is cached. At N=8 and K=64 consume 1024 input bytes and emit 256 bytes even when quantized. This averages 615.4 MB/s total at the hypothetical clock. LOAD needs 1.6 GB/s instantaneous input and SEND needs 400 MB/s output. No DDR measurements.

## Next experiment
Run vivado -mode batch -source vivado.tcl -tclargs 8 and repeat with 4. Vivado was unavailable here. Inspect routed setup/hold, unconstrained paths, DSP packing and LUT headroom before selecting a build. This out-of-context script has no PS integration, board constraints or bitstream. Clock rate, power and hardware behavior remain unverified. Next add an AXI stream adapter with a 64-bit input gearbox and packed result words. Check stalled payload stability, beat counts, malformed TLAST and reset recovery before adding DMA. Explain why 64-bit ingress takes two beats per 8-lane operand pair and recalculate throughput.
