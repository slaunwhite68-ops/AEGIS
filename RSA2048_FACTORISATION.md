# RSA-2048 factorisation — status, strategy, obstacles

## Level 5 status: **NOT ACHIEVED.**
No 2048-bit modulus was factored. No 2048-bit challenge was attempted, because every available method is infeasible by many orders of
magnitude (below), and an attempt would produce no evidence.

## What was actually done at the target's structure (but at small sizes)
Proper keys (CSPRNG, balanced, |p−q| bound) up to 176 bits (56 keys, 56–176 bits) were factored by QS with only N given; every factor
verified by Baillie–PSW + 40-round random-base MR. This is **not** evidence about 2048 bits.

## Feasibility (Mission 7), every number heuristic
| Quantity | Value | Basis |
|---|---|---|
| RSA-240 → RSA-250 cost ratio | 3.00 observed vs 2.71 L[1/3] prediction | verified records, same hardware/software |
| RSA-2048 core-years from RSA-250, c=(64/9)^(1/3) | 6.3·10¹⁴ | L[1/3] ratio, o(1) dropped |
| same, c fitted to 240→250 (2.117) | 8.8·10¹⁵ | two-point fit, noisy |
| same, c ±5 % | 1.7·10¹⁴ – 2.3·10¹⁵ | sensitivity |
| matrix-step core-years (250 cy × L[1/3,2β] ratio) | 5.8·10¹³ | heuristic, β=(8/9)^(1/3) |
| matrix dimension relative to RSA-250 | ×4.8·10⁵ | heuristic; absolute size NOT sourced |
**Dominant uncertainties:** (1) the constant c and the dropped o(1) — together they move the estimate by >10× between defensible
choices; (2) future algorithmic/implementation gains (RSA-240/250 were "significantly less expensive than anticipated", per their
authors); (3) the matrix step's memory/communication, which core-years do not capture; (4) hardware reference (core-years on a 2.1 GHz
Xeon ≠ elapsed time: RSA-250's 2 700 core-years ran in a few months on tens of thousands of machines).
**Robust conclusion:** 10¹⁴–10¹⁶ core-years for GNFS at 2048 bits, i.e. ≥10¹¹× the largest factorisation ever done. The precise figure is
uncertain; the infeasibility is not.

## What would change this
A classical method with exponent below 1/3 (none known; see conjecture C1), or a large fault-tolerant quantum computer (Shor). None of
the hypotheses tested here moves the estimate at all.
