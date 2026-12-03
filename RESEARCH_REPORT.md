# Research report — Phase 2 (current)

> The Phase-1 report is retained below the divider for the audit trail. Several of its claims were corrected or
> retracted in Phase 2 — consult INDEPENDENT_AUDIT.md before citing anything in the Phase-1 section.

## 1. Question
Can a new mathematical representation expose the factor structure of a properly generated balanced semiprime without the
usual exponential search or smoothness machinery? Finding: no evidence that it can. Every candidate with a concrete,
testable statement reduced to a known method or to the original factoring problem.

## 2. Corrected cost model
Smoothness probability (Dickman rho, validated in section 4.1) sets the relation yield of every congruence-of-squares
method, but it is not the whole cost. Detection cost (trial division vs sieving), relation count (factor-base size),
linear algebra (about B^2, memory-bound) and, for GNFS, polynomial selection and filtering each matter. CFRAC and QS use
auxiliary numbers of equal size; QS wins by sieving, not by smaller numbers. GNFS lowers the exponent by making its
two-sided norms sub-polynomially small. The Phase-1 "single smoothness bottleneck, size is the whole game" statement is
corrected (INDEPENDENT_AUDIT.md section B2).

## 3. Hypotheses and outcomes (full detail in MATHEMATICAL_HYPOTHESES.md)
| Hypothesis | Outcome | Classification |
|---|---|---|
| H-LAT0 Schnorr lattice relations, no leaked bits | 5 relations / 7020 CVPs (90 keys, 32-64 bits); median |u-vN| grows 2^48 -> 2^111, always above N | falsified at tested sizes; reproduces published refutations |
| H-2ADIC bitwise representation | nodes = 2^h - 1 exactly at delta=0; success threshold about 2 - sqrt 2 with side info | falsified without side info (proved); partial-exposure attack only |
| H-CRT local modular information | mutual information within permutation null (p >= 0.11) | falsified, as derived |
| H-REL large-prime variants | sieve length /2.4 (1LP), /5.1 (2LP); wall x2.2, x27 | Level 2, implementation-dependent |
| H-ALPHA QS value smoothness vs random | ratio 0.35-2.11, sign tracks alpha | known theory reproduced |
| C1 sub-L[1/3] needs smaller auxiliary numbers | not testable here | conjecture only, not claimed |

## 4. Measurements
4.1 Dickman rho predicts the smooth fraction of random integers within about 10% (9 configs, 200000 samples each).
4.2 QS (numpy block sieve) factored 56 of 56 CSPRNG keys from 56 to 176 bits, all verified; median 3 ms to 80 s.
    Exponential vs L[1/2] model selection is inconclusive (delta-AIC 0.4); polynomial is rejected.
4.3 ECM: 92 of 92 runs succeeded on 16-40-bit factors with a 64-bit cofactor; effort follows the smallest factor
    (data noisy, 3-5 reps, no stage 2).
4.4 Coppersmith (exact integral LLL): recovers p from 16 hidden low bits of an 80-bit key, fails at 24 hidden bits
    (reproduction of the N^(1/4) bound).
4.5 Reductions: phi(N), e*d-1, and a square-root oracle each factor 256-bit keys instantly (classical equivalences).

## 5. RSA-2048 feasibility (RSA2048_FACTORISATION.md)
The controlled anchors RSA-240 and RSA-250 confirm the L[1/3] shape to about 10%. Extrapolation gives roughly
1.7e14 to 8.8e15 core-years depending on the constant; the dominant uncertainty is the constant / o(1) term, the second
is unmodelled linear-algebra memory and communication.

## 6. Conclusion
Levels 1-2 reached; Levels 3-5 not. No genuinely new construction was found. The strongest remaining direction (stronger
lattice reduction, BKZ, for H-LAT0) has published negative evidence at much larger scale and is recorded as the next step
in CHECKPOINT.md; it was not started.

---
# PHASE 1 REPORT (superseded where INDEPENDENT_AUDIT.md says so)

# Factoring properly generated RSA moduli — an honest experimental study

**Scope.** Balanced semiprimes N = p·q with two *independently generated*, equal-size
primes (proper RSA key generation). Every factorization below was verified by
recomputing p·q = N. No result claims to break RSA-2048; the goal was to locate the
real mathematical bottleneck and test whether it can be moved.

## Verdict up front (taxonomy)

**Proven here (by construction + verification):**
- A congruence-of-squares engine (Dixon / CFRAC / Quadratic Sieve) that factors balanced
  semiprimes up to 88 bits, all verified.
