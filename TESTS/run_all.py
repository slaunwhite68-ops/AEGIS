#!/usr/bin/env python3
"""Reproduce the complete test suite with ONE command (from the repository root):

    python TESTS/run_all.py            # quick suite (~minutes)
    python TESTS/run_all.py --full     # adds larger sizes

Every test records: category, algorithm, bits, N, parameters, status, wall time, CPU time,
peak traced memory, and independent verification (p*q==N, Baillie-PSW and 40-round
random-base Miller-Rabin on both factors). Proper-key tests receive ONLY N from
keygen.challenge(); factors are discarded before the attack runs.
Categories: unit | proper_key | proper_key_probe | side_information | weak_key_demo | reduction_demo.
Expectation: must_succeed (counted as failure if not verified) | record (outcome only).
Exit status 1 if any must_succeed test fails."""
import sys, os, time, json, csv, tracemalloc, argparse, random, secrets
from fractions import Fraction
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"..","SOURCE"))
from rsalab import primality, keygen, special, subexp, ecm, lattice, branch_prune, reductions, weak_keys, schnorr_lattice
from rsalab.verify import verify
from rsalab.special import primes_upto
ap=argparse.ArgumentParser(); ap.add_argument("--full",action="store_true"); A=ap.parse_args()
OUT=os.path.join(HERE,"results"); os.makedirs(OUT,exist_ok=True)
rows=[]; fails=[]
def record(cat,alg,bits,N,params,fn,expect="must_succeed",verify_fn=None):
    tracemalloc.start(); w0=time.perf_counter(); c0=time.process_time(); err=None
    try: out=fn()
    except Exception as ex: out={"factor":None,"status":"error"}; err=repr(ex)
    wall=time.perf_counter()-w0; cpu=time.process_time()-c0; peak=tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    out=out if isinstance(out,dict) else {"factor":out,"status":"ok" if out else "fail"}
    fac=out.get("factor"); p,q=(fac if fac else (None,None))
    v=verify_fn(out) if verify_fn else verify(N,p,q)
    extra={k:(v2 if isinstance(v2,(int,float,str,bool,type(None))) else str(v2)) for k,v2 in out.items() if k not in ("factor","widths")}
    if "widths" in out: extra["max_width"]=max(out["widths"]); extra["final_depth"]=len(out["widths"])
    r=dict(category=cat,algorithm=alg,bits=bits,N=str(N) if N else "",params=json.dumps(params),status=out.get("status"),
           wall_s=round(wall,4),cpu_s=round(cpu,4),peak_mem_kb=round(peak/1024,1),verified=bool(v.get("verified")),
           product_ok=v.get("product"),bpsw_ok=v.get("bpsw"),mr40_ok=v.get("mr40"),p=str(p) if p else "",q=str(q) if q else "",
           expectation=expect,extra=json.dumps(extra),error=err)
    rows.append(r)
    bad = expect=="must_succeed" and not r["verified"]
    if bad: fails.append(r)
    print(f"[{'FAIL' if bad else ' ok '}] {cat:17s} {alg:24s} {str(bits):>5} wall={wall:8.3f}s verified={r['verified']} status={r['status']}"+(f" err={err}" if err else ""),flush=True)
    return out
def unit(name,cond):
    rows.append(dict(category="unit",algorithm=name,bits="",N="",params="",status="ok" if cond else "fail",wall_s=0,cpu_s=0,peak_mem_kb=0,
                     verified=bool(cond),product_ok="",bpsw_ok="",mr40_ok="",p="",q="",expectation="must_succeed",extra="",error=None))
    if not cond: fails.append(rows[-1])
    print(f"[{' ok ' if cond else 'FAIL'}] unit {name}",flush=True)
# ---------------- unit tests ----------------
lim=100000; ps=set(primes_upto(lim))
unit("bpsw_vs_sieve_1e5", all(primality.is_probable_prime(n)==(n in ps) for n in range(lim)))
unit("mr40_vs_sieve_1e4", all(primality.miller_rabin_random(n)==(n in ps) for n in range(2,10000)))
psp=[2047,3277,4033,4681,8321,15841,29341,3215031751,561,1105,1729,2465,2821,6601,5459,5777,10877,16109,18971,
     (2**61-1)*(2**89-1),2**67-1,3825123056546413051,318665857834031151167461]
