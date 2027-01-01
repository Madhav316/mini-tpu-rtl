"""Check the uncut Yosys transition against a symbolic matrix fold."""
from pathlib import Path
import sys
import z3 as z

if not __debug__:
    raise RuntimeError("Python assertions must be enabled")
N = int(sys.argv[1])
print(f"Z3 {z.get_version_string()} timeout=30000ms per solver call", flush=True)
assert N in (4, 8)
lanes = range(N)
cells = [(i, j) for i in lanes for j in lanes]
bv = z.BitVecVal
zero = bv(0, 8)
pe = lambda i, j: f"rows[{i}].cols[{j}]"
reg = lambda i, j, field: pe(i, j) + "." + field
skew = lambda i, d, side: f"rows[{i}].skew[{d}].{side}"


def transition():
    # Parse definitions with Z3. The assertions below are AST handles only.
    # No initial conditions, design assumptions or constraints enter a query.
    smt = Path(f"proof/tile{N}.smt2").read_text()
    keys = "state rst pause cmd_valid in_valid out_ready m1 n1 k1 mode shift a b mr nr kr op sh t idx addr qa qb cmd_ready in_ready out_valid last raw data".split()
    keys += [reg(i, j, f) for i, j in cells for f in ("h", "v", "sum")]
    keys += [skew(i, d, f) for i in lanes for d in range(i) for f in "uv"]
    keys += ["bankA", "bankB"]
    query = "(declare-const cur tile_s)(declare-const nxt tile_s)\n"
    query += "(assert (tile_t cur nxt))\n"
    for key in keys:
        name = "tile_m" if key.startswith("bank") else "tile_n"
        term = f"(|{name} {key}| cur)"
        query += f"(assert (= {term} {term}))\n"
    ast = z.parse_smt2_string(smt + query)
    signals = {key: ast[k+1].arg(0) for k, key in enumerate(keys)}
    # Require a total functional next-state definition, one equation per register.
    assert z.is_and(ast[0])
    assignments = {}
    for eq in ast[0].children():
        assert z.is_eq(eq)
        expr, target = eq.children()
        assert target.num_args() == 1 and str(target.arg(0)) == "nxt"
        assert target.decl() not in assignments
        assignments[target.decl()] = expr
    d = {k: assignments[v.decl()] for k, v in signals.items()
         if v.decl() in assignments}
    assert all(v.num_args() == 1 and str(v.arg(0)) == "cur" for k, v in signals.items() if k in d)
    assert len(d) == len(assignments) == 13 + 3*N*N + N*(N-1), (len(d), len(assignments))
    assert len({signals[k].decl() for k in d}) == len(d)
    return signals, d


s, D = transition()
checks = 0


def prove(label, goal):
    global checks
    checks += 1
    reduced = z.simplify(goal)
    if z.is_true(reduced):
        return
    solver = z.Solver()
    solver.set(timeout=30000)
    solver.add(z.Not(reduced))
    result = solver.check()
    if result != z.unsat:
        detail = solver.model() if result == z.sat else solver.reason_unknown()
        raise AssertionError((N, label, result, detail))


def product(x, y):
    return z.SignExt(16, z.SignExt(8, x) * z.SignExt(8, y))


def hop(old, a, b):
    """One simultaneous advance. Expose the arriving operands as well."""
    new, arrivals = {}, {}
    for i in lanes:
        for side, stream in (("u", a), ("v", b)):
            for d in range(i):
                new[skew(i, d, side)] = old[skew(i, d-1, side)] if d else stream[i]
    for i, j in cells:
        x = old[reg(i, j-1, "h")] if j else (old[skew(i, i-1, "u")] if i else a[i])
        y = old[reg(i-1, j, "v")] if i else (old[skew(j, j-1, "v")] if j else b[j])
        arrivals[i, j] = x, y
        new[reg(i, j, "h")] = x
        new[reg(i, j, "v")] = y
        acc = reg(i, j, "sum")
        new[acc] = old[acc] + product(x, y)
    return new, arrivals


def inject(word, limit, t, kr):
    return [z.If(z.And(z.UGE(limit, i), z.ULE(t, z.ZeroExt(1, kr))),
                 z.Extract(8*i+7, 8*i, word), zero) for i in lanes]


def check_mesh():
    step, _ = hop(s, inject(s["qa"], s["mr"], s["t"], s["kr"]),
                  inject(s["qb"], s["nr"], s["t"], s["kr"]))
    clear = z.Or(s["rst"], z.And(s["state"] == 0, z.Not(s["pause"]), s["cmd_valid"]))
    advance = z.And(s["state"] == 3, z.Not(s["pause"]), z.Not(s["rst"]))
    for k, val in step.items():
        expected = z.If(clear, bv(0, val.size()), z.If(advance, val, s[k]))
        prove(k, D[k] == expected)
    print(f"N={N} actual mesh equations={len(step)}", flush=True)
    return {k: bv(0, v.size()) for k, v in step.items()}


