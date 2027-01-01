"""Generate pin traces and expectations independently from axis/reference.py."""
import random
import struct
import sys

N = int(sys.argv[1])
assert N in (4, 8) and __debug__
rng = random.Random(2027+N)
B, beats = N*N//2, N//4
header = 1 << 56
negative = sys.argv[2:] == ["--swap"]
swapped = False
reset = (1, 0, 0, 0, 0, 0, 0, 0, 0, 0)


def edge(data=None, last=False, ready=True, *, blocked=False, result=None, tail=False, error=False):
    print(0, int(data is not None), data or 0, int(last), int(ready), int(not blocked),
          int(result is not None), result or 0, int(tail), int(error))


def reference(cmd, payload):
    """Decode signed lanes from wire bytes and add accepted outer products."""
    m, n, k = (cmd & 7)+1, ((cmd >> 3) & 7)+1, ((cmd >> 6) & 63)+1
    assert len(payload) == k*beats
    wire = b"".join(x.to_bytes(8, "little") for x in payload)
    accum = [0]*(N*N)
    for ab in struct.iter_unpack(f"<{2*N}b", wire):
        for r in range(m):
            for c in range(n):
                accum[N*r+c] += ab[r]*ab[N+c]

    def finish(x):
        if cmd & (1 << 12):
            x = max(x, 0)
        if cmd & (1 << 13):
            step = 1 << ((cmd >> 14) & 31)
            magnitude = (2*abs(x)+step)//(2*step)
            x = max(-128, min(127, magnitude if x >= 0 else -magnitude))
        return x

    raw = struct.pack(f"<{N*N}i", *map(finish, accum))
    return struct.unpack(f"<{B}Q", raw)


def command(m, n, k, mode, shift):
    return header + m-1 + (n-1)*8 + (k-1)*64 + mode*4096 + shift*16384


def packet(cmd, payload, *, waits=False, cancel=None, queued=None):
    global swapped
    edge(cmd)
    for i, word in enumerate(payload):
        if waits:
            for _ in range(rng.randrange(4)):
                edge(ready=False)
        edge(word, i+1 == len(payload))
    for _ in range(len(payload)//beats + 2*N-1):
        edge(queued, blocked=True)
    for j, pair in enumerate(reference(cmd, payload)):
        edge(queued, blocked=True)
        edge(queued, blocked=True)
        if negative and not swapped:
            assert pair == 0xffffc080
            pair <<= 32
            swapped = True
        delay = (1 + j % 4) if waits else 0
        for _ in range(delay):
            edge(queued, ready=False, blocked=True, result=pair, tail=j == B-1)
        if j == cancel:
            print(*reset)
            return
        edge(queued, blocked=True, result=pair, tail=j == B-1)


def retry():
    packet(header, [0x7f00000080] if N == 4 else [128, 127])


def mismatch(k, pos):
    """Invert exactly one TLAST at request index pos, including the header."""
    end = beats*k
    for i in range(pos+1):
        if i and i % 11 == 0:
            edge()
        x = command(N, N, k, 3, 31) if i == 0 else rng.getrandbits(64)
        edge(x, i == pos and pos < end)
    if pos == end:
        # Missing delimiter. Header-like traffic in DROP must be discarded.
        edge(header, error=True)
        for _ in range(1+k % 7):
            edge()
            edge(header)
        edge(0, True)
    else:
        # Closed frame. Hold the retry until the abort bubble ends.
        edge(header, blocked=True, error=True)
    retry()


print(*reset)
retry()
if negative:
    print(2)
    sys.exit()
for k in range(1, 65):
    for pos in range(k*beats+1):
        mismatch(k, pos)
    for mode in range(4):
        cmd = command(1+(k-1) % N, 1+(k//N) % N, k, mode, (k-1) % 32)
        packet(cmd, [rng.getrandbits(64) for _ in range(k*beats)], waits=True, queued=header)
        retry()

# All 256 opcodes with a nonzero reserved bit, alternating closure and drain.
for opcode in range(256):
    close = opcode & 1
    edge((opcode << 56) | (1 << (19+opcode % 37)), close)
    if close:
        edge(header, blocked=True, error=True)
    else:
        edge(header, True, error=True)
    retry()

# Cancel while each response position is stalled, with pending next command.
for pos in range(B):
    packet(command(N, N, 2, 0, 0), [rng.getrandbits(64) for _ in range(2*beats)],
           waits=True, cancel=pos, queued=header)
    retry()
# Cancel during the abort bubble and after many undelimited DROP cycles.
edge(header, True)
print(*reset)
retry()
edge(0)
edge(error=True)
for _ in range(257):
    edge(header)
print(*reset)
retry()
if N == 8:
    edge(header)
    edge(0x8877665544332211)
    print(*reset)
    retry()
for _ in range(4):
    edge()
print(2)
