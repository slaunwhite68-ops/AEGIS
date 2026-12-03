# GNFS vs SIQS on identical moduli (Phase 4, experiments E4-A, E4-B, E4-C)

**Summary (measured).** On the same CSPRNG-generated balanced semiprimes from 64 to 104 bits, the SIQS in AEGIS
factored every modulus, taking a median of 0.4–2.0 s per size. The teaching-scale GNFS factored 19 of the 20
moduli-and-sieve runs it attempted. Its line-sieve version took a median of 4.4–254 s per size (64–96 bits), which
is 6–300× slower than SIQS on the same modulus. The special-q lattice sieve was a further 3–13× slower than the line
sieve. One 104-bit GNFS run was stopped at the 3,600 s limit, while the other 104-bit modulus finished in 32 s.
SIQS alone went on to 160 bits in 248 s. Every factorisation reported was verified. These results are what the
literature predicts: the QS/NFS crossover for optimised implementations is reported near 85–100 decimal digits
(about 280–330 bits), far above anything run here. **GNFS is not new and nothing here bears on RSA-2048.**

Figure: `figures/phase4_gnfs_vs_siqs.png`. (a) wall time; (b) GNFS-line stage shares; (c) linear algebra.

## 1. Set-up
* **Moduli.** `rsalab.keygen.challenge(bits)`: two random primes of exactly bits/2 bits from the OS CSPRNG. Only N is
  passed to the algorithms. There were 2 keys per size at 64, 72, 80, 88, 96 and 104 bits, and the same N was used
  for every method (E4-A). E4-B reuses key 0 at 64/72/80 bits. E4-C uses 1 new key per size at 112–160 bits.
* **Machine.** One process on one core of a 2-core Linux x86-64 container, CPython 3.13 with numpy 2.5. Wall time
  includes everything after N is given. Peak memory is the `tracemalloc` peak of Python and numpy allocations.
* **Verification.** Every reported factorisation was checked by p·q = N plus BPSW and 40-round Miller–Rabin on both
  factors (`rsalab.verify`). Runs that hit the time limit are recorded with status `timeout` and kept in the data.
* **Implementations.** `aegis/research/siqs.py` and `aegis/gnfs/*` (details in RESEARCH_NOTES.md). The parameters
  are fixed tables chosen by small pilot runs, the same for both keys of a size. There was no per-key tuning.
* **Reproduce.** `python SOURCE/experiments/exp_gnfs_vs_siqs.py 64,72,80,88,96,104 2 88 3600`;
  `exp_gnfs_linalg.py 64,72,80`; `exp_siqs_extension.py 112,120,128,136,144,152,160 1`.

## 2. E4-A: runtime, yield, matrices, memory
Medians per size from `data/phase4/gnfs_vs_siqs_summary.csv` (raw rows in `gnfs_vs_siqs.csv`).

| bits | SIQS s | GNFS-line s (min–max) | GNFS-lattice s (min–max) | SIQS matrix rows | GNFS-line matrix rows | SIQS peak MB | GNFS-line peak MB |
|---|---|---|---|---|---|---|---|
| 64 | 0.37 | 4.4 (2.5–6.3) | 15.8 (11.8–19.9) | 155 | 776 | 0.4 | 3.6 |
| 72 | 0.82 | 14.7 (10.1–19.2) | 63.2 (60.1–66.2) | 217 | 1,166 | 0.6 | 6.5 |
| 80 | 0.42 | 36.3 (34.5–38.0) | 116.7 (110.6–122.8) | 207 | 1,630 | 0.5 | 10.1 |
| 88 | 0.66 | 52.0 (18.2–85.7) | 327.8 (238.7–416.9) | 327 | 2,373 | 0.8 | 15.6 |
| 96 | 1.39 | 254.0 (177.8–330.2) | not run | 274 | 3,395 | 0.8 | 25.5 |
| 104 | 2.02 | 31.7 and **>3,600 (timeout)** | not run | 417 | 4,028 | 1.3 | 29.7 |

Verified factorisations: SIQS 12/12, GNFS-line 11/12, GNFS-lattice 8/8. The lattice sieve was run only up to 88
bits. It was slower than the line sieve at every size: 3.2–13.1× across the 8 paired runs.

Observations:
1. **SIQS was faster on every modulus**, by 5.7× (64-bit key 0) up to 300× (96-bit key 1). There is no crossover
   anywhere in the measured range.
2. **Sieving dominates GNFS.** The median sieve share of GNFS-line time was 56% at 64 bits and 80–96% above that
   (panel b). Polynomial selection and the square root together took under 1 s in every run.
