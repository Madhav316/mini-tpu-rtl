"""One-step induction over the actual flattened adapter and core, with ghost beat count."""
import sys
from pathlib import Path
import z3 as z

N = int(sys.argv[1])
if N not in (4, 8) or not __debug__:
    raise ValueError("Use N=4 or N=8 with Python assertions enabled")
W = (N-1).bit_length()
B = N*N//2
bv, bits = z.BitVecVal, z.Extract


def transition():
    names = """state remaining frame_error rst s_axis_tvalid s_axis_tready s_axis_tlast
    s_axis_tdata m_axis_tvalid m_axis_tready m_axis_tlast m_axis_tdata
    core.state core.kr core.mr core.nr core.op core.sh core.addr core.idx core.t
    core.bankA core.bankB core.rst core.cmd_valid core.in_valid core.out_ready
    core.out_valid core.data core.last packer.half_full packer.full packer.tail""".split()
    names += ["core.raw"] + [f"core.sums[{i}]" for i in range(N*N)]
    if N == 8:
        names.append("saved_a")
    script = Path(f"build/adapter{N}.smt2").read_text()
    script += "\n(declare-const cur axis_tile_s)(declare-const nxt axis_tile_s)\n"
    script += "(assert (axis_tile_t cur nxt))\n"
    for name in names:
        kind = "m" if name.startswith("core.bank") else "n"
        fn = f"|axis_tile_{kind} {name}|"
        # These equalities are extraction handles, never solver assumptions.
        script += f"(assert (= ({fn} cur) ({fn} nxt)))\n"
    ast = z.parse_smt2_string(script)
    assert z.is_and(ast[0])
    pairs = []
    for eq in ast[0].children():
        assert z.is_eq(eq)
        val, reg = eq.children()
        assert reg.num_args() == 1 and str(reg.arg(0)) == "nxt"
        pairs.append((reg, val))
    assert len(set(k for k, _ in pairs)) == len(pairs)
    old = {k: ast[i+1].arg(0) for i, k in enumerate(names)}
    new = {k: z.substitute(ast[i+1].arg(1), *pairs) for i, k in enumerate(names)}
    return old, new


s, d = transition()
sent = z.BitVec("retired_pairs", 8)
H, A, C, R, DROP = range(5)
IDLE, LOAD, PRIME, RUN, SEND = range(5)
rst, err, st = s["rst"], s["frame_error"], s["state"]
data, last, valid = (s["s_axis_t"+k] for k in ("data", "last", "valid"))
word, tail, offer, accept = (s["m_axis_t"+k] for k in ("data", "last", "valid", "ready"))
fire = z.And(offer, accept)
rem = s["remaining"]
half, full = s["packer.half_full"], s["packer.full"]
retired = z.If(z.Or(rst, st != R, z.And(fire, tail)), bv(0, 8),
               z.If(fire, sent+1, sent))


def wide(v):
    return z.ZeroExt(8-v.size(), v)


def invariant(v, q):
    state, core = v["state"], v["core.state"]
    h, f, eop = v["packer.half_full"], v["packer.full"], v["packer.tail"]
    empty = z.Not(z.Or(h, f))
    kr, addr, idx = v["core.kr"], v["core.addr"], v["core.idx"]
    active = z.Or(state == A, z.And(N == 8, state == C))
    busy = z.Or(core == PRIME, z.And(core == RUN, z.ULE(wide(v["core.t"]), wide(kr)+2*N-2)))
    # Equality in 8 bits is exact because q<B and at most two scalars are buffered.
    pending = z.If(h, bv(1, 8), z.If(f, bv(2, 8), bv(0, 8)))
    progress = z.Or(z.And(busy, empty, q == 0),
                    z.And(core == SEND, wide(idx) == 2*q+pending, z.Implies(f, z.Not(eop))),
                    z.And(core == IDLE, f, eop, q == B-1))
    return z.Or(
        z.And(z.Or(state == H, state == DROP), empty, q == 0,
              z.Or(core == IDLE, z.And(v["frame_error"], core == LOAD))),
        z.And(active, z.Not(v["frame_error"]), empty, q == 0, core == LOAD,
              z.ULE(addr, kr), v["remaining"] == kr-addr),
        z.And(state == R, z.Not(v["frame_error"]), z.ULT(q, B),
              z.Not(z.And(h, f)), progress))


J = invariant(s, sent)


def prove(name, prop, pre=J):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(pre, z.Not(prop))
    result = solver.check()
    if result != z.unsat:
        why = solver.reason_unknown() if result == z.unknown else solver.model()
        raise AssertionError((name, result, why))
    print(f"N={N} PASS {name}", flush=True)


prove("reset", z.And(invariant(d, retired), d["state"] == H, d["core.state"] == IDLE,
                     z.Not(d["frame_error"]), z.Not(s["s_axis_tready"]),
                     z.Not(offer), z.Not(tail)), rst)
prove("inductive-step", invariant(d, retired))
payload = z.Or(st == A, st == C)
ready = z.And(z.Not(rst), z.Or(st == DROP, z.And(st == H, z.Not(err)), payload))
take = z.And(ready, valid)
legal = z.And(bits(63, 19, data) == (1 << 37),
              z.ULT(z.ZeroExt(1, bits(2, 0, data)), N),
              z.ULT(z.ZeroExt(1, bits(5, 3, data)), N))
is_pair = z.Or(N == 4, st == C)
terminal = z.And(is_pair, rem == 0)
fault = z.And(take, z.Or(z.And(st == H, z.Or(last, z.Not(legal))),
                        z.And(payload, last != terminal)))
