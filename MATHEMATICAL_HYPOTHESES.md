# Mathematical Hypotheses (Phase 2)
Format per hypothesis: proposition · mechanism / derivation · assumptions · prediction if true · falsifier · experiment ·
result · prior art · classification. Data in `data/`, code in `SOURCE/experiments/`.

## Ranking (Mission 6)
| Rank | Hypothesis | Mathematical plausibility of a *complexity* gain | Difference from established methods | Feasibility here | Evidence | Decisive disproof |
|---|---|---|---|---|---|---|
| 1 | **H-LAT0** lattice relation generation with no leaked bits (Schnorr-type) | low (published claim, refuted) | **high** — no sieve, relations from CVP | high at 32–64 bits | 5 relations / 7 020 CVP on 90 keys; |u−vN| > N always | yield per CVP collapsing with N, or yield ≤ Dickman prediction for |u−vN| |
| 2 | **H-2ADIC** bitwise / 2-adic representation of p·q=N | none without side information (derivation) | medium | high | exact 2^h−1 nodes at δ=0 | exponential node count at δ=0 (observed) |
| 3 | **H-CRT** local modular information | none (derivation) | low | high | MI ≈ null for 8 moduli | MI within permutation null (observed) |
| 4 | **H-REL** relation-collection variants (1LP/2LP) | constant factor only (theory) | low (known) | high | sieve ÷2.4 / ÷5.1, wall ×2.2 / ×27 | net cost not reduced (observed here) |
| 5 | **H-ALPHA** smoothness of QS values vs random | constant factor (multiplier choice) | low (known) | high | ratio 0.35–2.1, tracks α | — (confirmed as known theory) |
| — | **C1** (conjecture) a sub-L[1/3] classical method requires auxiliary numbers smaller than NFS norms | unprovable here | — | — | historical pattern only | a sub-L[1/3] method with NFS-size norms |
Rank 1 was investigated in depth (H-LAT0 below); ranks 2–3 were settled by derivation plus confirming experiment.

## H-LAT0 — lattice relations without leaked factor bits  (strongest candidate)
* **Proposition.** Closest vectors in Schnorr's prime-number lattice (rows (f(i)eᵢ | ⌊C ln pᵢ⌉), target (0…0 | ⌊C ln N⌉), C=N^c)
  yield exponent vectors e with u=∏p^{e⁺}, v=∏p^{e⁻}, u/v≈N, such that z=u−vN is pₙ-smooth often enough to collect n+2 relations
  u ≡ z (mod N) in sub-exponential (Schnorr: polynomial) time.
* **Mechanism.** |Σeᵢ ln pᵢ − ln N| ≈ ε small ⇒ |z| = vN·|e^{±ε}−1| ≈ vN·ε. Smoothness of z then follows Dickman ρ(log|z|/log pₙ)
  unless the lattice output is *structurally* smoother than its size.
* **What information does it require?** Only N — no leaked bits. That is what makes it the strongest candidate. The question is
  purely whether |z| can be made small enough: with v ≥ 1 and ε ≥ 1/C, |z| ≳ N/C·v, and v grows with the lattice dimension.
* **Prediction if Schnorr is right:** yield per CVP roughly constant as N grows, and above ρ(log|z|/log pₙ).
* **Falsifier:** yield per CVP falling steeply with N, and observed yield ≈ ρ-prediction (no structural smoothness).
* **Experiments:** `exp_schnorr.py` (n=24 primes, c=1, 8 reductions × 13 Babai targets per N, 3 keys per size 32–64 bits, QS baseline on
  the same N); `exp_schnorr_deep.py` (sizes of z vs Dickman prediction, 2 keys per size).
* **Result.** 90 CSPRNG keys (32–64 bits; n∈{24,48}; c∈{0.8,1.0,1.3}; 3 keys per cell), 7 020 exact CVP calls: **5 fac-relations in total** (32-bit: 4, 40-bit: 1, 48–64-bit: 0) against ≥26 needed per key; **no key factored**. Median log₂|u−vN| = 48, 60, 74, 92, 111 for 32/40/48/56/64-bit N — always larger than N (ratio of exponents 1.04–2.56), and larger n or c made it worse. Dickman ρ at those sizes predicts 10⁻⁴…10⁻¹⁵ per candidate, consistent with the observed near-zero yield: no evidence of structural smoothness beyond size. QS factored 87/90 of the same keys (the 3 failures, all 32-bit, were a QS bug found here and since fixed — see INDEPENDENT_AUDIT §C). Limitation: LLL+Babai only, not the BKZ/primal-dual reduction Schnorr specified; a float64 first attempt was invalid (C·ln p > 2⁵³) and was discarded unrun.
* **Prior art.** Schnorr ePrint 2021/232, 2021/933; refutations by Ducas (SchnorrGate) and Aboumrad–Widdows–Kaushik arXiv:2308.07804.
* **Classification.** **Falsified at 32–64 bits** with LLL+Babai (reproduces the published refutations). Not a factoring method for proper keys at any size tested.

