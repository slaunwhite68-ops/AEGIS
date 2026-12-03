# Mission 8 — Secondary cryptography research (honest scope)

## Decision: no new construction proposed
The directive asks for a construction only if it offers a genuine advantage and comes with a precise security model, assumptions,
known attacks and a statement of novelty. The factoring programme produced **no new hardness insight** (`BREAKTHROUGH_ASSESSMENT.md`),
so there is nothing from it to build on. An "original" cryptosystem invented without such a basis would violate the directive's own
rule ("do not mistake an unfamiliar construction for a secure one"). None is proposed.

## What the research does imply (with evidence)
1. **Properly generated RSA keys are not weakened by anything tested here.** Every attack that succeeded needed structure absent from
   proper keys (close primes, smooth p−1, shared primes, small d, leaked bits) — `TESTS/results/test_results.csv` categories
   `weak_key_demo` and `side_information`.
2. **Key-generation hygiene is the practical risk surface**: CSPRNG prime generation, |p−q| bounds, uniqueness across keys
   (batch-GCD), standard d; side-channel/partial-exposure resistance (branch-and-prune and Coppersmith thresholds measured here show
   how little leakage suffices: ≈¼·log₂N contiguous bits of one factor, or ≈58.6 % of random bits of both factors).
3. **Migration to post-quantum schemes is motivated by Shor's algorithm, not by classical progress.** Prefer standardised, reviewed
   schemes (NIST FIPS 203 ML-KEM, FIPS 204 ML-DSA, FIPS 205 SLH-DSA — [27], unverified this session), typically deployed in hybrid
   mode with classical schemes during transition.
4. **Lattice-reduction experience from this project is relevant only qualitatively** to lattice cryptography: LLL in dimension ≤ 31
   behaves as expected; it says nothing about the SVP hardness parameters (dimension ≥ 500) that ML-KEM relies on.

## Open items (not pursued, with reason)
- New hardness assumptions: none identified with a plausible security argument.
- Parameter studies of existing PQC schemes: out of scope for a factoring repository; would require established estimators (e.g. the
  lattice estimator) rather than ad-hoc code.
