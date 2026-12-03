"""Exact integral LLL (Cohen, Alg. 2.6.7), floating LLL + Babai (numpy) for large-dimension
heuristics, and complete Coppersmith/Howgrave-Graham factoring with known high bits."""
import math
from math import gcd
import numpy as np
def lll_int(Bas,dn=99,dd=100):
    b=[list(map(int,r)) for r in Bas]; n=len(b)
    dot=lambda u,v: sum(x*y for x,y in zip(u,v))
    d=[0]*(n+1); d[0]=1; lam=[[0]*n for _ in range(n)]
    d[1]=dot(b[0],b[0])
    if d[1]==0: raise ValueError("zero vector")
    k=1; kmax=0
    def red(k,l):
        if 2*abs(lam[k][l])>d[l+1]:
            q=(2*lam[k][l]+d[l+1])//(2*d[l+1])
            b[k]=[x-q*y for x,y in zip(b[k],b[l])]
            lam[k][l]-=q*d[l+1]
            for i in range(l): lam[k][i]-=q*lam[l][i]
    def swap(k):
        b[k],b[k-1]=b[k-1],b[k]
        for j in range(k-1): lam[k][j],lam[k-1][j]=lam[k-1][j],lam[k][j]
        lm=lam[k][k-1]; Bv=(d[k-1]*d[k+1]+lm*lm)//d[k]
        for i in range(k+1,kmax+1):
            t=lam[i][k]
            lam[i][k]=(d[k+1]*lam[i][k-1]-lm*t)//d[k]
            lam[i][k-1]=(Bv*t+lm*lam[i][k])//d[k+1]
        d[k]=Bv
    while k<n:
        if k>kmax:
            kmax=k
            for j in range(k+1):
                u=dot(b[k],b[j])
                for i in range(j): u=(d[i+1]*u-lam[k][i]*lam[j][i])//d[i]
                if j<k: lam[k][j]=u
                else:
                    if u==0: raise ValueError("dependent rows")
                    d[k+1]=u
        red(k,k-1)
        if dd*d[k+1]*d[k-1] < dn*d[k]*d[k]-dd*lam[k][k-1]**2:
            swap(k); k=max(1,k-1)
        else:
            for l in range(k-2,-1,-1): red(k,l)
            k+=1
    return b
def _gso(B):
    n=B.shape[0]; Bs=np.zeros_like(B); mu=np.zeros((n,n))
    for i in range(n):
        v=B[i].copy()
        for j in range(i):
            mu[i,j]=(B[i]@Bs[j])/(Bs[j]@Bs[j]); v-=mu[i,j]*Bs[j]
        Bs[i]=v
    return Bs,mu
def lll_float(B,delta=0.99,max_iter=2000000):
    """Floating-point LLL with incremental Gram-Schmidt updates (Cohen Alg. 2.6.3 swap formulas).
    Heuristic tool: outputs are used only to propose candidates that are then verified exactly."""
    B=np.array(B,dtype=np.float64); n=B.shape[0]
    _,mu=_gso(B); Bs0,_=_gso(B); Bn=np.array([Bs0[i]@Bs0[i] for i in range(n)])
    k=1; it=0
    while k<n and it<max_iter:
        it+=1
        for j in range(k-1,-1,-1):
            q=round(mu[k,j])
            if q:
                B[k]-=q*B[j]; mu[k,:j]-=q*mu[j,:j]; mu[k,j]-=q
        if Bn[k] >= (delta-mu[k,k-1]**2)*Bn[k-1]:
            k+=1
        else:
            m=mu[k,k-1]; Bnew=Bn[k]+m*m*Bn[k-1]
            mu[k,k-1]=m*Bn[k-1]/Bnew; Bn[k]=Bn[k-1]*Bn[k]/Bnew; Bn[k-1]=Bnew
            B[[k-1,k]]=B[[k,k-1]]
            if k>1: mu[[k-1,k],:k-1]=mu[[k,k-1],:k-1]
            if k+1<n:
                t=mu[k+1:,k].copy()
                mu[k+1:,k]=mu[k+1:,k-1]-m*t
                mu[k+1:,k-1]=t+mu[k,k-1]*mu[k+1:,k]
            k=max(k-1,1)
    Bs,_=_gso(B)
    return B,Bs
def babai(B,Bs,t):
    b=np.array(t,dtype=np.float64).copy()
    for i in range(B.shape[0]-1,-1,-1):
        c=round((b@Bs[i])/(Bs[i]@Bs[i]))
        if c: b-=c*B[i]
    return np.array(t,dtype=np.float64)-b
def _pmul(a,b):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b): r[i+j]+=x*y
    return r
def _ppow(a,e):
    r=[1]
    for _ in range(e): r=_pmul(r,a)
    return r
def _peval(Q,x): return sum(c*x**k for k,c in enumerate(Q))
def integer_roots(Q,lo,hi):
    """Integer roots of integer polynomial Q in [lo,hi): numpy estimates + exact verification
    + exact integer bisection on each sign change of a sampled grid around estimates."""
    Q=list(Q)
    while len(Q)>1 and Q[-1]==0: Q.pop()
    if len(Q)<=1: return []
    g=0
    for c in Q: g=gcd(g,abs(c))
    Q=[c//g for c in Q]
    out=set()
    try:
        sc=max(abs(c) for c in Q)
        est=np.roots([c/sc for c in Q[::-1]])
    except Exception:
        est=[]
    for r in est:
        if abs(r.imag)<=1e-3*max(1,abs(r.real)):
            rr=int(round(r.real))
            for c in range(rr-3,rr+4):
                if lo<=c<hi and _peval(Q,c)==0: out.add(c)
            # exact bisection near estimate
            a,b=max(lo,rr-(1<<12)),min(hi-1,rr+(1<<12))
            if a<b:
                fa,fb=_peval(Q,a),_peval(Q,b)
                if fa==0: out.add(a)
                if fb==0: out.add(b)
                if fa*fb<0:
                    while b-a>1:
                        m=(a+b)//2; fm=_peval(Q,m)
                        if fm==0: out.add(m); break
                        if (fm<0)==(fa<0): a,fa=m,fm
                        else: b=m
    return sorted(out)
def coppersmith_known_high(N,a,X,m=4,t=4):
    """Given a = p with its low bits cleared (p = a + x0, 0 <= x0 < X), find p | N.
    Howgrave-Graham lattice: N^(m-i) f^i (i<=m), x^j f^m (1<=j<=t), f(x)=x+a."""
    f=[a,1]; D=m+t
    polys=[_pmul([N**(m-i)],_ppow(f,i)) for i in range(m+1)]+[_pmul([0]*j+[1],_ppow(f,m)) for j in range(1,t+1)]
    rows=[[(p[k] if k<len(p) else 0)*X**k for k in range(D+1)] for p in polys]
    red=lll_int(rows)
    for v in sorted(red,key=lambda v:sum(x*x for x in v)):
        Q=[v[k]//X**k for k in range(D+1)]
        for x0 in integer_roots(Q,0,X):
            g=gcd(a+x0,N)
            if 1<g<N: return dict(factor=(g,N//g),x0=x0,status="ok",dim=D+1)
    return dict(factor=None,status="fail",dim=D+1)
