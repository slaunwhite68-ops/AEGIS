# Literature review and novelty assessment
References by number refer to `REFERENCES.md` (V = verified this session, U = unverified).

## 1. Landscape (established)
Exponent α in L_N[α,c] orders the general methods: Dixon/CFRAC/QS at α=1/2 [15], GNFS at α=1/3 [20]; ECM is L_p[1/2] in the
smallest factor p [18]; lattice methods are polynomial-time **given partial information** [7,8,11,17]; Shor is polynomial-time on a
fault-tolerant quantum computer [26]. Records: RSA-768 (2009, ~2000 core-years) [4], RSA-240 and RSA-250 (2019–20, ~900 and ~2700
core-years, same hardware/software) [1–3]. No classical general method below L[1/3] is known; no matching lower bound is known.

## 2. Hypothesis-by-hypothesis prior art
| Hypothesis (this project) | Closest known result | Established already | What this project changes | Verdict |
|---|---|---|---|---|
| H-CRT: N mod ℓ reveals p mod ℓ | elementary; equidistribution of primes in residue classes | trivially no local information | quantified with MI + permutation tests on 20 000 keys | **rediscovery / confirmation** |
| H-2ADIC: LSB-first branch-and-prune | Heninger–Shacham 2009 [11] (random known bits, incl. p,q-only case) | pruning thresholds; exponential without side info | independent derivation of p,q-only branching 2−2δ+δ²/2 (δ*=2−√2), measured transition; exact 2^h−1 node count at δ=0 | **reproduction**; the p,q-only threshold value is derived here and *not* verified against [11]'s text |
| Lattice with no leaked bits (Schnorr) | Schnorr 2021 [12]; refutations [13,14] | claim widely judged unfounded; yield collapses | independent re-implementation and measurement at 32–64 bits | **reproduction of refutation** |
| Coppersmith threshold | Coppersmith 1996 [7,8], Howgrave-Graham [9], Rivest–Shamir (1/3) [17] | ¼·log₂N known bits of P suffice | reproduction only | **reproduction** |
| Fermat + QR exclusion (H-X) | classical exclusion-moduli Fermat refinements | yes | none | **rediscovery** |
| Large-prime variations | Lenstra–Manasse [5], Boender–te Riele [6] | constant-factor gains; 2LP pays off ≳75 digits | controlled measurement showing net slowdown at ≤104 bits in a numpy-sieve implementation | **reproduction + engineering note** |
| Smoothness of QS values vs random | Dickman/CEP [16,23]; multiplier/α theory [28] | yes | measured ratio 0.35–2.1 tracking α | **reproduction** |
| Information-equivalent quantities (φ, λ-multiples, √ oracle) | Miller 1976 [22], Rabin 1979 [21] | proven reductions | executable demonstrations | **reproduction** |

## 3. Novelty statement
Nothing in this repository is claimed as a new factoring algorithm or a new mathematical theorem. The independent contributions are
(i) a fully verified, reproducible test harness; (ii) controlled measurements that **corrected** several Phase-1 claims; (iii) an
explicit derivation-plus-measurement of the p,q-only 2-adic pruning threshold (likely already known — flagged unverified).
