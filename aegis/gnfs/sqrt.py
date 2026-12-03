"""Algebraic square root for the GNFS (odd degree, monic f).

Given the multiset S of (a, b) pairs from a dependency, delta = f'(alpha)^2 * prod (a - b alpha) is a square
in Z[alpha]. We compute delta exactly in Z[x]/(f) (product tree), choose an inert prime p = 3 (mod 4) so
Z[alpha]/(p) = GF(p^d) with p^d = 3 (mod 4), take sqrt = delta^((q+1)/4) in GF(q), Hensel-lift the inverse
square root to p^(2^k) beyond the coefficient bound, and verify beta^2 == delta EXACTLY before returning.
This is the "brute-force with p-adic lifting" approach (cf. Couveignes 1993 for odd degree; the exact
product is affordable at the sizes run here). Montgomery/Nguyen's method would be needed at large sizes.
"""
from .poly import mulmod_monic, deriv, inert_primes


def product_tree(polys, f):
    layer = list(polys)
    if not layer:
        return [1] + [0] * (len(f) - 2)
    while len(layer) > 1:
        nxt = []
        for i in range(0, len(layer) - 1, 2):
            nxt.append(mulmod_monic(layer[i], layer[i + 1], f))
        if len(layer) % 2:
            nxt.append(layer[-1])
        layer = nxt
    return layer[0]


def _pow_mod(base, e, f, mod):
    d = len(f) - 1
    r = [1] + [0] * (d - 1)
    b = [x % mod for x in base]
    while e:
        if e & 1:
            r = mulmod_monic(r, b, f, mod)
        b = mulmod_monic(b, b, f, mod)
        e >>= 1
    return r


def algebraic_sqrt(pairs, f, p=None):
    d = len(f) - 1
    fd = deriv(f) + [0] * (d - len(deriv(f)))
    terms = [[a, -b] + [0] * (d - 2) for a, b in pairs]
    gamma = product_tree(terms, f)
    delta = mulmod_monic(mulmod_monic(fd, fd, f), gamma, f)
    bound_bits = max(abs(c) for c in delta).bit_length() + 8 * d + 64
    ps = [p] if p else inert_primes(f, 1 << 20, 3)
    for p in ps:
        dm = [c % p for c in delta]
        if all(c == 0 for c in dm):
            continue
        q = p ** d
        r = _pow_mod(dm, (q + 1) // 4, f, p)
        if mulmod_monic(r, r, f, p) != dm:
            continue                      # delta is not a square mod p (should not happen for a true square)
        # inverse square root s0 = r^{-1} = r^{q-2}
        s = _pow_mod(r, q - 2, f, p)
        mod = p
        while mod.bit_length() < bound_bits:
            mod = mod * mod
            dmod = [c % mod for c in delta]
            # Newton for inverse sqrt: s <- s * (3 - delta s^2) / 2
            s2 = mulmod_monic(s, s, f, mod)
            t = mulmod_monic(dmod, s2, f, mod)
            t = [(-x) % mod for x in t]
            t[0] = (t[0] + 3) % mod
            s = mulmod_monic(s, t, f, mod)
            inv2 = pow(2, -1, mod)
            s = [x * inv2 % mod for x in s]
        beta = mulmod_monic([c % mod for c in delta], s, f, mod)
        beta = [x - mod if x > mod // 2 else x for x in beta]
        if mulmod_monic(beta, beta, f) == delta:
            return beta, dict(inert_prime=p, lift_bits=mod.bit_length(), delta_bits=bound_bits - 8 * d - 64)
    return None, dict(error="square root failed")
