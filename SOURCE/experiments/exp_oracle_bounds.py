import sys, os, csv, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "..", "..", "data", "phase3"); os.makedirs(DATA, exist_ok=True)
"""PHASE 3 / E3-E. Algorithm-independent lower bound on the number of lattice vectors (smooth pairs u, v) that
ANY Schnorr-type method must inspect: W = 2 Z* S(N) with R(Z*) = pi(B)+1 (rsalab.relation_bounds).
This uses only N's size, so it can be evaluated at RSA-2048 without a key; no factoring is attempted.
Grid: bit lengths 32..2048, lattice prime count n, and z-base pi_B in {n (Schnorr fac-relations), 2 n l (TNSS sr-pairs)}.
Usage: python SOURCE/experiments/exp_oracle_bounds.py"""
from rsalab.relation_bounds import oracle_bound

def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in keys})

rows = []
GRID_BITS = [32, 48, 64, 80, 100, 128, 256, 512, 1024, 2048]
GRID_N = [24, 48, 64, 128, 300, 1000, 3000, 10000]
for bits in GRID_BITS:
    lnN = (bits - 0.5)*math.log(2)
    for n in GRID_N + ([30000, 100000, 300000, 1000000] if bits >= 512 else []):
        for variant in ("fac_relation_piB=n", "sr_pair_piB=2nl"):
            piB = n if variant.startswith("fac") else 2*n*bits
            if piB > 3_000_000: continue
            t0 = time.perf_counter()
            r = oracle_bound(lnN, n, piB)
            r.update(bits=bits, variant=variant, time_s=time.perf_counter()-t0,
                     log2_W_per_relation=r["log2_W"] - math.log2(piB+1))
            rows.append(r)
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
write_csv(os.path.join(DATA, "oracle_bounds.csv"), rows)
print("done", len(rows))
