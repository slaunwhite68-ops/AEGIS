"""Factor bases, line sieve, special-q lattice sieve and relation verification for the GNFS.

A relation is a coprime pair (a, b), b > 0, such that
  rational norm  R = a - b m        is B_r-smooth (allowing one large prime < LP_r),
  algebraic norm A = b^d f(a/b)     is B_a-smooth (allowing one large prime < LP_a; in the lattice sieve the
                                     special-q is a further known factor).
Algebraic primes are recorded as ideals (p, r) with r = a b^{-1} mod p (valid because f is monic and
gcd(a, b) = 1, so p | F(a, b) implies p does not divide b).
"""
import math
import time
from math import gcd

import numpy as np

from .poly import roots_mod_p, homog, evalp


def primes_upto(n):
    s = np.ones(n + 1, dtype=bool)
    s[:2] = False
    for i in range(2, int(n ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return np.nonzero(s)[0].tolist()


class FactorBase:
    def __init__(self, f, m, Br, Ba, n_qc=32, lp_mult=30):
        self.f, self.m, self.Br, self.Ba = f, m, Br, Ba
        self.rat = [(p, m % p) for p in primes_upto(Br)]
        self.alg = []
        for p in primes_upto(Ba):
            for r in roots_mod_p(f, p):
                self.alg.append((p, r))
        self.LPr = lp_mult * Br
        self.LPa = lp_mult * Ba
        # quadratic characters: primes above the large-prime bound with simple roots
        self.qc = []
        fd = [i * f[i] for i in range(1, len(f))]
        p = max(self.LPa, self.LPr) + 1
        while len(self.qc) < n_qc:
            p += 1
            if all(p % q for q in range(2, int(p ** 0.5) + 1)):
                for s in roots_mod_p(f, p):
                    if evalp(fd, s) % p and len(self.qc) < n_qc:
                        self.qc.append((p, s))
        self.rp = np.array([p for p, _ in self.rat], dtype=np.int64)
        self.rr = np.array([r for _, r in self.rat], dtype=np.int64)
        self.ap = np.array([p for p, _ in self.alg], dtype=np.int64)
        self.ar = np.array([r for _, r in self.alg], dtype=np.int64)
        self.rlog = np.log2(self.rp).astype(np.float32)
        self.alog = np.log2(self.ap).astype(np.float32)


def _is_prime_small(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def factor_relation(a, b, fb, special=None):
    """Trial-factor both norms. Returns relation dict or None. special = (q, s) ideal known to divide."""
    if b <= 0 or gcd(a, b) != 1:
        return None
    R = a - b * fb.m
    F = homog(fb.f, a, b)
    if R == 0 or F == 0:
        return None
    rat = {}
    x = abs(R)
    idx = np.nonzero(((a - b * fb.rr) % fb.rp) == 0)[0]
    for i in idx.tolist():
        p = int(fb.rp[i])
        while x % p == 0:
            x //= p
            rat[p] = rat.get(p, 0) + 1
    if x != 1:
        if x < fb.LPr and x > fb.Br and _is_prime_small(x):
            rat[x] = rat.get(x, 0) + 1
        else:
            return None
    alg = {}
    y = abs(F)
    if special:
        q, s = special
        while y % q == 0:
            y //= q
            alg[(q, s)] = alg.get((q, s), 0) + 1
    idx = np.nonzero(((a - b * fb.ar) % fb.ap) == 0)[0]
    for i in idx.tolist():
        p, r = int(fb.ap[i]), int(fb.ar[i])
        while y % p == 0:
            y //= p
            alg[(p, r)] = alg.get((p, r), 0) + 1
    if y != 1:
        if y < fb.LPa and y > fb.Ba and _is_prime_small(y):
            r = a * pow(b, -1, y) % y
            alg[(y, r)] = alg.get((y, r), 0) + 1
        else:
            return None
    return dict(a=a, b=b, neg=R < 0, rat=rat, alg=alg)


def _log2_abs(x):
    return np.log2(np.abs(x) + 1.0)


def line_sieve(fb, b_from, b_to, A, slack=4.0, stats=None):
    """Classical line sieve over a in [-A, A) for each b in [b_from, b_to)."""
    rels = []
    f = fb.f
    d = len(f) - 1
    a_vals = np.arange(-A, A, dtype=np.float64)
    small = 20
    rsel = [i for i in range(len(fb.rat)) if fb.rat[i][0] >= small]
    asel = [i for i in range(len(fb.alg)) if fb.alg[i][0] >= small]
    Lr = math.log2(fb.LPr) + slack
    La = math.log2(fb.LPa) + slack
    for b in range(b_from, b_to):
        S_r = np.zeros(2 * A, dtype=np.float32)
        S_a = np.zeros(2 * A, dtype=np.float32)
        st = (b * fb.rr + A) % fb.rp
        for i in rsel:
            S_r[st[i]::fb.rp[i]] += fb.rlog[i]
        st = (b * fb.ar + A) % fb.ap
        for i in asel:
            S_a[st[i]::fb.ap[i]] += fb.alog[i]
        nr = _log2_abs(a_vals - b * float(fb.m))
        Fa = np.zeros_like(a_vals)
        for k in range(d, -1, -1):
            Fa = Fa * a_vals + f[k] * float(b) ** (d - k)
        na = _log2_abs(Fa)
        cand = np.nonzero((S_r >= nr - Lr) & (S_a >= na - La))[0]
        if stats is not None:
            stats["lines"] = stats.get("lines", 0) + 1
            stats["candidates"] = stats.get("candidates", 0) + len(cand)
        for i in cand.tolist():
            rel = factor_relation(int(i - A), b, fb)
            if rel:
                rels.append(rel)
    return rels


def reduce_lattice(q, s):
    """Gauss-reduce the basis {(q,0), (s,1)} of {(a,b): a = b s mod q}."""
    u = (q, 0)
    v = (s, 1)
    def n2(w): return w[0] * w[0] + w[1] * w[1]
    if n2(u) < n2(v):
        u, v = v, u
    while True:
        mu = round((u[0] * v[0] + u[1] * v[1]) / n2(v))
        u = (u[0] - mu * v[0], u[1] - mu * v[1])
        if n2(u) >= n2(v):
            return v, u
        u, v = v, u


def lattice_sieve(fb, q, s, I, J, slack=4.0, stats=None):
    """Special-q lattice sieve: points (a,b) = i*u + j*v with i in [-I, I), j in [1, J]."""
    (u0, u1), (v0, v1) = reduce_lattice(q, s)
    rels = []
    f = fb.f
    d = len(f) - 1
    ii = np.arange(-I, I, dtype=np.int64)
    small = 20
    Lr = math.log2(fb.LPr) + slack
    La = math.log2(fb.LPa) + slack + math.log2(q)
    def prep(P, Rt, logs):
        U = (u0 - Rt * u1) % P
        V = (v0 - Rt * v1) % P
        ok = (U != 0) & (P >= small)
        Uinv = np.zeros_like(P)
        for k in np.nonzero(ok)[0].tolist():
            Uinv[k] = pow(int(U[k]), -1, int(P[k]))
        coef = (V * Uinv) % P
        return np.nonzero(ok)[0].tolist(), coef
    rsel, rcoef = prep(fb.rp, fb.rr, fb.rlog)
    asel, acoef = prep(fb.ap, fb.ar, fb.alog)
    for j in range(1, J + 1):
        S_r = np.zeros(2 * I, dtype=np.float32)
        S_a = np.zeros(2 * I, dtype=np.float32)
        st = (I - j * rcoef) % fb.rp
        for k in rsel:
            S_r[st[k]::fb.rp[k]] += fb.rlog[k]
        st = (I - j * acoef) % fb.ap
        for k in asel:
            S_a[st[k]::fb.ap[k]] += fb.alog[k]
        a = (ii * u0 + j * v0).astype(np.float64)
        b = (ii * u1 + j * v1).astype(np.float64)
        nr = _log2_abs(a - b * float(fb.m))
        Fa = np.zeros_like(a)
        bp = np.ones_like(a)
        # homogeneous evaluation
        Fa = np.zeros_like(a)
        for k in range(d, -1, -1):
            Fa = Fa * a + f[k] * b ** (d - k) if False else Fa
        Fa = sum(f[k] * a ** k * b ** (d - k) for k in range(d + 1))
        na = _log2_abs(Fa)
        cand = np.nonzero((S_r >= nr - Lr) & (S_a + math.log2(q) >= na - La + math.log2(q)))[0]
        if stats is not None:
            stats["lines"] = stats.get("lines", 0) + 1
            stats["candidates"] = stats.get("candidates", 0) + len(cand)
        for k in cand.tolist():
            A_ = int(ii[k]) * u0 + j * v0
            B_ = int(ii[k]) * u1 + j * v1
            if B_ < 0:
                A_, B_ = -A_, -B_
            if B_ == 0:
                continue
            rel = factor_relation(A_, B_, fb, special=(q, s))
            if rel:
                rels.append(rel)
    return rels
