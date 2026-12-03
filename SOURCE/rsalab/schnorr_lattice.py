"""Schnorr's lattice approach to relation finding ('fac-relations': u, v, |u - vN| all p_n-smooth),
2021 permutation-diagonal variant: basis rows (f(i) e_i | round(C ln p_i)), target (0..0 | round(C ln N)),
C = N^c. Reduced with floating LLL, closest vector by Babai. A fac-relation u == u - vN (mod N)
is a congruence between two smooth numbers; enough of them factor N via GF(2) linear algebra."""
import math, time, random
import numpy as np
from math import gcd, log
from .lattice import lll_float, babai
from .special import primes_upto
from .linalg import finish
def first_primes(n):
    lim=max(30,int(n*(log(n)+log(log(n)+1))+10))
    while True:
        ps=primes_upto(lim)
        if len(ps)>=n: return ps[:n]
        lim*=2
def _smooth_exps(v,primes):
    e=[0]*(len(primes)+1)
    if v<0: e[0]=1; v=-v
    for i,p in enumerate(primes):
        while v%p==0: v//=p; e[i+1]+=1
    return e,v
def schnorr_relations(N,n=30,c=1.0,trials=20,extra_babai=0,rng=None,max_time=120.0):
    rng=rng or random.SystemRandom(); t0=time.perf_counter()
    P=first_primes(n); C=float(N)**c
    rels={}; stats=dict(cvp=0,candidates=0,fac_relations=0,lll_time=0.0)
    for _ in range(trials):
        if time.perf_counter()-t0>max_time: break
        f=list(range(1,n+1)); rng.shuffle(f)
        B=np.zeros((n,n+1))
        for i in range(n): B[i,i]=f[i]; B[i,n]=round(C*log(P[i]))
        t=np.zeros(n+1); t[n]=round(C*log(N))
        tl=time.perf_counter(); R,Rs=lll_float(B); stats["lll_time"]+=time.perf_counter()-tl
        targets=[t]
        for _ in range(extra_babai):
            tt=t.copy(); tt[:n]=np.array([rng.choice((-1,0,1))*f[i]*0.5 for i in range(n)]); targets.append(tt)
        for tt in targets:
            stats["cvp"]+=1
            v=babai(R,Rs,tt)
            e=[int(round(v[i]/f[i])) for i in range(n)]
            u=1; w=1
            for i,ei in enumerate(e):
                if ei>0: u*=P[i]**ei
                elif ei<0: w*=P[i]**(-ei)
            if gcd(u*w,N)!=1: continue
            z=u-w*N; stats["candidates"]+=1
            if z==0: continue
            ez,rem=_smooth_exps(z,P)
            if rem==1:
                eu,_=_smooth_exps(u,P)
                tot=[a+b for a,b in zip(eu,ez)]
                rels[u]=(u%N,tot)
    stats["fac_relations"]=len(rels); stats["needed"]=n+2
    fb=[-1]+P
    fac=finish(N,fb,list(rels.values())) if len(rels)>n+1 else None
    stats["time"]=time.perf_counter()-t0
    return dict(factor=fac,status="ok" if fac else "fail",n=n,c=c,**stats)

# ---------------- exact pipeline (Phase-2 fix: float64 cannot hold C*ln p for C~N>2^53) ----------------
from decimal import Decimal, getcontext
from fractions import Fraction
from .lattice import lll_int
def _ln_dec(x, prec):
    getcontext().prec=prec; return Decimal(x).ln()
def _gso_exact(B):
    n=len(B); Bs=[]; nr=[]
    for i in range(n):
        v=[Fraction(x) for x in B[i]]
        for j in range(i):
            mu=sum(Fraction(a)*b for a,b in zip(B[i],Bs[j]))/nr[j]
            v=[a-mu*b for a,b in zip(v,Bs[j])]
        Bs.append(v); nr.append(sum(x*x for x in v))
    return Bs,nr
def _babai_exact(B,Bs,nr,t):
    b=[Fraction(x) for x in t]; n=len(B)
    for i in range(n-1,-1,-1):
        c=sum(x*y for x,y in zip(b,Bs[i]))/nr[i]
        c=(2*c.numerator+c.denominator)//(2*c.denominator)
        if c: b=[x-c*y for x,y in zip(b,B[i])]
    return [Fraction(x)-y for x,y in zip(t,b)]
def schnorr_relations_exact(N,n=24,c=1.0,trials=6,extra_babai=12,rng=None,max_time=600.0):
    rng=rng or random.SystemRandom(); t0=time.perf_counter()
    P=first_primes(n); bits=N.bit_length(); prec=int((c*bits+40)/3.3)+10
    C=int(Decimal(N)**Decimal(c)) if c!=1.0 else N
    lnP=[int((Decimal(C)*_ln_dec(p,prec)).to_integral_value()) for p in P]
    lnN=int((Decimal(C)*_ln_dec(N,prec)).to_integral_value())
    rels={}; st=dict(cvp=0,candidates=0,lll_time=0.0,log2_z=[])
    for _ in range(trials):
        if time.perf_counter()-t0>max_time: break
        f=list(range(1,n+1)); rng.shuffle(f)
        B=[[ (f[i] if j==i else 0) for j in range(n)]+[lnP[i]] for i in range(n)]
        tl=time.perf_counter(); Rr=lll_int(B); st["lll_time"]+=time.perf_counter()-tl
        Bs,nr=_gso_exact(Rr)
        for k in range(extra_babai+1):
            tt=[0]*n+[lnN]
            if k: tt=[rng.choice((-1,0,1))*(f[i]//2) for i in range(n)]+[lnN]
            st["cvp"]+=1
            v=_babai_exact(Rr,Bs,nr,tt)
            e=[int(round(v[i]/f[i])) for i in range(n)]
            u=1; w=1
            for i,ei in enumerate(e):
                if ei>0: u*=P[i]**ei
                elif ei<0: w*=P[i]**(-ei)
            if gcd(u*w,N)!=1: continue
            z=u-w*N
            if z==0: continue
            st["candidates"]+=1; st["log2_z"].append(math.log2(abs(z)))
            ez,rem=_smooth_exps(z,P)
            if rem==1:
                eu,_=_smooth_exps(u,P); rels[u]=(u%N,[a+b for a,b in zip(eu,ez)])
    fb=[-1]+P
    fac=finish(N,fb,list(rels.values())) if len(rels)>n+1 else None
    lz=st.pop("log2_z")
    return dict(factor=fac,status="ok" if fac else "fail",n=n,c=c,fac_relations=len(rels),needed=n+2,
                median_log2_z=(sorted(lz)[len(lz)//2] if lz else None),time=time.perf_counter()-t0,**st)
