import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data","phase3"); os.makedirs(DATA,exist_ok=True)
def write_csv(path,rows):
    keys=[]
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path,"w",newline="") as fh:
        w=csv.DictWriter(fh,fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k:r.get(k,"") for k in keys})

"""PHASE 3 / E3-A. Controlled comparison of lattice reducers on Schnorr's construction.
Fixed per comparison cell: N (CSPRNG, attacker sees only N), n, c=1.0, permutation f, and the 13 Babai targets.
Varied: ONLY the reduction method. CVP step identical (exact rational Babai). Exact CVP (fplll) as a
method-independent reference for n<=24. Logs every candidate to data/phase3/candidates.csv.
Usage: python SOURCE/experiments/exp_bkz_vs_lll.py [bits_csv] [keys_per_size] [perms_per_key]"""
from rsalab import keygen
from rsalab import schnorr_bkz as S
from fractions import Fraction
from rsalab.linalg import finish
from rsalab.verify import verify
BITS=[int(x) for x in (sys.argv[1] if len(sys.argv)>1 else "32,40,48,56,64,80").split(",")]
KEYS=int(sys.argv[2]) if len(sys.argv)>2 else 3
PERMS=int(sys.argv[3]) if len(sys.argv)>3 else 2
NS=(24,48); C_EXP=1.0; NT=12
METH={24:["phase2_float_lll","phase2_int_lll","fplll_lll","fplll_bkz_10","fplll_bkz_20"],
      48:["phase2_float_lll","phase2_int_lll","fplll_lll","fplll_bkz_10","fplll_bkz_20","fplll_bkz_30","fplll_bkz_40"]}
rng=random.SystemRandom()
summ=[]; cands=[]
for bits in BITS:
    for n in NS:
        for k in range(KEYS):
            N=keygen.challenge(bits); P,C,lnP,lnN=S.build(N,n,C_EXP); kid=f"{bits}b_n{n}_k{k}"
            rels_by_method={}
            for pi in range(PERMS):
                f=list(range(1,n+1)); rng.shuffle(f)
                B=S.basis(n,f,lnP); T=S.targets(n,f,lnN,NT,rng)
                g0=S.gram_det(B); m0=S.metrics(B)
                ref=[S.exact_cvp(B,t) for t in T] if n<=24 else None
                for m in METH[n]:
                    Rr,res=S.reduce(B,m)
                    same=(S.gram_det(Rr)==g0)
                    gso=S._gso_exact(Rr) if same else None
                    met=S.metrics(Rr,gso) if same else {}
                    zs=[]; nrel=0; dists=[]
                    if same:
                        for ti,t in enumerate(T):
                            bv=S.babai_vec(Rr,t,gso); d=S.dist2(bv,t); dists.append(0.5*math.log2(d) if d>0 else 0.0)
                            cd=S.candidate(N,P,f,bv)
                            row=dict(key=kid,bits=bits,n=n,perm=pi,method=m,target=ti,log2_dist=dists[-1],
                                     exact_cvp_log2_dist=(0.5*math.log2(S.dist2(ref[ti],t)) if ref else ""),
                                     valid=cd is not None)
                            if cd:
                                zs.append(cd["log2_abs_z"]); row.update(log2_u=cd["log2_u"],log2_v=cd["log2_v"],log2_abs_z=cd["log2_abs_z"],
                                    z_below_N=cd["log2_abs_z"]<math.log2(N),smooth=cd["smooth"])
                                if cd["smooth"]:
                                    nrel+=1; eu,_=S._smooth_exps(cd["u"],P); ez,_=S._smooth_exps(cd["z"],P)
                                    rels_by_method.setdefault(m,{})[cd["u"]]=(cd["u"]%N,[a+b for a,b in zip(eu,ez)])
                            cands.append(row)
                    summ.append(dict(key=kid,bits=bits,n=n,dim=n,perm=pi,method=m,same_lattice=same,
                        time_s=res["time_s"],py_peak_kb=res["py_peak_kb"],maxrss_growth_kb=res["maxrss_growth_kb"],
                        log2_det=met.get("log2_det",""),init_log2_b1=m0["log2_b1"],init_rhf=m0["root_hermite"],init_log2_orth=m0["log2_orth_defect"],
                        red_log2_b1=met.get("log2_b1",""),red_rhf=met.get("root_hermite",""),red_log2_orth=met.get("log2_orth_defect",""),
                        red_gs_slope=met.get("gs_slope",""),median_log2_dist=(statistics.median(dists) if dists else ""),
                        candidates=len(zs),min_log2_z=(min(zs) if zs else ""),median_log2_z=(statistics.median(zs) if zs else ""),
                        n_z_below_N=sum(z<math.log2(N) for z in zs),relations=nrel,log2_N=math.log2(N)))
                    print(kid,pi,m,"same" if same else "DIFF",f"t={res['time_s']:.2f}s",
                          f"rhf={met.get('root_hermite',float('nan')):.4f}" if same else "",
                          f"med_log2z={statistics.median(zs):.1f}" if zs else "", "rels",nrel,flush=True)
            for m,rd in rels_by_method.items():
                fac=finish(N,[-1]+P,list(rd.values())) if len(rd)>n+1 else None
                ok=bool(fac) and verify(N,*fac)["verified"]
                summ.append(dict(key=kid,bits=bits,n=n,method=m,perm="ALL",relations=len(rd),needed=n+2,factored=ok))
write_csv(os.path.join(DATA,"bkz_vs_lll_summary.csv"),summ)
write_csv(os.path.join(DATA,"candidates.csv"),cands)
print("rows",len(summ),"candidates",len(cands))
