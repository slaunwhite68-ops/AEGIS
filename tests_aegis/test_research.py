import random
import pytest


def test_siqs_small():
    from aegis.research.siqs import siqs
    from rsalab.keygen import challenge
    from rsalab.verify import verify
    N = challenge(64)
    r = siqs(N, max_time=120)
    assert r["status"] == "ok" and verify(N, *r["factor"])["verified"]


def test_gauss_and_wiedemann_find_dependencies():
    from aegis.gnfs.linalg import gauss_dependencies, wiedemann_dependencies
    rnd = random.Random(3)
    ncols, nrows = 60, 75
    rows = [sum(1 << rnd.randrange(ncols) for _ in range(5)) for _ in range(nrows)]
    for deps in (gauss_dependencies(rows, ncols), wiedemann_dependencies(rows, ncols, seed=1, time_limit=60)):
        assert deps
        for d in deps:
            x = 0
            for i in d:
                x ^= rows[i]
            assert x == 0


def test_polynomial_selection_identity():
    from aegis.gnfs.poly import select_polynomial, evalp
    from rsalab.keygen import challenge
    N = challenge(80)
    P = select_polynomial(N, 3)
    assert evalp(P["f"], P["m"]) % N == 0
    assert P["f"][-1] == 1  # monic


@pytest.mark.slow
def test_gnfs_end_to_end_64bit():
    from aegis.gnfs.driver import run_gnfs
    from rsalab.keygen import challenge
    from rsalab.verify import verify
    N = challenge(64)
    r = run_gnfs(N, sieve="line", max_time=600)
    assert r["status"] == "ok" and verify(N, *r["factor"])["verified"]
    assert r["sqrt"]["exact_check"] if "exact_check" in (r.get("sqrt") or {}) else True


def test_lab_records_claim_types(store):
    from aegis.research.lab import run_factoring, import_research_history, analyse_modulus
    from rsalab.keygen import challenge
    eid, ok, summ, _ = run_factoring(store, challenge(48), "rho")
    assert ok and store.scalar("SELECT claim_type FROM experiments WHERE id=?", (eid,)) == "measured"
    n = import_research_history(store)
    assert import_research_history(store) == 0  # idempotent
    types = {r["claim_type"] for r in store.query("SELECT claim_type FROM experiments")}
    assert types <= {"measured", "theoretical", "heuristic", "unverified"}
    r = analyse_modulus(challenge(64))
    assert "not evidence" in r["interpretation"]
