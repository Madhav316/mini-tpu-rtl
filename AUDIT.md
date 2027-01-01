# Mini TPU Lab 02 | independent verification

Frozen input Lab 02 archive, SHA-256 6ced2d8188f3356a97c729a9ef967302c8c7ff3bbe9223a82756890714397a4f. SHA256SUMS pins the entire extracted src tree including nested Lab 01 in src/base. Issue #3 targets main e1f407ad870c5023bd77bd4a913145d1cb4400d8 (tree 71287b2f86f5d5afb90ed873111463edaaf19951). Authority assumed here is src/README.md plus the tile port declarations. No claim about later design chat revisions or other RTL. Blackboard XC7Z007S provisional, RTL only.

In a clean extraction on Linux with Python 3.12, make, unzip and a C++20 compiler, install once with
```
python3 -m pip install --target deps verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310
bash induction.sh
bash formal.sh
bash directed.sh
bash replay.sh
```
Each command is independent and checks the manifest. Allow several minutes. Run with Python assertions enabled. Logs supplied under evidence are from this snapshot. Generated proof, build, sim* and checked.sv are disposable. Replay uses the original bash entry points on a scratch copy. All reference vectors stream from Python. To debug a discrepancy, regenerate with python3 oracle.py 4 or 8 and inspect the reported 1-based row. Fields in order are rst pause cmd_valid in_valid out_ready m1 n1 k1 mode shift a b cmd_ready in_ready out_valid last data (unsigned bit patterns). Invalid data is ignored.

## 1. Contract

B={0,1}, U(d)=B^d, N∈{4,8}, W=log2 N. One rising edge per step, pre-edge observations. I=B^5 × U(W)^2 × U(6) × U(2) × U(5) × U(8N)^2 in the vector order above. O=B^4 × U(32). Decode shape M=m1+1, L=n1+1, K=k1+1. Bytes are signed two's complement, lane zero least significant. All encodings legal.

S is the Cartesian product of phase U(3), saved encoded command U(2W+13), address U(6), run counter U(7), index U(2W), two arrays of 64 words U(8N), two read registers U(8N), two skew chains of i bytes per i=0..N−1, and N² tuples (east byte,south byte,sum U(32)). Unused phase codes can be totalized by transitioning to idle, outside post-reset obligations.

λ(s,u) gives cmd_ready=¬rst∧¬pause∧Idle, in_ready=¬rst∧¬pause∧Load, out_valid=¬rst∧Send, last=out_valid∧index=N²−1. Data is F(sum[divmod(index,N)]) on valid cycles. For totality one may select that same mux when invalid, with its value projected out of the contract. F first replaces negative z by zero if mode bit 0. If bit 1, divide by 2^shift, round nearest with ties away from zero, clip to [−128,127]. Return signed 32 bits. No scaling multiplier beyond unity.

δ keeps unmentioned registers. Counters wrap at declared width. Priority order and phase updates follow.

* rst cancels, enters Idle and clears all mesh tuples and skew. Banks need no reset. Otherwise command acceptance (valid AND ready) saves configuration, clears mesh and skew, sets address zero and enters Load.
* Each accepted Load writes both current words at address p. Increment until p=K−1, then enter Prime with address zero.
* Unpaused Prime and Run fetch the pre-edge addressed pair into read registers and increment address. Prime enters Run with t=0. Unpaused Run advances every delay and cell simultaneously, increments t, and on old t=K+2N−3 enters Send at index 0.
* Run injects read bytes for t<K and active row or column, else zero. Row i delays A by i hops before entering column 0, column j delays B by j before row 0. Each cell forwards old incoming x east and y south and adds signed xy modulo 2^32. No advance outside enabled Run.
* Each Send with out_ready increments index even under pause. Final acceptance returns Idle. No simultaneous reissue.