- The cost of this whole family is dominated by one quantity — the *size* of the numbers
  tested for smoothness — measured directly (Exp 1).
- Large-prime variation yields a measurable, constant-factor improvement (Exp 2).
- ECM cost is set by the *smallest* prime factor, so balanced keys are its worst case (Exp 4).

**Conjecture / heuristic (standard, used with the o(1) caveat):**
- GNFS L_N[1/3,(64/9)^(1/3)] and QS L_N[1/2,1] extrapolations to RSA-2048 (Phase 4).

**Tested and FALSIFIED (my own hypothesis):**
- H-X, a quadratic-residue sieve accelerating Fermat on balanced N: prunes candidates but
  leaves the dominant O(√N) sweep intact — a constant/poly factor, not a complexity gain (Exp 5).

**NOT achieved (stated plainly):**
- No improvement to the *asymptotic complexity* of factoring balanced semiprimes.
- No method found that scales toward RSA-2048. RSA-2048 remains classically infeasible.

## 1. Baseline — no elementary method scales (Phase 1)
On a strong 64-bit key, trial division, Fermat and Pollard p−1 all fail immediately (no small
factor, primes not close, p−1 not smooth). Pollard rho is the general-purpose attack and its
measured time follows 2^(bits/4) = N^(1/4): 0.024 s (64-bit) → 0.83 s (88) → 41.4 s (104). The
geometric-mean growth is ≈4× per +8 bits — exactly the theoretical N^(1/4). rho is finished past
~120 bits.

## 2. Diagnostic — weak keys (Phase 2, NOT the main track)
For completeness, four structural attacks were verified on deliberately flawed keys: Fermat
(close primes), Pollard p−1 (smooth p−1), batch-GCD (shared prime across 300 keys; found exactly
the 2 injected), Wiener (42-bit d on a 512-bit modulus). These are the only ways RSA falls in the
real world, and none touches properly generated keys. Treated here strictly as a control.

## 3. The subexponential family and its single bottleneck (Phase 3)
**Instrument:** one GF(2)-linear-algebra core shared by Dixon, CFRAC and a from-scratch QS
(Tonelli–Shanks roots, log-sieving). Validated on balanced semiprimes (40–60 bit) with all
factorizations verified.

**Exp 1 — the smoothness lever (the fundamental bottleneck).** On an 80-bit balanced N with bound
B=500: residues of size ~N (Dixon) were smooth in 0/200,000 trials; halving the bit-length to
~√N (QS/CFRAC) gave P≈5×10⁻⁶. Dickman ρ predicts the ratio ρ(6.63)/ρ(8.81) ≈ 1.4×10³. *No new
arithmetic is involved — only the numbers get smaller.* This is precisely and only the lever GNFS
pulls (algebraic norms sub-polynomially small ⇒ L[1/3]).

**Exp 3 — tuned QS scaling.** QS factors balanced semiprimes 40→88 bit (0.008→1.7 s), all verified.
Honest caveat: over this small range an L[1/2] fit (R²=0.87) barely beats a pure-exponential fit
(R²=0.87); the range is too small to cleanly separate them, and pure Python cannot reach sizes that
would. Reported as-is, no overclaim.

**Exp 2 — large-prime variation (measurable improvement).** From an identical sieve, pairing
partial relations sharing a leftover prime added +60% relations at 80-bit (20→32) and +78% at
90-bit (116→207). **Classification: improves the *constant* in L[1/2], not the 1/2 exponent.** A
real optimization; not a complexity-class change. (A correctness subtlety: the shared large prime
must be divided out via its modular inverse, or the final congruence breaks — fixed and verified.)

## 4. Why balanced is the worst case (Exp 4, ECM)
With a fixed 50-bit large prime, ECM time rose with the *small* factor: 12-bit→0 s, 20-bit→0.05 s,
28-bit→0.57 s — independent of N's total size. ECM's cost is L_p[1/2] in the *smallest* factor p.
A balanced RSA-2048 modulus has smallest factor ~1024-bit, so ECM there is L[1/2] in a 1024-bit
number — astronomically worse than GNFS. **ECM is ruled out for balanced RSA.**

