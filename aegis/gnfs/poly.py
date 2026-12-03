"""Polynomial arithmetic and GNFS polynomial selection.

Polynomials are lists of ints, lowest degree first. All selections are monic (leading coefficient 1),
which keeps the algebraic side free of projective roots and simplifies the square root.

Selection method: base-m (Buhler–Lenstra–Pomerance). For several m near N^(1/d) we write N in base m with
balanced digits, keep monic candidates, and rank them by an estimate of the average log-size of the
algebraic norm plus Murphy's alpha (root property). This is a textbook method, not an optimised
(Kleinjung / Murphy–Montgomery) selector — see docs/aegis/GNFS_VS_SIQS.md.
"""
import math
import random


# ----------------------------------------------------------------- integer polynomials
def strip(a):
    while len(a) > 1 and a[-1] == 0:
        a = a[:-1]
    return a


def evalp(f, x):
    r = 0
    for c in reversed(f):
        r = r * x + c
    return r


def homog(f, a, b):
    """F(a,b) = b^d f(a/b)."""
    d = len(f) - 1
    r = 0
    bp = 1
    ap = [1]
    for _ in range(d):
        ap.append(ap[-1] * a)
    for i in range(d, -1, -1):
        r += f[i] * ap[i] * bp
        bp *= b
    return r


def deriv(f):
    return [i * f[i] for i in range(1, len(f))] or [0]


def mulmod_monic(a, b, f, mod=None):
    """(a*b) mod f in Z[x] (or (Z/mod)[x]); f monic."""
    d = len(f) - 1
    prod = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                prod[i + j] += x * y
    for k in range(len(prod) - 1, d - 1, -1):
        c = prod[k]
        if c:
            for j in range(d):
                prod[k - d + j] -= c * f[j]
            prod[k] = 0
    out = prod[:d] + [0] * max(0, d - len(prod))
    if mod:
        out = [x % mod for x in out]
    return out


# ----------------------------------------------------------------- GF(p) polynomials
def pmod(a, p):
    return strip([x % p for x in a])


def pdivmod(a, b, p):
    a = pmod(a, p)
    b = pmod(b, p)
    if b == [0]:
        raise ZeroDivisionError
    inv = pow(b[-1], -1, p)
    q = [0] * max(1, len(a) - len(b) + 1)
    while len(a) >= len(b) and a != [0]:
        c = a[-1] * inv % p
        k = len(a) - len(b)
        q[k] = c
        for i, y in enumerate(b):
            a[i + k] = (a[i + k] - c * y) % p
        a = strip(a)
        if len(a) - 1 < len(b) - 1:
            break
    return strip(q), a


def pgcd(a, b, p):
    a, b = pmod(a, p), pmod(b, p)
    while b != [0]:
        a, b = b, pdivmod(a, b, p)[1]
    if a != [0]:
        inv = pow(a[-1], -1, p)
        a = [x * inv % p for x in a]
    return a


def pmulmod(a, b, f, p):
    prod = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                prod[i + j] += x * y
    return pdivmod(prod, f, p)[1]


def ppowmod(base, e, f, p):
    r = [1]
    b = pdivmod(base, f, p)[1]
    while e:
        if e & 1:
            r = pmulmod(r, b, f, p)
        b = pmulmod(b, b, f, p)
        e >>= 1
    return r