initial = check_mesh()


def stop(kr):
    return z.ZeroExt(1, kr) + 2*N - 2


def controller():
    state, addr, t, idx, kr = (s[k] for k in ("state", "addr", "t", "idx", "kr"))
    idle, load, prime, run, send = [state == v for v in range(5)]
    rst = s["rst"]
    en = z.And(z.Not(rst), z.Not(s["pause"]))
    issue = z.And(idle, en, s["cmd_valid"])
    write = z.And(load, en, s["in_valid"])
    read = z.And(z.Or(prime, run), en)
    final_t = stop(kr)
    last = idx == N*N-1
    J = z.Or(idle, send, z.And(load, z.ULE(addr, kr)), z.And(prime, addr == 0),
             z.And(run, z.ULE(t, final_t), addr == z.Extract(5, 0, t+1)))
    valid = z.And(send, z.Not(rst))
    prove("pins", z.And(s["cmd_ready"] == z.And(idle, en),
                        s["in_ready"] == z.And(load, en),
                        s["out_valid"] == valid, s["last"] == z.And(valid, last)))
    prove("invariant", z.Implies(z.Or(J, rst),
          z.substitute(J, *[(s[k], D[k]) for k in ("state", "t", "kr", "addr")])))
    prove("reset", z.Implies(rst, D["state"] == 0))
    for k, pin in zip(("mr", "nr", "kr", "op", "sh"), ("m1", "n1", "k1", "mode", "shift")):
        prove(k, D[k] == z.If(issue, s[pin], s[k]))
    phase = z.If(issue, 1, z.If(z.And(write, addr == kr), 2,
                z.If(z.And(prime, en), 3, z.If(z.And(run, en, t == final_t), 4,
                z.If(z.And(send, s["out_ready"], last), 0, z.BV2Int(state))))))
    prove("phase", z.Implies(z.And(J, z.Not(rst)), z.BV2Int(D["state"]) == phase))
    prove("counter", z.Implies(z.And(J, z.Not(rst)), z.And(
        z.Implies(D["state"] == 1, D["addr"] == z.If(issue, bv(0, 6), z.If(write, addr+1, addr))),
        z.Implies(D["state"] == 2, D["addr"] == 0),
        z.Implies(D["state"] == 3, z.And(
            D["t"] == z.If(prime, bv(0, 7), z.If(en, t+1, t)),
            D["addr"] == z.Extract(5, 0, D["t"]+1))),
        z.Implies(D["state"] == 4, D["idx"] == z.If(run, bv(0, idx.size()),
                                                    z.If(s["out_ready"], idx+1, idx))))))
    # G is an arbitrary total ghost array. Invalidate by forgetting its prefix.
    # Check an arbitrary slot of the accepted prefix and the current read word.
    reads = {}
    p = z.BitVec("p", 6)
    for bank, q, data in (("bankA", "qa", "a"), ("bankB", "qb", "b")):
        G = z.Array("G_"+bank, z.BitVecSort(6), z.BitVecSort(8*N))
        G1 = z.If(write, z.Store(G, addr, s[data]), G)
        prove(bank, D[bank] == z.If(write, z.Store(s[bank], addr, s[data]), s[bank]))
        prove(q, D[q] == z.If(read, s[bank][addr], s[q]))

        def prefix(v):
            return z.Or(z.And(v["state"] == 1, z.ULT(p, v["addr"])),
                        z.And(z.UGE(v["state"], 2), z.ULE(p, v["kr"])))

        def match(v, ghost):
            return z.And(z.Implies(prefix(v), v[bank][p] == ghost[p]),
                         z.Implies(z.And(v["state"] == 3, v["t"] == z.ZeroExt(1, p),
                                         z.ULE(p, v["kr"])), v[q] == ghost[p]))
        prove(bank+" induction", z.Implies(z.Or(rst, z.And(J, match(s, G))), match(D, G1)))
        # Instantiate the inductive read theorem at p=t for each active step.
        words = []
        for t0 in range(64+2*N-2):
            time = bv(t0, 7)
            slot = bv(t0 % 64, 6)
            held = z.substitute(match(s, G), (p, slot), (t, time), (state, bv(3, 3)))
            word = G[slot] if t0 < 64 else z.BitVec(f"drain_{q}_{t0}", 8*N)
            size = s["mr" if bank == "bankA" else "nr"]
            real = inject(s[q], size, time, kr)
            ghost = inject(word, size, time, kr)
            prove(f"{q} injection {t0}", z.Implies(held, z.And(*[
                real[i] == ghost[i] for i in lanes])))
            words.append(word)
        reads[q] = words
    # A non-reset bubble preserves all relevant state. SEND ignores pause.
    hold = z.And(J, z.Not(rst), z.Or(z.And(load, z.Not(write)),
                 z.And(z.Or(prime, run), z.Not(en)), z.And(send, z.Not(s["out_ready"]))))
    prove("hold", z.Implies(hold, z.And(*[D[k] == s[k] for k in D if k not in initial])))
    print(f"N={N} controller, paired-bank induction and stalls PASS", flush=True)
    return reads["qa"], reads["qb"]


