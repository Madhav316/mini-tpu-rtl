"""Emit pre-edge pin vectors and observations. One row per rising edge."""
import sys
N=int(sys.argv[1])
def post(x,op,s):
    if op&1:x=max(x,0)
    if not op&2:return x
    q,r=divmod(abs(x),2**s)
    q+=2*r>=2**s
    return min(127,max(-128,-q if x<0 else q))
def pack(row):
    return sum((v%256)<<(8*i) for i,v in enumerate(row))
def reset():
    print(1,1,1,1,1,*([0]*12))
def tile(m,n,A,B,op,s,cut=-1):
    k=len(A)
    Z=[post(sum(a[i]*b[j] for a,b in zip(A,B)),op,s)
       if i<m and j<n else 0 for i in range(N) for j in range(N)]
    first=2*k+2*N
    for p in range(first+N*N):
        cmd=p==0
        load=0<p<=k
        send=p>=first
        a,b=(pack(A[p-1]),pack(B[p-1])) if load else (0,0)
        # Stall each phase twice. Accept all outputs with pause high.
        for h in range(3):
            pause=send or h<2
            ready=h==2
            if p==cut and h==1:
                reset()
                return
            print(*map(int,[0,pause,cmd,load,ready,m-1,n-1,k-1,op,s,a,b,
                      cmd and ready,load and ready,send,p==first+N*N-1,
                      Z[p-first]%2**32 if send else 0]))
reset()
# Isolated impulses exercise every physical route and every time at K=64.
for i in range(N):
    for j in range(N):
        for t in range(64):
            A=[[0]*N for _ in range(64)]
            B=[[0]*N for _ in range(64)]
            A[t][i]=-128
            B[t][j]=127
            tile(N,N,A,B,0,0)
# Scalar thresholds and poisoned padding.
def scalar(x,op,s):
    sign=-1 if x<0 else 1
    hi,lo=divmod(abs(x),127)
    pad=[-128]*(N-1)
    tile(1,1,[[sign*hi]+pad,[sign*lo]+pad],[[127]+pad,[1]+pad],op,s)
for op in range(4):
    for s in range(32):
        for z in (0,1,2,3,126,127,128,129,253,254,255,256,257,258):
            for x in ({0} if not z else (z,-z)):scalar(x,op,s)
for p in range(128+2*N+N*N):
    tile(N,N,[[-128]*N]*64,[[-128]*N]*64,3,4,p)
    scalar(-3,2,1)
print(0,0,0,0,0,*([0]*7),1,0,0,0,0)