Environment for transactions A1 requires at least one sampled synchronous reset before use, binary sampled signals, no clock loss or timing violation. A2 holds each pending valid and its payload through acceptance unless reset intervenes. Only handshakes count. No dependence on unused lanes or inactive payloads. Safety checks may allow stronger stress by dropping A2. A3 for completion alone requires no abort, continued clock edges, eventual joint !pause and in_valid at each pending load, eventual !pause at each compute step and eventual out_ready at each pending output. No fixed fairness deadline. Permanent pause in Run is a counterexample to unconditional completion.

Obligations P1–P9 appear in the matrix below. For every uninterrupted issue and every q=iN+j, the qth offered result must equal F(Σ over p=0..K−1 of A[i,p]B[p,j]) inside M×L and zero outside. Offers remain unchanged through backpressure. With issue at offset 0, first offer at 2K+2N and final transfer at 2K+2N+N²−1 without stalls. Add one per missed service edge before the event. Reset suppresses all transfers immediately at the sampled edge.

## 2. Cardinalities

Raw per-edge state/input pairs, including unreachable encodings, equal 2^(s+d), where s=29+4W+1032N+56N² and d=18+2W+16N. For N=4 this is 2^(5061+86)=2^5147, for N=8 it is 2^(11881+152)=2^12033. Reachable counts unknown. Legal waits have no finite length bound. Standalone MAC has 2^48 inputs and postprocessing 2^39. All exceed 10^7, excluding exhaustive simulation.

Encoded configurations C=N²·64·4·32 give 131072 and 524288. Exactly 256^((M+L)K) active matrix pairs per fixed command, reaching 2^4096 and 2^8192. Exact total active cases per build is 128 Σ(K=1..64) (Σ(i=1..N) 256^(iK))². Including inactive bytes instead gives 128N² Σ(K=1..64) 256^(2NK). Neither count includes stalls.

## 3. Finite projections

Enumerate c=0..C−1, successively divmod by 32,4,64,N,N to recover shift,mode,k1,n1,m1. Unique mixed radix decoding gives exactly the nested check.cpp order. For every bin use the formula in §1 on its actual paired words. Likewise enumerate 256a+b over unsigned bytes and sign-decode both, crossing each with the four distinct seeds in pairs.cpp. Expected result is (seed+signed(a)signed(b)) mod 2^32. The bench uses signed order, also bijective. These projections, and cuts 0 through 2·64+2N+N²−1 for the chosen maximum command, are finite. None exhausts arbitrary reset histories or complete input tuples. No illegal command codes.

## 4. Proof structure and test allocation

Partition by phase, reset, service predicate, final/nonfinal counter, retained command and counters. Equal labels give the same control successor and handshake observations regardless of matrix bits by inspection of the control cone. For memory at arbitrary address w retain its old word, equality addr=w, write value and read/write enables. This suffices for its successor and reads hitting w. For arithmetic retain exact signed product and seed, or exact activated value and shift and quantize flag. Identical keys have identical arithmetic outputs. Quantized values also coalesce by equal signed clipped rounded quotient for that output alone. For mesh histories retain exact delayed bytes and partial sums for future computation. Sign, sparsity, saturation, corner position or shape alone cannot identify equivalent traces. Representatives there are samples.

Arithmetic miters use arbitrary inputs. MAC checks typed product widening and wrap, sharing the SV signed multiply semantics. Post logic is extracted verbatim and compared to a wider guard-bit rounding model. local.svh strengthens control.svh. bank.svh universally selects a fixed address in both real banks. Three-frame SAT skips frames 1–2 to accommodate history and registered assertions. Only the final comparison is checked, with no assertion of whole-trace equivalence. rank.svh instead encodes an explicit base and inductive step using prior-state shadow registers and combinational assertions at frame 2 with arbitrary frame 1. No reset assumption in SAT. Check that reset establishes J and J∧¬reset implies J′. J means legal phase with Load address<K, Prime address=0, Run t≤K+2N−3 and address=(t+1) mod 64. Idle and Send unrestricted. Read the expressions in rank.svh for the remaining service count R. Idle iff R=0 under J. Issue sets R=2K+2N+N²−1. Busy steps subtract the service bit. Thus induction extends this invariant to every post-reset prefix. A3 makes each positive rank eventually decrease, so service terminates. This last inference uses mathematical fairness, with no temporal fairness solver.

