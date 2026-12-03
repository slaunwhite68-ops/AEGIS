"""Self-Initialising Quadratic Sieve (SIQS) with the single-large-prime variation.

Reference algorithm: Contini, "Factoring integers with the self-initializing quadratic sieve" (1997);
Knuth–Schroeppel multiplier selection. Pure Python + numpy sieve arrays. The sieve, Gray-code polynomial
switching and the solution updates are vectorised over the factor base; trial division of candidates is
done only by primes whose roots match the candidate position.

Input: N only. Output dict with the factor pair (verified by multiplication) and run statistics.
"""
import math
import random
import time
import tracemalloc
from math import gcd, isqrt, log

import numpy as np

from ..gnfs.linalg import gauss_dependencies


def _primes_upto(n):
    s = np.ones(n + 1, dtype=bool)
    s[:2] = False
    for i in range(2, isqrt(n) + 1):
        if s[i]:
            s[i * i::i] = False
    return np.nonzero(s)[0].tolist()


def _sqrt_mod(n, p):
    n %= p
    if p == 2 or n == 0:
        return n
    if p % 4 == 3:
        return pow(n, (p + 1) // 4, p)
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m, c, t, r = s, pow(z, q, p), pow(n, q, p), pow(n, (q + 1) // 2, p)
    while t != 1:
        i, t2 = 0, t
        while t2 != 1:
            t2 = t2 * t2 % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m, c, t, r = i, b * b % p, t * b * b % p, r * b % p
    return r


def _params(digits):
    # (factor-base size, half sieve length M, large-prime multiplier); tuned on this machine, see benchmark
    table = [(20, 120, 1 << 13), (25, 180, 1 << 13), (30, 260, 1 << 14), (35, 400, 1 << 14), (40, 600, 1 << 15),
             (45, 900, 1 << 15), (50, 1300, 1 << 16), (55, 1900, 1 << 16), (60, 2600, 1 << 16), (70, 4500, 1 << 17)]
    for d, F, M in table:
        if digits <= d:
            return F, M
    return table[-1][1], table[-1][2]


def _multiplier(N):
    best, bk = -1e9, 1
    small = _primes_upto(200)
    for k in (1, 3, 5, 7, 11, 13, 15, 17, 19, 21, 23, 29, 31, 33, 35, 37, 39, 41, 43, 47):
        kN = k * N
        score = -0.5 * log(k)
        if kN % 8 == 1:
            score += 2 * log(2)
        elif kN % 8 == 5:
            score += log(2)
        elif kN % 4 == 3:
            score += 0.5 * log(2)
        for p in small[1:]:
            if k % p == 0:
                score += log(p) / p
            elif pow(kN % p, (p - 1) // 2, p) == 1:
                score += 2 * log(p) / (p - 1)
        if score > best:
            best, bk = score, k
    return bk


def siqs(N, F=None, M=None, lp_mult=60, max_time=3600.0, seed=None):
    t0 = time.perf_counter()
    tracemalloc.start()
    rng = random.Random(seed)
    stats = dict(algorithm="SIQS", bits=N.bit_length(), polys=0, a_values=0, candidates=0, fulls=0,
                 partials=0, combined=0)
    for p in _primes_upto(1000):
        if N % p == 0 and N != p:
            return dict(factor=(p, N // p), status="small_factor", **stats)
    r = isqrt(N)
    if r * r == N:
        return dict(factor=(r, r), status="square", **stats)
    digits = len(str(N))
    F0, M0 = _params(digits)
    F = F or F0
    M = M or M0
    k = _multiplier(N)
    kN = k * N
    # factor base
    fb, roots = [], []
    for p in _primes_upto(60 * F + 1000):
        if p == 2:
            fb.append(2)
            roots.append(1 if kN % 2 else 0)
        elif kN % p == 0:
            fb.append(p)
            roots.append(0)
        elif pow(kN % p, (p - 1) // 2, p) == 1:
            fb.append(p)
            roots.append(_sqrt_mod(kN, p))
        if len(fb) >= F:
            break
    P = np.array(fb, dtype=np.int64)
    T = np.array(roots, dtype=np.int64)
    LOG = np.array([int(round(log(p) * 1.4426950408889634 * 2)) for p in fb], dtype=np.int32)  # 2*log2 units
    pmax = fb[-1]
    LP = lp_mult * pmax
    stats.update(multiplier=k, fb_size=len(fb), M=M, pmax=pmax, lp_bound=LP)
    small_cut = 30                                   # small-prime variation: do not sieve p < 30
    sieve_idx = [i for i, p in enumerate(fb) if p >= small_cut and kN % p]
    # threshold in 2*log2 units: log2(M*sqrt(kN/2)) minus slack for skipped small primes + large prime
    target = 2 * (math.log2(M) + 0.5 * math.log2(kN / 2))
    thresh = int(target - 2 * math.log2(LP) - 2 * 6)
    need = len(fb) + 12
    rels = []          # (v, exps dict, extra_Y)
    partial = {}       # large prime -> (v, exps)
    # A selection: s primes from the factor base around target size
    target_A = isqrt(2 * kN) // M
    lo_i = max(2, len(fb) // 4)
    hi_i = max(lo_i + 4, len(fb) // 2 + 2)
    pool = [i for i in range(lo_i, hi_i) if kN % fb[i]]
    avg = sum(math.log(fb[i]) for i in pool) / len(pool)
    s = max(2, int(round(math.log(target_A) / avg)))
    used_A = set()
    sieve = np.zeros(2 * M, dtype=np.int32)
    while len(rels) < need:
        if time.perf_counter() - t0 > max_time:
            tracemalloc.stop()
            return dict(factor=None, status="timeout", wall_s=time.perf_counter() - t0, relations=len(rels), **stats)
        # --- choose A
        for _ in range(100):
            qs_ = sorted(rng.sample(pool, s - 1))
            A0 = 1
            for i in qs_:
                A0 *= fb[i]
            want = target_A // A0
            best = min((i for i in pool if i not in qs_), key=lambda i: abs(fb[i] - want))
            qs_ = sorted(qs_ + [best])
            A = A0 * fb[best]
            if A not in used_A:
                break
        used_A.add(A)
        stats["a_values"] += 1
        qset = set(qs_)
        # --- B_l values
        Bl = []
        for i in qs_:
            q = fb[i]
            Aq = A // q
            g = roots[i] * pow(Aq % q, -1, q) % q
            if g > q // 2:
                g = q - g
            Bl.append(Aq * g)
        b = sum(Bl)
        assert (b * b - kN) % A == 0
        # --- per-prime data (vectorised)
        mask = np.array([i not in qset and kN % fb[i] != 0 for i in range(len(fb))])
        Amod = np.array([A % p for p in fb], dtype=np.int64)
        ainv = np.zeros(len(fb), dtype=np.int64)
        for i in range(len(fb)):
            if mask[i]:
                ainv[i] = pow(int(Amod[i]), -1, fb[i])
        Bainv2 = [(2 * (np.array([Bv % p for p in fb], dtype=np.int64)) * ainv) % P for Bv in Bl]
        bmod = np.array([b % p for p in fb], dtype=np.int64)
        s1 = (ainv * ((T - bmod) % P) + M) % P
        s2 = (ainv * ((-T - bmod) % P) + M) % P
        nb = 1 << (s - 1)
        for j in range(nb):
            if j > 0:
                # Gray code step: v = index of lowest set bit of j, sign from the next bit
                v = (j & -j).bit_length() - 1
                sign = 1 if ((j >> (v + 1)) & 1) else -1   # b_new = b + 2*sign*... per Contini
                if sign > 0:
                    b = b + 2 * Bl[v]
                    s1 = (s1 - Bainv2[v]) % P
                    s2 = (s2 - Bainv2[v]) % P
                else:
                    b = b - 2 * Bl[v]
                    s1 = (s1 + Bainv2[v]) % P
                    s2 = (s2 + Bainv2[v]) % P
            stats["polys"] += 1
            c = (b * b - kN) // A
            sieve[:] = 0
            for i in sieve_idx:
                if not mask[i]:
                    continue
                p = fb[i]
                lg = LOG[i]
                sieve[s1[i]::p] += lg
                if s2[i] != s1[i]:
                    sieve[s2[i]::p] += lg
            hits = np.nonzero(sieve >= thresh)[0]
            for pos in hits.tolist():
                stats["candidates"] += 1
                x = pos - M
                g = (A * x + 2 * b) * x + c            # Q = A*g, v = A x + b
                v = A * x + b
                exps = {}
                if g < 0:
                    exps[-1] = 1
                    g = -g
                if g == 0:
                    continue
                for i in qs_:
                    exps[fb[i]] = exps.get(fb[i], 0) + 1
                # candidate divisors: primes whose roots match pos, plus non-sieved small primes
                mpos = ((pos - s1) % P == 0) | ((pos - s2) % P == 0)
                cand_idx = np.nonzero(mpos)[0].tolist()
                for i, p in enumerate(fb):
                    if p >= small_cut:
                        break
                    if i not in cand_idx:
                        cand_idx.append(i)
                for i in cand_idx:
                    p = fb[i]
                    while g % p == 0:
                        g //= p
                        exps[p] = exps.get(p, 0) + 1
                if g == 1:
                    rels.append((v, exps, 1))
                    stats["fulls"] += 1
                elif g < LP and g > pmax:
                    stats["partials"] += 1
                    if g in partial:
                        v2, e2 = partial.pop(g)
                        e = dict(exps)
                        for p_, k_ in e2.items():
                            e[p_] = e.get(p_, 0) + k_
                        inv = pow(g, -1, N) if gcd(g, N) == 1 else None
                        if inv is None:
                            tracemalloc.stop()
                            return dict(factor=(gcd(g, N), N // gcd(g, N)), status="lucky_gcd", **stats)
                        rels.append((v * v2 % N, e, g))
                        stats["combined"] += 1
                    else:
                        partial[g] = (v, exps)
            if len(rels) >= need:
                break
    t_sieve = time.perf_counter() - t0
    # --- linear algebra
    cols = {-1: 0}
    for i, p in enumerate(fb):
        cols[p] = i + 1
    rows = []
    for v, e, _ in rels:
        m = 0
        for p_, k_ in e.items():
            if k_ & 1:
                m |= 1 << cols[p_]
        rows.append(m)
    t1 = time.perf_counter()
    deps = gauss_dependencies(rows, len(cols), max_deps=64)
    t_la = time.perf_counter() - t1
    fac = None
    for dep in deps:
        X = 1
        Y = 1
        tot = {}
        for i in dep:
            v, e, extra = rels[i]
            X = X * v % N
            Y = Y * extra % N
            for p_, k_ in e.items():
                tot[p_] = tot.get(p_, 0) + k_
        for p_, k_ in tot.items():
            if p_ == -1:
                continue
            Y = Y * pow(p_, k_ // 2, N) % N
        d = gcd(X - Y, N)
        if 1 < d < N:
            fac = (d, N // d)
            break
    peak = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()
    stats.update(relations=len(rels), matrix_rows=len(rows), matrix_cols=len(cols), dependencies=len(deps),
                 sieve_s=t_sieve, linalg_s=t_la, wall_s=time.perf_counter() - t0, peak_py_kb=peak)
    ok = bool(fac and fac[0] * fac[1] == N)
    return dict(factor=fac if ok else None, status="ok" if ok else "fail", **stats)
