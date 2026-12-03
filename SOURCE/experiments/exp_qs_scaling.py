import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""Controlled QS scaling: 5 independent CSPRNG keys per size, FIXED parameter policy B=2*L[1/2,1/2],
block=max(2^14,8B), single attempt, failures recorded. Question: over the reachable range, does an
L[1/2] model fit better than a pure exponential in bits? (Expected: indistinguishable at these sizes.)"""
from rsalab.keygen import challenge
from rsalab.subexp import qs
from rsalab.verify import verify
SIZES=[int(s) for s in (sys.argv[1].split(",") if len(sys.argv)>1 else "56,64,72,80,88,96".split(","))]
REPS=int(sys.argv[2]) if len(sys.argv)>2 else 5
TAG=sys.argv[3] if len(sys.argv)>3 else ""
rows=[]
for b in SIZES:
    for r in range(REPS):
        N=challenge(b); w=time.perf_counter(); c=time.process_time()
        out=qs(N,lp="none",max_time=600)
        wall=time.perf_counter()-w; cpu=time.process_time()-c
        f=out["factor"]; v=verify(N,*f) if f else {"verified":False}
        rows.append(dict(bits=b,rep=r,N=str(N),wall_s=wall,cpu_s=cpu,status=out["status"],verified=v["verified"],B=out["B"],
                         fb_size=out["fb_size"],sieve_length=out["sieve_length"],candidates=out["candidates"],fulls=out["fulls"],
                         dependencies_tried=out.get("dependencies_tried")))
        print(rows[-1]["bits"],r,round(wall,2),out["status"],v["verified"],flush=True)
write_csv(f"qs_scaling_controlled{TAG}.csv",rows)
import numpy as np
med={b:statistics.median([x["wall_s"] for x in rows if x["bits"]==b and x["verified"]]) for b in SIZES}
bs=np.array(SIZES,float); y=np.log([med[b] for b in SIZES])
L=np.array([math.sqrt(b*math.log(2)*math.log(b*math.log(2))) for b in SIZES])
def fit(x):
    A=np.vstack([x,np.ones_like(x)]).T; coef,res,_,_=np.linalg.lstsq(A,y,rcond=None)
    pred=A@coef; ss=((y-pred)**2).sum(); return coef,1-ss/((y-y.mean())**2).sum(),ss
cL,r2L,ssL=fit(L); cB,r2B,ssB=fit(bs)
summ=dict(median_wall=med,fit_L12=dict(slope=cL[0],R2=r2L,SSE=ssL),fit_bits=dict(slope=cB[0],R2=r2B,SSE=ssB))
json.dump(summ,open(os.path.join(DATA,f"qs_scaling_fit{TAG}.json"),"w"),indent=1,default=float); print(summ)
