"""GNFS driver: polynomial selection -> factor bases -> sieving -> filtering -> linear algebra -> square root.

Every stage is timed and its statistics are returned so the benchmark (exp_gnfs_vs_siqs) can compare stages
with SIQS on identical moduli. Factors are verified by multiplication; primality is checked by the caller.
"""
import math
import time
import tracemalloc
from math import gcd

from .poly import select_polynomial, evalp, deriv, roots_mod_p
from .sieve import FactorBase, line_sieve, lattice_sieve, primes_upto
from .linalg import gauss_dependencies, wiedemann_dependencies
from .sqrt import algebraic_sqrt


def default_params(bits):
    # (B_r = B_a, half-width A (line) / I (lattice), large-prime multiplier); chosen by small pilot runs.
    table = [(64, 1200, 1 << 11), (72, 2000, 1 << 12), (80, 3200, 1 << 12), (88, 5000, 1 << 13),
             (96, 8000, 1 << 13), (104, 12000, 1 << 14), (112, 18000, 1 << 14), (120, 26000, 1 << 15),
             (128, 36000, 1 << 15), (144, 70000, 1 << 16), (160, 120000, 1 << 16)]
    for b, B, A in table:
        if bits <= b:
            return dict(B=B, A=A, lp_mult=30)
    return dict(B=table[-1][1], A=table[-1][2], lp_mult=30)


