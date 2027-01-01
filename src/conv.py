"""Valid NHWC cross-correlation versus tiled HW, batch one."""
import random, subprocess
r=random.Random(902)
def pack(row):
    return sum((v&255)<<(8*i) for i,v in enumerate(row))
def run(h,w,c,f,o,mode,s):
    def value():return r.randint(-128,127)
    x=[[[value() for _ in range(c)] for _ in range(w)] for _ in range(h)]
    weights=[[[[value() for _ in range(o)] for _ in range(c)] for _ in range(f)] for _ in range(f)]
    pos=[(i,j) for i in range(h-f+1) for j in range(w-f+1)]
    def post(z):
        if mode&1:z=max(0,z)
        if mode&2:
            z=(-1 if z<0 else 1)*((abs(z)+(1<<s)//2)>>s)
            z=max(-128,min(127,z))
        return z
    gold=[[post(sum(x[i+u][j+v][a]*weights[u][v][a][b]
                    for u in range(f) for v in range(f) for a in range(c)))
           for b in range(o)] for i,j in pos]
    A=[[a for row in x[i:i+f] for cell in row[j:j+f] for a in cell] for i,j in pos]
    B=[b for row in weights for cell in row for b in cell]
    lines=[]; keys=[]
    split=len(B)>64
    for i in range(0,len(A),8):
        for j in range(0,o,8):
            for p in range(0,len(B),64):
                keys.append((i,j))
                lines.append((min(8,len(A)-i),min(8,o-j),min(64,len(B)-p),0 if split else mode,s))
                for q in range(p,min(p+64,len(B))):
                    lines.append((pack([row[q] for row in A[i:i+8]]),pack(B[q][j:j+8])))
    inp=''.join(' '.join(map(str,line))+'\n' for line in lines)
    got=subprocess.check_output(['objstream/Vtile'],input=inp,text=True).splitlines()
    assert len(got)==len(keys)
    out=[[0]*o for _ in pos]
    for (i,j),line in zip(keys,got):
        vals=list(map(int,line.split()))
        assert len(vals)==64
        for a in range(i,min(i+8,len(A))):
            for b in range(j,min(j+8,o)):out[a][b]+=vals[8*(a-i)+b-j]
    if split:out=[[post(v) for v in row] for row in out]
    assert out==gold
    return len(keys),len(pos)*o
cases=[run(*shape,mode,10) for shape in [(5,5,3,3,4),(6,7,8,3,9),(3,4,1,1,8)] for mode in range(4)]
print('PASS convolutions',len(cases),'commands',sum(a for a,b in cases),'scalar outputs',sum(b for a,b in cases))
