import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""H-LAT0: lattice relation generation without leaked bits (Schnorr 2021), EXACT pipeline
(Decimal logarithms, integral LLL, exact rational Babai). Grid over N size, number of primes n, scale exponent c.
Records per N: CVP calls, fac-relations found, median log2|u-vN|, Dickman-predicted yield for numbers of that size,
and the QS baseline (fulls per second) on the same N.
Prediction (refutations): |u-vN| is far too large -> yield ~ rho prediction ~ 0 and does not improve with N.
Falsifier (Schnorr vindicated at this scale): relations per CVP stay O(1) and exceed the rho prediction."""
import numpy as np
from math import log2
from rsalab.keygen import challenge
from rsalab.schnorr_lattice import schnorr_relations_exact, first_primes
from rsalab.subexp import qs
_rho_cache={}
def dickman_rho(u, du=1e-3):
    if u<=1: return 1.0
    key=round(u,2)
    if key in _rho_cache: return _rho_cache[key]
    n=int(u/du)+2; rho=np.ones(n); c=np.zeros(n); k=int(round(1/du))
    for i in range(1,n):
        x=i*du
        if x>1: rho[i]=(c[i-1]-c[i-k])/x
        c[i]=c[i-1]+0.5*(rho[i-1]+rho[i])*du
    _rho_cache[key]=float(rho[int(u/du)]); return _rho_cache[key]
rows=[]
for b in (32,40,48,56,64):
    for n in (24,48):
        for c in (0.8,1.0,1.3):
            for r in range(3):
                N=challenge(b)
                out=schnorr_relations_exact(N,n=n,c=c,trials=6,extra_babai=12,max_time=300)
                pn=first_primes(n)[-1]; lz=out["median_log2_z"]
                pred=dickman_rho(lz/log2(pn)) if lz else float("nan")
                t=time.perf_counter(); q=qs(N,lp="none",max_time=120); tq=time.perf_counter()-t
                rows.append(dict(bits=b,n=n,c=c,rep=r,cvp=out["cvp"],candidates=out["candidates"],fac_relations=out["fac_relations"],
                    needed=out["needed"],rel_per_cvp=out["fac_relations"]/max(1,out["cvp"]),median_log2_z=lz,
                    median_log2_z_over_log2N=(lz/log2(N)) if lz else "",rho_pred_yield_at_median=pred,
                    schnorr_factored=out["status"]=="ok",schnorr_time=out["time"],lll_time=out["lll_time"],
                    qs_status=q["status"],qs_time=tq,qs_fulls_per_s=(q.get("fulls") or 0)/max(tq,1e-9)))
                print(b,n,c,r,out["fac_relations"],"/",out["cvp"],"log2z",round(lz,1) if lz else None,"pred",f"{pred:.1e}",flush=True)
write_csv("schnorr_lattice.csv",rows)