def filter_relations(rels, extra_cols):
    """Duplicate removal then iterative singleton removal. Returns (kept, stats)."""
    st = dict(raw=len(rels))
    seen = set()
    uniq = []
    for r in rels:
        k = (r["a"], r["b"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    st["after_duplicates"] = len(uniq)
    cur = uniq
    passes = 0
    while True:
        passes += 1
        cnt = {}
        for r in cur:
            for p in r["rat"]:
                cnt[("r", p)] = cnt.get(("r", p), 0) + 1
            for I in r["alg"]:
                cnt[("a",) + I] = cnt.get(("a",) + I, 0) + 1
        nxt = [r for r in cur if all(cnt[("r", p)] > 1 for p in r["rat"]) and all(cnt[("a",) + I] > 1 for I in r["alg"])]
        if len(nxt) == len(cur):
            break
        cur = nxt
    cols = set()
    for r in cur:
        cols.update(("r", p) for p in r["rat"])
        cols.update(("a",) + I for I in r["alg"])
    st.update(after_singletons=len(cur), singleton_passes=passes, ideal_columns=len(cols),
              total_columns=len(cols) + extra_cols, excess=len(cur) - len(cols) - extra_cols)
    return cur, sorted(cols), st


def legendre(a, p):
    a %= p
    if a == 0:
        return 0
    return 1 if pow(a, (p - 1) // 2, p) == 1 else -1


def build_matrix(rels, cols, fb):
    idx = {c: i + 1 for i, c in enumerate(cols)}       # column 0 = sign of rational norm
    base = len(cols) + 1
    rows = []
    for r in rels:
        m = 1 if r["neg"] else 0
        for p, e in r["rat"].items():
            if e & 1:
                m |= 1 << idx[("r", p)]
        for I, e in r["alg"].items():
            if e & 1:
                m |= 1 << idx[("a",) + I]
        for k, (q, s) in enumerate(fb.qc):
            if legendre(r["a"] - r["b"] * s, q) == -1:
                m |= 1 << (base + k)
        rows.append(m)
    return rows, base + len(fb.qc)


def run_gnfs(N, sieve="lattice", linalg="gauss", params=None, max_time=7200.0, log=None):
    T = {}
    t0 = time.perf_counter()
    tracemalloc.start()
    bits = N.bit_length()
    P = dict(default_params(bits))
    P.update(params or {})
    say = log or (lambda *a: None)
    # 1. polynomial selection
    t = time.perf_counter()
    sel = select_polynomial(N, P.get("degree"), method=P.get("polysel", "maxcoef"), A=P["A"])
    f, m = sel["f"], sel["m"]
    assert evalp(f, m) == N
    T["polyselect_s"] = time.perf_counter() - t
    say(f"poly f={f} m={m} alpha={sel['alpha']:.2f}")
    # 2. factor bases
    t = time.perf_counter()
    fb = FactorBase(f, m, P["B"], P["B"], lp_mult=P["lp_mult"])
    T["factorbase_s"] = time.perf_counter() - t
    extra_cols = 1 + len(fb.qc)
    # 3. sieving (with periodic filtering to decide when to stop)
    t = time.perf_counter()
    sst = {}
    rels = []
    target_cols = len(fb.rat) + len(fb.alg)
    fstats = None
    if sieve == "line":
        b = 1
        step = 25
        while True:
            rels += line_sieve(fb, b, b + step, P["A"], stats=sst)
            b += step
            if len(rels) > 0.8 * target_cols:
                kept, cols, fstats = filter_relations(rels, extra_cols)
                say(f"line b<{b}: raw {len(rels)} kept {len(kept)} cols {fstats['total_columns']}")
                if fstats["excess"] >= 20:
                    break
            if time.perf_counter() - t0 > max_time:
                break
        sst["b_max"] = b
    else:
        qs = []
        q = P["B"] + 1
        I = P["A"] // 2
        J = P.get("J", max(32, I // 8))
        done_q = 0
        while True:
            q += 1
            if not all(q % k for k in range(2, int(q ** 0.5) + 1)):
                continue
            for s in roots_mod_p(f, q):
                rels += lattice_sieve(fb, q, s, I, J, stats=sst)
                done_q += 1
            if len(rels) > 0.8 * target_cols and done_q % 2 == 0:
                kept, cols, fstats = filter_relations(rels, extra_cols)
                say(f"special-q up to {q}: raw {len(rels)} kept {len(kept)} cols {fstats['total_columns']}")
                if fstats["excess"] >= 20:
                    break
            if time.perf_counter() - t0 > max_time:
                break
        sst.update(special_q=done_q, q_max=q, I=I, J=J)
    T["sieve_s"] = time.perf_counter() - t
    if fstats is None or fstats["excess"] < 1:
        tracemalloc.stop()
        return dict(status="timeout" if time.perf_counter() - t0 > max_time else "insufficient_relations",
                    factor=None, times=T, sieve_stats=sst, filter_stats=fstats, poly=sel, params=P)
    # 4. filtering (final) + matrix
    t = time.perf_counter()
    kept, cols, fstats = filter_relations(rels, extra_cols)
    rows, ncols = build_matrix(kept, cols, fb)
    T["filter_s"] = time.perf_counter() - t
    weight = sum(bin(r).count("1") for r in rows)
    # 5. linear algebra
    t = time.perf_counter()
    if linalg == "wiedemann":
        deps = wiedemann_dependencies(rows, ncols, max_deps=16, seed=1)
    else:
        deps = gauss_dependencies(rows, ncols, max_deps=48)
    T["linalg_s"] = time.perf_counter() - t
    # 6. square roots
    t = time.perf_counter()
    fac = None
    sqrt_info = []
    fdm = evalp(deriv(f), m) % N
    for dep in deps:
        S = [kept[i] for i in dep]
        # rational square root from the known factorisations
        ex = {}
        for r in S:
            for p, e in r["rat"].items():
                ex[p] = ex.get(p, 0) + e
        if any(e & 1 for e in ex.values()):
            sqrt_info.append("rational exponents odd")
            continue
        x = fdm
        for p, e in ex.items():
            x = x * pow(p, e // 2, N) % N
        beta, info = algebraic_sqrt([(r["a"], r["b"]) for r in S], f)
        sqrt_info.append(info)
        if beta is None:
            continue
        y = evalp(beta, m) % N
        if (x * x - y * y) % N:
            sqrt_info.append("x^2 != y^2 mod N")
            continue
        g = gcd(x - y, N)
        if 1 < g < N:
            fac = (g, N // g)
            break
    T["sqrt_s"] = time.perf_counter() - t
    peak = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()
    T["total_s"] = time.perf_counter() - t0
    ok = bool(fac and fac[0] * fac[1] == N)
    return dict(status="ok" if ok else "fail", factor=fac if ok else None, times=T, poly=sel, params=P,
                fb=dict(rational=len(fb.rat), algebraic=len(fb.alg), qc=len(fb.qc), LPr=fb.LPr, LPa=fb.LPa),
                sieve_stats=sst, filter_stats=fstats, matrix=dict(rows=len(rows), cols=ncols, weight=weight,
                dependencies=len(deps)), deps_tried=len(sqrt_info), sqrt=sqrt_info[:4], peak_py_kb=peak,
                linalg=linalg, sieve=sieve)