issue = z.And(take, st == H, legal, z.Not(last))
put = z.And(take, payload, is_pair, z.Not(fault))
prove("handshakes", z.And(s["s_axis_tready"] == ready, s["core.cmd_valid"] == issue,
                          s["core.in_valid"] == put, s["core.rst"] == z.Or(rst, err),
                          d["frame_error"] == fault, z.Not(z.And(err, d["frame_error"]))))
next_phase = z.If(z.Or(rst, z.And(fire, tail), z.And(take, st == DROP, last)), bv(H, 3),
             z.If(fault, z.If(last, bv(H, 3), bv(DROP, 3)),
             z.If(issue, bv(A, 3), z.If(z.And(take, payload),
             z.If(terminal, bv(R, 3), z.If(is_pair, bv(A, 3), bv(C, 3))), st))))
prove("parser-drain", z.And(d["state"] == next_phase,
      d["remaining"] == z.If(issue, bits(11, 6, data),
                     z.If(z.And(put, z.Not(last)), rem-1, rem))))
for name, lo, size in (("mr", 0, W), ("nr", 3, W), ("kr", 6, 6), ("op", 12, 2), ("sh", 14, 5)):
    key = "core."+name
    prove(name, d[key] == z.If(issue, bits(lo+size-1, lo, data), s[key]))
if N == 8:
    save = z.And(st == A, take, z.Not(last))
    prove("retain-A", d["saved_a"] == z.If(save, data, s["saved_a"]))
for bank, value in (("core.bankA", s.get("saved_a", bits(31, 0, data))),
                    ("core.bankB", bits(63, 64-8*N, data))):
    prove(bank, d[bank] == z.If(put, z.Store(s[bank], s["core.kr"]-rem, value), s[bank]))

capture = z.And(st == R, z.Not(rst), s["core.state"] == SEND, z.Not(full))
prove("offer-count", z.And(offer == z.And(full, z.Not(rst)),
      tail == z.And(offer, sent == B-1),
      z.Implies(capture, z.And(wide(s["core.idx"]) == sent*2+z.If(half, bv(1, 8), bv(0, 8)),
                               s["core.out_valid"], s["core.out_ready"])),
      z.Implies(z.And(full, st == R), z.Not(s["core.out_ready"]))))
low = bits(31, 0, word)
prove("pack", z.Implies(capture, z.If(half,
      z.And(d["packer.full"], d["m_axis_tdata"] == z.Concat(s["core.data"], low)),
      z.And(d["packer.half_full"], bits(31, 0, d["m_axis_tdata"]) == s["core.data"]))))
prove("hold", z.Implies(z.And(offer, z.Not(accept)), z.And(
      d["m_axis_tdata"] == word, d["packer.full"], d["packer.tail"] == tail,
      z.Implies(z.Not(d["rst"]), z.And(d["m_axis_tvalid"], d["m_axis_tlast"] == tail)))))


def rank(v, q):
    core = v["core.state"]
    left = wide(v["core.kr"])+2*N-1
    compute = z.If(core == PRIME, left+1,
                   z.If(core == RUN, left-wide(v["core.t"]), bv(0, 8)))
    part = z.If(v["packer.full"], bv(2, 8), z.If(v["packer.half_full"], bv(1, 8), bv(0, 8)))
    return z.If(v["state"] == R, compute+3*(B-q)-part, bv(0, 8))


prove("result-rank", z.Implies(z.And(st == R, z.Not(rst)), z.And(
      z.UGT(rank(s, sent), 0),
      rank(d, retired) == rank(s, sent)-z.If(z.And(full, z.Not(accept)), bv(0, 8), bv(1, 8)))))
prove("launch-rank", z.Implies(z.And(put, last),
      z.And(d["core.state"] == PRIME, rank(d, retired) == wide(s["core.kr"])+2*N+3*B)))
prove("pair-sequence", z.And(
    z.Implies(z.And(st == R, z.Not(rst), half), capture),
    z.Implies(z.And(fire, z.Not(tail)), z.And(d["core.state"] == SEND,
              z.Not(d["packer.full"]), z.Not(d["packer.half_full"]))),
    z.Implies(z.And(capture, z.Not(half)), d["core.state"] == SEND)))

# Check the row-major selector for arbitrary stored sums at each physical index.
for i in range(N*N):
    idx = s["core.idx"]
    selected = z.substitute(s["core.raw"], (idx, bv(i, idx.size())))
    assert z.is_true(z.simplify(selected == s[f"core.sums[{i}]"])), i
print(f"N={N} PASS raw-select indices={N*N}", flush=True)

# Generalize only the raw mux subterm, then check that reinsertion reconstructs data.
raw = z.BitVec("raw", 32)
post = z.substitute(s["core.data"], (s["core.raw"], raw))
assert z.substitute(post, (raw, s["core.raw"])).eq(s["core.data"])
sh = wide(s["core.sh"])
amount = z.ZeroExt(25, sh)
op = s["core.op"]
x = z.If(z.And(bits(0, 0, op) == 1, raw < 0), bv(0, 33), z.SignExt(1, raw))
mag = z.If(x < 0, -x, x)
rounded = z.LShR(mag, amount) + (z.LShR(mag, amount-1) & 1)
signed = z.If(x < 0, -rounded, rounded)
clip = z.If(signed < -128, bv(-128, 33), z.If(signed > 127, bv(127, 33), signed))
prove("scalar-transform", post == bits(31, 0, z.If(bits(1, 1, op) == 1, clip, x)), True)
