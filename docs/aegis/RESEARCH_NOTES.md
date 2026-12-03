# Research notes: the AEGIS Research Laboratory and GNFS module

Nothing in this module is new mathematics. The quadratic sieve (Pomerance, 1981), its self-initialising variant
(Contini, 1997), the number field sieve (Lenstra, Lenstra, Manasse and Pollard; Buhler et al., 1990–93), Wiedemann's
algorithm (1986) and Couveignes/Montgomery-style square roots are all decades old. The point of this
re-implementation is to have **every stage instrumented and readable**, and to compare the two sieves on **identical
moduli** under the same interpreter, with claim labels attached.

## Claim labels used in the store
| Label | Meaning in AEGIS | Examples |
|---|---|---|
| measured | Produced by code run here; factors verified by multiplication and BPSW + 40-round Miller–Rabin | SIQS/GNFS runs, LLL vs BKZ control, E4-A/E4-B rows |
| theoretical | A proved statement | Phase-3 support-exclusion lemma (I4) |
| heuristic | Depends on a standard but unproved assumption | Hildebrand–Tenenbaum smoothness estimates, GSA-based BKZ floor, Phase-3 asymptotic conclusion |
| unverified | Imported or reported, not re-checked here | (none at release) |

## SIQS (`aegis/research/siqs.py`)
* Knuth–Schroeppel multiplier choice; factor base of primes with (kN/p) = 1; `a` built as a product of factor-base
  primes near √(2kN)/M; all 2^(s−1) `b` values by Gray code with incremental root updates (self-initialisation).
* Sieve over [−M, M] with numpy `np.add.at` log accumulation; threshold with a slack term; candidates trial-divided
  over the factor base; one large prime (≤ `lp_mult`·p_max) with partial-relation combining.
* GF(2) elimination shared with the GNFS (`gnfs/linalg.py`).
* This is separate from the Phase 1/2 `rsalab.subexp.qs`, a single-polynomial QS with a block sieve that reached 176
  bits in Phase 2. The SIQS here is the one compared with GNFS.

## GNFS (`aegis/gnfs/`)
| Stage | Implementation | Notes / simplifications |
|---|---|---|
| Polynomial selection | Base-m, degree 3 (< 200 bits), monic, several m near N^(1/(d+1)), scored by size and a Murphy α estimate; irreducibility checked by distinct-degree factorisation mod small primes | No Kleinjung search, no skew optimisation, no rotation/translation |
| Factor bases | Rational primes p ≤ B; algebraic pairs (p, r) with f(r) ≡ 0 (mod p) via Cantor–Zassenhaus; 32 quadratic-character columns | Same bound on both sides |
| Line sieve | For each b, sieve a ∈ [−A, A] on both sides with log approximations; gcd(a, b) = 1 | numpy vectorised per prime |
| Lattice sieve | Special-q on the algebraic side; Gauss-reduced basis of the q-lattice; per-j line sieving in the (i, j) plane, mapped back to (a, b) | Line sieving inside the lattice, not Franke–Kleinjung bucket sieving |
| Large primes | One per side, bound = 30 · B | No 2LP/3LP, no cycle-finding beyond pairing |
| Filtering | Duplicate removal, then iterative singleton removal | No clique removal or merge |
| Linear algebra | Bit-packed dense Gaussian elimination (Python big integers as rows); scalar Wiedemann with Berlekamp–Massey for comparison | Block Lanczos / block Wiedemann not implemented |
| Square root | Product tree for δ = f′(α)² ∏(a − bα) exactly in Z[x]/(f); inert prime p ≡ 3 (mod 4) so F_{p^d} square roots use δ^((q+1)/4); Newton (Hensel) lift of δ^(−1/2) to a modulus above the coefficient bound; β = δ·δ^(−1/2); exact check β² = δ | Exact arithmetic, so feasible only at teaching sizes |
| Verification | gcd(φ(β) ± f′(m)∏(a − bm)^(1/2), N), then multiplication and BPSW + MR(40) on both factors | |

## Phase 4 experiments
* **E4-A** (`SOURCE/experiments/exp_gnfs_vs_siqs.py`, `data/phase4/gnfs_vs_siqs.csv`): SIQS vs GNFS (line, lattice) on
  the same CSPRNG balanced semiprimes. Results and interpretation in `GNFS_VS_SIQS.md`.
* **E4-B** (`exp_gnfs_linalg.py`, `data/phase4/gnfs_linalg.csv`): Gauss vs Wiedemann on the same GNFS matrices.

## Relation to Phases 1–3
Phase-3 Outcome C stands: the Schnorr-style lattice construction cannot supply useful relations. No further BKZ work
on it was done. The Research Laboratory's LLL/BKZ button reruns only a small control (40-bit, n = 24) so a user can
see the Phase-3 effect (better reduction, unchanged residue size) for themselves. All Phase 1–3 data are importable
as read-only experiment records, keeping their original claim types and negative findings.
