"""Independent host, signed GEMM and precomputed pre-edge bus schedule."""
import random
import sys

N = int(sys.argv[1])
rng = random.Random(316 + N)
header = 1 << 56
count = N*N//2
beats = N//4
reset = (1,0,0,0,0,0,0,0,0,0)

def cycle(v=0, x=0, last=0, ready=1, take=1, offer=0, y=0, tail=0, err=0):
    return (0,v,x,last,ready,take,offer,y,tail,err)

def emit(rows):
    for row in rows:
        print(*map(int,row))

def data(m,n,k,mode,shift,pattern=None):
    def byte():
        return rng.randrange(-128,128)
    a = [[byte() for _ in range(k)] for _ in range(N)]
    b = [[byte() for _ in range(N)] for _ in range(k)]
    if pattern:
        for i in range(N):
            a[i] = [pattern[0]] * k
        b = [[pattern[1]]*N for _ in range(k)]
    cmd = header | (m-1) | ((n-1)<<3) | ((k-1)<<6) | (mode<<12) | (shift<<14)
    inputs = [cmd]
    for p in range(k):
        buf = bytes(x%256 for x in [r[p] for r in a]+b[p])
        inputs.extend(int.from_bytes(buf[i:i+8], "little") for i in range(0,len(buf),8))
    def scalar(i,j):
        if i>=m or j>=n:
            return 0
        z = sum(a[i][p]*b[p][j] for p in range(k))
        if mode&1:
            z=max(0,z)
        if mode&2:
            q,r=divmod(abs(z),2**shift)
            z=(-1 if z<0 else 1)*(q+(2*r>=2**shift))
            z=max(-128,min(127,z))
        return z%2**32
    outputs=[scalar(i,j) | (scalar(i,j+1)<<32) for i in range(N) for j in range(0,N,2)]
    return inputs,outputs

def transaction(m,n,k,mode,shift,pattern=None,wait=False,queue=False):
    inputs,outputs=data(m,n,k,mode,shift,pattern)
    for i,x in enumerate(inputs):
        while wait and rng.randrange(4)==0:
            yield cycle(x=rng.getrandbits(64),last=rng.randrange(2))
        yield cycle(1,x,i==len(inputs)-1)
    def busy(**kwargs):
        return cycle(v=queue,x=header if queue else 0,take=0,**kwargs)
    for _ in range(1+k+2*N-2):
        yield busy()
    for i,y in enumerate(outputs):
        yield busy()
        yield busy()
        waits=(rng.randrange(4) if wait else 0)
        if wait and i in (0,count-1):
            waits+=5
        for j in range(waits+1):
            yield busy(ready=j==waits,offer=1,y=y,tail=i==count-1)

def recover():
    # Header is exactly the word held during preceding busy cycles.
    return transaction(1,1,1,0,0,(-128,127))

def malformed(words,early):
    for i,x in enumerate(words):
        yield cycle(1,x,early and i==len(words)-1)
    if early:
        yield cycle(1,header,take=0,err=1)
    else:
        # Bad packet has no terminator yet. A legal-looking header must be ignored.
        yield cycle(1,header,err=1)
        yield cycle()
        yield cycle(1,0,1)
    yield from recover()

emit([reset])
for k in range(1,65):
    for mode in range(4):
        emit(transaction(N,1,k,mode,k%32,wait=True,queue=True))
        emit(recover())
for mode in range(4):
    for xy in [(-128,-128),(-128,127),(1,5),(-1,5),(1,127),(-1,127)]:
        emit(transaction(N,N,1,mode,1,xy))
for _ in range(512):
    emit(transaction(rng.randint(1,N),rng.randint(1,N),rng.randint(1,64),
                     rng.randrange(4),rng.randrange(32),wait=True))

request,_=data(N,N,64,0,0)
for length in range(1,len(request)):
    emit(malformed(request[:length],True))
emit(malformed(request,False))
for bit in list(range(19,64))+([2,5] if N==4 else []):
    emit(malformed([header^(1<<bit)],False))
# Cancel in DROP and on a held final output, then start fresh.
emit([cycle(1,0),cycle(err=1),reset])
emit(recover())
full=list(transaction(N,N,64,0,0))
assert len(full)==64*(beats+1)+2*N+3*count
for cut in range(len(full)):
    emit(full[:cut])
    emit([reset])
    emit(recover())
emit(full[:-1])
emit([cycle(ready=0,take=0,offer=1,y=full[-1][7],tail=1),reset])
emit(recover())
emit([cycle()]*5)
print(2)
