# BKZ vs LLL on Schnorr's construction (Phase 3, Mission 2 and E3-A)

## 1. Design: one variable at a time

For every cell the following are **fixed**: N (CSPRNG balanced semiprime; the attack code receives N only),
n, c = 1.0, the prime list, the permutation f, the 13 Babai targets (one plain, twelve perturbed as in Phase 2),
the exact rational Babai nearest-plane routine, and the relation test. **Only the reduction method changes.**

| Method | What it is |
|---|---|
| `phase2_float_lll` | the original Phase-2 float64 LLL (`rsalab.lattice.lll_float`), kept for the record |
| `phase2_int_lll` | the corrected Phase-2 exact integral LLL (Cohen Alg. 2.6.7, δ = 0.99) |
| `fplll_lll` | fplll LLL, δ = 0.99 (fpylll 0.6.4), established implementation |
| `fplll_bkz_b` | fplll native BKZ, block size b ∈ {10, 20} (n = 24) and {10, 20, 30, 40} (n = 48), Schnorr–Euchner enumeration, no pruning, `AUTO_ABORT`, max 8 tours, run after fplll LLL |

Grid: bits ∈ {32, 40, 48, 56, 64, 80, 96, 128} × n ∈ {24, 48} × 3 keys × 2 permutations = 96 (key, f) cells
per method; 13 targets each → 624 Babai candidates per method and n. For n = 24, fplll's exact CVP gives a
method-independent reference distance for every target.

Correctness gates (TESTS/test_phase3.py, 37/37 pass): same lattice before and after reduction (exact Gram
determinant by Bareiss elimination), exact CVP ≤ Babai distance for every method, decodability of every
Babai vector, census = brute force.

## 2. BKZ availability: documented, not invented

fplll's BKZ 2.0 (Chen–Nguyen) needs the default strategy file. **The fpylll 0.6.4 wheel installed here ships
without it** (`RuntimeError: Cannot open strategies file`). We therefore ran fplll's **native BKZ**, which is
BKZ with full, unpruned Schnorr–Euchner enumeration in each block. This is slower than BKZ 2.0 at large block
sizes but at least as strong per tour. Nothing was re-implemented. BKZ 2.0 / progressive BKZ remain untested,
and §5 explains why that does not affect the conclusion.

## 3. Results (data/phase3/aggregate_bkz_vs_lll.csv, paired_beta_vs_fplll_lll.csv, candidates.csv)

Medians over the 48 (key, f) cells per n with a valid reduction. rhf = root Hermite factor of the reduced
basis, orth = log₂ orthogonality defect, dist = median log₂ Babai distance, β = median log₂|z| / log₂ N.

