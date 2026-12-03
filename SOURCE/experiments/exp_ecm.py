import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""ECM factor-size study (NOT proper RSA keys: unbalanced products are used deliberately to vary the
smallest factor). Prediction (Lenstra 1987): expected effort depends on the smallest prime factor p,
heuristically L_p[1/2, sqrt2], not on N. Test: fixed 64-bit cofactor; small factor 16..28 bits;
5 trials each; best B1 from a fixed grid; plus a 48-bit balanced key (two 24-bit factors)."""
from rsalab.keygen import random_prime, challenge
from rsalab.ecm import ecm
rows=[]
for sb in (16,20,24,28):
    for B1 in (500,2000,8000):
        for r in range(5):
            N=random_prime(sb)*random_prime(64); w=time.perf_counter(); out=ecm(N,B1=B1,max_curves=5000,max_time=120)
            rows.append(dict(kind="unbalanced",small_bits=sb,N_bits=N.bit_length(),B1=B1,rep=r,wall_s=time.perf_counter()-w,curves=out["curves"],status=out["status"]))
            print(rows[-1],flush=True)
for r in range(5):
    N=challenge(48); w=time.perf_counter(); out=ecm(N,B1=2000,max_curves=5000,max_time=120)
    rows.append(dict(kind="balanced48",small_bits=24,N_bits=48,B1=2000,rep=r,wall_s=time.perf_counter()-w,curves=out["curves"],status=out["status"]))
write_csv("ecm_factor_size.csv",rows)
