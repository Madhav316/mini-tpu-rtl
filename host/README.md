# Host control

Run `make host` after root dependency setup. This is a stand-alone 32-bit AXI4-Lite slave for a local 256-byte window. Clock and active-high synchronous reset are shared with its job consumer. Protection attributes are ignored. Only aligned offsets below are defined. Unmapped accesses return SLVERR.

| Offset | Register | Semantics |
|---|---|---|
| 0x00 | Start | Write 1 to snapshot the job. Reads zero. Effective zero is a no-op. |
| 0x04 | Status | Bit 0 busy, 1 done, 2 error. Write one to clear bits 1 and 2. |
| 0x08 | Source | 32-bit byte address of interleaved operand beats without header |
| 0x0c | Destination | 32-bit byte address of packed output |
| 0x10 | Command | [Header bits 18:0](../axis/README.md), upper bits zero. Opcode 1 is added by hardware. |

One buffered AW and W may arrive in either order. The write commits one cycle after both have arrived. WSTRB selects bytes. Responses hold until accepted. Reads snapshot on AR, including the old value on a simultaneous write. Start returns SLVERR and sets sticky error for invalid data, a busy engine, nonzero reserved command bits, unsupported dimensions or addresses misaligned to 8 bytes. A successful start clears prior flags. Writes to config while busy stage the next job.

The pending descriptor holds job_src, job_dst and job_header until job_valid and job_ready handshake. Busy spans queueing and execution. Beginning the next cycle, pulse job_done after all writes succeed or job_error after failure and quiescence. Error wins simultaneous completion and events override software clears. A rejected start can leave error set alongside a later successful completion. Reset both sides together to discard partial writes and jobs.

## DMA boundary

A future consumer must check address range and overlap, arm the 4N²-byte destination, emit the header, then read 2NK bytes in stream order with TLAST on the final beat. Check output TLAST and all write responses before completion. Test 4 KiB splits, bus faults and coordinated recovery before enabling DDR. No DMA, stream wiring, board timing or hardware results are included here.

## Recorded simulation

Verilator 5.054 passed 144 combinations per build (3 registers × 3 AW/W orders × 16 strobes). N=4 completed 2,760 simulated cycles and N=8 completed 2,728. Directed checks include held B and R responses, busy rejection, queued descriptor stability, simultaneous completion and flag clear, and resets during split writes, pending responses and execution. This is sampled simulation with a mock job consumer.

## Burst planning subset

The stand-alone burst_plan block checks both initial ranges for alignment, nonzero length, overlap and 32-bit address wrap. Supply NK/4 read beats and N²/2 write beats, excluding the synthesized header. Latch legal once before issuing either channel. On each channel advance its pointer by eight bytes per completed beat and decrement its remaining count. Each output count is the minimum of remaining beats, 16 and beats to the next 4 KiB boundary. Issue only for a nonzero count and encode AxLEN as count minus one. This helper drives no bus signals and is not wired into control.

The same make host run passed all 512 aligned page offsets × 128 positive lengths for both counts and 15 directed boundary cases, including an end exactly at 2³².