3. **Filtering efficiency.** After duplicate and singleton removal, a median 28% of raw relations survived for the
   line sieve (31% for the lattice sieve). The line sieve produced no duplicates. The lattice sieve produced 0.2–1.2%
   duplicates from overlapping special-q lattices.
4. **Matrices.** GNFS matrices were 5–10× larger than SIQS matrices on the same N (776–4,028 vs 155–417 rows). Even
   so, linear algebra stayed under 6 s in every GNFS run.
5. **Large per-modulus variation in GNFS.** Two 104-bit moduli needed 200 and more than 32,275 sieve lines (32 s vs
   more than 3,600 s). Two 88-bit moduli took 18 s and 86 s. We checked whether |c1|/m of the base-m polynomial
   explains this. It does not: in 3 of 6 same-size pairs, the key with the smaller |c1|/m was the slower one. The
   cause is **not established**. The likely factors are the joint smoothness of the two norms and root properties,
   which a proper Murphy-E-scored, skewed, non-monic polynomial selection would control. That is not implemented
   (KNOWN_LIMITATIONS.md). An experimental log-norm score is included but was not benchmarked.
6. **Why the lattice sieve lost here.** The special-q sieve in AEGIS line-sieves inside each q-lattice in Python,
   with per-q basis reduction and remapping overhead. It has none of the bucket-sieving machinery that makes lattice
   sieving win in production sievers. At these sizes the overhead outweighs the yield gain. This is an
   implementation result, not a statement about lattice sieving in general.

## 3. E4-B: linear algebra (same GNFS matrices)
| bits | matrix | weight | Gauss s (dependencies) | Wiedemann s (dependencies) | factor found |
|---|---|---|---|---|---|
| 64 | 785 × 694 | 19,676 | 0.28 (48) | 602 (8), time budget reached | yes / yes |
| 72 | 1,178 × 1,153 | 30,878 | 0.62 (48) | 617 (1), time budget reached | yes / yes |
| 80 | 1,631 × 1,604 | 43,802 | 1.04 (48) | 629 (8), time budget reached | yes / yes |

Dense bit-packed elimination, using Python big integers as rows, was 600–2,100× faster than the scalar Wiedemann
implementation at these sizes. Wiedemann's advantage is asymptotic: it needs O(n) matrix-vector products and
O(weight) memory, which matters only for very large sparse matrices and in block form (block Wiedemann, as in
CADO-NFS). The scalar Python version does one product per bit and failed in many random projections. Block Lanczos
is not implemented.

## 4. E4-C: SIQS beyond the GNFS range (1 key per size; small samples)
| bits | 112 | 120 | 128 | 136 | 144 | 152 | 160 |
|---|---|---|---|---|---|---|---|
| SIQS s | 2.7 | 6.9 | 16.8 | 45.2 | 46.6 | 115.5 | 247.6 |
| factor base | 400 | 600 | 600 | 900 | 900 | 1,300 | 1,300 |
| polynomials (a values) | 52 | 102 | 306 | 575 | 583 | 1,000 | 2,406 |

All 7 were verified. The flat step between 136 and 144 bits comes from the parameter table, which is the same for
both sizes. With one key per size, these numbers should not be fitted.

## 5. What this does and does not show
* **Measured:** at 64–104 bits in pure Python, SIQS beats this GNFS on every modulus. GNFS cost is dominated by
  sieving and varies by more than 100× between moduli of the same size.
* **Consistent with literature (not re-derived here):** the QS/NFS crossover for optimised implementations lies near
  85–100 digits. Gaudry reports the CADO-NFS / msieve-QS crossover at about 85 digits. A pure-Python GNFS without
  production polynomial selection or bucket sieving would cross over much later, if at all, at sizes we did not run.
* **Not shown:** anything about RSA-2048, any new algorithm, or how GNFS scales in general. The 104-bit timeout is
  a property of this implementation and that modulus.
* The Phase 1/2 single-polynomial QS (`rsalab.subexp.qs`) reached 176 bits in Phase 2. That result stands and was not
  re-run.

## Data files
`data/phase4/gnfs_vs_siqs.csv` (32 rows; per-run JSON detail: stage times, filter stats, matrix, polynomial,
parameters, square-root info), `gnfs_vs_siqs_summary.csv`, `gnfs_linalg.csv`, `siqs_extension.csv`; logs
`data/phase4_bench.log`, `phase4_linalg.log`, `phase4_siqs_ext.log`. The E4-A run was interrupted by a machine
restart during the second 104-bit GNFS run. The script resumes from the saved CSV using the same N, so no modulus was replaced.
