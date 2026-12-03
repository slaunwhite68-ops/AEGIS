"""Research Laboratory services: RSA modulus analysis, factoring experiments, lattice comparisons, smoothness
checks, and import of the Phase 1-3 evidence. Every stored result carries a ClaimType.
"""
import csv
import json
import math
import os
import sys
import time
import tracemalloc

from .. import __version__
from ..core.models import ClaimType

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if os.path.join(REPO, "SOURCE") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "SOURCE"))


def _verify(N, f):
    from rsalab.verify import verify
    return verify(N, *f)["verified"] if f else False


def analyse_modulus(N, time_budget=20.0):
    """Bounded weak-key checks on a public modulus. A 'no weakness found' result is bounded, never a proof."""
    from rsalab.special import trial_division, fermat, pollard_pm1, pollard_rho_brent
    from rsalab.primality import is_probable_prime
    t0 = time.perf_counter()
    res = dict(bits=N.bit_length(), checks=[])

    def add(name, bound, outcome, factor=None):
        res["checks"].append(dict(check=name, bound=bound, outcome=outcome,
                                  factor=[str(x) for x in factor] if factor else None,
                                  verified=_verify(N, factor) if factor else None))

    if is_probable_prime(N):
        add("primality", "BPSW", "N is (probably) prime — not an RSA modulus")
        return res
    f = trial_division(N, 10 ** 6)
    add("trial division", "primes < 1e6", "factor found" if f else "none", f)
    if f:
        return res
    r = math.isqrt(N)
    add("perfect square", "exact", "square" if r * r == N else "not a square", (r, r) if r * r == N else None)
    f = fermat(N, max_iter=200000)
    add("Fermat (close primes)", "2e5 iterations (|p-q| small)", "factor found" if f else "none", f)
    if not f:
        f = pollard_pm1(N, B1=200000)
        add("Pollard p-1", "B1 = 2e5", "factor found" if f else "none", f)
    if not f and N.bit_length() <= 140:
        f = pollard_rho_brent(N, max_iter=2 * 10 ** 6)
        add("Pollard rho (Brent)", "2e6 iterations", "factor found" if f else "none", f)
    res["wall_s"] = time.perf_counter() - t0
    res["interpretation"] = ("Bounded checks only. 'none' means the specific weakness was not found within the stated "
                             "bound; it is not evidence that the key is secure, nor that it is weak.")
    return res


def run_factoring(store, N, method="siqs", is_demo=False, **kw):
    tracemalloc.start()
    t0 = time.perf_counter()
    if method == "siqs":
        from .siqs import siqs
        r = siqs(N, **kw)
        fac, stats = r.get("factor"), {k: v for k, v in r.items() if k != "factor"}
    elif method.startswith("gnfs"):
        from ..gnfs.driver import run_gnfs
        r = run_gnfs(N, sieve=kw.pop("sieve", "line"), linalg=kw.pop("linalg", "gauss"), **kw)
        fac = r.get("factor")
        stats = {k: v for k, v in r.items() if k != "factor"}
    elif method == "ecm":
        from rsalab.ecm import ecm
        r = ecm(N, B1=kw.get("B1", 2000), max_time=kw.get("max_time", 60))
        fac = r.get("factor") if isinstance(r, dict) else r
        stats = r if isinstance(r, dict) else {}
    elif method == "rho":
        from rsalab.special import pollard_rho_brent
        fac = pollard_rho_brent(N)
        stats = {}
    else:
        raise ValueError(method)
    wall = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1] / 1024
    tracemalloc.stop()
    ok = _verify(N, fac) if fac else False
    summary = (f"{method.upper()} factored a {N.bit_length()}-bit N in {wall:.2f}s; factors verified (BPSW+MR40)" if ok
               else f"{method.upper()} did not factor the {N.bit_length()}-bit N ({stats.get('status', 'fail')}) in {wall:.2f}s")
    eid = store.add_experiment(f"factor.{method}", dict(N=str(N), bits=N.bit_length(), **{k: str(v) for k, v in kw.items()}),
                               "ok" if ok else "fail", ClaimType.MEASURED.value, summary,
                               dict(factor=[str(x) for x in fac] if fac else None, stats=json.loads(json.dumps(stats, default=str))),
                               verified=ok, wall_s=wall, peak_mem_kb=peak, code_version=__version__, is_demo=is_demo)
    return eid, ok, summary, stats


