# Independent Audit of Phase 1

Status legend — **ESTABLISHED** (proved theorem, or verified computation with adequate statistics) ·
**HEURISTIC** (standard model, not proved) · **REPRODUCED** (known result re-observed here) ·
**CORRECTED** (Phase-1 claim was wrong or overstated) · **UNVERIFIED** · **RETRACTED**.

Phase-1 artefacts audited: `RESEARCH_REPORT.md` (v1), `BREAKTHROUGH_ASSESSMENT.md`, `MATHEMATICAL_HYPOTHESES.md`,
`EXPERIMENTS.md`, `BENCHMARKS.csv`, `SOURCE/legacy_v1/*`, Phase-1 CSVs (restored in `data/legacy_phase1/`).

## A. Cross-cutting defects found in Phase 1
1. **One key per size, fixed `random.seed`, prime generation in the same process as the attack.** The attack code did not read
   the factors, but the protocol did not exclude it. *Fix:* `rsalab.keygen.challenge()` draws primes from the OS CSPRNG and
   returns only N; Phase-2 proper-key experiments use only this path (`TESTS/run_all.py`, `SOURCE/experiments/*`).
2. **Primality only by fixed-base Miller–Rabin.** *Fix:* Baillie–PSW plus 40-round random-base MR on every claimed factor
   (`rsalab/verify.py`); BPSW tested against a sieve to 10⁵ and 23 known pseudoprimes (unit tests).
3. **Incomplete source** (`coppersmith.py` root-finding stub, `subexp.py` without drivers) and **missing CSVs**. *Fix:* complete
   package `SOURCE/rsalab/`, Phase-1 CSVs restored, single-command suite `python TESTS/run_all.py` (34 tests, 0 failures).
4. **Narrative text hard-coded before results** in at least one Phase-1 cell (the 768/829 cross-check), later contradicted by the
   computed numbers. *Fix:* all Phase-2 conclusions are computed from data files.

## B. Result-by-result audit

### B1. "Smoothness probabilities match Dickman ρ" (Phase-1 Exp 1) — **CORRECTED → now ESTABLISHED for random integers**
* *Tested:* fraction of B-smooth values among ~2⁷⁹ (Dixon-like) and ~2⁵⁹ (QS-like) numbers, 200 000 samples each.
* *Defect:* the QS-scale estimate rested on **one** smooth event (95 % Poisson CI ≈ 1.3·10⁻⁷ – 2.8·10⁻⁵); the Dixon-scale count
  was zero. The printed "×5 000 000" ratio was a division by a floor value. "Halving the bit-length" was wrong (79 → 59 bits).
* *Phase-2 re-test* (`exp_smoothness.py`, `data/smoothness_audit.csv`): 9 configurations (values 2⁴⁰–2⁵⁶, B = 2¹⁰–2¹⁴),
  200 000 samples, 20–12 784 smooth events each. **Random integers match ρ(u) within ≈10 %** in all 9.
* *New finding (known theory, REPRODUCED):* QS polynomial values are **not** uniformly smoother than random integers: ratio
  0.35–0.88 for two N, 1.39–2.11 for a third. The sign follows the "α" correction (which small primes are quadratic residues mod
  N) — the reason the Knuth–Schroeppel multiplier exists. Phase-1 "QS values are smoother because they are smaller" is
  **CORRECTED**: size dominates, but an N-dependent factor of up to ~3× rides on top.

### B2. "Single smoothness bottleneck shared by Dixon, CFRAC, QS, GNFS" — **CORRECTED (oversimplification)**
Smoothness probability enters every congruence-of-squares method, but the methods differ in *where the cost goes*:
| | auxiliary numbers | how smoothness is detected | relation target | linear algebra | other dominant costs |
|---|---|---|---|---|---|
| Dixon | x² mod N, size ~N | trial division per candidate | π(B)+ε | dense/sparse GF(2) | trial division, huge u |
| CFRAC | Qᵢ < 2√N from continued fraction of √N | trial division (Qᵢ are not polynomial values → **cannot sieve**) | π(B)+ε | GF(2) | per-candidate division |
| QS | g(x)=(⌈√N⌉+x)²−N, size ~√N·M | **sieving** (amortised O(log log B) per candidate) | ~π(B)/2 (QR primes) | sparse GF(2), ~B² | sieve memory/bandwidth; polynomial switching (MPQS/SIQS) |
| GNFS | rational a−bm **and** algebraic norm N(a−bα) | lattice sieving on **both** sides | two factor bases | block Wiedemann/Lanczos on ~10⁸-row matrices; **filtering** (singleton/clique removal, merging) | **polynomial selection** (changes norm sizes by large constants, Murphy-α), square root in the number field |
* CFRAC and QS have auxiliary numbers of the **same** size (~√N); QS wins because sieving replaces per-candidate trial division.
  So "residue size is the whole game" (Phase 1) was **wrong**: detection cost matters as much as smoothness probability.
