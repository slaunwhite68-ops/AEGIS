# OPERATION RSA-2048 — Phase 4: PROJECT AEGIS

**Phase 4 adds AEGIS**, an offline Windows/Linux desktop application (Python 3, PySide6, SQLite) for read-only
cryptographic discovery, an evidence-linked dependency graph, PQC migration planning against NIST IR 8547 and the NCSC
timelines, and tamper-evident assurance reporting. It also includes a research laboratory with a new SIQS and an
instrumented GNFS benchmarked against each other. **No claim is made that RSA-2048 is broken.** AEGIS is a research
prototype with no certification or government approval.

Start here: `docs/aegis/USER_GUIDE.md`, `docs/aegis/ARCHITECTURE.md`, `docs/aegis/GNFS_VS_SIQS.md`,
`docs/aegis/SECURITY_THREAT_MODEL.md`, `docs/aegis/KNOWN_LIMITATIONS.md`,
`docs/aegis/PRIOR_ART_AND_DIFFERENTIATION.md`, `CHECKPOINT.md`.

```bash
pip install -r requirements.txt
python -m aegis                                   # desktop application
PYTHONPATH=.:SOURCE QT_QPA_PLATFORM=offscreen python -m pytest -q     # 25 tests
python -m aegis demo load && python -m aegis report && python -m aegis verify
python SOURCE/experiments/exp_gnfs_vs_siqs.py 64,72,80,88,96,104 2 88 3600   # E4-A
```

Everything below this line is the Phase-3 README, unchanged.

---

# OPERATION RSA-2048 — research repository (Phase 3: the lattice investigation)

**Phase 3 status:** no factorisation obtained or claimed. Stronger lattice reduction (fplll BKZ up to block 40,
and exact enumeration of the 5,000 closest vectors) improves the lattice but not the residues |u - vN|, which stay
at N^1.2 or more. Their smoothness is *depleted* relative to random integers, for a provable reason (support
exclusion, LATTICE_MATHEMATICS.md I4). **Decision: Outcome C, a mathematical limitation of the Schnorr-style
construction.** Start with `PHASE3_REPORT.md`. Then read `BKZ_VS_LLL.md`, `LATTICE_MATHEMATICS.md`,
`LATTICE_HYPOTHESES.md`, `LATTICE_EXPERIMENTS.csv` and `PHASE3_REFERENCES.md`.

Phase-3 reproduction (from the repository root):
```
python TESTS/test_phase3.py
python SOURCE/experiments/exp_bkz_vs_lll.py 32,40,48,56,64,80,96,128 3 2
python SOURCE/experiments/exp_relation_census.py
python SOURCE/experiments/exp_exact_enum_yield.py 32,40,48,56,64,80,96,128 3 5000
python SOURCE/experiments/exp_large_fb_yield.py 40,48,56,64,72,80 2 3000
python SOURCE/experiments/exp_large_fb_yield.py 88,96,100 2 3000 48 large_fb_yield_n48_88_100.csv
python SOURCE/experiments/exp_oracle_bounds.py
python SOURCE/experiments/exp_support_exclusion.py 32,36,40,48 6 5000
python SOURCE/experiments/exp_approx_cvp_floor.py
python SOURCE/experiments/analyse_phase3.py
```
Requires fpylll 0.6.4 (with cysignals) in addition to the Phase-2 requirements.

Everything below this line is the Phase-2 README, unchanged.

---

# OPERATION RSA-2048 — research repository (Phase 2 handover)

**Objective:** find a mathematically sound method to factor a properly generated, balanced RSA-2048 modulus.

**Status: Level 5 NOT achieved.** No 2048-bit modulus was factored. No method tested changes any complexity exponent.
This is Outcome B (unresolved) with the barriers documented.

## What Phase 2 contains
1. Independent audit of Phase 1 (`INDEPENDENT_AUDIT.md`): 10 results re-examined; several corrected, one figure
   retracted, two "original" claims reclassified as reproduction/rediscovery; 6 Phase-2 implementation bugs found and
   fixed (section C).
