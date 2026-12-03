"""Baillie-PSW (strong base-2 Miller-Rabin + strong Lucas, Selfridge method A) and an
independent Miller-Rabin with CSPRNG bases. No BPSW counterexample is known."""
import secrets
from math import isqrt
SMALL_PRIMES=[2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97]
def _sprp(n,a):
    d=n-1; s=0
    while d%2==0: d//=2; s+=1
    x=pow(a,d,n)
    if x==1 or x==n-1: return True
    for _ in range(s-1):
        x=x*x%n
        if x==n-1: return True
    return False
def jacobi(a,n):
    if n<=0 or n%2==0: raise ValueError("n must be odd positive")
    a%=n; r=1
    while a:
        while a%2==0:
            a//=2
            if n%8 in (3,5): r=-r
        a,n=n,a
        if a%4==3 and n%4==3: r=-r
        a%=n
    return r if n==1 else 0
def _strong_lucas(n):
    D=5
    while True:
        j=jacobi(D,n)
        if j==-1: break
        if j==0 and abs(D)<n: return False
        D=-D-2 if D>0 else -D+2
    P=1; Q=(1-D)//4
    d=n+1; s=0
    while d%2==0: d//=2; s+=1
    U,V,Qk=1,P,Q%n
    for b in bin(d)[3:]:
        U=U*V%n; V=(V*V-2*Qk)%n; Qk=Qk*Qk%n
        if b=='1':
            U,V=P*U+V, D*U+P*V
            if U&1: U+=n
            if V&1: V+=n
            U=(U//2)%n; V=(V//2)%n; Qk=Qk*Q%n
    if U==0 or V==0: return True
    for _ in range(s-1):
        V=(V*V-2*Qk)%n
        if V==0: return True
        Qk=Qk*Qk%n
    return False
def is_probable_prime(n):
    """Baillie-PSW."""
    if n<2: return False
    for p in SMALL_PRIMES:
        if n%p==0: return n==p
    if isqrt(n)**2==n: return False
    return _sprp(n,2) and _strong_lucas(n)
def miller_rabin_random(n, rounds=40):
    """Independent check: MR with 40 CSPRNG-chosen bases (error <= 4^-40)."""
    if n<2: return False
    for p in SMALL_PRIMES:
        if n%p==0: return n==p
    for _ in range(rounds):
        if not _sprp(n, 2+secrets.randbelow(n-3)): return False
    return True
