import sys, os, time, csv, math, statistics, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "..", "..", "data", "phase3"); os.makedirs(DATA, exist_ok=True)
"""PHASE 3 / E3-C. The 'infinite block size' limit of Schnorr's construction.

For each (N, n, c, f) take the K lattice vectors that are EXACTLY closest to the target (unpruned
enumeration; no reduction heuristic can rank vectors better than this). For each vector record |z| and
whether z is p_n-smooth. Compare the observed number of fac-relations with the number expected if
smoothness of z depended only on its size:  E = sum_k dens(|z_k|), dens from rsalab.schnorr_bkz.smooth_density.
  ratio obs/E ~ 1  -> lattice proximity carries no smoothness information beyond the size of z;
                      the only lever is making |z| small, which is fixed by the geometry, not the reducer.
  ratio obs/E >> 1 -> the construction concentrates smooth z near the target (would be a genuine signal).
Also validates smooth_density against exact smooth counts (Psi) where exhaustive counting is cheap.
N only: keygen.challenge returns N; factors are never used by the attack (only by verify()).
Usage: python SOURCE/experiments/exp_exact_enum_yield.py [bits_csv] [keys] [K]"""
from rsalab import keygen
from rsalab import schnorr_bkz as S
from rsalab.linalg import finish
from rsalab.verify import verify

BITS = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "32,40,48,56,64,80,96,128").split(",")]
KEYS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
K = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
MCTRL = 10   # matched random draws per candidate (empirical null)
rng = random.SystemRandom()

def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in keys})

# --- (0) validate the smooth-density approximation against exact counts -----------------------------
val = []
for npr, top in ((8, 36), (10, 36), (12, 36), (16, 32), (24, 28)):
    P = S.first_primes(npr)
    Sm = S.smooth_numbers(P, 2**top)
    for xb in range(16, top+1, 4):
        lo, hi = 2**(xb-1), 2**xb
        exact = sum(1 for s in Sm if lo < s <= hi) / (hi - lo)
        ht = 10**S.smooth_density(2**(xb-0.5), P); sx = 10**S.smooth_density_simplex(2**(xb-0.5), P)
        val.append(dict(n_primes=npr, p_n=P[-1], log2_x=xb, exact_density=exact, ht_density=ht, ht_ratio=ht/exact if exact else "",
                        simplex_density=sx, simplex_ratio=sx/exact if exact else ""))
write_csv(os.path.join(DATA, "smooth_density_validation.csv"), val)
for r in val: print("density check", r, flush=True)

# --- (1) exact top-K yield ------------------------------------------------------------------------
grid = []
for bits in BITS:
    for n in (24, 32, 48):
        for c in ((0.8, 1.0, 1.2) if bits in (48, 64) and n == 32 else (1.0,)):
            grid.append((bits, n, c))
rows = []; vec_rows = []
for bits, n, c in grid:
    for k in range(KEYS):
        N = keygen.challenge(bits); P, C, lnP, lnN = S.build(N, n, c)
        f = list(range(1, n+1)); rng.shuffle(f)
        B = S.basis(n, f, lnP); t = [0]*n + [lnN]
        t0 = time.perf_counter(); top = S.exact_topk(B, t, K); te = time.perf_counter() - t0
        cvp = S.exact_cvp(B, t); top1_ok = S.dist2(top[0], t) == S.dist2(cvp, t)
        zs = []; E = 0.0; obs = 0; nvalid = 0; below = 0; rels = {}; ctrl_hits = 0; ctrl_draws = 0
        for rank, v in enumerate(top):
            cd = S.candidate(N, P, f, v)
            if cd is None: continue
            nvalid += 1; zs.append(cd["log2_abs_z"]); below += cd["log2_abs_z"] < math.log2(N)
            d = 10**S.smooth_density(abs(cd["z"]), P); E += d
            ctrl_hits += S.matched_random_smooth(abs(cd["z"]), P, MCTRL, rng); ctrl_draws += MCTRL
            if cd["smooth"]:
                obs += 1
                eu, _ = S._smooth_exps(cd["u"], P); ez, _ = S._smooth_exps(cd["z"], P)
                rels[cd["u"]] = (cd["u"] % N, [a+b for a, b in zip(eu, ez)])
            if rank < 50 or cd["smooth"]:
                vec_rows.append(dict(bits=bits, n=n, c=c, key=k, rank=rank, log2_dist=0.5*math.log2(S.dist2(v, t)),
                                     log2_u=cd["log2_u"], log2_v=cd["log2_v"], log2_abs_z=cd["log2_abs_z"],
                                     log10_pred_density=math.log10(d) if d > 0 else -999, smooth=cd["smooth"]))
        fac = None
        if len(rels) > n + 1:
            fac = finish(N, [-1] + P, list(rels.values()))
        ok = bool(fac) and verify(N, *fac)["verified"]
        rows.append(dict(bits=bits, n=n, c=c, key=k, K=len(top), enum_time_s=te, top1_equals_exact_cvp=top1_ok,
                         log2_dist_top1=0.5*math.log2(S.dist2(top[0], t)), log2_dist_topK=0.5*math.log2(S.dist2(top[-1], t)),
                         valid_candidates=nvalid, min_log2_z=min(zs), median_log2_z=statistics.median(zs),
                         median_log2_z_over_log2N=statistics.median(zs)/math.log2(N), n_z_below_N=below,
                         observed_relations=obs, expected_relations_HT=E,
                         expected_relations_matched_random=ctrl_hits*nvalid/ctrl_draws if ctrl_draws else "",
                         obs_over_expected_HT=(obs/E if E > 0 else ""), needed=n+2, distinct_relations=len(rels), factored=ok))
        print({k2: (round(v2, 4) if isinstance(v2, float) else v2) for k2, v2 in rows[-1].items()}, flush=True)
write_csv(os.path.join(DATA, "exact_enum_yield.csv"), rows)
write_csv(os.path.join(DATA, "exact_enum_vectors.csv"), vec_rows)
print("done", len(rows), "cells")
