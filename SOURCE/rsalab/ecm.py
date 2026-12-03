"""Lenstra ECM, Weierstrass affine coordinates, stage 1 only. Cost governed by the smallest factor."""
import random, time
from math import gcd
from .special import primes_upto
class _Found(Exception): pass
def _add(P,Q,a,N):
    if P is None: return Q
    if Q is None: return P
    x1,y1=P; x2,y2=Q
    if x1==x2 and (y1+y2)%N==0: return None
    if P==Q: num,den=(3*x1*x1+a)%N,(2*y1)%N
    else: num,den=(y2-y1)%N,(x2-x1)%N
    g=gcd(den,N)
    if g>1: raise _Found(g)
    l=num*pow(den,-1,N)%N; x3=(l*l-x1-x2)%N
    return (x3,(l*(x1-x3)-y1)%N)
def _mul(k,P,a,N):
    R=None
    while k:
        if k&1: R=_add(R,P,a,N)
        P=_add(P,P,a,N); k>>=1
    return R
def ecm(N,B1=2000,max_curves=1000,max_time=60.0,rng=None):
    rng=rng or random.SystemRandom(); t0=time.perf_counter(); pl=primes_upto(B1); c=0
    while c<max_curves and time.perf_counter()-t0<max_time:
        c+=1; P=(rng.randrange(N),rng.randrange(N)); a=rng.randrange(N)
        try:
            for p in pl:
                pk=p
                while pk*p<=B1: pk*=p
                P=_mul(pk,P,a,N)
                if P is None: break
        except _Found as f:
            g=f.args[0]
            if 1<g<N: return dict(factor=(g,N//g),status="ok",curves=c,B1=B1)
    return dict(factor=None,status="fail",curves=c,B1=B1)
