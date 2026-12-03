# LATTICE_HYPOTHESES (Phase 3)

Status vocabulary:
- **Rejected**: the data contradict it.
- **Supported**: the data agree within the tested range; no proof.
- **Proved**: a mathematical proof is given in LATTICE_MATHEMATICS.md.
- **Open**: not testable with what was run.

Every test receives N only, from CSPRNG balanced semiprimes (`rsalab.keygen.challenge`). Factors are used
only by `verify()`. No result below is a factorisation, and none was obtained in Phase 3.

| ID | Hypothesis | Test | Result | Status |
|---|---|---|---|---|
| H3.1 | The Phase-2 failure (5 relations in 7,020 CVPs; |z| > N) was caused by poor LLL quality | E3-A: exact integral LLL vs fplll LLL on identical (N, f, targets); 96 cells per method | Median Δβ = 0.000 (n = 24, p = 0.18; n = 48, p = 0.34). Both give β ≈ 1.4 (n = 24) and 1.95 (n = 48). The original float64 LLL was *broken*, not weak: it returned a different lattice in 30 of 48 cells per n, every cell from 56 bits up | **Rejected** (float bug confirmed, Phase-2 defect C1) |
| H3.2 | BKZ with larger block size produces residues |z| < N and hence relations | E3-A: BKZ-10/20 (n = 24), BKZ-10/20/30/40 (n = 48), paired against fplll LLL | rhf 1.0116 → 1.0089 and orthogonality defect 51.2 → 45.4 (log₂), but β unchanged except BKZ-20 at n = 48 (median Δβ = −0.088, p = 0.002). 1 distinct relation in 3,744 BKZ candidates; 0 dependencies | **Rejected** |
| H3.3 | Exact CVP / exact top-K enumeration (the β → n limit of BKZ) would succeed where Babai fails | E3-C: exact top-5000, 84 (bits, n, c, key) cells, 32–128 bits | 52 relations in 420,000 vectors. No key reached n + 2. β median 1.24–6.50; β increases with bits at every n (p ≤ 0.012) | **Rejected** |
| H0 | Smoothness of z depends only on |z| (no lattice-specific enrichment) | E3-C, against HT density and matched random integers | observed / expected = 0.36 (p = 2.6·10⁻¹⁸): *depleted*, not enriched | **Rejected as stated**; replaced by H0′ |
| H0′ | z behaves like a random integer of its size that is coprime to the primes used by e | E3-F: 72 cells, 360,000 vectors, coprime-conditioned matched null | observed 129 vs 95.6 (ratio 1.35). Remaining small excess: hypothesis H3.5 | **Supported** (to within a factor 1.35) |
| I4 | z is coprime to every p_i with e_i ≠ 0 (p_i ∤ N) | proof; E3-F and TESTS (every candidate checked) | holds for all 360,000 + 900 test vectors | **Proved** |
| H3.4 | Enough relations *exist* in small boxes, and are merely not found | E3-B exhaustive census, 14 boxes at 32–40 bits | 236 relations exist; 4 boxes have ≥ n + 2. They sit at a median 86,000× the exact-CVP distance (Gaussian-heuristic rank ~10^59, minimum 10^15.7) | **Supported**: they exist but are unreachable by any distance-ordered search |
| H3.5 | The residual 1.35× excess over H0′ comes from the unit structure of u and v modulo the *unused* primes (P(p | z) = 1/(p−1) rather than 1/p; z always even when 2 is unused) | not separately tested | — | **Open** (an O(1) local factor in any case; it cannot change exponential scaling) |
| H3.6 | Changing the scaling exponent c reduces |z| | E3-C, c ∈ {0.8, 1.0, 1.2} at 48 and 64 bits | β increases with c: 1.37 / 1.48 / 1.73 at 48 bits and 1.25 / 1.63 / 2.24 at 64 bits. No relations at 64 bits for any c | **Rejected** (in the tested direction; c < 0.8 not tested) |
| H3.7 | sr-pairs with a large z-base (TNSS-style B = p_{2nℓ}) scale polynomially | E3-D: exact top-3000, 40–100 bits, 2 keys per size | observed/null = 0.70 (p = 1.2·10⁻⁸). Candidates needed grow from 10^4.8 (40 bits) to 10^8.8 (100 bits). An exponential fit is preferred over a power law, but weakly (ΔAIC 2.8). The power-law fit would be bits^9.7 | **Not supported** in the measured range. The asymptotic argument (LATTICE_MATHEMATICS §6) predicts exponential growth for any polynomial B |
| H3.8 | At RSA-2048 a perfect candidate ordering (oracle) would make the relation shape feasible | E3-E, HT oracle bound | needs n ≳ 3·10⁵ lattice primes for W < 2^112. At that n, BKZ-500 + Babai gives ≥ 10^146 candidates (E3-G) | **Rejected** for BKZ/Babai-based methods (heuristic). Feasible only with exact CVP in dimension ≳ 10⁵, for which no algorithm is known |

## Conjectures (stated, not proved)

- **C3.1.** For Schnorr's lattice with c ≥ 0.8 and n ≤ (ln N)², the median β of the exactly-closest vectors is
  bounded below by a constant > 1 as N → ∞. Evidence: E3-C; β never fell below 1.24 at any (bits, n). Fails if
  a larger-n experiment shows β decreasing toward ½.
- **C3.2.** Under H0′ no distance-ordered generator on this lattice beats Dixon's L[½, √2] asymptotically.
  Basis: LATTICE_MATHEMATICS §6 with β ≥ 1.

## What would overturn the Phase-3 conclusion

Any one of the following, measured on CSPRNG keys with N only:
- a construction or weighting whose top-K vectors show obs/expected ≫ 1 under H0′ (true enrichment);
- β decreasing with bit length at the best n;
- a dependency found at ≥ 64 bits from fewer candidates than the size-only null predicts.
