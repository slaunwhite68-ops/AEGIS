# LATTICE_MATHEMATICS: what Schnorr's prime-number lattice can and cannot deliver

Phase 3, Mission 3. Each statement is labelled:
- **Identity**: exact algebra.
- **Bound**: a rigorous inequality.
- **Heuristic**: follows from a stated independence assumption.
- **Measured**: from an experiment in this repository, with the file it comes from.

Notation: n lattice primes p_1 < … < p_n (y = p_n); a permutation f of {1,…,n}; scaling C = ⌊N^c⌉;
ψ'_y(x) is the local density of y-smooth integers near x, and Ψ_y(x) is their count up to x.

## 1. The construction (as implemented in Phase 2 and Phase 3)

The basis rows are b_i = f_i·e_i + ⌊C ln p_i⌉·e_{n+1} ∈ ℤ^{n+1} (i = 1..n). The target is t = ⌊C ln N⌉·e_{n+1}.
For an integer exponent vector e, the lattice vector is b(e) = Σ e_i b_i, and

u(e) = ∏_{e_i>0} p_i^{e_i},  v(e) = ∏_{e_i<0} p_i^{−e_i},  z = u − vN.

A **fac-relation** is a vector with z ≠ 0, gcd(uv, N) = 1 and z p_n-smooth. Then u ≡ z (mod N) with both sides
p_n-smooth, and n + 2 such relations give a GF(2) dependency. An **sr-pair** (Schnorr 2021; TNSS) asks only
that z be B-smooth for a larger bound B, and then π(B) + 1 of them are needed. For every lattice vector,
whatever algorithm produced it, u and v are p_n-smooth by construction.

## 2. Identities

**(I1) Distance.** Let ε := ln u − ln v − ln N, and let δ_i, δ_N ∈ [−½, ½] be the rounding errors. Then

  ‖b(e) − t‖² = Σ f_i² e_i² + ℓ²,  ℓ = Cε + δ,  δ = Σ e_i δ_i − δ_N,  |δ| ≤ (‖e‖₁ + 1)/2.

**(I2) Residue.** z = vN(e^ε − 1), hence |z| = vN|ε|(1 + O(|ε|)) = v · N^{1−c} · |ℓ − δ| · (1 + O(|ε|)).
For c = 1 this is |z| ≈ v·|ℓ − δ|. The additive residue grows linearly in v. The lattice distance sees v only
through ‖e‖.

**(I3) Determinant.** The matrix-determinant lemma applied to BBᵀ = D² + ccᵀ, with D = diag(f) and c_i = ⌊C ln p_i⌉, gives

  det L = ∏ f_i · (1 + Σ c_i²/f_i²)^{1/2} ≈ n! · C · W,  W := (Σ (ln p_i / f_i)²)^{1/2}.

**(I4) Support exclusion (new in this repository; proof below; checked on 360,000 exactly-closest vectors in
E3-F with no exception).** If p_i ∤ N and e_i ≠ 0, then p_i ∤ z.
*Proof.* The supports of u and v are disjoint. If e_i > 0 then p_i | u and p_i ∤ vN, so p_i ∤ u − vN. If e_i < 0
then p_i | vN and p_i ∤ u, so again p_i ∤ z. ∎
**Consequence:** z can be p_n-smooth only over the *unused* primes P₀(e) = {p_i : e_i = 0}. The closer vectors
use more primes as N grows. E3-F measures a median |P₀| of 12, 11, 10 and 8 for n = 24 at 32, 36, 40 and 48
bits (data/phase3/aggregate_support_exclusion.csv). The effective factor base for z therefore shrinks exactly
where it is needed. I4 explains the depletion in §7: relations are rarer than for random integers of the same size.

## 3. Bounds

**(B1) Forced length (Bound).** Σ |e_i| ln p_i ≤ ‖(f_i e_i)‖₂ · W by Cauchy–Schwarz, and ln u − ln v = ln N + ε.
Hence every lattice vector whose last coordinate is near the target's satisfies
‖(f_i e_i)‖₂ ≥ (ln N − |ε|)/W.

**(B2) Size of v (Identity).** ln v = ( Σ|e_i| ln p_i − ln N − ε ) / 2. The weighted ℓ₁-mass of e beyond ln N
goes half into v. The CVP objective penalises this excess only through ‖e‖₂. This is why the closest vectors
have large v, and by (I2) large |z|.

