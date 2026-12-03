# PHASE 3 REPORT: The Lattice Investigation (LLL, BKZ and the search for factoring relations)

**Bottom line.** No factorisation was obtained in Phase 3, and none is claimed. Stronger lattice reduction
improves the lattice: lower root Hermite factor and lower orthogonality defect. It does not improve the
factoring-relevant quantity, the size of the residue z = u − vN. Exact enumeration, which no reducer can beat
at ranking vectors by distance, gives the same picture. The Schnorr-style construction ranks candidates by a
quantity that does not control |z|. Its candidates are also slightly *less* likely to be smooth than random
integers of the same size, for a provable reason (support exclusion, I4). **Decision: Outcome C, a
mathematical limitation of the construction** (§7). All Phase-1/2 files are unchanged. Phase-3 material is
new files only, except the documented updates to CHECKPOINT.md and README.md (the Phase-2 checkpoint is
preserved as CHECKPOINT_PHASE2.md).

## 1. Mission 1: reconstruction of the Phase-2 Schnorr experiment

| Item | Phase 2 (SOURCE/rsalab/schnorr_lattice.py, data/schnorr_lattice.csv) |
|---|---|
| Construction | Schnorr 2021 prime-number lattice, permutation-diagonal variant: rows (f(i)·e_i \| round(C ln p_i)), target (0,…,0 \| round(C ln N)), C = N^c |
| Precision | Decimal logs at int((c·bits+40)/3.3)+10 digits; all lattice entries exact integers |
| Reduction | exact integral LLL (δ = 0.99) after Phase-2 defect C1 (float64 LLL invalid once C ln p > 2⁵³) |
| CVP | exact rational Babai nearest plane; per trial 1 plain target + 12 perturbed targets (±f(i)/2) |
| Grid | bits 32–64 × n ∈ {24, 48} × c ∈ {0.8, 1.0, 1.3} × 3 keys = 90 keys, 234 CVPs per key, **7,020 CVPs** |
| Result | **5 fac-relations** in total (32b n24 c1.0: 2; 32b n48 c0.8: 1; 32b n48 c1.0: 1; 40b n48 c0.8: 1), at most 2 per key against the n + 2 = 26 or 50 needed. Median log₂\|z\|/log₂N between 1.04 and 2.56 in every cell |
| Not stored in Phase 2 | the relation vectors themselves and the full residue distributions. Phase 3 logs every candidate (data/phase3/candidates.csv, exact_enum_vectors.csv) |

**What a usable relation is.** It is a vector with z ≠ 0, gcd(uv, N) = 1 and z p_n-smooth (fac-relation), or
B-smooth (sr-pair). A factoring dependency needs n + 2 (respectively π(B) + 1) of them.

**Why there was no factor.** There were never enough relations: 2 at most per key, against 26–50 needed. The
reason is the residue size, |z| ≈ N^{1.0–2.6} (LATTICE_MATHEMATICS §2, identity I2: |z| ≈ v·N^{1−c}·|ℓ|). The
question "was it LLL?" is answered by E3-A and E3-C below: no.

## 2. Mission 2: BKZ vs LLL under identical conditions (details in BKZ_VS_LLL.md)

* Established implementation: fplll via fpylll 0.6.4. BKZ 2.0 could not be run (no strategy file in the wheel).
  This is documented, not invented. fplll native BKZ with unpruned enumeration was run instead.
* One variable at a time: same N, n, c, permutation f, 13 targets and Babai routine; only the reducer changes.
  96 (key, f) cells per method over 32–128 bits; 624 candidates per method and n.
* Recorded per row (LATTICE_EXPERIMENTS.csv, data/phase3/bkz_vs_lll_summary.csv): dimension, log₂ det,
  initial and reduced root Hermite factor, ‖b₁‖, orthogonality defect, Gram–Schmidt slope and profile, time,
  Python heap and RSS growth, Babai distance, exact-CVP distance (n = 24), log₂|z| min/median, number with
  |z| < N, relations, dependency/factorisation.
* Result: BKZ improves the lattice (rhf 1.0116 → 1.0089, orthogonality defect 2^51.2 → 2^45.4 at n = 48).
  The residue exponent β = log₂|z|/log₂N does not change (paired median Δβ between −0.09 and +0.01).
  1 distinct relation in 6,240 candidates (4 hits, all from BKZ, at 32 bits); no dependency, no factor.
