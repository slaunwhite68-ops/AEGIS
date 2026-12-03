"""Phase 3: explicit, algorithm-independent counts for Schnorr-type relations (LATTICE_MATHEMATICS.md, sec. 5).

A Schnorr relation is u - vN = z with u, v smooth over the lattice primes p_1..p_n (automatic for every lattice
vector) and z smooth over a bound B (B = p_n in Schnorr's original fac-relations; B > p_n in the 'sr-pair'
variant). Under the independence heuristic H0 (smoothness of an integer depends only on its size; tested
empirically in E3-B and E3-C) the expected number of such triples with 0 < |z| <= Z is

    R(Z) = 2 Psi_B(Z) * S(N),     S(N) = sum_{v p_n-smooth} psi'_{p_n}(vN)

where psi'_y(x) is the local density of y-smooth integers near x. The number of smooth PAIRS (u, v) with
|u - vN| <= Z -- i.e. every lattice vector, whatever reduction or enumeration produced it -- is 2 Z S(N).
Hence even an oracle that lists smooth pairs in increasing order of |z| must inspect

    W(Z*) = 2 Z* S(N)  pairs, where Z* solves R(Z*) = pi(B) + 1.

All densities use the Hildebrand-Tenenbaum saddle point (validated to ~4% in smooth_density_validation.csv).
Everything is computed in natural logarithms so that N of 2048 bits is handled exactly in log space."""
import math
import numpy as np

def primes_upto(m):
    s = np.ones(m+1, dtype=bool); s[:2] = False
    for i in range(2, int(m**0.5)+1):
        if s[i]: s[i*i::i] = False
    return np.nonzero(s)[0]

def first_primes(k):
    m = max(30, int(k*(math.log(k+2)+math.log(math.log(k+3))+2)))
    while True:
        p = primes_upto(m)
        if len(p) >= k: return p[:k]
        m *= 2

class HT:
    """Hildebrand-Tenenbaum saddle-point estimates for a fixed prime set P (all primes <= y)."""
    def __init__(self, P):
        self.L = np.log(np.asarray(P, dtype=np.float64)); self.lny = float(self.L[-1])
    def alpha(self, lx):
        """Saddle point: sum ln p/(p^a - 1) = ln x (decreasing in a). Safeguarded Newton on a."""
        L = self.L
        g = lambda a: float(np.sum(L/np.expm1(a*L))) - lx
        lo, hi = 1e-12, 1.0
        while g(hi) > 0: hi *= 2
        a = 0.5*(lo+hi)
        for _ in range(60):
            ea = np.expm1(a*L); val = float(np.sum(L/ea)) - lx
            if val > 0: lo = a
            else: hi = a
            if abs(val) < 1e-10*max(1.0, lx) or hi-lo < 1e-15: break
            der = -float(np.sum(L*L*(ea+1)/ea**2))
            an = a - val/der
            a = an if lo < an < hi else 0.5*(lo+hi)
        return a
    def lnPsi(self, lx):
        """ln Psi(x, y), x = e^lx."""
        if lx <= self.lny: return lx            # every integer <= y is y-smooth (up to O(1))
        a = self.alpha(lx); L = self.L
        lnzeta = -float(np.sum(np.log1p(-np.exp(-a*L))))
        phi2 = float(np.sum(L*L*np.exp(a*L)/np.expm1(a*L)**2))
        return a*lx + lnzeta - math.log(a) - 0.5*math.log(2*math.pi*phi2)
    def lndens(self, lx):
        """ln of the local density psi'(x) ~ a Psi(x)/x."""
        if lx <= self.lny: return 0.0
        a = self.alpha(lx)
        return min(0.0, math.log(a) + self.lnPsi(lx) - lx)

def logsumexp(a):
    a = np.asarray(a); m = a.max(); return float(m + np.log(np.sum(np.exp(a-m))))

def lnS(lnN, ht, smax=None, steps=600):
    """ln S(N) = ln sum_{v smooth} psi'(vN) ~ ln int psi'(e^s N) dPsi(e^s), integrated in s = ln v.
    The v = 1 term is added exactly; the integrand is d Psi(e^s)/ds * psi'(e^s N)."""
    smax = smax or 3.0*lnN
    s = np.linspace(0.0, smax, steps+1); ds = s[1]-s[0]
    lp = np.array([ht.lnPsi(x) for x in s])
    dlnPsi = np.gradient(lp, ds)                                   # d ln Psi / ds
    terms = [lp[i] + math.log(max(dlnPsi[i], 1e-300)) + ht.lndens(lnN + s[i]) + math.log(ds) for i in range(1, len(s))]
    return logsumexp([ht.lndens(lnN)] + terms)

def oracle_bound(lnN, n, piB=None, vmax_exp=1.0):
    """Minimal |z| bound Z* with R(Z*) = pi(B)+1 and the oracle work W = 2 Z* S(N) (both as ln), with v
    restricted to v <= N^vmax_exp (default v <= N). Also reports S for v <= N^2 and v <= N^3: when these keep
    growing the sum over v diverges (Psi exponent alpha > 1/2), i.e. relations are NOT scarce for large v, and
    the bound only describes the restricted range v <= N^vmax_exp (flag 'S_converged')."""
    P = first_primes(n); htu = HT(P)
    piB = piB or n
    PB = P if piB == n else first_primes(piB); htz = htu if piB == n else HT(PB)
    ls = lnS(lnN, htu, smax=vmax_exp*lnN, steps=300)
    ls2 = lnS(lnN, htu, smax=2*lnN, steps=300); ls3 = lnS(lnN, htu, smax=3*lnN, steps=300)
    need = math.log(piB + 1)
    lo, hi = 0.0, 1.0
    while math.log(2) + htz.lnPsi(hi) + ls < need: hi *= 2
    for _ in range(100):
        mid = 0.5*(lo+hi)
        if math.log(2) + htz.lnPsi(mid) + ls >= need: hi = mid
        else: lo = mid
    lnZ = hi
    lnW = math.log(2) + lnZ + ls
    a_N = htu.alpha(lnN)
    return dict(n=n, p_n=int(P[-1]), pi_B=piB, B=int(PB[-1]), alpha_at_N=a_N, lnS_vleN=ls, lnS_vleN2=ls2, lnS_vleN3=ls3,
                S_converged=bool(ls3 - ls2 < 0.1), lnZstar=lnZ, lnW=lnW,
                log2_Zstar=lnZ/math.log(2), log2_W=lnW/math.log(2), Zstar_over_N_exponent=lnZ/lnN)