Datapath argument for review. Before Run step t<K the held word is pair t by load uniqueness, Prime and one-cycle prefetch. Extra reads including wrap are masked. With zero extension outside the active domain, the input to cell (i,j) at step t is the pair indexed t−i−j. Base follows from cleared delays. Each enabled hop adds one unit of delay, with row and column paths both length i+j. Stalls preserve hop count. Induction over enabled updates gives prefix p≤t−i−j after edge t. At K+2N−3 every last term has arrived. Every prefix lies in [−64·128·127,64·128²], so signed wrap cannot occur in a legal tile. This reasoning depends on checking all wiring, clear and enables against RTL. End-to-end refinement is not machine-certified.

Simulation targets residual integration risk. oracle.py generates K=64 single impulses at each (i,j,p), scalar thresholds with poisoned inactive lanes across all mode/shift codes, then resets during a held edge at each maximum-command phase with immediate short recovery. Each ordinary phase waits twice, all output acceptances occur while paused. monitor.svh checks synchronous obligations and A2 on these traces, using explicit per-lane history because Verilator 5.054 generated a shared lane-0 past value for a generated $stable(probe) in the first checker. No RTL edits. Historical scripts are replayed for provenance.

### Matrix refinement for issue #3

Run `make matrix`. The same I, S, O, δ, λ and cardinalities in §§1–3 apply. Ghost state is observer history and imposes no input constraints. For each N use induction on rising edges starting with A1. Safety allows arbitrary binary inputs, even violations of A2. Only eventual completion uses A3.

1. **Control.** J and rank are checked by induction.sh. The protocol observer starts from any J-state and predicts the next phase, accepted configuration, beat count, enabled update count and output number. The two-frame query checks every such transition, including stalls, and reset from any state. The direct pin equations are checked on the successor of an arbitrary state. Consequently address in Load counts preceding accepts and t in Run counts preceding advances, independent of elapsed time.
2. **Operand history.** Fix any p∈[0,63]. Write G[p] only on paired acceptance number p. Invalidate on reset or issue. The fresh query proves, from arbitrary RAM, that slots below the load count (all p<K after loading) are fresh and equal G[p]. It also proves Run(t=p<K) ⇒ (qa,qb)=G[p]. Its precondition is reset or J and both prior implications. Reset establishes the implications vacuously in Idle. J is independently inductive. One arbitrary constant covers all slots since the observer has no influence on tile. A speculative read after K, including wrap at 64, has no data obligation.
3. **Delay refinement.** Define Aᵢ(p) and Bⱼ(p) as signed bytes of G[p], zero outside [0,K) or inactive lanes. Cut qa and qb to unrestricted words in the mesh proof. The previous lemma discharges the read contract whenever injection is enabled. Check each mask, boundary, skew register and forward register. For each directed path define D₀(t) as its masked injection. For h≥1, Dₕ(0)=0 at entry to Run by issue clear and subsequent holds, Dₕ(t+1)=Dₕ₋₁(t). A paused edge leaves h and t unchanged. Hence Dₕ(t)=D₀(t−h) with zero negative indices. Path lengths i+j and j+i give the same p=t−i−j at every PE.
4. **Reference accumulation.** In a scratch module assemble.py checks the literal port binding of the single generated MAC instance, then substitutes an independent arbitrary 32-bit result per PE per edge. cell.svh proves that the accumulator loads precisely that result on advance and otherwise clears or holds as specified. Substitute the universal mac_check theorem for that result. Define Cᵢⱼ(t)=Σ over 0≤p<t−i−j of Aᵢ(p)Bⱼ(p). At t=0 all sums and C are zero. Assuming equality before update t, the MAC adds precisely the common-index product, so the new value equals Cᵢⱼ(t+1). The range in §4 guarantees ordinary integer equality. After K+2N−2 updates even i+j=2N−2 has all K terms.
5. **Observation.** The select check covers all idx and arbitrary sums in one frame. Substitute C into raw and use the separate post miter for F. The protocol check starts Send at zero and only advances on acceptance. A stall holds sums, configuration and index, so the next offer is identical unless reset. Reset masks valid, returns Idle, clears routes and invalidates ghost words. Repeating the base case excludes contributions from any canceled prefix. Rank gives the timing and conditional progress in §1.