* The original float64 LLL produced a *different lattice* in 30 of 48 cells per n, every cell from 56 bits up.
  This confirms Phase-2 defect C1.

## 3. Mission 3: mathematical limits (details and proofs in LATTICE_MATHEMATICS.md)

| Question in the directive | Answer | Type |
|---|---|---|
| Why do residues exceed N? | \|z\| = v·N^{1−c}·\|ℓ − δ\| (I2). Lattice distance controls ‖e‖ and \|ℓ\|, not v. ln v = (Σ\|e_i\| ln p_i − ln N)/2 (B2), and the closest vectors carry weighted ℓ₁ mass well beyond ln N | Identity + measured |
| Lattice size and determinant | det L ≈ n!·C·W (I3); every near-target vector has ‖(f_i e_i)‖ ≥ ln N / W (B1) | Identity / Bound |
| Target and c | raising c narrows the rounding window but forces larger v. Measured β *rises* with c (1.37 → 1.73 at 48 bits; 1.25 → 2.24 at 64 bits) | Bound + measured |
| Reduction quality | exact top-K (the β → n limit) gives the same β as Babai after LLL; BKZ-40 is not better | Measured (E3-A, E3-C) |
| Mapping to N | z is coprime to every prime used by e (**I4, proved**). The effective z-factor base shrinks to the unused primes | Proof + measured |
| Explicit bounds | oracle bound W = 2Z*S(N) on vectors any method must inspect (§5); approximate-CVP floor log₂\|z\| ≳ n log₂ δ(b) (B4) | Heuristic (H0) |

## 4. Mission 4: progressive experiments (N only; several CSPRNG keys per size; failures retained)

| Exp. | What | Sizes | Keys | Key result | Files |
|---|---|---|---|---|---|
| E3-A | reducer comparison (5–7 methods) | 32–128 b, n 24/48 | 3 keys × 2 perms | β unchanged by BKZ; 1 relation; 0 factorisations | bkz_vs_lll_summary.csv, candidates.csv |
| E3-B | exhaustive relation census + lattice rank | 32–40 b, n 10/12 | 2 per box | 236 relations exist, at median 86,000× the CVP distance (GH rank 10^59) | relation_census.csv, census_relations_detail.csv |
| E3-C | exact top-5000 enumeration | 32–128 b, n 24/32/48, c 0.8/1.0/1.2 | 3 | 52 relations in 420,000 vectors; obs/expected = 0.36 (p = 2.6·10⁻¹⁸); β increases with bits | exact_enum_yield.csv, exact_enum_vectors.csv |
| E3-D | sr-pairs, B = p_{2nℓ} (TNSS choice) | 40–100 b | 2 | obs/null = 0.70; candidates needed 10^4.8 → 10^8.8 | large_fb_yield*.csv |
| E3-E | oracle bound (no key needed) | 32–2048 b, n ≤ 10⁶ | – | RSA-2048 needs n ≳ 3·10⁵ for W < 2^112 | oracle_bounds.csv |
| E3-F | support-exclusion lemma and H0′ | 32–48 b | 6 | lemma holds on all 360,000 vectors; obs/H0′ = 1.35 | support_exclusion.csv |
| E3-G | BKZ-b + Babai floor at large n | 2048 b | – | ≥ 10^43.5 (n = 10⁵) and ≥ 10^146 (n = 3·10⁵) candidates even with BKZ-500 | approx_cvp_floor.csv |

Failures and interruptions that were kept, not hidden:
- The fpylll strategy file was missing.
- The first census test was vacuous and was fixed to be non-vacuous.
- The first top-K enumeration with MPFR GSO returned wrong vectors at 56 bits: the top-1 distance was 2^10.2,
  against 2^6.1 for exact CVP. It was replaced by a shifted-target, long-double enumeration that is checked
  against exact CVP in every cell; 84 of 84 cells agree.
- Unpruned enumeration in dimension 64 (E3-D, 90 bits) was too slow on this machine. It was stopped, its
  40–80-bit rows were recovered from the log, and 88–100 bits were rerun with n = 48 (documented in the CSV
  file names).
- The first oracle run diverged for large n. It now reports `S_converged` and restricts to v ≤ N.

Not extrapolated: no Phase-3 *measurement* is projected to 2048 bits. E3-E and E3-G evaluate formulae at
2048 bits and are labelled heuristic.

