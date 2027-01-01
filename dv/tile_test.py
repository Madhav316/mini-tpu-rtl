"""Pin-level pyuvm agents. No hierarchical access to the implementation."""
import random
from types import SimpleNamespace

import cocotb
from cocotb.triggers import RisingEdge, Timer
import pyuvm as u


class Source(u.uvm_agent):
    def drive(self, shape, words, p, pause, reset):
        d = cocotb.top
        m, n, k, mode, shift = shape
        d.rst.value = reset
        d.pause.value = pause
        d.cmd_valid.value = int(p == 0)
        d.in_valid.value = int(1 <= p <= k)
        d.m1.value, d.n1.value, d.k1.value = m-1, n-1, k-1
        d.mode.value, d.shift.value = mode, shift
        d.a.value, d.b.value = words[p-1] if 1 <= p <= k else (0, 0)


class Sink(u.uvm_agent):
    def drive(self, ready):
        cocotb.top.out_ready.value = ready


class Pins(u.uvm_monitor):
    def build_phase(self):
        self.ap = u.uvm_analysis_port("ap", self)

    async def run_phase(self):
        names = ("rst pause cmd_valid cmd_ready in_valid in_ready out_ready "
                 "m1 n1 k1 mode shift a b out_valid last data").split()
        while True:
            await RisingEdge(cocotb.top.clk)
            self.ap.write(SimpleNamespace(**{
                name: int(getattr(cocotb.top, name).value) for name in names
            }))


def lanes(word, size):
    return [((word >> (8*i) & 255) ^ 128)-128 for i in range(size)]


def transform(z, op, shift):
    if op & 1:
        z = max(0, z)
    if op & 2:
        q, r = divmod(abs(z), 1 << shift)
        q += 2*r >= 1 << shift
        z = max(-128, min(127, -q if z < 0 else q))
    return z & 0xffffffff


class Scoreboard(u.uvm_subscriber):
    def build_phase(self):
        self.size = len(cocotb.top.a)//8
        self.phase = "idle"
        self.cuts, self.bins, self.holds = set(), set(), set()
        self.completed = self.checked = 0

    def write(self, v):
        s, d = self.phase, self.size
        if v.rst:
            assert not (v.cmd_ready or v.in_ready or v.out_valid or v.last)
            self.cuts.add(s)
            self.phase = "idle"
            return
        assert v.cmd_ready == (s == "idle" and not v.pause)
        assert v.in_ready == (s == "load" and not v.pause)
        assert v.out_valid == (s == "send")
        assert v.last == (s == "send" and self.index == d*d-1)
        if (s == "send" and not v.out_ready) or (s != "send" and v.pause):
            self.holds.add(s)
        if v.cmd_ready and v.cmd_valid:
            self.cmd = v
            self.count = self.index = 0
            self.gold = [0]*(d*d)
            self.phase = "load"
        elif v.in_ready and v.in_valid:
            a, b = lanes(v.a, d), lanes(v.b, d)
            for i in range(self.cmd.m1+1):
                for j in range(self.cmd.n1+1):
                    self.gold[i*d+j] += a[i]*b[j]
            self.count += 1
            if self.count == self.cmd.k1+1:
                self.phase = "prime"
        elif s == "prime" and not v.pause:
            self.left = self.count+2*d-2
            self.phase = "run"
        elif s == "run" and not v.pause:
            self.left -= 1
            if not self.left:
                self.phase = "send"
        elif s == "send":
            c = self.cmd
            want = transform(self.gold[self.index], c.mode, c.shift)
            assert v.data == want, (self.index, v.data, want)
            self.checked += 1
            if v.out_ready:
                self.index += 1
                if v.last:
                    self.completed += 1
                    self.bins.add((c.mode, self.count))
                    self.phase = "idle"


@u.test()
class Recovery(u.uvm_test):
    def build_phase(self):
        self.source = Source("source", self)
        self.sink = Sink("sink", self)
        self.pins = Pins("pins", self)
        self.score = Scoreboard("score", self)

    def connect_phase(self):
        self.pins.ap.connect(self.score.analysis_export)

    async def run_phase(self):
        self.raise_objection()
        d = self.score.size
        rng = random.Random(316)
        clk = cocotb.top.clk
        clk.value = 0

        async def edge(reset, shape, words, p, pause, ready):
            self.source.drive(shape, words, p, pause, reset)
            self.sink.drive(ready)
            await Timer(5, unit="ns")
            clk.value = 1
            await Timer(5, unit="ns")
            clk.value = 0

        async def command(k, mode, cut=None):
            shape = (d if k == 64 else 1, d-1 if k == 1 else d, k, mode, 7)
            words = [(rng.getrandbits(8*d), rng.getrandbits(8*d)) for _ in range(k)]
            first = 2*k+2*d
            for p in range(first+d*d):
                await edge(0, shape, words, p, 1, 0)
                if p == cut:
                    await edge(1, shape, words, p, 0, 1)
                    return
                await edge(0, shape, words, p, int(p >= first), 1)

        await edge(1, (1, 1, 1, 0, 0), [], -1, 0, 0)
        for mode, cut in enumerate((1, 65, 66, 128+2*d+d*d-1)):
            await command(64, mode, cut)
            for k in (1, 64):
                await command(k, mode)
        await edge(0, (1, 1, 1, 0, 0), [], -1, 0, 0)
        sb = self.score
        assert sb.phase == "idle" and sb.completed == 8
        assert sb.checked == 18*d*d-1
        assert sb.cuts == sb.holds == {"idle", "load", "prime", "run", "send"}
        assert sb.bins == {(op, k) for op in range(4) for k in (1, 64)}
        self.logger.info("N=%d completed=%d offers=%d reset phases=%d bins=%d",
                         d, sb.completed, sb.checked, len(sb.cuts), len(sb.bins))
        self.drop_objection()
