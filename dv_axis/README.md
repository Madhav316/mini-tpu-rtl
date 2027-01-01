# Independent stream integration checks

Design [PR #5 at 5e3b14b](https://github.com/Madhav316/mini-tpu-rtl/commit/5e3b14b801a53671773599cc186c42d8b244378d). [Packet contract](../axis/README.md) · [recorded output](results.txt). Run at the root with Python 3.12, assertions enabled, GNU make and C++20.

```sh
python3 -m pip install --target deps verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310 z3-solver==4.13.4.0
make axis-dv
```

## 1. Contract and obligations

One rising edge per step. Let N∈{4,8}, P=N/4, B=N²/2. I consists of reset, input valid, last, 64-bit data and output ready. O consists of input ready, output valid, last, 64-bit data and frame_error. Both are 68 bits. S is the product of tile registers and RAM in [the tile audit](../AUDIT.md), parser phase (3), K countdown (6), saved A (64), error (1), output register (64), half/full/tail flags (3). Observers are outside S.

Assume binary synchronous sampling, an initial reset and packet-boundary restart after reset. The host holds an offered input until transfer or reset. Endpoints discard transferred prefixes on reset. Safety proofs admit even changing stalled input. For completion require no intervening reset, eventual presentation of remaining beats, an accepted delimiter in DROP, and eventual ready on each outstanding response. No upper bound on stalls. Without a delimiter DROP may persist forever.

**λ.** Suppress ready and valid on reset. Otherwise accept in HEADER outside the error bubble, throughout payload and in DROP. Output valid iff full, last iff valid and q=B−1 where q counts already retired pairs. Output data is constrained only on valid cycles. Error reports the previous accepted fault, clearing after one cycle. It can still be high on a reset edge. Reset clears the register for the following cycle.

**δ.** Reset empties the parser and packer and resets the core. Otherwise only accepted beats change packet position. A header requires opcode 1, bits 55:19 zero, both encoded dimensions below N and last=0. Capture the remaining fields per the contract. At payload offset j starting at zero, last must equal [j=PK−1]. Every Pth beat writes pair floor(j/P) to both banks, A low then B high for N=4 or saved A then B for N=8. Any fault suppresses that command or pair and resets the tile on the following edge. Return to HEADER on a closing fault. Otherwise drain through the next accepted last, ignoring all contents. The final legal pair enters RESULT. Capture two core scalars, expose and hold the pair until acceptance, then repeat. Block new headers through the final transfer.

For i,j inside the active rectangle, Zᵢⱼ=Σₚ AᵢₚBₚⱼ over K signed byte pairs. Outside, Z=0. F applies optional ReLU then optional nearest division by 2^shift with ties away from zero and signed INT8 clipping, returned as INT32. Word q contains F(Z) at row-major indices 2q and 2q+1, earlier word low. An uninterrupted request costs 1+PK+1+K+2N−2+3B edges including both endpoints. Add each input bubble and offered output wait. No fairness is needed for count or stability safety.

## 2. Size

Use raw S×I per edge, including unreachable registers and the unused N=4 A latch. The tile contributes 5,061 or 11,881 bits. Adding 141 adapter bits and 68 inputs gives 2^5270 or 2^12090 cases. Legal waits have no finite length bound. Exhaustive simulation exceeds 10⁷ cases. Of 2^65 header data/last combinations exactly N²·64·4·32 are legal (131,072 or 524,288). Each fixed header admits 2^(16NK) payloads or 2^(8(M+L)K) active matrix pairs for M rows and L columns.

## 3. Exhaustible projections

For K=1…64 invert last exactly once at position 0…PK, counting the header. The generator visits every (K,position) once, 2,144 or 4,224 cases. Expect early close at positions below PK and drain at PK. Every fault is followed by a short known-good retry. This exhausts a position projection only. The legal sweep visits each (K,mode) once with seeded words, shape and shift. It does not exhaust headers or payloads.

## 4. Method

`formal.sh` flattens the unmodified adapter plus real tile using Yosys 0.72 and exports SMT with RAM arrays. `prove.py` extracts register equations. The equalities used to read signal expressions are never solver assumptions. Z3 4.13.4 checks negated implications with a 15 s limit per query. SAT, unknown or timeout fails. No core stub, input assumptions or artificial ready schedule are used.

Reset establishes J. With q=0 outside RESULT, HEADER/DROP have an empty packer and idle core except during abort. Payload requires Load and remaining=kr−addr. In RESULT let b be 0,1,2 buffered scalars. J requires q<B, no half/full overlap, zero progress in Prime/Run, idx=2q+b in Send, or idle with the final full pair. q advances only on a nonfinal output transfer and clears on reset or final transfer. The arbitrary J→J′ check extends to every reset-started history. Phase, accept, header legality, pair boundary, countdown zero, packer occupancy and terminal flags determine control. Equal labels preserve control decisions, not numerical outputs. Data remains symbolic in the store, capture, selector and transform checks.

From final input acceptance, rank = remaining Prime/Run edges + 3(B−q)−b. It starts at K+2N−1+3B, fits 8 bits even at N=8 and drops by one except on a held full pair. Thus RESULT terminates under service. The whole request latency additionally uses the payload count and host assumptions.

`packets.py` independently decodes little-endian wire bytes, accumulates outer products and precomputes expected pins. It reuses the frozen C++ pin comparator, not its Python oracle. Seed 2027+N exercises queued headers, bubbles, waits at every pair, all four modes, all K, every single last inversion, all opcodes with a reserved bit set, header-like drain traffic, and reset at every held response position, during abort and prolonged DROP and after saved A for N=8. Reset during other phases and isolated header flips are also covered by the prerequisite `make axis`. The negative control swaps the first known pair. A pass requires the specific data mismatch 0xffffc08000000000 versus 0x00000000ffffc080 at cycle 14 or 23. No DUT mutation.

## 5. Completeness

|Property|Expectation|Method|Observed scope|
|---|---|---|---|
|Parser and cancellation|J′, legal issue, paired writes, error′=fault, DROP and reset rules|Induction and one-step SMT|PASS both sizes, arbitrary stalls|
|Output|idx=2q+b, low then high, stall hold, last iff q=B−1 on offer|Induction + SMT|PASS both sizes, real scalar interface|
|Selector and F|raw=sums[idx], data=F(raw)|All physical indices + symbolic arithmetic|PASS 16/64 selectors and arbitrary raw/mode/shift|
|Progress|Positive RESULT rank falls on service|SMT transition + fairness argument|Conditional, no unconditional time bound|
|Integrated numerical result|Every offered pair equals packed F(Z)|Sampled pin comparison|2,923 / 5,028 completed packets, 5,200 / 21,760 held cycles|
|Framing and recovery|One error and no stale response|Formal control + sampled traces|2,401 / 4,481 non-reset error observations, 11 / 36 resets|
|Original packer|Seven local checks|Bounded SAT|Frame two only in prerequisite|

The new runs had no DUT counterexamples or solver timeouts. No machine proof here connects all bank histories through the entire mesh to final numerical outputs. No complete reachability or assertion antecedent coverage, four-state simulation, independent clock reset, timing closure, hardware, AXI-Lite or DDR DMA checks. The existing pin comparator skips error on reset. The SMT reset proof checks the next error register.

## 6. Review

Confirm reset discards partial replies at both ends, the one-cycle abort bubble, full-width beats, host retry delimiter policy and service assumptions. Review field offsets, wire byte order, rounding and the SMT extraction and ghost counter against the intended host. A missing delimiter requires an explicit recovery policy outside this adapter.
