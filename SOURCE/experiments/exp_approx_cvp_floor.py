import sys, os, csv, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "..", "..", "data", "phase3"); os.makedirs(DATA, exist_ok=True)
"""PHASE 3 / E3-G. Heuristic floor on the residue produced by APPROXIMATE CVP in large dimension
(LATTICE_MATHEMATICS.md, B4). For RSA-2048 the oracle bound (E3-E) only stops being prohibitive for
n >= ~3e5 lattice primes. In that dimension no exact CVP is feasible; BKZ-b gives root Hermite factor
delta(b) (Chen 2013 formula, GSA) and Babai's error is about (1/2) max ||b*_i|| ~ (1/2) delta^n det^(1/n).
Since |z| ~ v * |l| >= |l| with |l| <= dist, log2|z| >~ log2 dist. Yield per candidate <= psi'_{p_n}(2^log2dist) (HT);
candidates per relation >= 1/yield; BKZ-b cost >= 2^(0.292 b) per SVP call (classical sieving exponent).
Everything here is a HEURISTIC LOWER BOUND on cost, no factoring is attempted.
Usage: python SOURCE/experiments/exp_approx_cvp_floor.py"""
from rsalab.relation_bounds import HT, first_primes

def delta_bkz(b):
    return ((b/(2*math.pi*math.e))*(math.pi*b)**(1.0/b))**(1.0/(2*(b-1)))

rows = []
bits = 2048; lnN = bits*math.log(2)
for n in (10_000, 30_000, 100_000, 300_000, 1_000_000):
    P = first_primes(n); ht = HT(P)
    W = math.sqrt(sum((math.log(p)/(i+1))**2 for i, p in enumerate(P)))     # f = identity (best case for W)
    log2_det = (math.lgamma(n+1) + lnN + math.log(W))/math.log(2)
    for b in (100, 200, 300, 400, 500):
        d = delta_bkz(b)
        log2_dist = n*math.log2(d) + log2_det/n - 1.0
        lx = max(log2_dist, 1.0)*math.log(2)
        lnyield = ht.lndens(lx)
        rows.append(dict(bits=bits, n=n, p_n=int(P[-1]), bkz_block=b, delta=d, log2_babai_dist=log2_dist,
                         beta_floor=log2_dist/bits, log10_yield_per_candidate=lnyield/math.log(10),
                         log10_candidates_per_relation=-lnyield/math.log(10),
                         log10_total_candidates=math.log10(n+2) - lnyield/math.log(10),
                         log2_bkz_svp_call=0.292*b))
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
keys = list(rows[0].keys())
with open(os.path.join(DATA, "approx_cvp_floor.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
print("done")
