# mini-tpu-rtl

Programmable signed INT8 matrix tile for FPGA study. Choose N=4 or 8. The tile buffers two operands, skews and drains an output-stationary mesh, then streams signed INT32 results with optional ReLU and shift-based quantization. Python lowers convolution to commands. The original personal array was never obtained. This repository starts with the independent Lab 01 mesh.

## Start here

1. Trace a 2×3 output with K=2 in [tile.sv](src/tile.sv). Follow operand p=1 to PE(1,2) on enabled run index 4. Explain which registers hold on pause.
2. Run the checks below. Review [P1–P9](AUDIT.md#5-completeness-matrix) alongside [the design contract](src/README.md).
3. Before changing RTL, review the checklist below and create a feature branch. Keep the audit tag as the comparison point.

Linux, Python 3.12, GNU make, C++20 and sha256sum. Run from the repository root with Python assertions enabled.

```bash
python3 -m pip install --target deps verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310 z3-solver==4.13.4.0
make check
make matrix
make compose
make replay
```

For [#3](https://github.com/Madhav316/mini-tpu-rtl/issues/3), `make matrix` runs the [component proofs](AUDIT.md#matrix-refinement-for-issue-3) and cancellation witnesses. `make compose` checks the [uncut RTL composition](AUDIT.md#uncut-rtl-composition). In an active virtual environment run `python3 -m pip install pyuvm==4.0.1 cocotb==2.0.1`, then `make uvm` for pin-level tests.

Allow several minutes. `make check` checks source hashes, runs the independent Python/Verilator vectors and runs Yosys SAT. Use `make directed` or `make formal` separately. `make replay` runs the original controller proof, convolution, encoded sweep, operand sweep and Lab 01 regression on a scratch copy. Run `make map` for the separate pre-LUT Xilinx resource pass. For Vivado, run `cd src` then `vivado -mode batch -source vivado.tcl -tclargs 8` or substitute 4. This is out-of-context only.

## Evidence and limits

| Check | Recorded outcome | Boundary |
|---|---|---|
| Encoded command sweep | 131,072 N=4 and 524,288 N=8 configurations | One sampled dataset per setting |
| Independent traces | 804,750 and 3,544,234 edges | Directed routes, stalls and reset recovery |
| Arithmetic SAT | MAC and postprocessing passed | Combinational blocks only |
| Matrix SAT | Controller and bank induction, local mesh and mux checks | Progress requires service |
| RTL composition | 5,120 symbolic dot products across both sizes | Two-state safety, [evidence](evidence/compose.txt) |
| pyuvm | 287 and 1,151 offers checked, 8 completed commands per size | Sampled stalls and resets |
| FPGA mapping | 16 or 64 DSP48E1 and two RAMB18 or RAMB36 respectively | Provisional XC7Z007S, no routed timing or hardware result |

See [audit](AUDIT.md) for assumptions, mathematical arguments and proof gaps, [summaries](evidence/) for archived outputs and [questions](src/base/questions.md) with [answers](src/base/answers.md) for baseline practice. Lab 01 proposals are historical. Lab 02 defines the current interface.

## Human review and next changes

- [ ] Check little-endian lane packing, zero padding, half-away rounding and saturation against the host model.
- [ ] Confirm pause leaves SEND live. Check reset during stalled output, then issue a fresh command. Review A1–A3 and fairness against the intended host.
- [ ] Review the induction and symbolic checker against the host contract, then check four-state reset and RAM behavior.
- [ ] Build a 64-bit AXI stream adapter. Require stable stalled beats, correct length and malformed TLAST recovery before AXI-Lite and DMA. The tile agents do not cover AXI.
- [ ] Confirm board revision and compare both sizes in Vivado for LUTs, clock slack and routing before board tests.

## Provenance

The local Git bundle reconstructs v0.1.0 (mesh), v0.2.0 (programmable tile) and v0.2.1 (audit and integration). [ARCHIVES.sha256](ARCHIVES.sha256) identifies the three original ZIPs, omitted here. [SHA256SUMS](SHA256SUMS) pins all extracted src files. A changed source intentionally fails the audit gate. For a new revision, review each diff, update only the affected pins, rerun all checks and record new evidence separately. Generated logs and tool binaries stay outside version control.