The proof scripts assemble temporary modules in proof/. Removing the external data port in sequential SAT is intentional. The mux and arithmetic are checked separately. The initial unsplit N=8 mesh run was interrupted without a verdict. The compositional queries above replace it. No single solver assertion directly compares arbitrary histories to the whole matrix product.

### Uncut RTL composition

Run `make matrix` for the preceding component lemmas, then `make compose` for the independent transition proof and `bash dv/check-offset.sh` for its negative control. See [recorded results](evidence/compose.txt). The input and state counts in §§1–3 still apply. No simulation of all data is claimed.

**P1–P3.** The second flow reads the SHA-pinned tile directly, flattens it including every MAC, retains RAM arrays and emits SMT-LIB with Yosys. It uses no substituted MAC, deleted output, formal assumptions or cut wires. In dv/compose.py, transition() reads the current-state signals and extracts the full simultaneous next-state map from tile_t. It checks the count and unique binding of all registers and arrays. The parser assertions are expression handles, never solver hypotheses. prove() accepts a simplified truth or UNSAT of the negated goal. SAT, unknown, timeout and failed structural checks stop the run.

The reset and inductive step establish J. The phase and counter checks link accepted commands to exactly K loads, Prime, enabled Run steps and ordered Send. For each bank, G updates only on accepted words. The prefix predicate forgets old contents at Idle and at issue with zero loads. Its induction over an arbitrary slot proves read alignment with G[t] whenever Run consumes t<K. For each enabled time the checker specializes this theorem to the injection muxes. Speculative reads at t≥K cannot affect either input. A hold preserves the controller and memory state. The mesh transition independently checks hold and clear for every register. Cancellation masks output and restarts the induction at Idle.

**P4–P6.** check_mesh() proves every actual register update against the same hop() function used by compose(), including signed multiply, add, clear and hold. Start with cleared registers. For t=0…63+2N−2 and every physical (i,j), Z3 checks both operands at p=t−i−j against independent indexed reads, zero outside active lanes and 0≤p<K. Python checks the previous prefix and the exact addition expression by AST identity. Congruence of multiplication and addition permits replacing the just-proved operand pair by the reference pair. The resulting prefix becomes the next state. Signed corner bounds exclude overflow. The endpoint equivalence links t=K+2N−3 to the controller comparison. The finite 70/78 enabled-update schedules cover every legal K. They impose no wall-clock bound.

**P7–P9.** For each endpoint, specialize kr=K−1, substitute the prefix into the actual row-major mux at q=iN+j and prove equality to a separate beat-order fold. Check all q, all K, arbitrary encoded shapes and paired words. Generalize the raw subterm in the actual data expression, check exact reconstruction and prove the result against a widened guard-bit rounding and saturation formula for arbitrary raw, op and shift. Ordered index progression, state holds and output equations cover repeated offers, even with pause. Safety extends over repeated commands and arbitrary finite or infinite stalls by the clear and stutter cases. Eventual completion still uses the rank argument and A3.

This is a compositional proof over the unmodified RTL transition, with the Python driver applying induction, substitution and congruence. It is not a single global temporal assertion or independently kernel-checked proof certificate. The 41/105-frame covers remain existential. Neither tool flow models X/Z, metastability, FPGA RAM collision semantics beyond the RTL, synthesis equivalence, AXI or hardware timing.

## 5. Completeness matrix

**Issue #3 extension.** The following results supersede corresponding baseline limits. The baseline remains below for reproducibility.

