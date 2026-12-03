import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""Controlled large-prime comparison: the SAME N, SAME B and block size, three variants
(none / single / double large prime). Each runs to a VERIFIED factorisation (or a recorded failure).
Metrics: wall/CPU time, sieve length, candidates, fulls, partials, cycles.
Hypothesis (literature: Lenstra-Manasse 1990/94): LP variants reduce sieving by a constant factor."""
from rsalab.keygen import challenge
from rsalab.subexp import qs
from rsalab.verify import verify
SIZES=[int(s) for s in (sys.argv[1].split(",") if len(sys.argv)>1 else "80,88,96".split(","))]
REPS=int(sys.argv[2]) if len(sys.argv)>2 else 3
rows=[]
for b in SIZES:
    for r in range(REPS):
        N=challenge(b)
        for lp in ("none","single","double"):
            w=time.perf_counter(); c=time.process_time(); out=qs(N,lp=lp,lp_mult=40,max_time=900)
            wall=time.perf_counter()-w; cpu=time.process_time()-c; f=out["factor"]; v=verify(N,*f) if f else {"verified":False}
            rows.append(dict(bits=b,rep=r,lp=lp,wall_s=wall,cpu_s=cpu,status=out["status"],verified=v["verified"],B=out["B"],
                fb_size=out["fb_size"],sieve_length=out["sieve_length"],candidates=out["candidates"],fulls=out["fulls"],
                partials=out["partials"],pp_partials=out["pp_partials"],cycles=out["cycles"]))
            print(b,r,lp,round(wall,2),out["sieve_length"],out["status"],v["verified"],flush=True)
write_csv("large_prime_controlled.csv",rows)
