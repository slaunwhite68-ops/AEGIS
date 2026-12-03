"""Special-purpose methods. On properly generated balanced keys only rho is expected to succeed
(at small sizes); trial division, Fermat and p-1 succeed only on structured inputs."""
import random
from math import gcd, isqrt
def primes_upto(n):
    s=bytearray([1])*(n+1); s[0:2]=b"\x00\x00"
    for i in range(2,isqrt(n)+1):
        if s[i]: s[i*i::i]=bytearray(len(range(i*i,n+1,i)))
    return [i for i in range(n+1) if s[i]]
def trial_division(N,bound=10**6):
    for d in primes_upto(min(bound,isqrt(N))):
        if N%d==0: return d,N//d
    return None
def fermat(N,max_iter=10**6):
    a=isqrt(N); a+=(a*a<N)
    for _ in range(max_iter):
        b2=a*a-N; b=isqrt(b2)
        if b*b==b2 and a-b>1: return a-b,a+b
        a+=1
    return None
def pollard_rho_brent(N,max_iter=None,rng=None):
    rng=rng or random.SystemRandom()
    if N%2==0: return 2,N//2
    it=0
    while True:
        y=rng.randrange(1,N); c=rng.randrange(1,N); m=128; g=r=q=1; x=ys=y
        while g==1:
            x=y
            for _ in range(r): y=(y*y+c)%N
            k=0
            while k<r and g==1:
                ys=y
                for _ in range(min(m,r-k)):
                    y=(y*y+c)%N; q=q*abs(x-y)%N; it+=1
                g=gcd(q,N); k+=m
            r*=2
            if max_iter and it>max_iter: return None
        if g==N:
            g=1
            while g==1:
                ys=(ys*ys+c)%N; g=gcd(abs(x-ys),N)
        if 1<g<N: return g,N//g
def pollard_pm1(N,B1=10**5,a=2):
    for p in primes_upto(B1):
        pk=p
        while pk*p<=B1: pk*=p
        a=pow(a,pk,N)
    g=gcd(a-1,N)
    return (g,N//g) if 1<g<N else None
