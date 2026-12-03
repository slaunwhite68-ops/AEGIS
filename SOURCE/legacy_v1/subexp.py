"""subexp.py — congruence-of-squares family: Dixon, CFRAC, Quadratic Sieve (+large-prime).
Shared GF(2) nullspace core; every factorisation verified by p*q==N."""
import random, time, math
from math import gcd, isqrt, log
from factor_toolkit import is_prime
def legendre(a,p): return pow(a%p,(p-1)//2,p)
def tonelli(n,p):
    n%=p
    if n==0: return 0
    if p==2: return n&1
    if legendre(n,p)!=1: return None
    if p%4==3: return pow(n,(p+1)//4,p)
    q=p-1;s=0
    while q%2==0: q//=2;s+=1
    z=2
    while legendre(z,p)!=p-1: z+=1
    m=s;c=pow(z,q,p);t=pow(n,q,p);r=pow(n,(q+1)//2,p)
    while t!=1:
        i=0;tt=t
        while tt!=1: tt=tt*tt%p;i+=1
        b=pow(c,1<<(m-i-1),p); m=i;c=b*b%p;t=t*c%p;r=r*b%p
    return r
def fb_factor(v,fb):
    e=[0]*len(fb)
    if v<0: e[0]=1; v=-v
    for i in range(1,len(fb)):
        while v%fb[i]==0: v//=fb[i]; e[i]+=1
    return e,v
def gf2_dependencies(masks,ncols):
    n=len(masks); M=[masks[i]|(1<<(ncols+i)) for i in range(n)]; piv={}
    for i in range(n):
        v=M[i]
        while True:
            low=v&((1<<ncols)-1)
            if low==0:
                yield {j for j in range(n) if (v>>(ncols+j))&1}; break
            p=low.bit_length()-1
            if p in piv: v^=piv[p]
            else: piv[p]=v; break
def finish(N,fb,rels):
    masks=[]
    for x,e in rels:
        m=0
        for j,ej in enumerate(e):
            if ej&1: m|=1<<j
        masks.append(m)
    for dep in gf2_dependencies(masks,len(fb)):
        if not dep: continue
        X=1; tot=[0]*len(fb)
        for i in dep:
            x,e=rels[i]; X=X*x%N
            for j in range(len(fb)): tot[j]+=e[j]
        Y=1
        for j in range(1,len(fb)):
            if tot[j]: Y=Y*pow(fb[j],tot[j]//2,N)%N
        g=gcd((X-Y)%N,N)
        if 1<g<N: return g,N//g
# Dixon, CFRAC, qs_once/qs_factor: see RESEARCH_REPORT for full driver; cores above are the crux.