## 5. Headline numbers

* Exact top-K (420,000 vectors): **52 relations against 143.5 expected** for random integers of the same sizes
  (HT density; 135.1 by matched random draws). **The lattice is depleted, not enriched** (ratio 0.36,
  p = 2.6·10⁻¹⁸). Conditioning on I4 brings the expectation to 95.6 (observed/expected 1.35).
* Residue exponent β (median per key): never below 1.24 at any (bits, n). It rises with bits at every n
  (+0.053, +0.022, +0.003 per bit for n = 24, 32, 48). β_min over 15,000 vectors rises from 0.17 (32 bits) to
  0.97–2.53 (128 bits).
* RSA-2048 oracle bound: 2^810 vectors at n = 10⁴, 2^217 at n = 10⁵, 2^85 at n = 3·10⁵. The BKZ-500 + Babai
  floor at the crossing point (n ≈ 10⁵) is ≳ 2^200 (figures/phase3_summary.png, panel d).

![Phase 3 summary](figures/phase3_summary.png)

(a) Median β = log₂|z|/log₂N of the 5,000 exactly-closest vectors (blue) and of Babai after LLL/BKZ-40 (red),
against modulus size. (b) Relations found vs the number expected for random integers of the same size, and,
for E3-F, for random integers obeying I4. (c) Candidates needed for a TNSS-style sr-pair dependency.
(d) RSA-2048: oracle lower bound vs BKZ + Babai floor against lattice dimension.

## 6. Mission 5: novelty test (scale: 1 = re-implementation of a known method; 2 = engineering improvement;
3 = new measurement or diagnostic of a known method; 4 = new mathematical result with proof or decisive
evidence, not found in the verified literature; 5 = demonstrated factoring benefit)

| Item | Closest prior work (PHASE3_REFERENCES.md) | Class |
|---|---|---|
| Controlled LLL/BKZ comparison with fplll | standard practice (R2–R5) | 1 |
| Exact integral LLL / Bareiss same-lattice check / cached exact GSO | engineering of the Phase-2 code | 2 |
| Exact top-K enumeration as the "infinite block size" limit | L3 used a "perfect optimizer" for the hybrid method; L4 compared optimisers | 3 |
| Size-only and matched-random null tests of lattice candidates | none found in L1–L9 | 3 |
| Support-exclusion lemma I4 and its measured depletion | not found in L1–L9. It is elementary and may be folklore | 3 (would be 4 only if confirmed absent from the wider literature, which was not checked) |
| Oracle bound W = 2Z*S(N) applied to RSA-2048 | standard smooth-number heuristics (S1) applied to this relation shape | 3 |
| BKZ + Babai residue floor (B4) | standard GSA reasoning (R3) | 3 |

Nothing reaches class 5. Nothing here is progress in integer factorisation. It is progress in
*understanding why* this construction does not factor.

## 7. Mission 6: decision

**Outcome C: mathematical limitation.** Reasons:
1. *Reduction-independence (measured):* exact enumeration, the best any reducer can do at ranking by distance,
   gives β ≥ 1.24 and no dependencies at any size from 32 to 128 bits. BKZ changes β by at most ~0.1.
2. *Wrong objective (identity):* |z| = v·N^{1−c}|ℓ| while the lattice norm sees only ‖e‖ and ℓ (I2, B2). The
   construction carries no information that couples lattice proximity to smoothness of z beyond its size, and
   the coupling it does carry is negative (I4).
3. *Cost consequences (heuristic, explicit):* with polynomial factor bases (Schnorr's n; TNSS's π(B) = 2nℓ),
   candidates per relation are N^{Θ(1)} for any fixed β > 0 (LATTICE_MATHEMATICS §6). With large bases the
   oracle bound and the BKZ floor together leave ≳ 2^200 candidates at RSA-2048.

The limitation is *not* that an RSA modulus hides information that weak keys leak; no weak-key structure was
used. It is that the construction's geometry does not encode what factoring needs.

Caveats: identities I1–I4 and B1–B2 are rigorous. Sections 5–6 rest on H0/H0′ (tested only up to 128 bits) and
on GSA. Conjecture C3.1 (β bounded below) is supported, not proved.

## 8. Mission 7: next directions, ranked (none started)

