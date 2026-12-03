import sys, os, time, csv, math, statistics, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "..", "..", "data", "phase3"); os.makedirs(DATA, exist_ok=True)
"""PHASE 3 / E3-D. Schnorr's construction with a SEPARATE, larger smoothness bound for z
(the 'sr-pair' variant used by Schnorr 2021 and by Tesoro et al. 2024, TNSS: z must be B-smooth with
B = p_{2 n l}, l = bit length, while u, v are p_n-smooth by construction).

For each N (CSPRNG, N only) and n, take the K exactly-closest lattice vectors (exact_topk) and count
  obs_B     z that are B-smooth
  E_B_null  expected count if B-smoothness of z depended only on |z| (matched random integers, 10 draws
            per candidate, same B)
and report relations per candidate, the residue exponent beta = log2|z| / l, and the projected number
of candidates needed for pi(B) + 1 relations, both observed and under the size-only null.
Usage: python SOURCE/experiments/exp_large_fb_yield.py [bits_csv] [keys] [K] [n_fixed] [out_csv]"""
from rsalab import keygen
from rsalab import schnorr_bkz as S

BITS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "40,48,56,64,72,80,90,100").split(",")]
KEYS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
K = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
M_CTRL = 10
NFIX = int(sys.argv[4]) if len(sys.argv) > 4 else None   # override the n schedule (used for 90/100 bits: n = 48)
OUT = sys.argv[5] if len(sys.argv) > 5 else "large_fb_yield.csv"
rng = random.SystemRandom()

def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in keys})

def is_smooth(x, M):
    """x is B-smooth iff repeated division by gcd(x, M) reaches 1, M = product of primes <= B."""
    x = abs(x)
    while x > 1:
        g = math.gcd(x, M)
        if g == 1: return False
        x //= g
    return True

def n_for(bits):            # lattice dimension growing with l, as in the TNSS experiments (n=32 at 70b, 64 at 100b)
    return 32 if bits <= 64 else (48 if bits <= 80 else 64)

rows = []
for bits in BITS:
    n = NFIX or n_for(bits)
    npr = 2*n*bits                                  # pi_2 = 2 n l primes (TNSS choice)
    PB = S.first_primes(npr); B = PB[-1]; MB = math.prod(PB)
    for k in range(KEYS):
        N = keygen.challenge(bits); P, C, lnP, lnN = S.build(N, n, 1.0)
        f = list(range(1, n+1)); rng.shuffle(f)
        Bm = S.basis(n, f, lnP); t = [0]*n + [lnN]
        t0 = time.perf_counter(); top = S.exact_topk(Bm, t, K); te = time.perf_counter() - t0
        zs = []; obs = 0; hits = 0; draws = 0; obs_n = 0
        for v in top:
            cd = S.candidate(N, P, f, v)
            if cd is None: continue
            za = abs(cd["z"]); zs.append(math.log2(za))
            obs_n += cd["smooth"]
            obs += is_smooth(za, MB)
            lo = max(2, (7*za)//8); hi = max(lo+1, (9*za)//8)
            for _ in range(M_CTRL):
                hits += is_smooth(rng.randrange(lo, hi+1), MB); draws += 1
        nv = len(zs); E = hits*nv/draws if draws else 0.0
        need = npr + 1
        rows.append(dict(bits=bits, n=n, pi_B=npr, B=B, key=k, K=nv, enum_time_s=te,
                         beta_median=statistics.median(zs)/bits, beta_p10=sorted(zs)[nv//10]/bits, beta_min=min(zs)/bits,
                         obs_B_smooth=obs, expected_B_size_only=E, obs_pn_smooth=obs_n,
                         rel_per_candidate=obs/nv, null_rel_per_candidate=E/nv,
                         log10_candidates_needed_obs=(math.log10(need*nv/obs) if obs else ""),
                         log10_candidates_needed_null=(math.log10(need*nv/E) if E > 0 else "")))
        print({kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in rows[-1].items()}, flush=True)
write_csv(os.path.join(DATA, OUT), rows)
print("done")
