import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""AUDIT of Phase-1 Exp 1 (which rested on ONE smooth event).
Proposition: (a) Dickman rho(u) predicts the smooth fraction of random integers of size x for bound B;
(b) QS polynomial values g(x)=(a0+x)^2-N are SMOOTHER than random integers of equal size, because each
factor-base prime p divides g with probability 2/p (two roots) instead of 1/p (and non-residue primes never).
Prediction under (b): P_smooth(QS) > P_smooth(random), quantified by the 'alpha' log-correction.
Falsified if QS values are not measurably smoother than random integers of identical size."""
import numpy as np
from rsalab.keygen import challenge
from rsalab.special import primes_upto
from rsalab.subexp import legendre
def dickman_rho(u, du=1e-4):
    if u<=1: return 1.0
    n=int(u/du)+2; rho=np.ones(n); c=np.zeros(n); k=int(round(1/du))
    for i in range(1,n):
        x=i*du
        if x>1: rho[i]=(c[i-1]-c[i-k])/x
        c[i]=c[i-1]+0.5*(rho[i-1]+rho[i])*du
    return float(rho[int(u/du)])
def smooth_mask(vals, primes):
    v=vals.copy()
    for p in primes:
        p=np.uint64(p)
        while True:
            m=(v%p==0)&(v>1)
            if not m.any(): break
            v[m]//=p
    return v==1
rows=[]
assert abs(dickman_rho(2)-0.30685)<2e-3 and abs(dickman_rho(3)-0.048608)<1e-3 and abs(dickman_rho(4)-0.0049109)<3e-4
for S in (40,48,56):
    Nb=2*(S-21); N=challenge(Nb); a0=math.isqrt(N)+1
    K=200000; rng=np.random.default_rng(secrets.randbits(64))
    xs=rng.integers(1,1<<20,size=K,dtype=np.int64)
    g=np.array([(a0+int(x))**2-N for x in xs],dtype=object)
    gq=np.array([int(v) for v in g],dtype=np.uint64)
    lo,hi=int(gq.min()),int(gq.max())
    rnd=rng.integers(lo,hi,size=K,dtype=np.uint64)
    for lb in (10,12,14):
        B=1<<lb; P=primes_upto(B)
        sq=smooth_mask(gq,P).sum(); sr=smooth_mask(rnd,P).sum()
        u=math.log(float(np.median(gq)))/math.log(B)
        alpha=sum((1/(p-1) - (2/(p-1) if (p==2 or legendre(N,p)==1) else 0.0) if p>2 else 0.0)*math.log(p) for p in P)
        ueff=(math.log(float(np.median(gq)))+alpha)/math.log(B)
        ci=lambda k:(max(0,k-1.96*math.sqrt(k)),k+1.96*math.sqrt(k))
        rows.append(dict(value_bits=S,N_bits=Nb,B=B,u=round(u,3),samples=K,smooth_qs=int(sq),smooth_random=int(sr),
            P_qs=sq/K,P_random=sr/K,P_qs_ci95=f"{ci(sq)[0]/K:.2e}-{ci(sq)[1]/K:.2e}",P_rand_ci95=f"{ci(sr)[0]/K:.2e}-{ci(sr)[1]/K:.2e}",
            rho_u=dickman_rho(u),alpha=round(alpha,3),rho_u_eff=dickman_rho(ueff),ratio_qs_over_random=(sq/sr if sr else float('nan'))))
        print(rows[-1],flush=True)
write_csv("smoothness_audit.csv",rows)
