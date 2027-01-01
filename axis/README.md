# 64-bit AXI4-Stream tile interface

Run `make axis` at repository root after the dependency setup. [Issue #2](https://github.com/Madhav316/mini-tpu-rtl/issues/2) also covers future memory integration.

## Host contract

Use one clock, full 8-byte beats, no optional sidebands, one packet in flight. Transfer on rising edges with TVALID and TREADY high. Hold TVALID, TDATA and TLAST stable until accepted, except on reset. The source must start at a packet boundary after reset.

| Request header | Meaning |
|---|---|
| 63:56 | 0x01 GEMM |
| 55:19 | Zero |
| 18:14 | Shift 0–31 |
| 13:12 | Bit 13 requantizes, bit 12 applies ReLU first |
| 11:6 | K−1 |
| 5:3, 2:0 | Columns−1, rows−1. Both dimensions must fit N |

Header TLAST is zero. For each p in 0..K−1 send A[:,p] followed by B[p,:]. Each byte is signed two's complement, lane zero in bits 7:0. N=4 uses one beat with A low and B high. N=8 uses two beats, A then B. Only the final B carries TLAST. Unused input lanes are ignored.

Receive N²/2 beats, two row-major signed INT32 results per beat, earlier word low. Requantized INT8 results are sign extended. Padded cells are zero. Only the final beat carries TLAST. The next header is blocked until after this transfer. Example for N=4 and M=L=K=1, send 0x0100000000000000 then 0x0000007f00000080 with TLAST. Expect 0x00000000ffffc080 (−16256), then seven zeros with TLAST on the eighth response.

## Faults and timing

Invalid opcode, reserved bit, out-of-range dimension or TLAST mismatch causes a one-cycle frame_error after detection. The adapter suppresses the offending command or pair, resets the core on that next edge and emits no response. Early TLAST closes the packet immediately. Otherwise DROP consumes through the next TLAST, including any valid-looking header. Missing TLAST forever requires reset. No timeout is assumed. The active-high synchronous rst cancels input, computation and any stalled result. Reset both endpoints together and discard already transferred prefixes. No independent cancel pin.

With no stalls, header through final transfer costs
`1 + K×(N/4) + 1 + K+2N−2 + 3×N²/2` edges.
The terms are header, payload, BRAM prime, skewed compute and output. Each output pair takes two capture cycles and a transfer cycle. K=64 costs 160 edges at N=4 or 304 at N=8. Every offered output stall adds one edge. These are cycle counts. Hardware frequency, LUTs, timing and board operation are unverified.

## Case matrix

| Requirement | Test | Expected |
|---|---|---|
| Framing and sign | All 64 K × 4 modes, queued follow-up command, directed extreme and tie products | Exact signed values, low word first, no interleaving |
| Data and waits | 512 random shapes per N, seed 316+N, randomized bubbles, long first and last output waits | Match precomputed schedule every cycle and hold both channels through stalls |
| Early TLAST | All 64 or 128 premature positions including header at K=64 | Error, no output, clean retry |
| Missing TLAST | Overrun with header-like garbage then delimiter | Drop through delimiter, clean retry |
| Header rejection | Single-bit flips at bits 19–63 and N=4 dimension bits 2,5 | Error on every mutation |
| Cancellation | Reset before every edge of a full K=64 transaction, in DROP and during stalled final output | No stale response, successful fresh command |

The Python host generates vectors without observing DUT ready. The C++ scoreboard checks exact ready, valid, TLAST, error pulses and every valid data word. Yosys SAT checks seven assertions at frame two for the isolated packer, with arbitrary preceding payload and handshake inputs. Checks cover reset, mutual exclusion, stability, transfer retirement and low/high capture. This leaves the parser, entire packet history and core equivalence outside the formal proof. No claim of AXI certification.

## Next integration

Add AXI-Lite sticky error, busy, accepted and completed counters with write-one-to-clear and coordinated reset. Arm the DMA result buffer (4N² bytes) before launching input (8+2NK bytes). Fence and flush input buffers before submission, wait for the write response and invalidate output cache lines before CPU reads. On frame_error abort the waiting receive descriptor and resynchronize both channels. Test independent AXI address/data stalls, response errors, burst splitting at 4 KiB and reset with outstanding transactions. AXI-Lite and DMA remain unimplemented.

## Recorded make axis results

Verilator 5.054 and Yosys 0.72 passed. Counts include recovery transactions and the initial reset.

| N | Cycles | Completed packets | Output wait cycles | Error pulses | Reset edges |
|---|---:|---:|---:|---:|---:|
| 4 | 134447 | 1322 | 16985 | 113 | 163 |
| 8 | 363663 | 1528 | 44459 | 175 | 307 |
