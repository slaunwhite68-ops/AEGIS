"""Congruence-of-squares methods: Dixon, CFRAC, Quadratic Sieve (block sieving with optional
single / double large-prime variations; cycles found with union-find on the large-prime graph).
All functions receive only N and public parameters."""
import time, random
from math import gcd, isqrt, log, exp, sqrt
import numpy as np
from .primality import is_probable_prime
from .linalg import finish
from .special import primes_upto, pollard_rho_brent
def legendre(a,p): return pow(a%p,(p-1)//2,p)
def tonelli(n,p):
    n%=p
    if n==0: return 0
    if p==2: return n&1
    if p%4==3: return pow(n,(p+1)//4,p)
    q=p-1; s=0
    while q%2==0: q//=2; s+=1
    z=2
    while legendre(z,p)!=p-1: z+=1
    m=s; c=pow(z,q,p); t=pow(n,q,p); r=pow(n,(q+1)//2,p)
    while t!=1:
        i=0; tt=t
        while tt!=1: tt=tt*tt%p; i+=1
        b=pow(c,1<<(m-i-1),p); m=i; c=b*b%p; t=t*c%p; r=r*b%p
    return r
def fb_factor(v,fb):
    e=[0]*len(fb)
    if v<0: e[0]=1; v=-v
    for i in range(1,len(fb)):
        p=fb[i]
        while v%p==0: v//=p; e[i]+=1
    return e,v
def default_B(N,k=2.0):
    L=log(N); return max(200,int(k*exp(0.5*sqrt(L*log(L)))))   # Phase-2: floor 200 (tiny N had <15 FB primes)
def _small_divisor(N,B):
    for p in primes_upto(B):
        if N%p==0 and p<N: return p
    return None

def dixon(N,B=None,extra=8,max_time=60.0,rng=None):
    rng=rng or random.SystemRandom(); t0=time.perf_counter()
    B=B or default_B(N,2.0)
    d=_small_divisor(N,B)
    if d: return dict(factor=(d,N//d),status="small_factor",B=B)
    fb=[-1]+primes_upto(B); rels=[]; trials=0; s=isqrt(N)+1
    while len(rels)<len(fb)+extra and time.perf_counter()-t0<max_time:
        x=rng.randrange(s,N); trials+=1
        e,r=fb_factor(x*x%N,fb)
        if r==1: rels.append((x,e))
    st={}
    fac=finish(N,fb,rels,st) if len(rels)>len(fb) else None
    return dict(factor=fac,status="ok" if fac else "fail",B=B,fb_size=len(fb),relations=len(rels),trials=trials,**st)

def cfrac(N,B=None,extra=8,max_time=60.0):
    t0=time.perf_counter(); B=B or default_B(N,2.0)
    d=_small_divisor(N,B)
    if d: return dict(factor=(d,N//d),status="small_factor",B=B)
    if isqrt(N)**2==N: return dict(factor=(isqrt(N),isqrt(N)),status="square")
    fb=[-1,2]+[p for p in primes_upto(B)[1:] if legendre(N,p)==1]
    g0=isqrt(N); m,dd,a=0,1,g0; A0,A1=1,g0%N; sign=-1; rels=[]; steps=0
    while len(rels)<len(fb)+extra and time.perf_counter()-t0<max_time:
        m=dd*a-m; dd=(N-m*m)//dd; a=(g0+m)//dd
        e,r=fb_factor(sign*dd,fb); sign=-sign
        if r==1: rels.append((A1,e))
        A0,A1=A1,(a*A1+A0)%N; steps+=1
    st={}
    fac=finish(N,fb,rels,st) if len(rels)>len(fb) else None
    return dict(factor=fac,status="ok" if fac else "fail",B=B,fb_size=len(fb),relations=len(rels),steps=steps,**st)

def qs(N,B=None,block=None,lp="none",lp_mult=40,extra=10,max_time=300.0,max_blocks=10**7):
    """lp in {'none','single','double'}. Returns stats incl. blocks sieved, candidates, fulls, partials, cycles."""
    t0=time.perf_counter()
    B=B or default_B(N,2.0)
    d=_small_divisor(N,B)
    if d: return dict(factor=(d,N//d),status="small_factor",B=B)
    if isqrt(N)**2==N: return dict(factor=(isqrt(N),isqrt(N)),status="square")
    block=block or max(1<<14, 8*B)
    fb=[-1]; pr=[]
    a0=isqrt(N)+1
    for p in primes_upto(B):
        if p==2: fb.append(2); pr.append((2,log(2),((N-a0)%2,))); continue
        if legendre(N,p)==1:
            t=tonelli(N%p,p); fb.append(p); pr.append((p,log(p),tuple(sorted({(t-a0)%p,(-t-a0)%p}))))
    LP1=lp_mult*B
    T={"none":log(B),"single":log(LP1)+1.0,"double":2*log(LP1)+1.0}[lp]
    need=len(fb)+min(extra,max(2,len(fb)//4)); last_try=0   # Phase-2 fix: small FB never reached FB+10
    full=[]; parent={}; adj={}; store=[]
    S=dict(fulls=0,partials=0,pp_partials=0,cycles=0,candidates=0,blocks=0)
    def find(v):
        root=v
        while parent.get(root,root)!=root: root=parent[root]
        while parent.get(v,v)!=root:
            nxt=parent[v]; parent[v]=root; v=nxt
        return root
    def path(a,b):
        prev={a:None}; dq=[a]
        while dq:
            u=dq.pop()
            if u==b: break
            for w,rid in adj.get(u,()):
                if w not in prev: prev[w]=(u,rid); dq.append(w)
        ids=[]; u=b
        while prev[u] is not None:
            u0,rid=prev[u]; ids.append(rid); u=u0
        return ids
    def add_partial(x,e,a,b):
        for v in (a,b):
            if v!=1 and gcd(v,N)>1: raise RuntimeError(("FACTOR",gcd(v,N)))
        if a==b:
            full.append((x*pow(a,-1,N)%N,e)); S["cycles"]+=1; return
        rid=len(store); store.append((x,e,a,b))
        ra,rb=find(a),find(b)
        if ra!=rb:
            parent[ra]=rb; adj.setdefault(a,[]).append((b,rid)); adj.setdefault(b,[]).append((a,rid))
        else:
            ids=path(a,b)+[rid]; X=1; E=[0]*len(fb); cnt={}
            for k in ids:
                xk,ek,ak,bk=store[k]; X=X*xk%N
                for t in range(len(fb)): E[t]+=ek[t]
                for v in (ak,bk):
                    if v!=1: cnt[v]=cnt.get(v,0)+1
            L=1
            for v,c in cnt.items():
                assert c%2==0
                L=L*pow(v,c//2,N)%N
            full.append((X*pow(L,-1,N)%N,E)); S["cycles"]+=1
    fac=None; i=0; st={}
    try:
        while fac is None and time.perf_counter()-t0<max_time and S["blocks"]<max_blocks:
            for start in (i*block, -(i+1)*block):
                sv=np.zeros(block,dtype=np.float32)
                for p,lg,rts in pr:
                    for r in rts: sv[(r-start)%p::p]+=lg
                xs=np.arange(start,start+block,dtype=np.float64)
                c0=float(a0*a0-N); target=np.log(np.abs(xs*xs+2.0*a0*xs+c0)+1.0)   # Phase-2: exact log|g(x)| (was log(2*a0*|x|))
                for j in np.nonzero(sv>=target-T)[0]:
                    x=start+int(j); A=a0+x
                    if A<=0: continue   # Phase-2 fix: A and -A give identical relations -> only trivial dependencies (small N)
                    g=A*A-N; S["candidates"]+=1
                    e=[0]*len(fb); v=g
                    if v<0: e[0]=1; v=-v
                    for k,(p,lg,rts) in enumerate(pr):
                        if x%p in rts:
                            while v%p==0: v//=p; e[k+1]+=1
                    if v==1: full.append((A%N,e)); S["fulls"]+=1
                    elif lp=="none": continue
                    elif v<LP1 and is_probable_prime(v): S["partials"]+=1; add_partial(A%N,e,1,v)
                    elif lp=="double" and v<LP1*LP1 and not is_probable_prime(v):
                        f=pollard_rho_brent(v,max_iter=20000)
                        if f:
                            a,b=f
                            if a<LP1 and b<LP1 and is_probable_prime(a) and is_probable_prime(b):
                                S["pp_partials"]+=1; add_partial(A%N,e,a,b)
                S["blocks"]+=1
                if len(full)>=need and len(full)>last_try:
                    last_try=len(full)
                    fac=finish(N,fb,full,st)
                    if fac: break
                    need=len(full)+max(2,len(fb)//10)
            i+=1
    except RuntimeError as ex:
        g=ex.args[0][1]; fac=(g,N//g)
    return dict(factor=fac,status="ok" if fac else "fail",B=B,fb_size=len(fb),block=block,lp=lp,LP1=LP1 if lp!="none" else None,
                relations_used=len(full),sieve_length=S["blocks"]*block,**S,**st)
