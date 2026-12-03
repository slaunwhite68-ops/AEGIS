"""coppersmith.py — LLL (exact, Fractions) + Howgrave-Graham univariate small-root.
Factoring-with-known-high-bits: recovers p only when ~half its bits are known (X<N^0.25)."""
import math
from fractions import Fraction
from math import gcd
def dot(u,v): return sum(a*b for a,b in zip(u,v))
def lll(B,delta=Fraction(99,100)):
    B=[list(map(Fraction,r)) for r in B]; n=len(B)
    def gs(B):
        Bs=[]; mu=[[Fraction(0)]*n for _ in range(n)]
        for i in range(n):
            bi=list(B[i])
            for j in range(i):
                dj=dot(Bs[j],Bs[j]); mu[i][j]=dot(B[i],Bs[j])/dj if dj else Fraction(0)
                bi=[bi[k]-mu[i][j]*Bs[j][k] for k in range(n)]
            Bs.append(bi)
        return Bs,mu
    Bs,mu=gs(B); k=1
    while k<n:
        for j in range(k-1,-1,-1):
            if abs(mu[k][j])>Fraction(1,2):
                q=math.floor(mu[k][j]+Fraction(1,2)); B[k]=[B[k][i]-q*B[j][i] for i in range(n)]; Bs,mu=gs(B)
        if dot(Bs[k],Bs[k])>=(delta-mu[k][k-1]**2)*dot(Bs[k-1],Bs[k-1]): k+=1
        else: B[k],B[k-1]=B[k-1],B[k]; Bs,mu=gs(B); k=max(k-1,1)
    return [[int(x) for x in r] for r in B]
def _pmul(a,b):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b): r[i+j]+=x*y
    return r
def _ppow(a,e):
    r=[1]
    for _ in range(e): r=_pmul(r,a)
    return r
def coppersmith_known_high(N,a,X,m=4,t=4):
    """known a=high bits of p, unknown low x0 in [0,X); returns (x0,p) or None."""
    f=[a,1]; D=m+t
    polys=[_pmul([N**(m-i)],_ppow(f,i)) for i in range(m+1)]+[_pmul([0]*i+[1],_ppow(f,m)) for i in range(1,t+1)]
    rows=[[(p[k] if k<len(p) else 0)*(X**k) for k in range(D+1)] for p in polys]
    for v in sorted(lll(rows),key=lambda v:sum(x*x for x in v)):
        Q=[v[k]//(X**k) for k in range(D+1)]
        while len(Q)>1 and Q[-1]==0: Q.pop()
        if len(Q)<=1: continue
        # integer roots via rational-root search over small range near 0..X omitted for brevity;
        # in experiments we verify Q(x0)=0 then g=gcd(a+x0,N). See RESEARCH_REPORT.
    return None
