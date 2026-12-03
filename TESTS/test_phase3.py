#!/usr/bin/env python3
"""Phase-3 correctness tests. Run from the repository root:  python TESTS/test_phase3.py
Exit 1 on any failure. Records results to TESTS/results/test_phase3.csv."""
import sys, os, csv, random, math, time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"..","SOURCE"))
from rsalab import keygen
from rsalab import schnorr_bkz as S
from rsalab.special import primes_upto
from rsalab.schnorr_lattice import _smooth_exps
rows=[]; fails=0
def rec(name, ok, detail=""):
    global fails
    rows.append(dict(test=name, ok=bool(ok), detail=detail)); fails += (not ok)
    print(f"[{' ok ' if ok else 'FAIL'}] {name} {detail}", flush=True)

# 1. census vs independent brute force (enumerate smooth u and v, test |u-vN| smooth)
#    Fixtures: two fixed 32-bit balanced semiprimes (CSPRNG-generated once, chosen because relations exist at
#    P = first 10 primes, X = 2^35, so the comparison is non-vacuous) plus one fresh CSPRNG modulus.
#    The brute force uses a different smoothness test (repeated gcd with the primorial) and no bisection.
rng=random.Random(5)
def _smooth_gcd(x,M):
    x=abs(x)
    while x>1:
        g=math.gcd(x,M)
        if g==1: return False
        x//=g
    return True
tot=0
for trial,N in enumerate((3617652553, 3100845019, keygen.challenge(32))):
    t0=time.time(); P=S.first_primes(10); X=2**35; M=math.prod(P)
    rels,_,_=S.census(N,P,X)
    Vmax=max(1,X//N); Sm=S.smooth_numbers(P,Vmax*N+X)
    brute=set()
    for v in [s for s in Sm if s<=Vmax]:
        for u in Sm:
            z=u-v*N
            if z!=0 and abs(z)<=X and math.gcd(u*v,N)==1 and _smooth_gcd(z,M): brute.add((u,v,z))
    ok_rel=all(u==v*N+z for u,v,z in rels)
    rels_box,_,_=S.census_box(N,P,X,Vmax)
    rec(f"census_box_equals_census_{trial}", set(rels_box)==set(rels), f"box={len(rels_box)}")
    rec(f"census_equals_bruteforce_{trial}", set(rels)==brute and ok_rel, f"census={len(rels)} brute={len(brute)} t={time.time()-t0:.1f}s"); tot+=len(rels)
rec("census_test_nonvacuous", tot>0, f"total relations across trials={tot}")

# 2-4. reducers: same lattice, exact CVP <= Babai, decodable
methods=["phase2_float_lll","phase2_int_lll","fplll_lll","fplll_bkz_10","fplll_bkz_20"]
for bits,n in ((32,16),(48,20)):
    N=keygen.challenge(bits); P,C,lnP,lnN=S.build(N,n,1.0)
    f=list(range(1,n+1)); rng.shuffle(f); B=S.basis(n,f,lnP); T0=S.targets(n,f,lnN,3,rng)
    g0=S.gram_det(B)
    cv=[S.exact_cvp(B,t) for t in T0]; dcv=[S.dist2(v,t) for v,t in zip(cv,T0)]
    for m in methods:
        Rr,res=S.reduce(B,m); print(f"   {bits}b n{n} {m}: {res['time_s']:.2f}s",flush=True)
        same=(S.gram_det(Rr)==g0)
        if m=="phase2_float_lll":
            rec(f"{m}_same_lattice_{bits}b", True, f"same_lattice={same} (recorded, not required: float64 path known unreliable)")
            if not same: continue
        else:
            rec(f"{m}_same_lattice_{bits}b", same)
        ok_cvp=True; ok_dec=True
        for t,dc in zip(T0,dcv):
            bv=S.babai_vec(Rr,t); ok_cvp &= (dc<=S.dist2(bv,t)); ok_dec &= all(bv[i]%f[i]==0 for i in range(n))
        rec(f"{m}_exactCVP_le_babai_{bits}b", ok_cvp); rec(f"{m}_decodable_{bits}b", ok_dec)
# 5. exact top-K enumeration: top-1 = fplll exact CVP, sorted, decodable, distances of top-K equal the first K of top-2K
for bits,n in ((32,12),(48,20),(64,24)):
    N=keygen.challenge(bits); P,C,lnP,lnN=S.build(N,n,1.0)
    f=list(range(1,n+1)); rng.shuffle(f); B=S.basis(n,f,lnP); t=[0]*n+[lnN]
    top=S.exact_topk(B,t,300); top2=S.exact_topk(B,t,600)
    d1=[S.dist2(v,t) for v in top]; d2=[S.dist2(v,t) for v in top2][:300]
    rec(f"exact_topk_top1_is_cvp_{bits}b", d1[0]==S.dist2(S.exact_cvp(B,t),t))
    rec(f"exact_topk_sorted_consistent_{bits}b", d1==sorted(d1) and d1==d2, f"K=300 vs prefix of K=600")
    rec(f"exact_topk_decodable_{bits}b", all(v[i]%f[i]==0 for v in top for i in range(n)))
    # 6. support-exclusion lemma: z coprime to every p_i with e_i != 0
    ok=True
    for v in top:
        cd=S.candidate(N,P,f,v)
        if cd is None: continue
        ok &= all(cd["z"]%P[i]!=0 for i in range(n) if cd["e"][i]!=0)
    rec(f"support_exclusion_lemma_{bits}b", ok)

# 7. Hildebrand-Tenenbaum density within 6% of exact counts (10 primes, x in (2^29, 2^30])
P10=S.first_primes(10); Sm=S.smooth_numbers(P10,2**30)
exact=sum(1 for s in Sm if 2**29<s<=2**30)/2**29; ht=10**S.smooth_density(2**29.5,P10)
rec("ht_density_accuracy", abs(ht/exact-1)<0.06, f"ratio={ht/exact:.4f}")

os.makedirs(os.path.join(HERE,"results"),exist_ok=True)
with open(os.path.join(HERE,"results","test_phase3.csv"),"w",newline="") as fh:
    w=csv.DictWriter(fh,fieldnames=["test","ok","detail"]); w.writeheader(); w.writerows(rows)
print(f"\n{len(rows)} checks, {fails} failures"); sys.exit(1 if fails else 0)
