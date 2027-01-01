import random
rng=random.Random(817)
def pack(xs,w):
    return format(sum((x % (1<<w)) << (i*w) for i,x in enumerate(xs)),'x')

def golden(a,b):
    return [sum(x*y for x,y in zip(row,col)) for row in a for col in zip(*b)]

def generate(f):
    shapes=[(8,8,8),(8,8,1),(8,8,16),(1,3,5)]
    shapes.extend((rng.randint(1,8),rng.randint(1,8),rng.randint(1,64)) for _ in range(100))
    for case,(m,n,k) in enumerate(shapes):
        def val(i,j,left):
            if case==0: return 0
            if case==1: return -128 if left else 127
            if case==2: return -128
            if case==3: return i-j
            return rng.randint(-128,127)
        a=[[val(i,p,True) if i<m else 0 for p in range(k)] for i in range(8)]
        b=[[val(p,j,False) if j<n else 0 for j in range(8)] for p in range(k)]
        lines=[]
        for t in range(k+14):
            if rng.randrange(4)==0: lines.append('ffffffffffffffff aaaaaaaaaaaaaaaa 0')
            west=pack([a[i][t-i] if 0<=t-i<k else 0 for i in range(8)],8)
            north=pack([b[t-j][j] if 0<=t-j<k else 0 for j in range(8)],8)
            lines.append(f'{west} {north} 1')
        print(len(lines),pack(golden(a,b),32),file=f)
        print(*lines,sep='\n',file=f)

if __name__=='__main__':
    with open('vectors.txt','w') as f: generate(f)