| n | method | rhf | log₂ orth. defect | Babai log₂ dist | β median | candidates | \|z\| < N | relations | median time (s) | max time (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| 24 | phase2_float_lll | 1.220 | 486.3 | 12.07 | 12.79 | 234* | 8 | 0 | 0.021 | 0.039 |
| 24 | phase2_int_lll | 1.0129 | 15.91 | 6.46 | 1.43 | 624 | 91 | 0 | 0.211 | 0.593 |
| 24 | fplll_lll | 1.0128 | 15.91 | 6.47 | 1.39 | 624 | 93 | 0 | 0.003 | 0.006 |
| 24 | fplll_bkz_10 | 1.0112 | 15.48 | 6.43 | 1.45 | 624 | 100 | 0 | 0.004 | 0.008 |
| 24 | fplll_bkz_20 | 1.0111 | 15.38 | 6.39 | 1.46 | 624 | 102 | 0 | 0.004 | 0.007 |
| 48 | phase2_float_lll | 1.094 | 993.8 | 10.52 | 4.64 | 234* | 2 | 0 | 0.062 | 0.093 |
| 48 | phase2_int_lll | 1.0120 | 52.10 | 6.76 | 1.95 | 624 | 8 | 0 | 1.151 | 5.06 |
| 48 | fplll_lll | 1.0116 | 51.25 | 6.76 | 1.96 | 624 | 9 | 0 | 0.013 | 0.057 |
| 48 | fplll_bkz_10 | 1.0092 | 46.79 | 6.73 | 1.96 | 624 | 14 | 1 | 0.023 | 0.092 |
| 48 | fplll_bkz_20 | 1.0089 | 45.76 | 6.77 | 1.90 | 624 | 15 | 1 | 0.023 | 0.125 |
| 48 | fplll_bkz_30 | 1.0089 | 45.51 | 6.72 | 1.99 | 624 | 6 | 1 | 0.036 | 0.350 |
| 48 | fplll_bkz_40 | 1.0089 | 45.41 | 6.72 | 1.95 | 624 | 9 | 1 | 0.079 | 10.20 |

\* The float64 Phase-2 LLL returned a basis of the **same lattice in only 18 of 48 cells per n (100 % at
32–48 bits, 0 % from 56 bits on)**, because C·ln p exceeds 2⁵³. Where it was valid it was badly reduced
(Babai distance about 2^6.2 times the exact CVP distance at n = 24). This confirms Phase-2 defect C1. It is a
broken implementation, not a weaker algorithm.

Babai vs exact CVP (n = 24, candidates.csv): median log₂ gap 0.229 (fplll LLL and exact integral LLL), 0.196
(BKZ-10), 0.202 (BKZ-20). Babai returned the exact closest vector for 10 %, 10 % and 12 % of targets.

Paired effect on β, each method vs fplll LLL on the same (key, f) cells (Wilcoxon signed-rank):
n = 24: BKZ-10 median Δβ = +0.008 (p = 0.92), BKZ-20 −0.006 (p = 0.76), exact integral LLL 0.000 (p = 0.18).
n = 48: BKZ-10 −0.064 (p = 0.18), **BKZ-20 −0.088 (p = 0.002)**, BKZ-30 −0.053 (p = 0.19), BKZ-40 −0.044 (p = 0.10).

Relations: across all 6,240 Babai candidates from the valid methods there was one distinct fac-relation, at 32 bits
with n = 48. BKZ-10, 20, 30 and 40 each found the same relation, giving 4 hits. No key reached the n + 2 relations a dependency needs. **No
factorisation.** Peak Python heap ≤ 145 kB per reduction. RSS growth ≤ 0.6 MB.

## 4. Interpretation

* **Lattice reduction quality improved as expected.** BKZ lowers the root Hermite factor (1.0128 → 1.0111 at
  n = 24; 1.0116 → 1.0089 at n = 48) and the orthogonality defect (51.2 → 45.4 log₂ at n = 48). Babai lands
  slightly closer to the target.
* **The factoring-relevant quantity did not move.** β, the residue exponent, stays at 1.4–2.0: Babai residues
  exceed N in the median at every size and block size. The only statistically significant change (BKZ-20,
  n = 48) is Δβ ≈ −0.09, i.e. |z| smaller by a factor of about N^0.09. Relations still need |z| = N^{o(1)}.
* **The Phase-2 failure was not caused by LLL.** The corrected exact LLL and fplll LLL agree (median Δβ = 0).
  BKZ up to block 40 does not change the outcome.

## 5. Why stronger reduction cannot be the fix

E3-C replaces "reduce, then Babai" by **exact enumeration of the 5,000 lattice vectors closest to the target**.
That is the limit of BKZ-β as β → n plus perfect CVP, so no reducer can return closer vectors. It finds the same
β (1.1–1.9) and the same relation rate as matched random integers of the same size (PHASE3_REPORT.md §5).
Untested BKZ variants (BKZ 2.0, progressive BKZ, larger blocks) sit between E3-A and E3-C and inherit the result.
The bottleneck is what the construction measures, which LATTICE_MATHEMATICS.md §2–§4 derive. It is not how
well the lattice is reduced.

**Lattice-reduction progress ≠ factoring progress.** Every improvement in §3 is real for the lattice. None of
it produced a factoring dependency.

Reproduce: `python SOURCE/experiments/exp_bkz_vs_lll.py 32,40,48,56,64,80,96,128 3 2` (about 6 min on 1 core).
