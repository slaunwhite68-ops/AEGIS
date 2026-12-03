# Phase 3 references

Status key: **V** = the bibliographic facts (authors, title, venue, year, identifier) were checked against a primary or index record during Phase 3, and the content attributed to the source was read in that record; **V-meta** = bibliographic facts checked, content attributed only as far as the abstract or index record states it; **U** = not checked in Phase 3 (carried over or cited from memory; do not rely on it without checking).

Phase-1/2 references remain in `REFERENCES.md`. They are not repeated here unless Phase 3 uses them.

## Lattice factoring: the construction under test and its evaluations

| # | Reference | Status | Used for |
|---|---|---|---|
| L1 | C. P. Schnorr, *Fast factoring integers by SVP algorithms, corrected*, IACR ePrint 2021/933 (also 2021/232) | V (REFERENCES.md [12]; cited as ePrint 2021/933 in L3's reference list) | The construction (prime-number lattice, target, fac/sr relations) |
| L2 | C. P. Schnorr, *Factoring integers and computing discrete logarithms via Diophantine approximation*, EUROCRYPT '91, LNCS 547, pp. 281–293 (1991) | V-meta (cited with these details in L3's reference list) | Origin of the approach |
| L3 | T. Khattar, N. Yosri, *A comment on "Factoring integers with sublinear resources on a superconducting quantum processor"*, arXiv:2307.09651 (2023) | V | Independent reimplementation: the sublinear-dimension hybrid factors only up to about 70 bits and then does not find enough relations |
| L4 | W. Aboumrad, D. Widdows, A. Kaushik, *Quantum and classical combinatorial optimizations applied to lattice-based factorization*, arXiv:2308.07804 (2023) | V | Independent reproduction: lattice-based factoring does not scale; simple classical heuristics beat the quantum optimisers |
| L5 | L. Ducas, *SchnorrGate*, https://github.com/lducas/SchnorrGate (2021); results quoted in the Microsec PKI blog post "RSA's not dead yet" (https://www.microsec.hu/en/pki-blog/rsas-not-dead-yet) | V-meta (repository existence and the quoted run b=40, n=47, 1000 trials, 0 relations as reported by the blog; the repository itself was not read) | Prior experimental evidence; our E3-C reaches the same qualitative result with exact enumeration |
| L6 | L. Ducas, *Schnorr's approach to factoring via lattices*, RISC seminar slides, CWI, 20 May 2021 (https://projects.cwi.nl/crypto/risc_materials/2021_05_20_ducas_slides.pdf) | V-meta | Context; also points to A. I. Vera, *A note on integer factorization using lattices*, arXiv:1003.5461 (2010) (U) |
| L7 | B. Yan et al., *Factoring integers with sublinear resources on a superconducting quantum processor*, arXiv:2212.12372 (2022) | V-meta (cited with this identifier by L3) | The claim of RSA-2048 with 372 qubits that L3/L4 refute |
| L8 | A. Grebnev et al., arXiv:2303.04656 (2023) | V-meta (abstract: additional resource analysis needed for the proposed quantum factorisation algorithm) | Context |
| L9 | M. Tesoro, I. Siloi, D. Jaschke, G. Magnifico, S. Montangero, *Integer factorization via tensor network Schnorr's sieving* (TNSS), arXiv:2410.16355 (v3) | V (content read on arXiv HTML v3) | Strongest recent pro-claim: factors RSA numbers up to 100 bits with lattice dimension 64 and z-smoothness base π₂ = 2nℓ; claims polynomial scaling from numerical evidence only. Tested against our E3-D and E3-E |

## Lattice reduction and enumeration

| # | Reference | Status | Used for |
|---|---|---|---|
| R1 | A. K. Lenstra, H. W. Lenstra Jr., L. Lovász, *Factoring polynomials with rational coefficients*, Math. Ann. 261 (1982) 513–534 | V (REFERENCES.md [10]) | LLL |
| R2 | C. P. Schnorr, M. Euchner, *Lattice basis reduction: improved practical algorithms and solving subset sum problems*, Math. Programming 66 (1994) 181–199 | V-meta | BKZ with Schnorr–Euchner enumeration (what `fplll_bkz_<b>` runs) |
| R3 | Y. Chen, P. Q. Nguyen, *BKZ 2.0: better lattice security estimates*, ASIACRYPT 2011, LNCS 7073 | V-meta | BKZ 2.0. We could **not** run BKZ 2.0 because the fpylll 0.6.4 wheel has no default strategy file (BKZ_VS_LLL.md §2) |
| R4 | N. Gama, P. Q. Nguyen, O. Regev, *Lattice enumeration using extreme pruning*, EUROCRYPT 2010, LNCS 6110, pp. 257–278 | V | Pruned enumeration. Not used: E3-C uses unpruned (exact) enumeration |
| R5 | The FPLLL development team, *fplll, a lattice reduction library* (https://github.com/fplll/fplll), and *fpylll* (https://github.com/fplll/fpylll), version 0.6.4 from PyPI | V | LLL, BKZ, CVP and enumeration used in E3-A/E3-C |
| R6 | H. Cohen, *A Course in Computational Algebraic Number Theory*, GTM 138, Alg. 2.6.7 (integral LLL) | U (REFERENCES.md [25]) | The Phase-2 exact integral LLL |

## Smooth numbers

| # | Reference | Status | Used for |
|---|---|---|---|
| S1 | A. Hildebrand, G. Tenenbaum, *On integers free of large prime factors*, Trans. AMS 296 (1986) 265–290, doi:10.2307/2000573 | V-meta | Saddle-point estimate of Ψ(x,y) used for every smoothness density in Phase 3. Its accuracy here was checked against exact counts: 3–4 % error (data/phase3/smooth_density_validation.csv) |
| S2 | A. Hildebrand, G. Tenenbaum, *Integers without large prime factors*, J. Théorie Nombres Bordeaux 5 (1993) 411–484 | V-meta | Survey; Dickman ρ background |
| S3 | J. D. Dixon, *Asymptotically fast factorization of integers*, Math. Comp. 36 (1981) 255–260 | U | Random-squares baseline L[1/2, √2] for residues of size N (LATTICE_MATHEMATICS.md §6) |

## Other

| # | Reference | Status | Used for |
|---|---|---|---|
| O1 | E. Barker, NIST SP 800-57 Part 1 Rev. 5, *Recommendation for Key Management: Part 1 – General* (May 2020), doi:10.6028/NIST.SP.800-57pt1r5 | V-meta (RSA-2048 ↔ 112-bit security strength, as reproduced from its comparable-strength table by secondary sources; the table itself was not opened) | The 112-bit reference line in figures/phase3_summary.png (d) |
| O2 | Y. Chen, *Réduction de réseau et sécurité concrète du chiffrement complètement homomorphe*, PhD thesis, ENS Paris (2013): root-Hermite-factor formula δ(b) | U | E3-G (B4) |
| O3 | 2^{0.292 b} classical sieving cost per SVP call (Becker–Ducas–Gama–Laarhoven, SODA 2016) | U | E3-G (B4) |

## Claims we did not verify

- That BKZ 2.0 or progressive BKZ would change E3-A: not tested (no strategy file). E3-C (exact enumeration) supersedes it for the question asked, because no reduction algorithm can rank lattice vectors better than exact distance order.
- The TNSS scaling claim T ≲ O(ℓ^59 log³ ℓ) was read but not reproduced. Our E3-D measures the same construction family (exact top-K instead of tensor-network sampling) and E3-E bounds it.