def lattice_comparison(store, bits=40, n=24, keys=1):
    """Small controlled LLL vs BKZ run on Schnorr's lattice (Phase-3 construction). Stored as MEASURED; the
    Phase-3 conclusion (no factoring benefit) is attached as THEORETICAL/HEURISTIC context."""
    from rsalab.keygen import challenge
    from rsalab import schnorr_bkz as S
    import random
    rows = []
    for _ in range(keys):
        N = challenge(bits)
        P, C, lnP, lnN = S.build(N, n, 1.0)
        f = list(range(1, n + 1))
        random.shuffle(f)
        B = S.basis(n, f, lnP)
        T = S.targets(n, f, lnN, 4, random.Random(1))
        for m in ("fplll_lll", "fplll_bkz_10", "fplll_bkz_20"):
            Rr, res = S.reduce(B, m)
            gso = S._gso_exact(Rr)
            met = S.metrics(Rr, gso)
            zs = []
            rels = 0
            for t in T:
                cd = S.candidate(N, P, f, S.babai_vec(Rr, t, gso))
                if cd:
                    zs.append(cd["log2_abs_z"] / math.log2(N))
                    rels += cd["smooth"]
            rows.append(dict(method=m, rhf=met["root_hermite"], log2_orth=met["log2_orth_defect"], time_s=res["time_s"],
                             beta_median=sorted(zs)[len(zs) // 2] if zs else None, relations=rels))
    eid = store.add_experiment("lattice.lll_vs_bkz", dict(bits=bits, n=n, keys=keys), "ok", ClaimType.MEASURED.value,
                               "LLL vs BKZ on Schnorr's lattice: reduction quality vs residue exponent beta "
                               "(Phase 3: BKZ improves rhf but not beta).", dict(rows=rows), verified=None,
                               code_version=__version__)
    return eid, rows


def smoothness_check(store, n_primes=10, log2_x=30):
    from rsalab import schnorr_bkz as S
    P = S.first_primes(n_primes)
    Sm = S.smooth_numbers(P, 2 ** log2_x)
    exact = sum(1 for s in Sm if 2 ** (log2_x - 1) < s <= 2 ** log2_x) / 2 ** (log2_x - 1)
    ht = 10 ** S.smooth_density(2 ** (log2_x - 0.5), P)
    eid = store.add_experiment("smoothness.ht_vs_exact", dict(n_primes=n_primes, log2_x=log2_x), "ok",
                               ClaimType.MEASURED.value, f"HT density / exact count = {ht / exact:.4f}",
                               dict(exact=exact, ht=ht), verified=True, code_version=__version__)
    return eid, exact, ht


def import_research_history(store):
    """Import Phase 1-4 results already on disk as read-only experiment records (idempotent ids)."""
    n = 0
    def add(eid, kind, claim, summary, result, verified=None, wall=None, source="phase"):
        nonlocal n
        if store.scalar("SELECT 1 FROM experiments WHERE id=?", (eid,)):
            return
        store.add_experiment(kind, {}, "imported", claim, summary, result, verified=verified, wall_s=wall,
                             code_version="phase-archive", source=source, exp_id=eid)
        n += 1
    p = os.path.join(REPO, "BENCHMARKS.csv")
    if os.path.exists(p):
        for i, r in enumerate(csv.DictReader(open(p))):
            v = str(r.get("verified", "")).lower() == "true"
            name = r.get("experiment") or r.get("algorithm") or "?"
            bits = r.get("bits", "?").replace(".0", "")
            add(f"P1P2-BENCH-{i:04d}", f"benchmark.{name}", ClaimType.MEASURED.value,
                f"Phase 1-2 {name} [{r.get('variant', '')}] {bits} bits: {r.get('metric', '')}={r.get('value', '')}, "
                f"verified={r.get('verified')} ({r.get('wall_s')} s)", r, v,
                float(r["wall_s"]) if r.get("wall_s") not in (None, "") else None, "phase1-2")
    for name, claim, summary in [
        ("data/phase3/aggregate_bkz_vs_lll.csv", ClaimType.MEASURED.value, "Phase 3 E3-A: BKZ vs LLL on Schnorr's lattice (beta unchanged)"),
        ("data/phase3/aggregate_exact_enum.csv", ClaimType.MEASURED.value, "Phase 3 E3-C: exact top-K enumeration yield"),
        ("data/phase3/oracle_bounds.csv", ClaimType.HEURISTIC.value, "Phase 3 E3-E: oracle bound on candidates (HT heuristic)"),
        ("data/phase3/approx_cvp_floor.csv", ClaimType.HEURISTIC.value, "Phase 3 E3-G: BKZ+Babai floor (GSA heuristic)"),
        ("data/phase3/support_exclusion.csv", ClaimType.MEASURED.value, "Phase 3 E3-F: support-exclusion lemma check (lemma itself: theoretical, proved)"),
        ("data/phase4/gnfs_vs_siqs.csv", ClaimType.MEASURED.value, "Phase 4 E4-A: GNFS vs SIQS on identical moduli"),
    ]:
        p = os.path.join(REPO, name)
        if os.path.exists(p):
            rows = list(csv.DictReader(open(p)))
            add("ARCH-" + name.replace("/", "_"), "archive." + os.path.basename(name), claim, summary,
                dict(rows=rows[:500], file=name, row_count=len(rows)), source="phase3" if "phase3" in name else "phase4")
    add("ARCH-phase3-lemma-I4", "theorem.support_exclusion", ClaimType.THEORETICAL.value,
        "Support exclusion (Phase 3, I4): z = u - vN is coprime to every lattice prime used by e. Proved.",
        dict(doc="LATTICE_MATHEMATICS.md I4"), True, source="phase3")
    add("ARCH-phase3-decision", "decision.schnorr_lattice", ClaimType.HEURISTIC.value,
        "Phase 3 Outcome C: the Schnorr-style construction cannot supply useful relations (measured to 128 bits; "
        "asymptotic part rests on stated heuristics). No further BKZ work on this construction.",
        dict(doc="PHASE3_REPORT.md"), None, source="phase3")
    return n
