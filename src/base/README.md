# Mini TPU lab 01 | Follow one product
Independent provisional mesh. Original RTL, test logs and SDC unavailable. Do not attribute these results to the previous design. When recovered, preserve a read-only snapshot, record commit, top, ports, reset, constraints and library hashes, rerun its own regression and adapt these boundary vectors before modifying it.

## Reproduce on Linux with Python 3, make and C++20
From this folder, run
```
python3 -m pip install --target deps verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310
bash run.sh
source env.sh
yowasp-yosys -p 'read_verilog -sv mesh.sv; synth -top mesh -noabc; stat' > synth.log
```
See results.txt and synthesis.txt. Python computes an unskewed matrix product. Seed 817 covers four directed tiles (zeros, negative product, maximum positive product, partial ramp) and 100 random shapes. Verilator checks 64 final sums including padding, clear and stable outputs on poisoned hold cycles. Two-state simulation leaves X behavior open.

## What runs today
Signed INT8 inputs, signed INT32 output-stationary mesh. Synchronous clear wins over step. On enabled edge t starting at zero, lane i of west carries A[i,t−i], lane j of north carries B[t−j,j]. Inject zero outside range. Lane zero is least significant. Product p reaches PE(i,j) at t=p+i+j. Inspect result word 8i+j after K+14 enabled edges. Hold step low to freeze all state. Sum wraps modulo 2^32. K≤64 keeps magnitude ≤1,048,576 from zero. Exercise — trace PE(2,3) for p=1, then insert a hold just before arrival. Predict the change before simulating.

## Proposed controller contract and gates
1. Automate skew and drain. Host tiles row-major M×K and K×N into m,n=1..8 and K=1..64. Pad tails. For larger K split in software and sum partial INT32 outputs modulo 2^32 before final postprocessing. Clear each command. Compare every legal shape and randomized stalls with the model. Count accepted edges independently of wall cycles.
2. Lower batch-one NHWC cross-correlation, stride 1, dilation 1, valid padding, in software. Flatten output positions into rows and (filter y,x,input channel) into K, one column per output channel. Compare reconstructed output to direct loops including a multi-K case.
3. Add optional ReLU then optional symmetric requantization. Widen to signed 64 bits, multiply by unsigned 16-bit scale, divide by 2^shift (0..31), round nearest ties away from zero and clamp to [-128,127], zero point 0. Test negative ties, endpoints and split reductions. Raw mode stays INT32.
4. Add one-cycle SRAM reads. A and B each use 64×64-bit words with eight lanes per K, skew via input delays. C uses 8×256-bit rows or low 64 bits for INT8. Separate buffers avoid port collisions. Check packed readback against software before DMA.
5. Implement single-command AXI4-Lite 32-bit slave. Byte offsets hex 00 doorbell (write 1), 04 status (busy/done/error bits 0/1/2, sticky done/error W1C), 08/0C/10 A/B/C byte pointers, 14 shape (m,n,K in successive low bytes), 18 instruction (opcode 1 GEMM bits 7:0, ReLU bit 8, quant bit 9), 1C scale low 16 and shift bits 20:16. Little endian. Snapshot on start, reject busy starts, bad shape, alignment or opcode with SLVERR. Accept address and data independently. FSM idle → fetch A then B → clear → run → store → done.
6. AXI4 master 64-bit, 32-bit aligned-to-8 byte addresses, one outstanding INCR burst, up to 16 beats split at 4 KiB. Host provides disjoint padded arrays. Transfer K beats per operand then 32 or 8 beats for C. Hold valid and payload through stalls. Consume outstanding responses on errors, stop issuing, mark output invalid and latch error. Done only after last successful B response. Reset system together and discard in-flight state. Pass randomized memory stalls, page splits and errors with byte-exact writes.

## UVM plan | unrun
Active Lite agent and AXI memory responder, passive mesh monitor. Virtual sequence initializes memory, drives register writes and tracks responses. Scoreboard snapshots accepted command and memory, imports Python expected bytes via files and checks every strobed write, address, completion and absence of extra writes. Flush pending queue on reset. Assert stable stalled payloads, exact LAST, no 4 KiB crossing, frozen mesh, completion ordering and no duplicate completion. Bound progress only with bounded responder latency. Cross m/n tail × K {1,2..63,64}, sign × saturation × ReLU, channel × stall length and split × response. Inject deliberate skew and strobe bugs to prove detection. Require zero unexpected errors, empty scoreboard and reviewed unreachable bins.

## Performance worksheet
At hypothetical 100 MHz, 64 MAC/cycle gives 6.4 GMAC/s or 12.8 GOP/s counting multiply and add separately. K=64 full tile takes 78 enabled edges, 4096/4992=82.05% useful slots, 5.25 GMAC/s compute only. Internal peak feed 16 B/cycle. Raw external traffic 1024+256=1280 B per tile. Serialized ideal 160 bus beats + 78 compute + 1 clear gives at least 239 cycles ignoring SRAM startup and protocol overhead, at most 1.714 GMAC/s. Measure actual launch-to-done cycles, payload bytes/second, stall breakdown and useful MACs/(64×cycles).
Yosys generic unmapped mesh only, no process, clock constraint or physical units. Compare subsequent variants at fixed PDK/library corner, tool versions, 10 ns target, declared IO delays, loads and uncertainty. Map cells, separate macro area, report setup/hold slack, placed cell area/core area, congestion and post-route extracted timing. Annotate representative and idle VCD/SAIF, check coverage, include clock and SRAM models, separate leakage and dynamic, divide workload energy by useful MACs. Keep GT3/USC predictive results separate pending area, RC, grid and SRAM validation.

## Read with a question
- [TPU paper](https://arxiv.org/abs/1704.04760) — where is reuse happening?
- [Integer inference](https://arxiv.org/abs/1712.05877) — what changes with nonzero zero points?
- [Arm AXI](https://developer.arm.com/documentation/ihi0022/latest/) — why buffer AW and W independently?
- [Accellera UVM](https://www.accellera.org/downloads/standards/uvm) — where should prediction live?
- [Yosys](https://yosyshq.readthedocs.io/projects/yosys/en/latest/) — what does mapping change?
