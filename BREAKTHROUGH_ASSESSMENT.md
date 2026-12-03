# Breakthrough assessment (Phase 2)

| Level | Status | Evidence |
|---|---|---|
| 1 Reproduction | **ACHIEVED** | 12 algorithm families reproduced and verified: trial division, Fermat, Pollard ρ, p−1, Dixon, CFRAC, QS (+1LP, +2LP), ECM, Coppersmith/LLL, branch-and-prune, Schnorr-type lattice relations, Wiener, batch-GCD, Miller/Rabin reductions. Suite: 34 tests, 0 failures (`TESTS/results/test_results.csv`). |
| 2 Engineering improvement | **ACHIEVED, narrowly** | numpy block-sieve QS factors 112-bit keys in ~0.4 s vs Phase-1's 1.7 s at 88 bits (same machine; implementation gain, not algorithmic). Large-prime variants cut sieve length 2.4–5.1× but were net slower here. |
| 3 Original mathematical contribution | **NOT ACHIEVED** | Every hypothesis tested is a reproduction or rediscovery of known results (LITERATURE_REVIEW.md). The p,q-only branch-and-prune threshold 2−√2 was derived independently but is probably known. |
| 4 Complexity breakthrough | **NOT ACHIEVED** | No hypothesis changes any exponent. |
| 5 RSA-2048 factorisation | **NOT ACHIEVED** | No 2048-bit modulus factored; no factors to report. |

## Discovered / disproved / improved
* **Disproved (by derivation + experiment):** local modular information (H-CRT); 2-adic representation without side information (H-2ADIC,
  exact 2^h−1); lattice relation generation without leaked bits (H-LAT0: 5 relations in 7 020 CVPs, residues larger than N).
* **Corrected from Phase 1:** single-bottleneck narrative; Dickman evidence (was one event); QS-scaling claims; large-prime "improvement";
  originality of H-X and the Coppersmith framing; the 4.5× anchor discrepancy; the unsourced matrix-memory figure (retracted).
* **Improves existing methods:** nothing beyond implementation speed.
* **Changes the complexity landscape:** nothing.

## What remains between this research and RSA-2048
A method below L[1/3] (none known, none found) or scaled quantum hardware. The gap is ≥10¹¹× the largest classical factorisation to date.
