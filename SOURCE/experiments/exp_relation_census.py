import sys, os, time, csv, math, statistics, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "..", "..", "data", "phase3"); os.makedirs(DATA, exist_ok=True)
"""PHASE 3 / E3-B. Ground truth that does not depend on any lattice algorithm.

(1) Census: every relation u = vN + z with u, v, |z| smooth over the first n primes, 1 <= v <= V, 0 < |z| <= X,
    gcd(uv, N) = 1 (rsalab.schnorr_bkz.census_box, exhaustive). Compared with n + 2 (needed for a dependency)
    and with the independence prediction  E = 2 * sum_{v} sum_{z} dens(vN)  (HT density).
(2) Position of every true relation in Schnorr's lattice (same n, c = 1, random permutation f): its exact
    distance to the target, its distance relative to the exact CVP distance, and its rank estimated by the
    Gaussian heuristic, log10 #{lattice points closer} ~ log10( V_n d^n / det ). The heuristic is checked
    against exact enumeration in exact_enum_yield.csv (distance of the K-th closest point).
    If true relations sit at ranks far beyond any feasible enumeration, reduction quality cannot reach them.
Usage: python SOURCE/experiments/exp_relation_census.py"""
from rsalab import keygen
from rsalab import schnorr_bkz as S

def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: r.get(k, "") for k in keys})

def log_ball(n, r): return (n/2)*math.log(math.pi) - math.lgamma(n/2+1) + n*math.log(r)

GRID = [  # (bits, n, log2 V, X rule)
    (32, 10, 4, "N"), (32, 12, 4, "N"), (32, 10, 8, "sqrtN*2^8"), (32, 12, 8, "sqrtN*2^8"),
    (36, 10, 4, "sqrtN*2^8"), (36, 12, 4, "sqrtN*2^8"), (40, 12, 4, "sqrtN*2^8"),
]
REPS = 2
rng = random.SystemRandom()
rows = []; rel_rows = []
for bits, n, lv, xr in GRID:
    for rep in range(REPS):
        N = keygen.challenge(bits); P, C, lnP, lnN = S.build(N, n, 1.0)
        X = N if xr == "N" else (math.isqrt(N) << 8); V = 2**lv
        t0 = time.perf_counter(); rels, nZ, nV = S.census_box(N, P, X, V); tc = time.perf_counter() - t0
        # independence prediction: each (v, +/-z) pair hits a smooth u with probability dens(vN)
        Vs = S.smooth_numbers(P, V)
        E = 2*nZ*sum(10**S.smooth_density(v*N, P) for v in Vs)
        f = list(range(1, n+1)); rng.shuffle(f); B = S.basis(n, f, lnP); t = [0]*n + [lnN]
        cv = S.exact_cvp(B, t); dcvp = math.sqrt(S.dist2(cv, t))
        logdet = 0.5*math.log(S.gram_det(B))
        ranks = []; dr = []
        for (u, v, z) in rels:
            e = [0]*n; uu, vv = u, v
            for i, p in enumerate(P):
                while uu % p == 0: uu //= p; e[i] += 1
                while vv % p == 0: vv //= p; e[i] -= 1
            vec = [f[i]*e[i] for i in range(n)] + [sum(e[i]*lnP[i] for i in range(n))]
            d = math.sqrt(S.dist2(vec, t)); lr = (log_ball(n, d) - logdet)/math.log(10)
            ranks.append(lr); dr.append(d/dcvp)
            rel_rows.append(dict(bits=bits, n=n, log2_V=lv, X_rule=xr, rep=rep, u=u, v=v, z=z, log2_abs_z=math.log2(abs(z)),
                                 log2_abs_z_over_log2N=math.log2(abs(z))/math.log2(N), lattice_dist=d, exact_cvp_dist=dcvp,
                                 dist_over_cvp=d/dcvp, log10_rank_GH=lr))
        rows.append(dict(bits=bits, n=n, p_n=P[-1], log2_V=lv, X_rule=xr, log2_X=math.log2(X), rep=rep, z_list_size=nZ, v_count=nV,
                         relations_exist=len(rels), needed=n+2, enough=len(rels) >= n+2, expected_independent_HT=E,
                         census_time_s=tc, exact_cvp_dist=dcvp,
                         min_dist_over_cvp=(min(dr) if dr else ""), median_dist_over_cvp=(statistics.median(dr) if dr else ""),
                         min_log10_rank=(min(ranks) if ranks else ""), median_log10_rank=(statistics.median(ranks) if ranks else "")))
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in rows[-1].items()}, flush=True)
write_csv(os.path.join(DATA, "relation_census.csv"), rows)
write_csv(os.path.join(DATA, "census_relations_detail.csv"), rel_rows)
print("done")
