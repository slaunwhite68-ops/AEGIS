"""DEMONSTRATION ONLY - deliberately weak key constructions and the attacks that break them.
Nothing here is evidence about properly generated RSA keys."""
import secrets, random
from math import gcd, isqrt, prod
from .primality import is_probable_prime
from .keygen import random_prime
from .special import fermat, pollard_pm1, primes_upto
def weak_close_primes(h,gap_bits=20):
    p=random_prime(h); q=p+(1<<gap_bits)|1
    while not is_probable_prime(q): q+=2
    return p*q,p,q
def weak_smooth_pm1(h,B=2000):
    pl=primes_upto(B)
    while True:
        m=2
        while m.bit_length()<h: m*=secrets.choice(pl)
        if is_probable_prime(m+1):
            q=random_prime(h); return (m+1)*q,m+1,q
def weak_shared_prime_batch(h,count=50):
    keys=[random_prime(h)*random_prime(h) for _ in range(count)]
    s=random_prime(h); i,j=secrets.randbelow(count),secrets.randbelow(count)
    while j==i: j=secrets.randbelow(count)
    keys[i]=s*random_prime(h); keys[j]=s*random_prime(h)
    return keys,(i,j)
def batch_gcd(ns):
    T=[ns]
    while len(T[-1])>1:
        X=T[-1]; T.append([prod(X[i:i+2]) for i in range(0,len(X),2)])
    R=[T[-1][0]]
    for lvl in range(len(T)-2,-1,-1):
        R=[R[i>>1]%(T[lvl][i]**2) for i in range(len(T[lvl]))]
    return [gcd(r//n,n) for r,n in zip(R,ns)]
def weak_small_d(h):
    while True:
        p=random_prime(h); q=random_prime(h)
        if p==q: continue
        N=p*q; phi=(p-1)*(q-1); dmax=isqrt(isqrt(N))//3
        d=secrets.randbelow(dmax//2)+dmax//4 | 1
        if gcd(d,phi)==1: return N,pow(d,-1,phi),d,p,q
def wiener(e,N):
    a,b=e,N; cf=[]
    while b: cf.append(a//b); a,b=b,a%b
    h0,h1,k0,k1=1,cf[0],0,1
    convs=[(h1,k1)]
    for x in cf[1:]:
        h0,h1=h1,x*h1+h0; k0,k1=k1,x*k1+k0; convs.append((h1,k1))
    for k,d in convs:
        if k==0 or (e*d-1)%k: continue
        phi=(e*d-1)//k; s=N-phi+1; disc=s*s-4*N
        if disc<0: continue
        r=isqrt(disc)
        if r*r==disc and ((s+r)//2)*((s-r)//2)==N: return (s+r)//2,(s-r)//2,d
    return None
