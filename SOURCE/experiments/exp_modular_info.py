import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""H-CRT, made falsifiable.
Part 1 (local information): for small primes l, does N mod l carry information about p mod l?
  Prediction (derivation): given N mod l = n != 0, every unit r is consistent (q = n r^-1); with p,q
  independently equidistributed over units, P(p mod l | N mod l) is uniform -> mutual information 0.
  Falsified if plug-in MI exceeds the permutation-null 99th percentile for any l.
Part 2 (2-adic representation + side information): LSB-first branch-and-prune. Derived expected
  children per wrong node: 2 - 2d + d^2/2 (d = fraction of known bits of each factor) -> threshold
  d* = 2 - sqrt(2) ~ 0.586; at d=0 the tree doubles every level (~sqrt(N) leaves).
  Falsified if success/width does not change sharply near d*."""
import numpy as np
from rsalab.keygen import generate_balanced
from rsalab.branch_prune import branch_and_prune, expected_branching
def mi(x,y):
    xs,yi=np.unique(x,return_inverse=True); ys,yj=np.unique(y,return_inverse=True)
    T=np.zeros((len(xs),len(ys))); np.add.at(T,(yi,yj),1); P=T/T.sum()
    px=P.sum(1,keepdims=True); py=P.sum(0,keepdims=True); nz=P>0
    return float((P[nz]*np.log2(P[nz]/(px@py)[nz])).sum())
K=int(sys.argv[1]) if len(sys.argv)>1 else 20000
keys=[generate_balanced(64) for _ in range(K)]
Ns=np.array([k[0] for k in keys],dtype=object); Ps=np.array([min(k[1],k[2]) for k in keys],dtype=object)
rows=[]; rng=np.random.default_rng(secrets.randbits(64))
for l in (3,5,7,11,13,17,8,16):
    x=np.array([int(n)%l for n in Ns]); y=np.array([int(p)%l for p in Ps])
    obs=mi(x,y); null=[mi(x,rng.permutation(y)) for _ in range(300)]
    rows.append(dict(part="local_MI",modulus=l,K=K,MI_bits=obs,null_mean=float(np.mean(null)),null_p99=float(np.quantile(null,0.99)),
                     p_value=float((np.sum(np.array(null)>=obs)+1)/(len(null)+1)),max_entropy_bits=math.log2(len(set(y.tolist())))))
    print(rows[-1],flush=True)
# Part 2
for d in (0.45,0.50,0.55,0.58,0.60,0.62,0.65,0.70):
    succ=0; nodes=[]; widths=[]
    for r in range(6):
        N,p,q=generate_balanced(512); h=256
        kp={i:(p>>i)&1 for i in range(h) if secrets.randbelow(10**6)<d*10**6}
        kq={i:(q>>i)&1 for i in range(h) if secrets.randbelow(10**6)<d*10**6}
        out=branch_and_prune(N,h,kp,kq,max_nodes=300000)
        succ+=out["status"]=="ok"; nodes.append(out["nodes"]); widths.append(max(out["widths"]))
    rows.append(dict(part="branch_prune",modulus="2^k",K=6,MI_bits="",null_mean="",null_p99="",p_value="",max_entropy_bits="",
                     delta=d,expected_branching=expected_branching(d),success=f"{succ}/6",median_nodes=statistics.median(nodes),median_max_width=statistics.median(widths)))
    print(rows[-1],flush=True)
for hh in (16,18,20,22):  # keygen floor is 32-bit N
    N,p,q=generate_balanced(2*hh); out=branch_and_prune(N,hh,max_nodes=10**8)
    rows.append(dict(part="branch_prune_delta0",modulus="2^k",K=1,MI_bits="",null_mean="",null_p99="",p_value="",max_entropy_bits="",
                     delta=0.0,expected_branching=2.0,success=out["status"],median_nodes=out["nodes"],median_max_width=max(out["widths"])))
    print(rows[-1],flush=True)
keys_=sorted({k for r in rows for k in r})
for r in rows:
    for k in keys_: r.setdefault(k,"")
write_csv("modular_information.csv",rows)
