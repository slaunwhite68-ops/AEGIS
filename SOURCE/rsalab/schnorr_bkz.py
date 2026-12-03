"""Phase 3: controlled LLL vs BKZ comparison on Schnorr's prime-number lattice, plus a
ground-truth relation census that is independent of any lattice algorithm.

Construction (identical to Phase 2, rsalab.schnorr_lattice.schnorr_relations_exact):
  rows b_i = (f(i) e_i | round(C ln p_i)), target t = (0,...,0 | round(C ln N)), C = floor(N^c),
  logarithms computed with Decimal at sufficient precision; all lattice data are exact integers.
Reduction methods compared on the SAME basis (same N, n, c, f):
  phase2_float_lll  original Phase-2 float64 LLL (rsalab.lattice.lll_float) -- known invalid when C ln p > 2^53
  phase2_int_lll    corrected Phase-2 exact integral LLL (rsalab.lattice.lll_int, delta=0.99)
  fplll_lll         fplll LLL (delta=0.99), established implementation (fpylll 0.6.4)
  fplll_bkz_<b>     fplll native BKZ (Schnorr-Euchner, unpruned), block size b, auto-abort, max_loops=8, after fplll LLL
CVP step for every method: the same exact rational Babai nearest-plane routine on the reduced basis,
applied to the same 13 targets per (key, f). Independent of reduction: fplll exact CVP (CVP.closest_vector)."""
import math, time, random, tracemalloc, resource, bisect
from math import gcd, log, log2
from decimal import Decimal, getcontext
import numpy as np
from fpylll import IntegerMatrix, LLL, BKZ, GSO, CVP
from .schnorr_lattice import first_primes, _smooth_exps, _gso_exact, _babai_exact
from .lattice import lll_int, lll_float

def build(N, n, c):
    P = first_primes(n); bits = N.bit_length(); prec = int((c*bits+60)/3.3)+20
    getcontext().prec = prec
    C = int(Decimal(N)**Decimal(c)) if c != 1.0 else N
    lnP = [int((Decimal(C)*Decimal(p).ln()).to_integral_value()) for p in P]
    lnN = int((Decimal(C)*Decimal(N).ln()).to_integral_value())
    return P, C, lnP, lnN

def basis(n, f, lnP):
    return [[(f[i] if j == i else 0) for j in range(n)] + [lnP[i]] for i in range(n)]