|Property|Formal statement|Method|Claim|
|---|---|---|---|
|P1, P2, P8|J, rank, pins and transaction counters follow δ|reset base and arbitrary step, protocol + rank|Unbounded component proof, eventual service conditional on A3|
|P3|fresh prefix equals G, read pair equals G[t] for t<K|induction, fresh|Unbounded component proof|
|P4–P6|fixed-width MAC, F and all enabled delay and sum updates|SAT + uncut SMT and symbolic fold|PASS for both sizes including machine-checked alignment and prefix composition|
|P7, P9|raw=sums[idx], stall stability, no canceled terms, exact offsets|SAT + uncut SMT composition|PASS for two-state safety via transition induction and all 5,120 endpoint bindings|
|Reachability|stalled Send → reset → fresh issue → Run pause → accepted paused last → Idle|SAT witness at 41 / 105 frames|Existential K=1, zero-initialized control, data cone removed. No all-traces claim|
|Integration|all offered data, last and handshake timing against an accepted-beat model|pyuvm sampled|287 / 1151 offers PASS. Eight completions per size|

`make uvm` uses pyuvm 4.0.1, cocotb 2.0.1 and Verilator 5.054. Active source and sink agents drive a deterministic schedule. A passive monitor publishes pre-edge pins. The subscriber reconstructs accepted outer products and checks every offer, including repeats. Seed 316 covers four modes × K∈{1,64}, shift 7, partial and full shapes, stalls in all phases, reset in Idle plus aborts in Load, Prime, Run and stalled final Send. Each abort precedes K=1 recovery. Expected offers are 2·8N² + 2(N²−1) + 1, including the aborted final hold. These are Python UVM components. No native SystemVerilog UVM run or AXI traffic.

### Archived baseline

Both sizes unless specified. “Sampled” applies to the integrated tile even where an isolated lemma has stronger evidence.

|Property|Formal statement / expectation|Method|Status of claim|
|---|---|---|---|
|P1 reset and legality|rst ⇒ Idle′, J∧¬rst ⇒ J′|formal proof, induction.sh|PASS unbounded under A1. Reset output suppression separately checked in P2|
|P2 handshake, issue and serialization|ready, valid, last as λ, phase and saved command as δ including holds|bounded proof, formal.sh local plus original prove.sh|PASS frame 3 only, arbitrary initial registers. No temporal induction of whole protocol|
|P3 banks|∀w, write hit ⇒ word′=payload else unchanged, read hit ⇒ Q′=word, no read ⇒ Q′=Q|bounded proof, formal.sh bank|PASS frame 3 only. No arbitrary-length freshness proof by solver|
|P4 MAC|next=(c+xy) mod 2^32|formal proof, combinational miter|PASS all 2^48 assignments, no protocol assumptions|
|P5 activation and quantization|data=F(raw)|formal proof, combinational miter|PASS all 2^39 assignments, assumes correct raw selection and saved settings at integration|
|P6 alignment, masking, accumulation|p=t−i−j and final dot product in stated range|sampled, original sweep + directed + mathematical argument §4|PASS observed outputs and sampled bounds, internal hop invariant awaits RTL refinement proof|
|P7 row order and backpressure|q↦divmod(q,N), stalled offer ⇒ same offer next unless reset, last exactly at N²−1|sampled data + bounded control|PASS sampled, no unbounded output data stability proof|
|P8 progress|busy∧¬rst ⇒ R′=R−service. Accepted issue ⇒ eventually Idle under A3|formal proof of rank + fairness argument|PASS unbounded rank under A1, conditional termination. No claim under starvation|
|P9 timing, cancellation and reuse|first and final offsets §1, aborted results never leak|sampled + rank proof for total service count|PASS sampled exact offers and recovery. Separate arbitrary-history noninterference proof open|

### Audit of saved claims

