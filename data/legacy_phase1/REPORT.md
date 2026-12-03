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