def output():
    # Generalize the raw mux subterm, prove the post-function for all raw words,
    # and check reinsertion reconstructs the original data equation exactly.
    r = z.BitVec("r", 32)
    post = z.substitute(s["data"], (s["raw"], r))
    assert z.substitute(post, (r, s["raw"])).eq(s["data"])
    sh = z.ZeroExt(28, s["sh"])
    x = z.If(z.And(z.Extract(0, 0, s["op"]) == 1, r < 0), bv(0, 33), z.SignExt(1, r))
    mag = z.If(x < 0, -x, x)
    rounded = z.LShR(mag, sh) + (z.LShR(mag, sh-1) & 1)
    y = z.If(x < 0, -rounded, rounded)
    clip = z.If(y < -128, bv(-128, 33), z.If(y > 127, bv(127, 33), y))
    prove("post", post == z.Extract(31, 0, z.If(z.Extract(1, 1, s["op"]) == 1, clip, x)))
    selected = {}
    for i, j in cells:
        q = bv(i*N+j, s["idx"].size())
        selected[i, j] = z.simplify(z.substitute(s["raw"], (s["idx"], q)))
        prove(f"mux {i},{j}", selected[i, j] == s[reg(i, j, "sum")])
    assert s["idx"].size() == (N*N).bit_length()-1
    print(f"N={N} output binding and post PASS", flush=True)
    return selected


def compose(A, B, selected):
    """Execute the proven hop function once for all K and all command fields."""
    # Each of the first 64 arbitrary pairs stands for the corresponding
    # accepted words when p<K. Later speculative reads are arbitrary too.
    steps = 64 + 2*N - 2
    assert len(A) == len(B) == steps
    m, n, kr = s["mr"], s["nr"], s["kr"]

    def lane(words, p, i, size):
        if p < 0:
            return zero
        byte = z.Extract(8*i+7, 8*i, words[p])
        return z.If(z.ULT(size, i), zero, byte)

    def operand(words, p, i, size):
        if p < 0 or p >= 64:
            return zero
        return z.If(z.ULT(kr, p), zero, lane(words, p, i, size))

    # Signed products fit 16 bits and every reachable active prefix fits 32.
    corners = [x*y for x in (-128, 127) for y in (-128, 127)]
    assert -2**15 <= min(corners) <= max(corners) < 2**15
    assert -2**31 <= 64*min(corners) <= 64*max(corners) < 2**31
    expected = {c: bv(0, 32) for c in cells}
    dots = expected.copy()
    old = initial
    for t in range(steps):
        updated, arrived = hop(old, inject(A[t], m, bv(t, 7), kr),
                               inject(B[t], n, bv(t, 7), kr))
        K = t+1-(2*N-2)
        # Exactly the value of K whose last enabled update is this step.
        prove(f"endpoint {t}", (stop(kr) == t) == (kr == K-1 if K > 0 else False))
        for i, j in cells:
            p = t-i-j
            x, y = arrived[i, j]
            a, b = operand(A, p, i, m), operand(B, p, j, n)
            tag = f"{i},{j} t={t}"
            prove("arrival "+tag, z.And(x == a, y == b))
            key = reg(i, j, "sum")
            # Congruence rewrite using the just-proven pair and prior prefix.
            # Do not assume arithmetic equivalence of the hop implementation.
            actual = updated[key]
            assert old[key].eq(expected[i, j])
            assert actual.eq(old[key] + product(x, y))
            if 0 <= p < 64:
                expected[i, j] = expected[i, j] + product(a, b)
            else:
                prove("empty "+tag, product(a, b) == 0)
            updated[key] = expected[i, j]
            if K > 0:
                # Independent left fold by accepted beat, without skew or t masks.
                dots[i, j] = dots[i, j] + product(lane(A, K-1, i, m), lane(B, K-1, j, n))
                final = z.substitute(updated[key], (kr, bv(K-1, 6)))
                raw = z.substitute(selected[i, j], (s[key], final))
                prove("dot "+tag, raw == dots[i, j])
        old = updated
    assert K == 64
    print(f"N={N} alignment/prefix={steps*N*N} final dots={64*N*N} PASS", flush=True)


compose(*controller(), output())
print(f"N={N} obligations={checks} PASS")
