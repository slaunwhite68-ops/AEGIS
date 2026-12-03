"""factor_toolkit.py — primality + special-purpose factoring. All verified by p*q==N."""
import random, math
from math import gcd, isqrt
_sp=[2,3,5,7,11,13,17,19,23,29,31,37]
def is_prime(n):
    if n<2: return False
    for p in _sp:
        if n%p==0: return n==p
    d=n-1;r=0
    while d%2==0: d//=2;r+=1
    for a in _sp:
        x=pow(a,d,n)
        if x==1 or x==n-1: continue
        for _ in range(r-1):
            x=x*x%n
            if x==n-1: break
        else: return False
    return True
def rprime(bits):
    while True:
        n=random.getrandbits(bits)|(1<<(bits-1))|1
        if is_prime(n): return n
def balanced_semiprime(bits):
    h=bits//2; p=rprime(h); q=rprime(bits-h)
    while q==p: q=rprime(bits-h)
    return p*q,p,q
def trial_division(N,bound=10**6):
    d=2
    while d<=bound and d*d<=N:
        if N%d==0: return d,N//d
        d+=1 if d==2 else 2
def fermat(N,cap=10**7):
    a=isqrt(N); a+=(a*a<N)
    for i in range(cap):
        b2=a*a-N; b=isqrt(b2)
        if b*b==b2: return a-b,a+b
        a+=1
def pollard_rho_brent(N,max_iter=None):
    if N%2==0: return 2,N//2
    while True:
        y=random.randrange(2,N-1); c=random.randrange(1,N-1); m=128; g=r=q=1; it=0
        while g==1:
            x=y
            for _ in range(r): y=(y*y+c)%N
            k=0
            while k<r and g==1:
                ys=y
                for _ in range(min(m,r-k)):
                    y=(y*y+c)%N; q=q*abs(x-y)%N; it+=1
                g=gcd(q,N); k+=m
                if max_iter and it>max_iter: return None
            r*=2
        if g==N:
            while True:
                ys=(ys*ys+c)%N; g=gcd(abs(x-ys),N)
                if g>1: break
        if g!=N: return g,N//g
def pollard_pm1(N,B=10**5):
    a=2
    for p in range(2,B+1):
        if is_prime(p):
            pk=p
            while pk<=B: a=pow(a,p,N); pk*=p
    g=gcd(a-1,N)
    if 1<g<N: return g,N//g