* check.cpp uses an independent scalar dot product with signed division truncating toward zero after a signed half-step. It compares every offered word including stalls and padded lanes. It mutates command fields after issue and randomizes valid even while waiting, violating A2 on some traces. Its wait count includes unaccepted issue attempts. Its abort loop returns after an idle check and does not check residual state directly. N=4 then 8 expected bins 131072/524288, words 2097184/33554560 including two extrema per build, holds 3736458/23954743, cuts 152/208. The extrema are +1048576 and −1040384.
* pairs.cpp expects 262144 additions using unsigned modular reference arithmetic with seeds 0, INT_MAX, INT_MIN bit pattern and all ones. Exhaustive for that projection only.
* conv.py and stream.cpp (N=8) expect 12 valid cross-correlations, 64 commands, 1248 active scalar outputs. Python loops directly over spatial coordinates for gold. K=72 uses host partial sums and host postprocessing. Padded outputs in this particular test are discarded. The direct and split paths share a post function, leaving common-mode error risk.
* prove.sh expected two SAT successes. Observed both with 15 imported checks each. Its conditions rely on DUT ready and last, so by itself it could miss permanently low ready or bad last. It removes data and cannot establish arithmetic. The new local checks cover those control definitions.
* Nested Lab 01 model.py and tb.sv expect 104 tiles (four directed, 100 seeded), 6656 final lanes and 1125 holds. They check clear, hold and final packed sums only on the predecessor mesh. No Lab 02 protocol evidence.
* Independent directed.sh expects 1024/4096 route-time impulses, 3456 scalar commands per build, 152/208 abort and recovery pairs. For B=128+2N+N² and D=4+2N+N², total rows are 2+64N²·3B+3456·3D+3B(B−1)/2+2B+3BD. Each row compares λ using a precomputed schedule independent of DUT ready. Failure stops the stream.

|Generator / entry|Expected|Observed|Scope|
|---|---|---|---|
|run.sh, N4|131072 bins + 2 extremes|131072 + 2, 2097184 words, 3736458 waits, 152 aborts|All encoded settings, sampled data|
|run.sh, N8|524288 bins + 2 extremes|524288 + 2, 33554560 words, 23954743 waits, 208 aborts|All encoded settings, sampled data|
|run.sh, pairs|262144|262144 PASS|Exhaustive seed projection|
|conv.sh|12 / 64 / 1248|12 / 64 / 1248 PASS|Sampled software integration|
|prove.sh|2 control SAT passes|2 PASS|Frame 3|
|directed.sh|804750 / 3544234 edges|804750 / 3544234 PASS|Sampled A2-compliant traces|
|base/run.sh|104 / 6656 / 1125|104 / 6656 / 1125 PASS|Lab 01 only|

**Baseline limitations at the original audit.** No unreachable assumptions are known. Directed traces witness both sizes through every phase and finite waits. No solver covers of every assertion antecedent or proof of exact reachability. The three-frame checks do not by themselves settle arbitrary histories. Proposed next proof uses ghost arrays updated solely on accepted beats, induction on delay depth and enabled time for an arbitrary cell, then an index-to-cell refinement across Send and resets. For a bounded alternative, 209/153 sampled edges cover initial reset plus one maximum unstalled command at N=8/4 through final transfer. Add one edge to observe return to idle. This longer BMC has not run and would leave longer stalls and repeated commands open. X/Z, power-up before reset, disabled data semantics, other N, AXI, external memory, asynchronous behavior, timing closure, board tests, synthesis equivalence and ASIC flows are excluded. map.sh stops before LUT mapping and vivado.tcl is a design flow. Their resource estimates were not reproduced as verification evidence.

## 6. Human review

Confirm this snapshot and its README match the intended revision, including bit order, ties, signed saturation, padding, custom pause during Send and abort semantics. Validate A1–A3 against the actual source and sink, especially joint service under intermittent pause. Review the arithmetic model's shared signed-product semantics, the post extraction, history alignment, arbitrary initial SAT state, rank bounds and each hop in §4 before relying on compositional reasoning. Review two-state memory and reset assumptions against actual FPGA inference and confirm board revision separately.

For #3, additionally review the symbolic-slot quantifier, J as the control invariant, the two-frame shadow-register alignment, the MAC binding and the composition of G, path delays, C and F. Review the SMT signal bindings, coverage of phase partitions and the Python congruence steps. The checker itself has no independent correctness proof. The control witnesses do not cover every assertion antecedent. No AXI or FPGA implementation claims follow.