## H-2ADIC — 2-adic (bitwise) representation of p·q = N
* **Proposition.** Writing p,q bitwise from the least significant end, the constraint p·q ≡ N (mod 2^{i+1}) prunes candidates fast
  enough to factor without side information.
* **Derivation.** Bit i of p·q equals pᵢ ⊕ qᵢ ⊕ (carry from lower bits) because p₀=q₀=1. Hence exactly 2 of the 4 extensions survive
  each level: the candidate set at depth i has size exactly 2^i (**theorem**, by induction). Reaching depth h=log₂√N costs 2^h − 1
  nodes ≈ √N. With a random fraction δ of the bits of each factor known, a wrong node has expected 2−2δ+δ²/2 children; the tree is
  sub-critical iff δ > 2−√2 ≈ 0.586.
* **Experiment** (`exp_modular_info.py`): δ=0, h=16,18,20,22 → nodes 65 535, 262 143, 1 048 575, 4 194 303 = 2^h−1 exactly.
  δ ∈ [0.45,0.70], 512-bit keys, 6 each, node budget 3·10⁵: success 0/6 (0.45), 3/6 (0.50), 5/6 (0.55), 6/6 (≥0.58).
* **Classification.** **Falsified as a factoring method** (exponential, ≈√N, at δ=0 — proved). Useful only as a partial-exposure
  attack; reproduces Heninger–Shacham 2009. The p,q-only threshold 2−√2 is derived here; not checked against their text.

## H-CRT — local modular information
* **Proposition.** Residues N mod ℓ (small ℓ) carry information about p mod ℓ.
* **Derivation.** For ℓ∤N, every unit r mod ℓ is consistent (q≡N·r⁻¹). If p and q are independently equidistributed over units, then
  P(p≡r | N≡n) = 1/φ(ℓ): **zero mutual information**. Aggregating over all ℓ ≤ L only reconstructs N mod ∏ℓ, i.e. N itself; any
  further constraint must use the integer equation p·q=N, which is the original problem. Constraints that *are* informative (φ(N),
  p+q, a multiple of λ(N), square roots mod N) are each provably **equivalent** to factoring (Miller 1976, Rabin 1979; demonstrated in
  `rsalab/reductions.py`, suite category `reduction_demo`).
* **Experiment.** 20 000 CSPRNG 64-bit keys, ℓ ∈ {3,5,7,11,13,17,8,16}, plug-in MI vs 300-permutation null: all p ≥ 0.11 (first run)
  and p ≥ 0.19 (independent rerun). **Falsified** (no local information), as derived.

## H-REL — relation-collection variants
Single and double large-prime variations (with union-find cycle detection) implemented and measured under identical N/B/block on 12
keys (80–104 bits): sieve length ÷2.4 (1LP), ÷5.1 (2LP); wall time ×2.2 (1LP), ×27 (2LP) — `data/large_prime_controlled.csv`.
**Level 2**, implementation- and size-dependent. Literature crossover for 2LP ≈75 decimal digits (Boender–te Riele 1996).

## H-ALPHA — smoothness of QS polynomial values
Measured ratio P_smooth(QS values)/P_smooth(random, same size) = 0.35–2.11 across three N, sign predicted by the α correction.
Known theory (multiplier selection). **Reproduction.**

## Mission 3E — connections to other areas (each with a specific statement)
| Area | Specific statement examined | Outcome |
|---|---|---|
| Algebraic geometry | Group order of E(F_p) smooth ⇒ factor found (ECM) | established method; cost set by smallest factor (B7 of audit) |
| Algebraic number theory | Norms in Z[α] for f(m)≡0 mod N are smaller than √N (NFS) | established; source of L[1/3] |
| Diophantine approximation | Continued fractions of √N (CFRAC), of e/N (Wiener), lattice CVP (H-LAT0) | CFRAC = L[1/2]; Wiener needs small d; H-LAT0 tested |
| Computational algebra | Bit-level polynomial system for p·q=N (Gröbner/SAT form) | equivalent to H-2ADIC tree; exponential without side info (proved) |
| Analytic number theory | Ψ(x,y)≈x·ρ(u) cost model | validated (audit B1); gives cost, not an algorithm |
| Graph/combinatorics | Large-prime relation graph, cycles ⇒ relations | implemented (H-REL); constant factor |
| Representation theory | — | no concrete testable statement identified; **not pursued** rather than invented |

## Conjecture C1 (stated, not claimed)
A classical algorithm below L[1/3] would need auxiliary numbers asymptotically smaller (or provably smoother) than NFS norms, or a
mechanism other than smooth relations. This is a reading of history, not a theorem; no lower bound for factoring is known.
