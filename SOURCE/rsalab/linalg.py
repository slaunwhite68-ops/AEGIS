"""GF(2) dependency finding (bitset Gaussian elimination) and congruence-of-squares finish."""
from math import gcd
def gf2_dependencies(masks, ncols):
    n=len(masks); piv={}
    for i in range(n):
        v=masks[i]|(1<<(ncols+i))
        while True:
            low=v&((1<<ncols)-1)
            if low==0:
                yield [j for j in range(n) if (v>>(ncols+j))&1]; break
            p=low.bit_length()-1
            if p in piv: v^=piv[p]
            else: piv[p]=v; break
def finish(N, fb, rels, stats=None):
    """rels: list of (x, exps) with x^2 == prod fb^exps (mod N). fb[0] = -1."""
    masks=[]
    for x,e in rels:
        m=0
        for j,ej in enumerate(e):
            if ej&1: m|=1<<j
        masks.append(m)
    tried=0
    for dep in gf2_dependencies(masks,len(fb)):
        tried+=1
        X=1; tot=[0]*len(fb)
        for i in dep:
            x,e=rels[i]; X=X*x%N
            for j in range(len(fb)): tot[j]+=e[j]
        Y=1
        for j in range(1,len(fb)):
            if tot[j]: Y=Y*pow(fb[j],tot[j]//2,N)%N
        g=gcd((X-Y)%N,N)
        if 1<g<N:
            if stats is not None: stats["dependencies_tried"]=tried
            return g,N//g
    if stats is not None: stats["dependencies_tried"]=tried
    return None
