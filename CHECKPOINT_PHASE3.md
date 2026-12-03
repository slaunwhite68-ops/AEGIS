# CHECKPOINT: end of Phase 3 (2026-12-03)

The Phase-2 checkpoint is preserved unchanged in `CHECKPOINT_PHASE2.md`.

## State
- Phase 3 is complete: Missions 1–7 are done and the deliverables are written. Tests: `python TESTS/test_phase3.py`
  gives 50/50 checks passing. The Phase-1/2 suite (`python TESTS/run_all.py`) was not modified.
- No factorisation was obtained in Phase 3. The largest factorisation in this repository remains the
  Phase-2 SIQS run at 176 bits.
- Decision: **Outcome C**, a mathematical limitation of the Schnorr-style construction (PHASE3_REPORT.md §7).

## Where each Phase-3 result lives
| Experiment | Script | Data |
|---|---|---|
| E3-A BKZ vs LLL | SOURCE/experiments/exp_bkz_vs_lll.py | data/phase3/bkz_vs_lll_summary.csv, candidates.csv, aggregate_bkz_vs_lll*.csv, paired_beta_vs_fplll_lll*.csv |
| E3-B census | exp_relation_census.py | relation_census.csv, census_relations_detail.csv, aggregate_census.csv |
| E3-C exact top-K | exp_exact_enum_yield.py | exact_enum_yield.csv, exact_enum_vectors.csv, smooth_density_validation.csv, aggregate_exact_enum.csv |
| E3-D sr-pairs | exp_large_fb_yield.py | large_fb_yield.csv (40–80 b; recovered from log after the dim-64 run was stopped), large_fb_yield_n48_88_100.csv, aggregate_large_fb.csv |
| E3-E oracle bound | exp_oracle_bounds.py | oracle_bounds.csv |
| E3-F support exclusion | exp_support_exclusion.py | support_exclusion.csv, aggregate_support_exclusion.csv |
| E3-G BKZ floor | exp_approx_cvp_floor.py | approx_cvp_floor.csv |
| Combined | analyse_phase3.py | LATTICE_EXPERIMENTS.csv (674 rows) |

## Known limitations carried forward
- BKZ 2.0 / progressive BKZ not run (no fplll strategy file in the fpylll 0.6.4 wheel). Exact enumeration
  bounds them from above.
- Unpruned enumeration in dimension 64 was too slow on this 2-core machine, so 88–100-bit sr-pair runs use n = 48.
- H0′ leaves a 1.35× residual (H3.5) that was not decomposed.
- I4 was checked against the references read (PHASE3_REFERENCES.md) only. It may be folklore.

## Next actions (Mission 7 ranking; none started)
1. SIQS beyond 176 bits (engineering baseline).
2. A small GNFS (degree 3–5, lattice sieve, linear algebra) at 100–160 bits, benchmarked against SIQS.
3. Alternative lattice weightings: low priority, because the oracle bound (LATTICE_MATHEMATICS §5) covers every generator of this relation shape.