* GNFS's exponent drop from 1/2 to 1/3 does come from smaller auxiliary numbers (norms of size L[2/3]), but its practical cost is
  shaped by polynomial selection and by the matrix step: RSA-250 spent 250 of ~2 700 core-years (≈9 %) on linear algebra, which is
  communication- and memory-bound and does not parallelise like sieving.

### B3. Quadratic Sieve scaling (Phase-1 Exp 3) — **CORRECTED; re-measured**
* *Defects:* one key per size; parameters changed adaptively inside the timed region; non-monotone times (64 < 56, 88 < 80);
  7 points; the timings mostly measured Python overhead.
* *Phase-2* (`exp_qs_scaling.py`, `data/qs_scaling_controlled*.csv`): fixed parameter policy, 4 CSPRNG keys per size 56–112 bits
  (+3 per size 120–176 bits, see below), all verified. 56–112 bits: L[1/2] fit R²=0.982 vs exponential fit R²=0.986 —
  **indistinguishable**. Extended to 120–176 bits (3 keys/size, all verified; median 1.3 s → 80 s). Over 56–176 bits (16 sizes, 56 keys): exponential fit AIC -41.04 (R² 0.9943), L[1/2] fit AIC -40.61 (R² 0.9941), polynomial AIC -20.88. Exponential vs L[1/2]: **ΔAIC 0.4 — no preference**; polynomial clearly rejected. `data/qs_scaling_model_comparison.json`.
* *Status:* the L[1/2] complexity of QS is **HEURISTIC** (standard, not proved); these data neither confirm nor refute it.

### B4. Large-prime variation (Phase-1 Exp 2) — **CORRECTED**
* *Defect:* neither Phase-1 run completed a factorisation; one N per size; the metric (relations from a fixed sieve) is not cost.
* *Phase-2* (`exp_large_prime.py`, `data/large_prime_controlled.csv`): 12 keys (80–104 bits), same N/B/block for all three
  variants, every run to a verified factorisation. Paired medians: single-LP **sieve length ÷2.4**, wall time **×2.2**;
  double-LP **sieve length ÷5.1**, wall time **×27**.
* *Conclusion:* the variants reduce sieve work as the literature says (Lenstra–Manasse 1994), but in this implementation sieving
  is cheap (numpy) and candidate processing expensive (Python), so the net effect is a slowdown at ≤104 bits — consistent with the
  reported crossover for double-LP near 75 decimal digits (Boender–te Riele 1996). **Level 2 (engineering), implementation- and
  size-dependent.** Phase-1's "measurable improvement" is replaced by this statement.

### B5. Fermat quadratic-residue sieve "H-X" (Phase 1) — **CORRECTED: rediscovery, not original**
* The mechanism (exclude t with t²−N a non-residue modulo small moduli) is the classical *exclusion-moduli* refinement of Fermat's
  method used in hand and mechanical sieves (Lehmer-era); not novel. *(Historical attribution UNVERIFIED this session.)*
* The window measurement used one key per size. The conclusion "W ≈ √N for random balanced primes, so the sweep is exponential" is
  **ESTABLISHED by derivation** (t−√N ≈ (p−q)²/(8√N) with |p−q| ~ √N), and is consistent with the data.

