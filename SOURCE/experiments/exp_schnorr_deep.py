"""SUPERSEDED (Phase 2): used float64 LLL/Babai, which cannot represent C*ln p for C~N>2^53;
results at >=56 bits would be numerical artefacts. Never run for the record. Replaced by exp_schnorr.py (exact pipeline)."""
import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""Deep test of the strongest candidate (lattice relation generation, no leaked bits).
Mechanism (Schnorr 2021): a close vector e gives u=prod p^e+, v=prod p^e-, with u/v ~ N, so z=u-vN is
'small' and might be smooth. Question: is z small ENOUGH? Prediction from smoothness theory: the yield
per CVP equals E[rho(log|z|/log p_n)] (times the probability that u is smooth, which is 1 by construction).
If observed yield ~ rho-prediction, the lattice gives no smoothness advantage beyond producing numbers of
that size; the method's fate is then fixed by how log|z| grows with N. Falsified if observed yield
greatly exceeds the rho prediction (i.e. lattice outputs are structurally smoother than their size)."""
import numpy as np
from math import gcd, log, log2
from rsalab.keygen import challenge
from rsalab.lattice import lll_float, babai
from rsalab.schnorr_lattice import first_primes, _smooth_exps
def dickman_rho(u, du=1e-4):
    if u<=1: return 1.0
    n=int(u/du)+2; rho=np.ones(n); c=np.zeros(n); k=int(round(1/du))
    for i in range(1,n):
        x=i*du
        if x>1: rho[i]=(c[i-1]-c[i-k])/x
        c[i]=c[i-1]+0.5*(rho[i-1]+rho[i])*du
    return float(rho[int(u/du)])
rows=[]; rng=random.SystemRandom()
for b in (32,40,48,56,64):
    for rep in range(2):
        N=challenge(b); n=24; P=first_primes(n); pn=P[-1]; C=float(N)
        zs=[]; smooth=0; cand=0
        for trial in range(6):
            f=list(range(1,n+1)); rng.shuffle(f)
            B=np.zeros((n,n+1))
            for i in range(n): B[i,i]=f[i]; B[i,n]=round(C*log(P[i]))
            t=np.zeros(n+1); t[n]=round(C*log(N))
            R,Rs=lll_float(B)
            for k in range(20):
                tt=t.copy()
                if k: tt[:n]=np.array([rng.choice((-1,0,1))*f[i]*0.5 for i in range(n)])
                v=babai(R,Rs,tt); e=[int(round(v[i]/f[i])) for i in range(n)]
                u=1; w=1
                for i,ei in enumerate(e):
                    if ei>0: u*=P[i]**ei
                    elif ei<0: w*=P[i]**(-ei)
                if gcd(u*w,N)!=1: continue
                z=abs(u-w*N)
                if z==0: continue
                cand+=1; zs.append(log2(z))
                if _smooth_exps(z,P)[1]==1: smooth+=1
        pred=float(np.mean([dickman_rho(lz/log2(pn)) for lz in zs])) if zs else float("nan")
        rows.append(dict(bits=b,rep=rep,n=n,p_n=pn,candidates=cand,smooth_observed=smooth,yield_observed=smooth/max(cand,1),
                         yield_rho_pred=pred,median_log2_z=float(np.median(zs)) if zs else "",median_log2_z_minus_log2N=(float(np.median(zs))-log2(N)) if zs else ""))
        print(rows[-1],flush=True)
write_csv("schnorr_deep.csv",rows)
