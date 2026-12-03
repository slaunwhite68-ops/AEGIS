"""GF(2) linear algebra shared by SIQS and GNFS.

Rows are relations, columns are primes / ideals / characters. Both solvers return *left* dependencies:
sets of row indices whose rows XOR to zero.

* gauss_dependencies  — dense bit-packed Gaussian elimination (rows as Python ints); exact, O(r^2 c / w).
* wiedemann_dependencies — scalar Wiedemann (Berlekamp–Massey over GF(2)) on the sparse transpose; the
  sparse "black-box" method that scales to large matrices in principle. Probabilistic: each successful
  trial yields one kernel vector; every vector is checked before it is returned.
"""
import random
import time


def gauss_dependencies(rows, ncols, max_deps=64):
    """rows: list of int bitmasks (bit j = column j). Returns list of lists of row indices."""
    n = len(rows)
    work = list(rows)
    hist = [1 << i for i in range(n)]          # which original rows make up each working row
    pivot_of_col = {}
    for i in range(n):
        r = work[i]
        h = hist[i]
        while r:
            low = r & -r
            col = low.bit_length() - 1
            j = pivot_of_col.get(col)
            if j is None:
                pivot_of_col[col] = i
                break
            r ^= work[j]
            h ^= hist[j]
        work[i] = r
        hist[i] = h
    deps = []
    for i in range(n):
        if work[i] == 0:
            h = hist[i]
            deps.append([k for k in range(h.bit_length()) if (h >> k) & 1])
            if len(deps) >= max_deps:
                break
    return deps


def _berlekamp_massey_gf2(s):
    """Minimal connection polynomial of a GF(2) sequence s (list of 0/1). Returns list C, C[0]=1."""
    n = len(s)
    C = [1] + [0] * n
    B = [1] + [0] * n
    L, m = 0, 1
    for i in range(n):
        d = s[i]
        for j in range(1, L + 1):
            d ^= C[j] & s[i - j]
        if d == 0:
            m += 1
        elif 2 * L <= i:
            T = C[:]
            for j in range(m, n + 1):
                C[j] ^= B[j - m]
            L = i + 1 - L
            B = T
            m = 1
        else:
            for j in range(m, n + 1):
                C[j] ^= B[j - m]
            m += 1
    return C[:L + 1], L


def wiedemann_dependencies(rows, ncols, max_deps=16, max_trials=200, seed=None, time_limit=600.0):
    """Find x (over relations) with sum_i x_i rows_i = 0, i.e. A x = 0 for A = M^T (ncols x nrows).
    A is applied as a black box through the column lists of the sparse matrix."""
    rng = random.Random(seed)
    nr = len(rows)
    # column-major sparse form of A = M^T: A_row[c] = bitmask over relations having column c
    A = [0] * ncols
    for i, r in enumerate(rows):
        while r:
            low = r & -r
            A[low.bit_length() - 1] |= (1 << i)
            r ^= low

    def apply(v):                       # A v (vector over relations) -> vector over columns, then lift to n=nr
        out = 0
        for c in range(ncols):
            if bin(A[c] & v).count("1") & 1:
                out |= (1 << c)
        return out

    # make it square n x n with n = nr by padding A with zero rows (columns ncols..nr-1 are zero)
    def apply_sq(v):
        return apply(v)

    deps = []
    seen = set()
    t0 = time.perf_counter()
    stats = dict(trials=0, matvecs=0)
    while len(deps) < max_deps and stats["trials"] < max_trials and time.perf_counter() - t0 < time_limit:
        stats["trials"] += 1
        v = rng.getrandbits(nr)
        u = rng.getrandbits(nr)
        seq = []
        w = v
        for _ in range(2 * nr + 2):
            seq.append(bin(u & w).count("1") & 1)
            w = apply_sq(w)
            stats["matvecs"] += 1
        C, L = _berlekamp_massey_gf2(seq)
        # minimal polynomial P(x) = x^L C(1/x): coefficients p_k = C[L-k]
        P = [C[L - k] for k in range(L + 1)]
        # factor out x^t: P = x^t Q with Q(0)=1
        t = 0
        while t <= L and P[t] == 0:
            t += 1
        if t > L:
            continue
        Q = P[t:]
        # w = Q(A) v  (Horner)
        w = 0
        for coef in reversed(Q):
            w = apply_sq(w)
            stats["matvecs"] += 1
            if coef:
                w ^= v
        if w == 0:
            continue
        # A^j w = 0 for some j <= t+1 (if projection captured the minimal polynomial); find kernel vector
        prev = w
        cur = apply_sq(w)
        stats["matvecs"] += 1
        steps = 0
        while cur != 0 and steps <= t + 2:
            prev, cur = cur, apply_sq(cur)
            stats["matvecs"] += 1
            steps += 1
        if cur != 0:
            continue
        x = prev
        if x == 0 or x in seen or apply(x) != 0:
            continue
        seen.add(x)
        deps.append([k for k in range(x.bit_length()) if (x >> k) & 1])
    wiedemann_dependencies.last_stats = stats
    return deps
