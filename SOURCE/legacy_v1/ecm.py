"""ecm.py — Lenstra ECM (gcd-on-failed-inverse). Cost scales with the SMALLEST factor."""
import random, time
from math import gcd
from factor_toolkit import is_prime
def ec_mul_factor(k,P,a,N):
    def add(P,Q):
        if P is None: return Q
        if Q is None: return P
        x1,y1=P; x2,y2=Q
        if x1==x2 and (y1+y2)%N==0: return None
        num=(3*x1*x1+a) if P==Q else (y2-y1); den=(2*y1) if P==Q else (x2-x1)
        g=gcd(den%N,N)
        if g>1: return ('F',g)
        l=num*pow(den,-1,N)%N; x3=(l*l-x1-x2)%N; return (x3,(l*(x1-x3)-y1)%N)
    R=None; Q=P
    while k>0:
        if k&1:
            R=add(R,Q)
            if isinstance(R,tuple) and len(R)==2 and R[0]=='F': return ('factor',R[1])
        Q=add(Q,Q)
        if isinstance(Q,tuple) and len(Q)==2 and Q[0]=='F': return ('factor',Q[1])
        k>>=1
    return ('ok',R)
def ecm(N,B1,max_curves=300,max_time=20):
    t0=time.perf_counter(); small=[p for p in range(2,B1) if is_prime(p)]; c=0
    while c<max_curves and time.perf_counter()-t0<max_time:
        c+=1; P=(random.randrange(1,N),random.randrange(1,N)); a=random.randrange(1,N)
        for p in small:
            pe=p
            while pe*p<=B1: pe*=p
            res=ec_mul_factor(pe,P,a,N)
            if res[0]=='factor':
                g=res[1]
                if 1<g<N: return g,N//g,c
                break
            P=res[1]
            if P is None: break
    return None