1. **SIQS beyond 176 bits** (engineering; class 1–2). It is the only route here that factors larger balanced
   semiprimes on this hardware. It gives an honest baseline but no RSA-2048 route (L[½, 1]).
2. **Number Field Sieve relation generation**: the most promising *mathematical* direction for this programme.
   NFS is the one place where lattice reduction demonstrably helps factoring (lattice sieving in the
   (a, b)-plane), and its norms are of size N^{1/d}, not N^{β≥1}. Schnorr's relation shape u − vN = z
   corresponds to the degree-1 case, which our bounds show is the weakest. A focused next phase would
   reproduce a small GNFS (degree 3–5, lattice sieve, filtering, block Lanczos/Wiedemann) at 100–160 bits and
   measure it against SIQS. Known algorithm: novelty class 1 unless a new idea emerges. L[⅓] remains
   ≈ 2^112 at RSA-2048.
3. **Alternative lattice constructions**: weightings that penalise v (an asymmetric ℓ₁ term is not a lattice
   norm), or multiplier embeddings. Low promise: the oracle bound of §5 applies to *every* generator of this
   relation shape. The best possible ordering still needs n ≳ 3·10⁵ at RSA-2048, where B4 applies.
4. **New relation generation beyond lattices** (e.g. hybrid ECM/QS cofactorisation): incremental constant
   factors only.

**Answer to the final question.** Stronger lattice reduction does **not** reveal a useful route. Within the
tested range, and under the stated heuristics, we have established that the existing Schnorr-style
construction cannot supply the needed information. Its candidates' residues are N^{≥1.2} in size, and their
smoothness is depleted, not enriched. No reducer can improve on exact enumeration, which fails the same way.
The most promising unexplored direction is the NFS family. There, lattices act on norms of size N^{1/d} rather
than on residues larger than N. It is a known L[⅓] method, not a break of RSA-2048.

## 9. Reproduction (from the repository root; Python 3 with fpylll 0.6.4, cysignals, numpy, pandas, scipy, matplotlib)

```
python TESTS/test_phase3.py                                                    # 50 checks, about 40 s
python SOURCE/experiments/exp_bkz_vs_lll.py 32,40,48,56,64,80,96,128 3 2       # E3-A, about 6 min
python SOURCE/experiments/exp_relation_census.py                               # E3-B, about 2 min
python SOURCE/experiments/exp_exact_enum_yield.py 32,40,48,56,64,80,96,128 3 5000   # E3-C, about 35 min
python SOURCE/experiments/exp_large_fb_yield.py 40,48,56,64,72,80 2 3000       # E3-D (n schedule 32/48)
python SOURCE/experiments/exp_large_fb_yield.py 88,96,100 2 3000 48 large_fb_yield_n48_88_100.csv
python SOURCE/experiments/exp_oracle_bounds.py                                 # E3-E, about 25 min
python SOURCE/experiments/exp_support_exclusion.py 32,36,40,48 6 5000          # E3-F, about 5 min
python SOURCE/experiments/exp_approx_cvp_floor.py                              # E3-G, seconds
python SOURCE/experiments/analyse_phase3.py                                    # aggregates + LATTICE_EXPERIMENTS.csv
```
Keys are fresh CSPRNG moduli on every run, so individual numbers vary. The aggregate statements above are what
should reproduce. The figure is drawn by the cell code recorded with figures/phase3_summary.png. The same
drawing code is in SOURCE/experiments/make_phase3_figure.py.

## 10. Phase-3 file map

PHASE3_REPORT.md · BKZ_VS_LLL.md · LATTICE_MATHEMATICS.md · LATTICE_HYPOTHESES.md · LATTICE_EXPERIMENTS.csv ·
PHASE3_REFERENCES.md · CHECKPOINT.md (Phase-2 version kept as CHECKPOINT_PHASE2.md) ·
SOURCE/rsalab/{schnorr_bkz.py, relation_bounds.py} · SOURCE/experiments/{exp_bkz_vs_lll.py,
exp_relation_census.py, exp_exact_enum_yield.py, exp_large_fb_yield.py, exp_oracle_bounds.py,
exp_support_exclusion.py, exp_approx_cvp_floor.py, analyse_phase3.py, make_phase3_figure.py} ·
TESTS/test_phase3.py (+ TESTS/results/test_phase3.csv) · data/phase3/* · figures/phase3_summary.png
