# Experiment log (Phase 2)
All proper-key inputs from `rsalab.keygen.challenge()` (OS CSPRNG; attacker receives only N). Every claimed factor verified by p·q=N, Baillie–PSW and 40-round random-base MR. Hardware: 2-core cloud VM, CPython 3, numpy; single-threaded; timing runs executed sequentially.

| id | name | script | inputs & parameters | result | data |
|---|---|---|---|---|---|
| E1 | smoothness_audit | exp_smoothness.py | 9 configs; values 2^40–2^56; B=2^10–2^14; 200 000 samples each | Dickman matches random integers within ~10%; QS/random ratio 0.35–2.11 tracks alpha | data/smoothness_audit.csv |
| E2 | qs_scaling | exp_qs_scaling.py | 56–112 bits ×4 keys; 120–176 bits ×3 keys; fixed B=2·L[1/2,1/2] | 56/56 verified; exp vs L[1/2] dAIC 0.4 (inconclusive) | data/qs_scaling_controlled*.csv, qs_scaling_model_comparison.json |
| E3 | large_prime | exp_large_prime.py | 80–104 bits ×3 keys × {none,1LP,2LP}, lp_mult 40 | 36/36 verified; sieve ÷2.4/÷5.1; wall ×2.2/×27 (paired medians) | data/large_prime_controlled.csv |
| E4 | ecm_factor_size | exp_ecm.py, exp_ecm_extended.py | small factor 16–40 bits, 64-bit cofactor; B1 grid; 3–5 reps; balanced 48-bit | 92/92 ok; best-B1 median 3.6 ms→92 ms | data/ecm_factor_size*.csv, ecm_best_B1_summary.csv |
| E5 | modular_information | exp_modular_info.py | 20 000 64-bit keys; 8 moduli; 300 permutations; branch-prune 512-bit ×6 per delta; delta=0 h=16–22 | MI null (p≥0.11); threshold 0.50–0.58; delta=0 nodes = 2^h−1 | data/modular_information.csv |
| E6 | schnorr_lattice | exp_schnorr.py (exact) | 32–64 bits; n∈{24,48}; c∈{0.8,1,1.3}; 3 keys; 78 CVP/key | 5 relations/7020 CVP; |u−vN|>N; 0 keys factored | data/schnorr_lattice.csv |
| E7 | gnfs_audit | exp_gnfs_audit.py | verified anchors RSA-240/250/768 | 240→250 ratio 3.00 vs 2.71 predicted; RSA-2048 1.7e14–8.8e15 cy | data/gnfs_audit.csv |
| T | test_suite | TESTS/run_all.py | 36 tests; proper keys 40–80 bits; side-info; weak-key demos; reductions | 36/36 pass | TESTS/results/test_results.csv |

## Failed / aborted runs (kept on record)
- Schnorr float pipeline (aborted after 15 min, then shown numerically invalid; INDEPENDENT_AUDIT C2–C3).
- First `exp_modular_info.py` run crashed in its δ=0 part (C1); its printed MI/branch-prune values agree with the rerun.
- Phase-1 experiments: superseded, data kept in `data/legacy_phase1/`.
- 3 QS failures on 32-bit keys inside `schnorr_lattice.csv` (C4).