2. Complete, tested source (`SOURCE/rsalab/`): 12 algorithm families; CSPRNG key generation that gives the attacker
   only N; verification by Baillie-PSW + 40-round random-base Miller-Rabin. Old abbreviated code kept in
   `SOURCE/legacy_v1/`.
3. Falsifiable experiments (`SOURCE/experiments/`, data in `data/`): smoothness audit, controlled QS scaling to 176
   bits, large-prime variants, ECM factor-size study, modular-information test, 2-adic branch-and-prune, exact
   Schnorr-lattice relation finding, GNFS feasibility audit with verified anchors.
4. Literature verification (`REFERENCES.md`, `LITERATURE_REVIEW.md`): each reference marked verified-this-session or not.

## Headline findings (all from `data/`)
| Question | Answer | Evidence |
|---|---|---|
| Does N mod l leak p mod l? | No (mutual information within permutation null; 8 moduli, 20000 keys) | modular_information.csv |
| Does a bitwise / 2-adic representation avoid the search? | No: exactly 2^h - 1 nodes (~sqrt N) with no side info; threshold ~2 - sqrt 2 | modular_information.csv |
| Can lattices find relations with no leaked bits (Schnorr)? | Not at 32-64 bits: 5 relations in 7020 CVPs; residues |u-vN| exceed N | schnorr_lattice.csv |
| Do large-prime variants help? | Sieve length cut 2.4x / 5.1x, but net slower here (implementation-dependent) | large_prime_controlled.csv |
| Is QS scaling L[1/2] or exponential at reachable sizes? | Indistinguishable over 56-176 bits (delta-AIC 0.4) | qs_scaling_model_comparison.json |
| RSA-2048 by GNFS? | ~1e14 to 1e16 core-years (heuristic); >= 1e11x the largest factorisation ever done | gnfs_audit.csv |

## Reproduce
Requirements: Python >= 3.9 and numpy; pandas + matplotlib only for the summary figure. Keys are random on each run,
so numbers vary statistically; the conclusions should not. Run from the repository root (the folder holding this file).

The 36-test suite (writes TESTS/results/test_results.csv; exits non-zero if any must-succeed test fails):

    python TESTS/run_all.py

The Quadratic Sieve experiment (the "56/56" result = 56 verified factorisations over 56-176 bits, in two parameter-matched runs):

    python SOURCE/experiments/exp_qs_scaling.py 56,64,72,80,88,96,104,112 4
    python SOURCE/experiments/exp_qs_scaling.py 120,128,136,144,152,160,168,176 3 _extended

The remaining experiments:

    python SOURCE/experiments/exp_gnfs_audit.py
    python SOURCE/experiments/exp_smoothness.py
    python SOURCE/experiments/exp_modular_info.py 20000
    python SOURCE/experiments/exp_large_prime.py 80,88,96,104 3
    python SOURCE/experiments/exp_ecm.py
    python SOURCE/experiments/exp_ecm_extended.py
    python SOURCE/experiments/exp_schnorr.py

Note: exp_schnorr_deep.py is marked SUPERSEDED (float64 pipeline, numerically invalid above ~55 bits) and is kept for
the record only; do not run it for results. Use exp_schnorr.py (exact pipeline).

## File map
Docs: README.md, RESEARCH_REPORT.md, INDEPENDENT_AUDIT.md, MATHEMATICAL_HYPOTHESES.md, LITERATURE_REVIEW.md,
EXPERIMENTS.md, CRYPTOGRAPHY_RESEARCH.md, BREAKTHROUGH_ASSESSMENT.md, RSA2048_FACTORISATION.md, REFERENCES.md,
CHECKPOINT.md. Data: BENCHMARKS.csv, data/*.csv, data/*.json, data/legacy_phase1/. Code: SOURCE/rsalab/,
SOURCE/experiments/, SOURCE/legacy_v1/. Tests: TESTS/run_all.py, TESTS/results/. Figures: figures/phase2_summary.png,
figures/rsa_scaling.png (Phase-1, superseded by the audit).