**(B3) Rounding window (Bound).** The lattice resolves ε only to about |δ|/C. For c ≤ 1 generic vectors have
|z| ≳ v·N^{1−c}·|δ|. Raising c narrows the window by N^{c−1}, but vectors inside it then become rarer (§5),
so v must grow to compensate. E3-C measures the net effect at 48 and 64 bits: the median β *increases* with c
(c = 0.8, 1.0, 1.2 gives β = 1.37, 1.48, 1.73 at 48 bits, and 1.25, 1.63, 2.24 at 64 bits).

**(B4) Approximate-CVP floor (Heuristic: GSA plus Chen's root-Hermite formula).** After BKZ-b in dimension n,
Babai's error is about ½·max‖b*_i‖ ≈ ½·δ(b)^n·det^{1/n}. Since |z| ≳ |ℓ| ≥ dist/√(n+1), the candidates satisfy
log₂|z| ≳ n·log₂δ(b) + (log₂ det)/n − ½log₂ n. This floor grows **linearly in the dimension**. It applies to every
large-n variant of the method that does not solve CVP exactly (data/phase3/approx_cvp_floor.csv).

## 4. Reduction-independence: why a better reducer cannot fix the yield

Let 𝒢 be any procedure that outputs a multiset 𝒱 of lattice vectors: any reduction, preprocessing, Babai,
or pruned or exact enumeration. The number of fac-relations it finds is Σ_{b∈𝒱} 1[z_b is p_n-smooth].

**H0 (size-only hypothesis).** P(z_b is B-smooth) = ψ'_B(|z_b|).
**H0′ (refined by I4).** z_b behaves like a random integer of size |z_b| that is coprime to the primes in supp(e).

Under H0 or H0′ the yield depends only on the sizes |z_b| (and on the supports). A reducer can raise the yield
only by changing what it returns in those two respects. Exact top-K enumeration returns the K vectors of
smallest distance. It is the β → n limit of BKZ-β plus perfect CVP. E3-C measures its |z| distribution directly.

## 5. Existence counts and an oracle bound (algorithm-independent; Heuristic H0)

The expected number of triples (u, v, z) with u, v p_n-smooth, v ≤ V, 0 < |z| ≤ Z and z B-smooth is

  R(V, Z) = 2 Ψ_B(Z) · S_V(N),  S_V(N) := Σ_{v ≤ V, v p_n-smooth} ψ'_{p_n}(vN).

The number of smooth **pairs** with |u − vN| ≤ Z is 2Z·S_V(N). These pairs are exactly the lattice vectors
with that residue bound. Hence **even an oracle that lists lattice vectors in increasing |z| must inspect**

  W = 2 Z* S_V(N) vectors, where R(V, Z*) = π(B) + 1.

No reduction, enumeration, quantum or tensor-network sampler that draws candidates from this lattice can need
fewer candidates under H0. Under H0′ it needs more, by I4. We compute S_V(N) by integrating the HT density over
s = ln v (rsalab/relation_bounds.py), with V = N. We also flag whether S keeps growing for V = N², N³; when it
does (α > ½), relations are not scarce at large v, and cost is set by search rather than existence.

Validation: the census (E3-B) counts all relations in 14 boxes at 32–40 bits. It finds 236 relations,
against an independence prediction of 1,090. The deficit has the same direction as I4. The bound is therefore
conservative, not optimistic.

## 6. Consequences for asymptotic cost (Heuristic)

Let the candidate residues satisfy |z| ≈ N^β, and let the smoothness base for z be y_z.

* **Polynomial factor bases** (Schnorr: n = O(ln N / ln ln N); TNSS: π(B) = 2nℓ). Here ln y_z = Θ(ln ln N) and
  u_z = β ln N / ln y_z, so ψ'(N^β) = exp(−(1+o(1)) u_z ln u_z) = N^{−Θ(β)}. The number of candidates per
  relation is **N^{Θ(1)}, exponential in the bit length**, for every fixed β > 0. Only β → 0 (|z| = N^{o(1)})
  could support a polynomial-resource claim. The measured β (§7) is ≥ 1.2 in the median and does not decrease.
* **Subexponential factor bases** y_z = L_N[½, a]. Residues of size N^β give at best the Dixon-type cost
  L_N[½, √(2β)]; β = 1 is Dixon's random squares, L[½, √2]. QS corresponds to β = ½ (L[½, 1]). GNFS is
  L[⅓, (64/9)^{1/3}]. A Schnorr-type method beats QS only if β < ½ **and** each candidate costs no more than a
  sieve step. It cannot reach GNFS's L[⅓] for any constant β. Moreover, B1/B2 tie the lattice dimension to the
  u–v factor base n, so a subexponential base means a lattice of dimension L[½]. By B4, approximate CVP in that
  dimension yields residues whose size grows like δ^n.

## 7. Measured

| Quantity | Value | Source |
|---|---|---|
| β median, exact top-5000, c = 1 (per (bits, n), medians over 3 keys) | 1.24–1.77 at 32 bits; 1.74–2.61 at 80 bits; 2.13–6.50 at 128 bits. The best n at each size never goes below 1.24 | aggregate_exact_enum.csv |
| β trend with bits at fixed n | +0.053/bit (n = 24), +0.022/bit (n = 32), +0.003/bit (n = 48), all positive (p ≤ 0.012) | analyse_phase3.py output |
| smallest single residue seen (β_min over 15,000 vectors) | 0.17 (32 bits) rising to 0.97–2.53 (128 bits) | aggregate_exact_enum.csv |
| H0 test, exact top-K, all sizes | observed 52 relations; HT-expected 143.5; matched-random 135.1; ratio 0.36, Poisson p = 2.6·10⁻¹⁸ (depleted) | exact_enum_yield.csv |
| H0′ test (I4 conditioning), 32–48 bits, 360,000 vectors | observed 129; unconditioned HT 356.7 (ratio 0.36); coprime-conditioned null 95.6 (ratio 1.35) | support_exclusion.csv |
| sr-pairs (B = p_{2nℓ}), 40–100 bits | observed 234 vs size-only null 333.1, ratio 0.70, p = 1.2·10⁻⁸ | large_fb_yield*.csv |
| sr-pair candidates needed (null rate), 40–100 bits | log₁₀ C = 2.38 + 0.064·bits (AIC −30.2); power law C ∝ bits^9.7 (AIC −27.3). The data favour exponential growth only weakly (ΔAIC 2.8), over a narrow range | aggregate_large_fb.csv |
| census: true relations' distance to the target | median 86,000×, minimum 20× the exact-CVP distance; Gaussian-heuristic rank median 10^59, minimum 10^15.7 | census_relations_detail.csv |
| oracle bound W, RSA-2048, fac-relations | n = 10³: 2^3720; 10⁴: 2^810; 10⁵: 2^217; 3·10⁵: 2^85; 10⁶: 2^23 | oracle_bounds.csv |
| oracle bound W, RSA-2048, sr-pairs π(B) = 2nℓ | n = 24…300: 2^1395 … 2^709 | oracle_bounds.csv |
| BKZ-b + Babai floor, RSA-2048 | n = 10⁵: ≥ 10^43.5 candidates (b = 500); n = 3·10⁵: ≥ 10^146; n = 10⁶: ≥ 10^555. One BKZ-500 SVP call costs ≈ 2^146 | approx_cvp_floor.csv |

**Reading the last two rows together (Heuristic).** For BKZ + Babai, the number of candidates is at least the
larger of the two bounds. The two curves cross near n ≈ 10⁵ at about 2^200 (figures/phase3_summary.png,
panel d). That exceeds the 112-bit security level of RSA-2048 before any reduction cost is counted.

## 8. Answer to the Mission-3 question

*"Can stronger lattice reduction produce a genuinely useful relation, or does the construction require
information that is unavailable in a properly generated RSA modulus?"*

Stronger reduction **cannot**, for a structural reason: the lattice ranks vectors by log-scale closeness
(‖e‖ and |ℓ|), while factoring needs a small *additive* residue |u − vN| = v·N^{1−c}·|ℓ| (I2). The factor v is
penalised only weakly (B2). The exact top-K vectors therefore have |z| ≥ N^{1.2} in the median (measured), and
their z are *less* likely to be smooth than random integers of the same size (I4, measured). What the
construction lacks is not hidden information about p and q. It lacks any coupling between lattice distance and
the residue's smoothness, beyond what the residue's size already gives. In the polynomial-dimension regime
that size forces exponential cost (§6). In the large-dimension regime the oracle bound and the
approximate-CVP floor together leave ≳ 2^200 candidates at RSA-2048 (§7).
