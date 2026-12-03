"""Deterministic/probabilistic reductions showing which 'modular information' is EQUIVALENT to
factoring (classical results; demonstrations use secret key material by design)."""
import random
from math import gcd, isqrt
def factor_from_phi(N,phi):
    s=N-phi+1; disc=s*s-4*N
    if disc<0: return None
    r=isqrt(disc)
    if r*r!=disc: return None
    p,q=(s+r)//2,(s-r)//2
    return (p,q) if p*q==N else None
def factor_from_ed(N,e,d,rng=None,tries=64):
    """Any multiple k of lambda(N) (here ed-1) factors N with prob >= 1/2 per base (Miller 1976)."""
    rng=rng or random.SystemRandom(); k=e*d-1; t=0
    while k%2==0: k//=2; t+=1
    for _ in range(tries):
        g=rng.randrange(2,N-1); x=pow(g,k,N)
        for _ in range(t):
            y=x*x%N
            if y==1 and x not in (1,N-1):
                f=gcd(x-1,N); return (f,N//f)
            x=y
    return None
def factor_with_sqrt_oracle(N,oracle,rng=None,tries=64):
    """Rabin (1979): a square-root oracle factors N; each query succeeds w.p. 1/2."""
    rng=rng or random.SystemRandom()
    for i in range(1,tries+1):
        x=rng.randrange(2,N-1)
        if gcd(x,N)>1: f=gcd(x,N); return (f,N//f),i
        y=oracle(x*x%N)
        if y not in (x,N-x):
            f=gcd(x-y,N); return (f,N//f),i
    return None,tries