def roots_mod_p(f, p, rng=random):
    """All roots of f modulo prime p (Cantor–Zassenhaus equal-degree splitting)."""
    fp = pmod(f, p)
    if fp == [0]:
        return list(range(p))
    if p < 50:
        return [r for r in range(p) if evalp(f, r) % p == 0]
    xp = ppowmod([0, 1], p, fp, p)
    g = pgcd(fp, strip([(xp[i] if i < len(xp) else 0) - (1 if i == 1 else 0) for i in range(max(len(xp), 2))]), p)
    out = []

    def split(h):
        if len(h) - 1 == 0:
            return
        if len(h) - 1 == 1:
            out.append((-h[0]) * pow(h[1], -1, p) % p)
            return
        while True:
            a = rng.randrange(p)
            w = ppowmod([a, 1], (p - 1) // 2, h, p)
            w = strip([(w[0] - 1) % p] + w[1:]) if w else [p - 1]
            d = pgcd(h, w, p)
            if 0 < len(d) - 1 < len(h) - 1:
                split(d)
                split(pdivmod(h, d, p)[0])
                return

    split(g)
    return sorted(out)


def is_irreducible_mod_p(f, p):
    """Distinct-degree test: f (degree d) irreducible over GF(p) iff gcd(f, x^{p^i}-x)=1 for i<=d/2
    and x^{p^d} = x mod f."""
    fp = pmod(f, p)
    d = len(fp) - 1
    if d != len(f) - 1:
        return False
    xpi = [0, 1]
    for i in range(1, d + 1):
        xpi = ppowmod(xpi, p, fp, p)
        if i <= d // 2:
            g = pgcd(fp, strip([(xpi[j] if j < len(xpi) else 0) - (1 if j == 1 else 0) for j in range(max(len(xpi), 2))]), p)
            if len(g) > 1:
                return False
    return strip(xpi) == [0, 1]


# ----------------------------------------------------------------- selection
def alpha_estimate(f, primes=(2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47)):
    """Murphy's alpha for squarefree-ish roots: sum_p (1/(p-1) - r_p * p/(p^2-1)) log p (simplified)."""
    a = 0.0
    for p in primes:
        r = len(roots_mod_p(f, p))
        a += (1.0 / (p - 1) - r * p / (p * p - 1)) * math.log(p)
    return a


def base_m_candidates(N, d, count=40):
    m0 = int(round(N ** (1.0 / d))) if N.bit_length() < 1000 else None
    # exact integer d-th root
    lo, hi = 1, 1 << (N.bit_length() // d + 2)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid ** d <= N:
            lo = mid
        else:
            hi = mid - 1
    m0 = lo
    out = []
    for delta in range(0, count):
        m = m0 - delta
        digits = []
        x = N
        for _ in range(d + 1):
            x, r = divmod(x, m)
            if r > m // 2:
                r -= m
                x += 1
            digits.append(r)
        if x != 0:
            continue
        f = strip(digits)
        if len(f) - 1 != d or f[-1] != 1:
            continue
        out.append((m, f))
    return out


def lognorm_score(f, A, Bmax, samples=24):
    """Mean of log|F(a,b)| over a grid covering the sieve region a in [-A, A], b in [1, Bmax] (a crude,
    unskewed stand-in for Murphy's E score; smaller is better)."""
    tot, n = 0.0, 0
    for i in range(samples):
        a = int(-A + (2 * A) * (i + 0.5) / samples)
        for j in range(1, samples + 1):
            b = max(1, int(Bmax * j / samples))
            v = abs(homog(f, a, b))
            tot += math.log(v + 1)
            n += 1
    return tot / n


def select_polynomial(N, d=None, method="maxcoef", A=None, Bmax=None, count=None):
    """Monic base-m selection. method="maxcoef" (default, used for all Phase-4 measurements: log max|c_i| + alpha
    over 40 candidates) or "lognorm" (EXPERIMENTAL, not benchmarked: mean log|F(a,b)| over the expected sieve region
    + alpha over 400 candidates). E4-A found large per-modulus variation in sieve cost that neither score explains;
    non-monic/skewed selection with a proper Murphy E score is future work."""
    bits = N.bit_length()
    d = d or (3 if bits < 200 else 5)
    best = None
    if method == "lognorm":
        A = A or (1 << 12)
        Bmax = Bmax or max(64, A // 4)
    for m, f in base_m_candidates(N, d, count or (40 if method == "maxcoef" else 400)):
        if evalp(f, m) != N:
            continue
        # irreducibility over Q: irreducible mod some prime (f monic, so mod-p irreducibility suffices)
        irr = any(is_irreducible_mod_p(f, p) for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53))
        if not irr:
            continue
        a = alpha_estimate(f)
        if method == "maxcoef":
            size = math.log(max(abs(c) for c in f) + 1)
        else:
            size = lognorm_score(f, A, Bmax)
        score = size + a
        if best is None or score < best[0]:
            best = (score, m, f, a)
    if best is None:
        raise RuntimeError("no irreducible monic base-m polynomial found")
    return dict(m=best[1], f=best[2], degree=d, alpha=best[3], score=best[0], method=method)


def inert_primes(f, start, count, congruent3mod4=True):
    """Primes p >= start with f irreducible mod p (and p = 3 mod 4 when requested)."""
    from math import isqrt
    out = []
    p = start | 1
    while len(out) < count:
        if all(p % q for q in range(3, isqrt(p) + 1, 2)) and (not congruent3mod4 or p % 4 == 3):
            if is_irreducible_mod_p(f, p):
                out.append(p)
        p += 2
    return out