## 5. Original hypothesis H-X, tested and falsified (Exp 5)
*Hypothesis:* for N=t²−s² (t=(p+q)/2, s=(p−q)/2), sieve Fermat's candidate t by requiring t²−N to
be a quadratic residue mod many small primes. *Measured:* (i) the Fermat window W=t_true−⌈√N⌉ grows
as ~2^(bits/2)=√N — exponential; (ii) the QR-sieve prunes survivors like c^k (c≈0.5–0.75 per prime),
matching the product of per-prime residue densities. *Verdict:* pruning reduces only the subdominant
perfect-square *checks*; the dominant O(√N) window *sweep* is untouched. **H-X is a constant/poly
heuristic, not a complexity improvement.** This is exactly why QS abandons "find the one t at
distance √N" for "collect L[1/2] small smooth relations" — the genuine conceptual leap, shown from
the failure side.

## 6. Extrapolation to RSA-2048 (Phase 4, heuristic)
Asymptotic L-formulae, o(1) dropped — order-of-magnitude only. Anchors: RSA-250 (829-bit) = 2700
core-years (actual, 2020); my QS = 1.2 s at 88-bit.

| bits | GNFS core-years | × vs RSA-250 | QS core-years |
|---|---|---|---|
| 512 | 7.2×10⁻² | 2.7×10⁻⁵ | 3.4×10⁵ |
| 768 | 4.4×10² | 0.16 | 6.4×10¹⁰ |
| 1024 | 5.4×10⁵ | 2.0×10² | 2.2×10¹⁵ |
| 2048 | 6.3×10¹⁴ | 2.3×10¹¹ | 6.1×10²⁹ |

RSA-2048 by GNFS ≈ 6×10¹⁴ core-years, ~2×10¹¹× the largest number ever factored. QS (L[1/2]) is
~10¹⁵× worse still — the exponent 1/3 vs 1/2 *is* the whole difference.

![Measured factoring times and heuristic extrapolation](rsa_scaling.png)

*Figure. (a) Measured pure-Python single-core times: Pollard rho (N^(1/4)) and this study's
Quadratic Sieve. (b) Heuristic core-year extrapolation of QS L[1/2] and GNFS L[1/3], anchored at
RSA-250 (actual) and this study's 88-bit QS; dotted line marks RSA-2048.*

## 7. What would actually move the exponent
Only a new *representation* producing smaller or non-random auxiliary numbers has ever lowered the
exponent (CFRAC→QS→GNFS: N → √N → sub-poly norms). H-X tested one such idea and failed. A classical
sub-L[1/3] algorithm would be a historic result; nothing in these experiments approaches it.
Shor's algorithm changes the picture only on a (nonexistent at scale) fault-tolerant quantum computer.

## Reproducibility
All runs: Claude Science Python kernel, single core, fixed RNG seeds. Data files: phase1_rho_scaling.csv,
qs_scaling.csv, extrapolation.csv. Every factorization verified by p·q = N.


---

## 8. Feasibility audit of the RSA-2048 estimate (Mission Five)
Cross-checking the two real records against a zero-o(1) L[1/3] curve: calibrating at RSA-768
overpredicts RSA-250 by **4.5x** (and vice-versa), because the records span 2009->2020 and fold in
a decade of algorithmic/hardware gains — they are not on one controlled curve. RSA-2048 point
estimates: 6.3e14 core-years (from RSA-250) vs 2.8e15 (from RSA-768); a +/-5% change in the GNFS
constant moves the estimate ~14x. **Honest statement: ~10^13-10^17 core-years**, with GNFS
linear-algebra memory (tens of TB-PB) a plausibly binding limit on its own. The earlier single
figure 6.3e14 should be read as one model point in that band.

## 9. Lattice route tested: Coppersmith/LLL information threshold
A from-scratch LLL + Howgrave-Graham was run on an 89-bit balanced N, hiding the low L bits of p.
Full factor recovery (verified) for **L <= 21**, failure for **L >= 22**, matching the Coppersmith
bound N^0.25 = 2^22.2. Conclusion: lattice reduction is a genuinely different mechanism but a
**partial-key-exposure attack** — it needs ~half of a factor's bits known in advance. A properly
generated balanced modulus leaks zero bits, so it provides **no information about the factors**.

## 10. Honest scorecard (Levels 1-5)
L1 Reproduction ACHIEVED; L2 Optimisation ACHIEVED (constant-factor); L3 Original mathematics
PARTIAL/NEGATIVE (hypotheses falsified + original characterisations, no positive new algorithm);
L4 asymptotic breakthrough NOT ACHIEVED; L5 RSA-2048 NOT ACHIEVED. Realistic terminus: Outcome B.