def targets(n, f, lnN, k, rng):
    T = [[0]*n + [lnN]]
    for _ in range(k):
        T.append([rng.choice((-1, 0, 1))*(f[i]//2) for i in range(n)] + [lnN])
    return T

def _log2_frac(x):
    return math.log2(x.numerator) - math.log2(x.denominator)

def metrics(B, gso=None):
    """GSO quality metrics from exact rational Gram-Schmidt (independent of the reducer)."""
    Bs, nr = gso if gso is not None else _gso_exact(B); n = len(B)
    lr = [0.5*_log2_frac(x) for x in nr]          # log2 ||b*_i||
    logdet = sum(lr)
    nb = [0.5*math.log2(sum(v*v for v in b)) for b in B]
    rhf = 2**((nb[0] - logdet/n)/n)
    slope = float(np.polyfit(np.arange(n), np.array(lr), 1)[0])
    return dict(log2_det=logdet, log2_b1=nb[0], root_hermite=rhf, log2_orth_defect=sum(nb)-logdet, gs_slope=slope,
                gs_profile=[round(x, 3) for x in lr])

def reduce(B, method):
    tracemalloc.start(); rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; t0 = time.perf_counter()
    if method == "phase2_float_lll":
        Rf, _ = lll_float(np.array(B, dtype=np.float64)); Rr = [[int(round(x)) for x in r] for r in Rf]
    elif method == "phase2_int_lll":
        Rr = lll_int(B)
    else:
        A = IntegerMatrix.from_matrix(B)
        LLL.reduction(A, delta=0.99)
        if method.startswith("fplll_bkz_"):
            beta = int(method.split("_")[-1])
            if beta < A.nrows:
                # fplll native BKZ (Schnorr-Euchner enumeration, no pruning). The fpylll 0.6.4 wheel ships
                # without fplll's default strategy file, so BKZ 2.0 pruning strategies are unavailable here.
                par = BKZ.Param(block_size=beta, max_loops=8, flags=BKZ.AUTO_ABORT | BKZ.MAX_LOOPS)
                BKZ.reduction(A, par)
        Rr = [[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)]
    dt = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    drss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - rss0
    return Rr, dict(time_s=dt, py_peak_kb=peak/1024, maxrss_growth_kb=drss)

def gram_det(B):
    """Exact Gram determinant det(B B^T) by fraction-free (Bareiss) elimination on integers.
    Equal values for two bases related by unimodular row operations (same lattice check)."""
    G = [[sum(a*b for a, b in zip(r1, r2)) for r2 in B] for r1 in B]; n = len(G); sign = 1; prev = 1
    for k in range(n-1):
        if G[k][k] == 0:
            sw = next((r for r in range(k+1, n) if G[r][k] != 0), None)
            if sw is None: return 0
            G[k], G[sw] = G[sw], G[k]; sign = -sign
        for i in range(k+1, n):
            for j in range(k+1, n):
                G[i][j] = (G[i][j]*G[k][k] - G[i][k]*G[k][j]) // prev
        prev = G[k][k]
    return sign*G[n-1][n-1]

def candidate(N, P, f, v):
    """Turn a lattice vector (first n coords = f(i) e_i) into (u, v, z) and test smoothness of z."""
    n = len(P); e = []
    for i in range(n):
        if v[i] % f[i] != 0: return None
        e.append(v[i] // f[i])
    u = 1; w = 1
    for i, ei in enumerate(e):
        if ei > 0: u *= P[i]**ei
        elif ei < 0: w *= P[i]**(-ei)
    if gcd(u*w, N) != 1: return None
    z = u - w*N
    if z == 0: return None
    ez, rem = _smooth_exps(z, P)
    return dict(e=e, u=u, v=w, z=z, log2_abs_z=math.log2(abs(z)), log2_u=math.log2(u), log2_v=math.log2(w),
                smooth=(rem == 1))

def babai_vec(Rr, t, gso=None):
    Bs, nr = gso if gso is not None else _gso_exact(Rr); cv = _babai_exact(Rr, Bs, nr, t)
    return [int(x) for x in cv]

def exact_cvp(B, t):
    A = IntegerMatrix.from_matrix(B); LLL.reduction(A, delta=0.99)
    return [int(x) for x in CVP.closest_vector(A, tuple(t))]

def dist2(v, t): return sum((a-b)**2 for a, b in zip(v, t))

def exact_topk(B, t, K, slack=1.6, prec=None):
    """The K lattice vectors closest to t, by exhaustive unpruned enumeration (fplll Enumeration with
    nr_solutions=K, MPFR GSO). This is the 'infinite block size' limit: no reducer + CVP heuristic can rank
    lattice vectors better than exact distance order. Radius chosen from the Gaussian heuristic for K points
    times `slack`, doubled until >= K solutions are found (or 6 doublings). Returns vectors sorted by distance."""
    # Numerics: the basis rows and the target have entries ~ C ln p (huge), but after reduction the basis
    # vectors are short. We therefore (1) reduce (LLL + BKZ-20), (2) subtract the exact rational Babai
    # vector w from t, so the shifted target t' = t - w has small entries, (3) enumerate around t' in
    # long-double GSO, and (4) add w back with exact integer arithmetic. Every returned vector is
    # re-measured exactly; the top-1 is checked against fplll's exact CVP in TESTS/test_phase3.py.
    from fpylll import GSO, Enumeration, EnumerationError
    A = IntegerMatrix.from_matrix(B); LLL.reduction(A, delta=0.99)
    n = A.nrows
    if n > 20: BKZ.reduction(A, BKZ.Param(block_size=20, max_loops=8, flags=BKZ.AUTO_ABORT | BKZ.MAX_LOOPS))
    Rr = [[A[i, j] for j in range(A.ncols)] for i in range(n)]
    w = babai_vec(Rr, t)
    tp = [a - b for a, b in zip(t, w)]
    M = GSO.Mat(A, float_type="ld"); M.update_gso()
    logdet = 0.5*sum(math.log(M.get_r(i, i)) for i in range(n))
    logVn = (n/2)*math.log(math.pi) - math.lgamma(n/2+1)
    r = max(math.exp((math.log(K) + logdet - logVn)/n)*slack, 1.05*math.sqrt(dist2(w, t)))
    tgt = M.from_canonical(tuple(float(x) for x in tp))
    sols = []
    for _ in range(8):
        enum = Enumeration(M, nr_solutions=K)
        try:
            sols = enum.enumerate(0, n, r*r, 0, target=tgt)
        except EnumerationError:
            sols = []
        if len(sols) >= K: break
        r *= 2**0.5
    out = {}
    for s in sols:
        coeffs = s[1] if isinstance(s[0], (int, float)) else s[0]
        x = [int(round(c)) for c in coeffs]
        v = tuple(w[j] + sum(x[i]*Rr[i][j] for i in range(n)) for j in range(A.ncols))
        out[v] = dist2(v, t)
    vs = sorted(out, key=out.get)
    return [list(v) for v in vs[:K]]

def smooth_density_simplex(x, P):
    """Shifted-simplex approximation (kept for the record; poor when ln x < sum ln p -- see
    data/phase3/smooth_density_validation.csv). Returns log10 of the local density."""
    n = len(P); h = 0.5*sum(math.log(p) for p in P); lx = math.log(x)
    ln_d = (math.log(n) + (n-1)*math.log(lx+h) - math.lgamma(n+1) - sum(math.log(math.log(p)) for p in P) - lx)
    return min(0.0, ln_d/math.log(10))

def smooth_density(x, P):
    """log10 of the probability that a random integer near x is P-smooth (P = all primes <= y), by the
    Hildebrand-Tenenbaum saddle-point estimate  Psi(x,y) ~ x^a zeta(a,y) / (a sqrt(2 pi phi2(a,y))),
    zeta(s,y) = prod_{p<=y} (1-p^-s)^-1, a solving sum ln p/(p^a - 1) = ln x; local density ~ a Psi/x.
    Hildebrand & Tenenbaum, Trans. AMS 296 (1986) 265-290. Validated against exact counts in
    exp_exact_enum_yield.py (smooth_density_validation.csv)."""
    lx = math.log(x)
    if lx <= math.log(P[-1]): return 0.0
    L = [math.log(p) for p in P]
    def g(a): return sum(l/math.expm1(a*l) for l in L) - lx
    lo, hi = 1e-9, 1.0
    while g(hi) > 0: hi *= 2
    for _ in range(64):
        mid = 0.5*(lo+hi)
        if g(mid) > 0: lo = mid
        else: hi = mid
    a = 0.5*(lo+hi)
    lnzeta = -sum(math.log1p(-math.exp(-a*l)) for l in L)
    phi2 = sum(l*l*math.exp(a*l)/math.expm1(a*l)**2 for l in L)
    lnPsi = a*lx + lnzeta - math.log(a) - 0.5*math.log(2*math.pi*phi2)
    ln_d = math.log(a) + lnPsi - lx
    return min(0.0, ln_d/math.log(10))

def matched_random_smooth(z_abs, P, m, rng):
    """Empirical null: number of P-smooth integers among m uniform draws from [0.875|z|, 1.125|z|]."""
    lo = max(2, (7*z_abs)//8); hi = max(lo+1, (9*z_abs)//8)
    return sum(_smooth_exps(rng.randrange(lo, hi+1), P)[1] == 1 for _ in range(m))

# ---------------- ground-truth census (no lattice involved) ----------------
def smooth_numbers(P, limit):
    out = [1]
    for p in P:
        new = []
        for x in out:
            y = x*p
            while y <= limit:
                new.append(y); y *= p
        out += new
    return sorted(out)

def census(N, P, X):
    """Every triple (u, v, z) with u = vN + z, u, v, |z| all P-smooth, 1 <= v <= X//N, 0 < |z| <= X,
    gcd(uv, N) = 1. Exhaustive: no lattice, no search heuristic."""
    Vmax = max(1, X//N)
    S = smooth_numbers(P, Vmax*N + X); Sset = set(S)
    Vs = [v for v in S if v <= Vmax]
    rels = []
    for v in Vs:
        i0 = bisect.bisect_left(S, max(1, v*N - X)); i1 = bisect.bisect_right(S, v*N + X)
        for u in S[i0:i1]:
            z = u - v*N
            if z != 0 and abs(z) in Sset and gcd(u*v, N) == 1:
                rels.append((u, v, z))
    return rels, len(S), len(Vs)

def census_box(N, P, X, V):
    """Every relation u = vN + z with u, v, |z| P-smooth, 1 <= v <= V, 0 < |z| <= X, gcd(uv, N) = 1.
    Memory O(Psi(X)): enumerates smooth v and smooth z and tests u by repeated gcd with prod(P).
    Agrees with census() when V = X//N (TESTS/test_phase3.py)."""
    M = 1
    for p in P: M *= p
    Z = smooth_numbers(P, X); Vs = smooth_numbers(P, V)
    rels = []
    for v in Vs:
        vN = v*N
        for zz in Z:
            for z in (zz, -zz):
                u = vN + z
                if u <= 0: continue
                x = u
                while x > 1:
                    g = gcd(x, M)
                    if g == 1: break
                    x //= g
                if x == 1 and gcd(u*v, N) == 1:
                    rels.append((u, v, z))
    return rels, len(Z), len(Vs)

def heuristic_R(N, P, X):
    """Heuristic count of relations with |z| <= X, v <= X/N (LATTICE_MATHEMATICS.md, eq. R)."""
    n = len(P); lnX = math.log(X); s = sum(math.log(math.log(p)) for p in P)
    lnR = (math.log(math.exp(0.5772156649)*math.log(P[-1])) + (2*n-1)*math.log(lnX)
           - math.lgamma(n+1) - math.lgamma(n) - 2*s - math.log(N))
    return math.exp(lnR)
