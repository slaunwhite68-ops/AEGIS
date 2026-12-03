import sys, os, time, csv, math, statistics, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "..", "..", "data", "phase3"); os.makedirs(DATA, exist_ok=True)
"""PHASE 3 / E3-F. Support-exclusion lemma (LATTICE_MATHEMATICS.md, Identity I4).

For a lattice vector with exponent vector e, z = u - vN is coprime to every p_i with e_i != 0 (p_i not dividing N):
  e_i > 0: p_i | u, p_i does not divide vN  =>  p_i does not divide z;   e_i < 0: p_i | vN, p_i does not divide u  =>  same.
So z can only be smooth over P0(e) = {p_i : e_i = 0}. This experiment
 (1) checks the lemma on every candidate (must hold with no exception),
 (2) records |P0(e)| for the exactly-closest vectors, and
 (3) compares observed p_n-smooth z with three size-only nulls:
     E_full_HT        HT density of p_n-smooth integers at |z| (the H0 of E3-C),
     E_match          matched random integers near |z| (10 draws, P-smoothness),
     E_match_coprime  matched random integers near |z| CONDITIONED to be coprime to the primes in supp(e),
                      which is the condition the lemma forces on z (refined null H0').
     If E_match_coprime matches the observations and E_full_HT / E_match do not, the depletion seen in E3-C is
     explained by the lemma and nothing else.
Usage: python SOURCE/experiments/exp_support_exclusion.py [bits_csv] [keys] [K]"""
from rsalab import keygen
from rsalab import schnorr_bkz as S

BITS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "32,36,40,48").split(",")]
KEYS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
K = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
rng = random.SystemRandom()
MD = 10

def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in keys})

def dens_subset(x, Q):
    """Density of Q-smooth integers near x, Q an arbitrary set of primes: HT saddle point over Q."""
    if not Q: return 0.0 if x > 1 else 1.0
    return 10**S.smooth_density(x, sorted(Q)) if math.log(x) > math.log(max(Q)) else 1.0

rows = []
for bits in BITS:
    for n in (24, 32, 48):
        for k in range(KEYS):
            N = keygen.challenge(bits); P, C, lnP, lnN = S.build(N, n, 1.0)
            f = list(range(1, n+1)); rng.shuffle(f)
            B = S.basis(n, f, lnP); t = [0]*n + [lnN]
            top = S.exact_topk(B, t, K)
            lemma_ok = True; obs = 0; Ef = 0.0; zeros = []; nv = 0; hm = 0; hc = 0; dr = 0
            for v in top:
                cd = S.candidate(N, P, f, v)
                if cd is None: continue
                nv += 1; e = cd["e"]; z = abs(cd["z"])
                for i, ei in enumerate(e):
                    if ei != 0 and z % P[i] == 0: lemma_ok = False
                Q = [P[i] for i in range(n) if e[i] == 0 and N % P[i] != 0]
                zeros.append(len(Q))
                Ef += 10**S.smooth_density(z, P) if z > P[-1] else 1.0
                supp = 1
                for i in range(n):
                    if e[i] != 0: supp *= P[i]
                lo = max(2, (7*z)//8); hi = max(lo+1, (9*z)//8)
                for _ in range(MD):
                    r = rng.randrange(lo, hi+1); hm += S._smooth_exps(r, P)[1] == 1
                    while math.gcd(r, supp) != 1: r = rng.randrange(lo, hi+1)
                    hc += S._smooth_exps(r, P)[1] == 1
                dr += MD
                obs += cd["smooth"]
            rows.append(dict(bits=bits, n=n, key=k, K=nv, lemma_holds_all=lemma_ok,
                             mean_free_primes=statistics.mean(zeros), median_free_primes=statistics.median(zeros),
                             observed=obs, expected_full_HT=Ef, expected_match=hm*nv/dr, expected_match_coprime=hc*nv/dr,
                             obs_over_full=(obs/Ef if Ef else ""), obs_over_match_coprime=(obs/(hc*nv/dr) if hc else "")))
            print({kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in rows[-1].items()}, flush=True)
write_csv(os.path.join(DATA, "support_exclusion.csv"), rows)
print("done")