unit("bpsw_rejects_known_pseudoprimes", not any(primality.is_probable_prime(n) for n in psp))
unit("bpsw_accepts_mersenne_primes", all(primality.is_probable_prime(2**e-1) for e in (61,89,107,127,521,607)))
unit("jacobi_matches_euler", all(primality.jacobi(a,p)%p==pow(a,(p-1)//2,p) for p in [3,5,7,101,1009,65537] for a in range(1,60) if a%p))
unit("tonelli", all(subexp.tonelli(a*a%p,p)**2%p==a*a%p for p in [3,5,13,17,97,65537,1000003] for a in range(1,50)))
def lll_ok(B0,Bn):
    from fractions import Fraction as Fr
    n=len(Bn); Bs=[]; mu=[[Fr(0)]*n for _ in range(n)]
    for i in range(n):
        v=[Fr(x) for x in Bn[i]]
        for j in range(i):
            mu[i][j]=sum(Fr(a)*b for a,b in zip(Bn[i],Bs[j]))/sum(b*b for b in Bs[j]); v=[a-mu[i][j]*b for a,b in zip(v,Bs[j])]
        Bs.append(v)
    nrm=[sum(x*x for x in b) for b in Bs]
    size=all(abs(mu[i][j])<=Fr(1,2) for i in range(n) for j in range(i))
    lov=all(nrm[k]>=(Fr(99,100)-mu[k][k-1]**2)*nrm[k-1] for k in range(1,n))
    def det(M):
        M=[[Fr(x) for x in r] for r in M]; d=Fr(1); n=len(M)
        for c in range(n):
            piv=next((r for r in range(c,n) if M[r][c]!=0),None)
            if piv is None: return 0
            if piv!=c: M[c],M[piv]=M[piv],M[c]; d=-d
            d*=M[c][c]
            for r in range(c+1,n):
                f=M[r][c]/M[c][c]; M[r]=[a-f*b for a,b in zip(M[r],M[c])]
        return d
    return size and lov and abs(det(B0))==abs(det(Bn))
rng=random.Random(7)
mats=[[[rng.randint(-10**6,10**6) for _ in range(6)] for _ in range(6)] for _ in range(5)]
unit("lll_int_size_lovasz_det", all(lll_ok(M,lattice.lll_int(M)) for M in mats))
def _lf_ok():
    from fractions import Fraction as Fr
    import numpy as _np
    rr=random.Random(11)
    for _ in range(5):
        M=[[rr.randint(-10**6,10**6) for _ in range(8)] for _ in range(8)]
        Bo,_=lattice.lll_float(M); Bn=[[int(round(x)) for x in row] for row in Bo]; n=8; Bs=[]; mu=[[Fr(0)]*n for _ in range(n)]
        for i in range(n):
            v=[Fr(x) for x in Bn[i]]
            for j in range(i):
                mu[i][j]=sum(Fr(a)*b for a,b in zip(Bn[i],Bs[j]))/sum(b*b for b in Bs[j]); v=[a-mu[i][j]*b for a,b in zip(v,Bs[j])]
            Bs.append(v)
        nr=[sum(x*x for x in b) for b in Bs]
        if not (all(abs(mu[i][j])<=Fr(51,100) for i in range(n) for j in range(i)) and all(nr[k]>=(Fr(97,100)-mu[k][k-1]**2)*nr[k-1] for k in range(1,n))): return False
    return True
unit("lll_float_conditions", _lf_ok())
Nk=keygen.challenge(64)
unit("keygen_exact_bits", Nk.bit_length()==64)
Nt,pt,qt=keygen.generate_balanced(128)
unit("keygen_primes_and_gap", primality.is_probable_prime(pt) and primality.is_probable_prime(qt) and abs(pt-qt)>2**keygen.min_gap_exp(64))
# ---------------- proper keys (attacker sees only N) ----------------
S=[48,64] if not A.full else [48,64,80]
for b in S:
    N=keygen.challenge(b); record("proper_key","pollard_rho_brent",b,N,{},lambda N=N: special.pollard_rho_brent(N))
for b in ([40] if not A.full else [40,48]):
    N=keygen.challenge(b); record("proper_key","dixon",b,N,{"B":"2*L^0.5"},lambda N=N: subexp.dixon(N,max_time=120))
for b in ([48,64] if not A.full else [48,64,80]):
    N=keygen.challenge(b); record("proper_key","cfrac",b,N,{"B":"2*L^0.5"},lambda N=N: subexp.cfrac(N,max_time=120))
for b,lp in ([(64,"none"),(80,"none"),(80,"single"),(80,"double")] if not A.full else [(64,"none"),(80,"none"),(96,"none"),(96,"single"),(96,"double")]):
    N=keygen.challenge(b); record("proper_key",f"qs_{lp}",b,N,{"B":"2*L^0.5","lp_mult":40},lambda N=N,lp=lp: subexp.qs(N,lp=lp,max_time=300))
N=keygen.challenge(48); record("proper_key","ecm",48,N,{"B1":2000},lambda N=N: ecm.ecm(N,B1=2000,max_time=120))
def _qs_small():
    ok=0
    for _ in range(20):
        N=keygen.challenge(32); out=subexp.qs(N,max_time=30); f=out["factor"]
        ok+= bool(f) and verify(N,*f)["verified"]
    return ok==20
unit("qs_small_N_regression_20x32bit", _qs_small())
# probes: special methods on proper keys (expected to fail; outcome recorded, not hidden)
N=keygen.challenge(64)
record("proper_key_probe","trial_division",64,N,{"bound":10**6},lambda N=N: special.trial_division(N,10**6),"record")
record("proper_key_probe","fermat",64,N,{"max_iter":10**5},lambda N=N: special.fermat(N,10**5),"record")
record("proper_key_probe","pollard_pm1",64,N,{"B1":10**4},lambda N=N: special.pollard_pm1(N,10**4),"record")
N=keygen.challenge(32)
record("proper_key_probe","schnorr_lattice",32,N,{"n":20,"c":1.0,"trials":10},lambda N=N: schnorr_lattice.schnorr_relations(N,n=20,c=1.0,trials=10),"record")
# ---------------- side information (bits of p deliberately revealed) ----------------
N,p,q=keygen.generate_balanced(80)
for L,exp in ((16,"must_succeed"),(24,"record")):
    a=(p>>L)<<L
    record("side_information",f"coppersmith_hide{L}",80,N,{"hidden_low_bits":L,"m":4,"t":4},lambda N=N,a=a,L=L: lattice.coppersmith_known_high(N,a,1<<L),exp)
N,p,q=keygen.generate_balanced(128); h=64
kp={i:(p>>i)&1 for i in range(h) if secrets.randbelow(100)<70}; kq={i:(q>>i)&1 for i in range(h) if secrets.randbelow(100)<70}
record("side_information","branch_prune_delta0.70",128,N,{"delta":0.7},lambda: branch_prune.branch_and_prune(N,h,kp,kq))
N=keygen.challenge(40)
record("proper_key","branch_prune_delta0",40,N,{"delta":0.0},lambda N=N: branch_prune.branch_and_prune(N,20,max_nodes=4*10**6))
# ---------------- weak-key demos (NOT evidence about proper keys) ----------------
N,p,q=weak_keys.weak_close_primes(64,20); record("weak_key_demo","fermat_close_primes",128,N,{"gap_bits":20},lambda N=N: special.fermat(N,10**6))
N,p,q=weak_keys.weak_smooth_pm1(64,2000); record("weak_key_demo","pm1_smooth",N.bit_length(),N,{"B1":3000},lambda N=N: special.pollard_pm1(N,3000))
keys,(i,j)=weak_keys.weak_shared_prime_batch(64,50)
def bg():
    g=weak_keys.batch_gcd(keys); return {"factor":(g[i],keys[i]//g[i]) if 1<g[i]<keys[i] else None,"status":"ok","hits":sum(1 for x in g if x>1)}
record("weak_key_demo","batch_gcd_50keys",128,keys[i],{"count":50},bg)
N,e,d,p,q=weak_keys.weak_small_d(128)
record("weak_key_demo","wiener_small_d",256,N,{"d_bits":d.bit_length()},lambda: (lambda r: {"factor":(r[0],r[1]) if r else None,"status":"ok" if r else "fail"})(weak_keys.wiener(e,N)))
# ---------------- reductions (use secret material by design) ----------------
N,p,q=keygen.generate_balanced(256)
record("reduction_demo","phi_to_factor",256,N,{},lambda: reductions.factor_from_phi(N,(p-1)*(q-1)))
from math import gcd as _g
phi=(p-1)*(q-1); e=65537
while _g(e,phi)!=1: e+=2
d=pow(e,-1,phi)
record("reduction_demo","ed_to_factor_miller",256,N,{"e":e},lambda: reductions.factor_from_ed(N,e,d))
def oracle(y):
    rp=subexp.tonelli(y%p,p); rq=subexp.tonelli(y%q,q)
    rp=rp if secrets.randbelow(2) else (-rp)%p; rq=rq if secrets.randbelow(2) else (-rq)%q
    return (rp*q*pow(q,-1,p)+rq*p*pow(p,-1,q))%N
record("reduction_demo","sqrt_oracle_rabin",256,N,{},lambda: (lambda r: {"factor":r[0],"status":"ok" if r[0] else "fail","queries":r[1]})(reductions.factor_with_sqrt_oracle(N,oracle)))
# ---------------- write ----------------
keys_=list(rows[0].keys())
with open(os.path.join(OUT,"test_results.csv"),"w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=keys_); w.writeheader(); w.writerows(rows)
with open(os.path.join(OUT,"test_results.jsonl"),"w") as f:
    for r in rows: f.write(json.dumps(r)+"\n")
print(f"\n{len(rows)} tests, {len(fails)} must_succeed failures. Results: TESTS/results/test_results.csv")
sys.exit(1 if fails else 0)
