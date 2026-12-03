# CHECKPOINT — research state (2026-12-03)

**Stage:** Phase 2 complete (handover). Outcome B (unresolved): no RSA-2048 factorisation; no complexity improvement found.
**Do not** treat any item below as a Phase-3 instruction; this file records state only.

## Completed in Phase 2
- Audit of all Phase-1 results (INDEPENDENT_AUDIT.md sections A-B); 6 implementation defects found and fixed (section C).
- Complete source + 36-test suite (final run: 36 tests, 0 failures, TESTS/results/test_results.csv).
- Experiments E1-E7 with raw data in data/ (see EXPERIMENTS.md); failed/aborted runs preserved there.

## Hypotheses (see MATHEMATICAL_HYPOTHESES.md)
- Falsified: H-CRT (local modular info); H-2ADIC (without side info); H-LAT0 (Schnorr lattice, 32-64 bits, LLL+Babai);
  Phase-1 H-X (rediscovery of exclusion-moduli Fermat).
- Engineering only: H-REL (large-prime variants); QS numpy-sieve speed.
- Reproduced known theory: H-ALPHA (QS value smoothness); Coppersmith threshold; ECM smallest-factor dependence;
  Miller/Rabin reductions.
- Open conjecture (not claimed): C1 (sub-L[1/3] needs smaller/structurally-smoother auxiliary numbers).

## Unresolved questions
1. Does BKZ (vs LLL) materially shrink |u-vN| in H-LAT0? Published evidence (refs 13-14) says not enough; untested here.
2. QS scaling model selection is inconclusive to ~180 bits; separating L[1/2] from exponential needs >= 250-bit data,
   which needs MPQS/SIQS (single-polynomial QS stops being practical near 180 bits in pure Python).
3. ECM factor-size curve needs >= 20 repetitions per cell and a stage 2 to fit L_p[1/2]; current data are too sparse.

## Next planned actions (priority order) — recorded, NOT started
1. Implement BKZ-20 and rerun exp_schnorr.py at 40-64 bits; stop if median log2|u-vN| stays above log2 N.
2. Implement SIQS and extend the QS scaling experiment to ~250 bits.
3. Verify the remaining U-marked references in REFERENCES.md.

## Compute used (Phase 2, approximate wall-clock)
Test suite ~2 min/run (several runs across fixes); smoothness 24 s; modular info ~12 s x2; QS scaling 3 s + 592 s;
large prime 35 s; ECM 4 s + 40 s; Schnorr exact 481 s (plus ~15 min aborted float run); analysis < 5 s.

## Checkpoint locations
Raw results: data/*.csv, data/*.json, TESTS/results/. Code at this checkpoint: SOURCE/. Phase-1 data: data/legacy_phase1/.