### B6. Coppersmith/LLL threshold (Phase 1) — **REPRODUCED (known theorem), not original**
* Coppersmith (EUROCRYPT '96) proves recovery from the top ¼·log₂N bits of P. Phase 1 measured recovery for ≤21 hidden bits of a
  45-bit P (89-bit N), failure ≥22 — consistent. The Phase-1 claim of an "original framing" is **withdrawn**.
* Phase-1 code: root-finding used floating `numpy.roots` (one spurious failure) and was left as a stub in `SOURCE`. *Fix:* exact
  integral LLL (Cohen 2.6.7, unit-tested for size-reduction, Lovász condition and determinant) and exact-verified root finding;
  test suite recovers p with 16 hidden bits of an 80-bit key and correctly fails at 24.

### B7. ECM "cost set by the smallest factor" (Phase 1) — **REPRODUCED (Lenstra 1987); Phase-1 evidence was weak**
* *Defect:* one sample per size; B1 changed with size (confounded).
* *Phase-2* (`exp_ecm.py`, `exp_ecm_extended.py`): 5 trials × 3 B1 per size for 16–28-bit factors and 3 × 3 for 32–40-bit factors,
  fixed 64-bit cofactor, plus balanced 48-bit keys. All 92 runs succeeded. Best-B1 median time rises from 3.6 ms (16-bit factor) to 92 ms (40-bit factor) with a fixed 64-bit cofactor; 3–5 repetitions per cell make the curve noisy (non-monotone at 24/28 bits). Balanced 48-bit keys (24-bit factors) cost about the same as 24-bit factors of 88-bit N. Consistent with effort governed by the smallest factor (**REPRODUCED**); the data are too sparse to fit L_p[1/2]. `data/ecm_best_B1_summary.csv`.

### B8. RSA-2048 GNFS estimate — **CORRECTED (anchors), still HEURISTIC**
* Phase 1 mixed RSA-768 (2009, Opteron, different software) with RSA-250 (2020, Xeon, CADO-NFS) and reported a 4.5× disagreement as
  evidence of model failure. Using the **controlled pair** RSA-240/RSA-250 (same team, hardware and software; 900 and 2 700
  core-years, verified) the L[1/3] model predicts a ratio of 2.71 vs 3.00 observed (≈10 %).
* Extrapolations from RSA-250: 6.3·10¹⁴ core-years with c=(64/9)^(1/3); 8.8·10¹⁵ with the c fitted to the 240→250 pair; ±5 % in c
  → 1.7·10¹⁴–2.3·10¹⁵. The two-point fit of c is itself noisy (parameter choices per record).
* **RETRACTED:** the Phase-1 statement "GNFS matrix for RSA-2048 is tens of TB–PB". It had no source. Replaced by a heuristic ratio
  only: matrix dimension ×~4.8·10⁵ relative to RSA-250 under L[1/3,(8/9)^(1/3)] scaling (`data/gnfs_audit.csv`).

### B9. "A new representation producing smaller auxiliary numbers is necessary for a major complexity improvement" — **CORRECTED → CONJECTURE**
* No lower bound for integer factoring is known; the statement is a **heuristic reading of history** (CFRAC/QS → GNFS), not a
  theorem. Counter-considerations: (i) detection cost (sieving) changed practical complexity without changing auxiliary size;
  (ii) quantum algorithms (Shor) change complexity by an entirely different mechanism (period finding); (iii) the L[1/3] barrier
  of NFS-type methods is not proved optimal. Re-stated in `MATHEMATICAL_HYPOTHESES.md` as conjecture C1.

### B10. Weak-key demonstrations (Phase-1 Phase 2) — **REPRODUCED; now segregated**
All four (Fermat/close primes, p−1/smooth, batch-GCD/shared prime, Wiener/small d) re-run in the suite under category
`weak_key_demo`, code isolated in `rsalab/weak_keys.py`, explicitly not evidence about properly generated keys.


## C. Defects found and fixed during Phase 2 (none hidden)
| # | Defect | How found | Effect | Fix | Data affected |
|---|---|---|---|---|---|
| C1 | `exp_modular_info.py` δ=0 part requested 16–40-bit keys below keygen's 32-bit floor | crash | CSV not written on first run | sizes 32–44 bits | rerun; both runs reported |
| C2 | float LLL recomputed full Gram–Schmidt per swap (O(n³)/swap) | Schnorr run produced nothing in 15 min | none (aborted) | incremental swap update (Cohen 2.6.3) + unit test | aborted run logged |
| C3 | float64 cannot hold C·ln p for C≈N>2⁵³ (Schnorr basis) | LLL "finished" in 0.00 s | any float result ≥56 bits would be an artefact | exact pipeline (Decimal logs, integral LLL, exact Babai) | `exp_schnorr_deep.py` marked SUPERSEDED, never run for the record |
| C4 | QS: for tiny N the sieve passed x < −√N, so A and −A gave duplicate relations | 3/18 QS failures at 32 bits in the Schnorr baseline | QS failed on some 32-bit keys | skip A ≤ 0 | the 3 failures remain in `schnorr_lattice.csv` |
| C5 | QS stopping rule waited for |FB|+10 relations; tiny FB never got there | regression test (20×32-bit) failed | same | attempt linear algebra once relations exceed |FB| by a small margin | — |
| C6 | QS threshold used log(2√N·|x|) instead of log|g(x)|; factor bound too small for tiny N | regression test still failed | same | exact log|g(x)|; B floor 200 | none for N ≥ 56 bits (sieve never reaches |x|≈√N); 100/100, 40/40, 40/40 keys at 32/40/48 bits now verified |
Large-N experiments (QS scaling, large-prime) ran on code before C4–C6; those changes cannot alter their behaviour because the sieve
never approaches |x| ≈ √N at ≥ 56 bits and B there is far above 200. The test suite was rerun after every fix (final: 36 tests, 0 failures).
